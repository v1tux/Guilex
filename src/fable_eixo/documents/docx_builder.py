"""Montador de DOCX editável do MANIS (§14).

- Narrativa, dados, títulos e tabelas totalmente editáveis (nunca imagem de
  página).
- Bloco profissional lido exclusivamente de
  ``config/dados_oficiais_escritorio.json``; espaço para assinatura humana;
  proibido inserir assinatura gráfica, certificado ou rubrica.
- Timbre: enquanto ``templates/manis/letterhead_status.json`` não estiver
  ``VALIDATED``, o documento sai como RASCUNHO TÉCNICO com aviso no
  cabeçalho e a versão final permanece bloqueada.
- Nenhum placeholder não resolvido pode restar (validador verifica).
"""

from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.shared import Cm, Emu, Mm, Pt
from PIL import Image

from ..domain.errors import SignatureProhibited
from ..domain.schemas import DraftPayload, EvidenceItem
from .office_config import OfficeConfig

LETTERHEAD_STATUS_FILE = Path(__file__).resolve().parents[3] / \
    "templates" / "manis" / "letterhead_status.json"

DRAFT_BANNER = "RASCUNHO TÉCNICO — TIMBRE NÃO VALIDADO"
STATUS_LINE = "STATUS: AGUARDANDO_VALIDACAO_HUMANA"

# Nomes de campos que caracterizam tentativa de assinatura automática.
_FORBIDDEN_SIGNATURE_KEYS = {"signature_image", "certificate", "rubric",
                             "assinatura_digitalizada"}


def letterhead_status(path: Path = LETTERHEAD_STATUS_FILE) -> dict:
    return json.loads(path.read_text("utf-8"))


LETTERHEAD_METRICS_FILE = Path(__file__).resolve().parents[3] / \
    "templates" / "manis" / "letterhead_metrics.json"
ASSETS_DIR = Path(__file__).resolve().parents[3] / \
    "templates" / "manis" / "assets"
HEADER_IMAGE = ASSETS_DIR / "timbre_cabecalho.png"
FOOTER_IMAGE = ASSETS_DIR / "timbre_rodape.png"
# Larguras e ancoragem do timbre vivem em letterhead_metrics.json, para
# ajustar sem mexer em código quando a medida exata chegar da auditoria.
HEADER_IMAGE_WIDTH_CM = 4.6
# 141/792: proporção da faixa, usada para saber a que altura ancorá-la.
FOOTER_ASPECT = 141 / 792


def letterhead_metrics(path: Path = LETTERHEAD_METRICS_FILE) -> dict:
    """Medidas do timbre canônico; vazio antes da auditoria dos modelos."""
    if not path.exists():
        return {}
    import json as _json
    return _json.loads(path.read_text("utf-8"))


def letterhead_validated(path: Path = LETTERHEAD_STATUS_FILE) -> bool:
    return letterhead_status(path).get("status") == "VALIDATED"


class DocxBuilder:
    def __init__(self, office: OfficeConfig | None = None,
                 letterhead_file: Path = LETTERHEAD_STATUS_FILE) -> None:
        self.office = office or OfficeConfig.load()
        self.letterhead_file = letterhead_file

    # ------------------------------------------------------------------

    def build(
        self,
        payload: DraftPayload,
        evidence_by_id: dict[str, EvidenceItem],
        out_path: str | Path,
        *,
        extra_options: dict | None = None,
    ) -> Path:
        # trava dura: qualquer tentativa de assinatura automática é rejeitada
        for key in (extra_options or {}):
            if key in _FORBIDDEN_SIGNATURE_KEYS:
                raise SignatureProhibited(
                    "Inserção de assinatura, certificado ou rubrica é "
                    "proibida: somente Guilherme assina.", option=key)

        doc = Document()
        self._setup_geometry(doc)
        self._header_footer(doc)

        # Endereçamento
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.add_run(payload.addressing).bold = True

        if payload.title:
            t = doc.add_paragraph()
            t.alignment = WD_ALIGN_PARAGRAPH.CENTER
            t.add_run(payload.title).bold = True

        # Tabela de cabeçalho do processo (editável)
        if payload.header_table:
            table = doc.add_table(rows=0, cols=2)
            table.style = "Table Grid"
            for entry in payload.header_table:
                row = table.add_row()
                row.cells[0].paragraphs[0].add_run(entry.label).bold = True
                row.cells[1].paragraphs[0].add_run(entry.value)

        doc.add_paragraph()
        q = doc.add_paragraph(payload.qualification_paragraph)
        q.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

        # Seções
        for section in list(payload.sections) + [payload.requests_section]:
            doc.add_heading(section.heading, level=min(section.level + 1, 4))
            for para in section.paragraphs:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                self._add_runs(p, para.text, para.bold_runs)
            for tbl in section.tables:
                if tbl.title:
                    tp = doc.add_paragraph()
                    tp.add_run(tbl.title).bold = True
                table = doc.add_table(rows=1, cols=len(tbl.header))
                table.style = "Table Grid"
                for i, h in enumerate(tbl.header):
                    table.rows[0].cells[i].paragraphs[0].add_run(h).bold = True
                for row_values in tbl.rows:
                    row = table.add_row()
                    for i, v in enumerate(row_values):
                        row.cells[i].paragraphs[0].add_run(v)
            for img in section.images:
                ev = evidence_by_id.get(img.evidence_id)
                if ev is None:
                    raise KeyError(
                        f"Imagem referencia evidência inexistente: "
                        f"{img.evidence_id}")
                self._add_image_with_caption(doc, ev, img.caption)

        # Local e data
        doc.add_paragraph()
        city = payload.signature_city or self.office.signature_city
        date_text = payload.signature_date_text or "[DATA]"
        loc = doc.add_paragraph(f"{city}, {date_text}.")
        loc.alignment = WD_ALIGN_PARAGRAPH.RIGHT

        # Bloco profissional (fonte canônica única) + espaço para assinatura
        doc.add_paragraph()
        doc.add_paragraph()
        sig_space = doc.add_paragraph("_" * 46)
        sig_space.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for line in self.office.professional_block_lines:
            bp = doc.add_paragraph(line)
            bp.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Notas de rodapé (fontes verificadas usadas)
        used = [c for c in payload.citations if c.footnote]
        if used:
            doc.add_paragraph()
            nh = doc.add_paragraph()
            nh.add_run("Notas de rodapé").bold = True
            for i, c in enumerate(used, start=1):
                doc.add_paragraph(f"[{i}] {c.footnote}")

        out = Path(out_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        doc.save(str(out))
        return out

    # ------------------------------------------------------------------

    def _setup_geometry(self, doc: Document) -> None:
        """Geometria do template canônico, medida nos modelos aprovados.

        Cai para A4/2,5 cm/Times somente se as métricas não existirem — o
        que só acontece antes da auditoria dos modelos. Geometria chutada
        gera peça com cara diferente da do escritório.
        """
        m = letterhead_metrics()
        pagina = m.get("page") or {}
        margens = m.get("margins_mm") or {}
        fonte = m.get("body_font") or {}
        for section in doc.sections:
            section.page_width = Mm(pagina.get("width_mm", 210.0))
            section.page_height = Mm(pagina.get("height_mm", 297.0))
            section.top_margin = Mm(margens.get("top", 25.0))
            section.bottom_margin = Mm(margens.get("bottom", 25.0))
            section.left_margin = Mm(margens.get("left", 25.0))
            section.right_margin = Mm(margens.get("right", 25.0))
            layout = m.get("letterhead_layout") or {}
            # Sem encostar o rodapé na borda, a faixa flutua no meio da
            # folha: ela tem 3,74 cm de altura na largura da página, e a
            # distância padrão de 1,25 cm empurra tudo para cima.
            if layout.get("footer_distance_cm") is not None:
                section.footer_distance = Cm(layout["footer_distance_cm"])
            if layout.get("header_distance_cm") is not None:
                section.header_distance = Cm(layout["header_distance_cm"])
        style = doc.styles["Normal"]
        style.font.name = fonte.get("name", "Times New Roman")
        style.font.size = Pt(fonte.get("size_pt", 12))

    @staticmethod
    def _ancorar_na_pagina(run, x_emu: int, y_emu: int) -> None:
        """Transforma a última imagem do run em imagem flutuante, ancorada
        à página.

        Imagem em parágrafo depende de recuo, e recuo negativo é aparado na
        renderização — foi por isso que a faixa do rodapé insistia em não
        chegar à borda. Ancorada à página, a posição é absoluta: x e y são
        medidos da borda do papel, não da coluna de texto.
        """
        from docx.oxml.ns import qn

        inline = run._r.findall(qn("w:drawing"))[-1][0]
        if not inline.tag.endswith("inline"):
            return
        anchor = OxmlElement("wp:anchor")
        for chave, valor in (("distT", "0"), ("distB", "0"), ("distL", "0"),
                             ("distR", "0"), ("simplePos", "0"),
                             ("relativeHeight", "251658240"),
                             ("behindDoc", "1"), ("locked", "0"),
                             ("layoutInCell", "1"), ("allowOverlap", "1")):
            anchor.set(chave, valor)

        simples = OxmlElement("wp:simplePos")
        simples.set("x", "0")
        simples.set("y", "0")
        anchor.append(simples)

        for nome, relativo, deslocamento in (("wp:positionH", "page", x_emu),
                                             ("wp:positionV", "page", y_emu)):
            posicao = OxmlElement(nome)
            posicao.set("relativeFrom", relativo)
            offset = OxmlElement("wp:posOffset")
            offset.text = str(int(deslocamento))
            posicao.append(offset)
            anchor.append(posicao)

        for filho in list(inline):
            anchor.append(filho)
        anchor.insert(4, OxmlElement("wp:wrapNone"))
        inline.getparent().replace(inline, anchor)

    def _header_footer(self, doc: Document) -> None:
        """Timbre oficial: logotipo no topo, faixa de contato no rodapé.

        As imagens são a papelaria do escritório, versionada em
        ``templates/manis/assets``. Faltando o arquivo, cai para o nome do
        escritório em texto — peça sem timbre é melhor que peça que finge
        ter timbre.
        """
        validated = letterhead_validated(self.letterhead_file)
        layout = letterhead_metrics().get("letterhead_layout") or {}
        nome = self.office.raw["office"]["display_name"]
        for section in doc.sections:
            header_p = section.header.paragraphs[0]
            header_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            if HEADER_IMAGE.exists():
                header_p.add_run().add_picture(
                    str(HEADER_IMAGE),
                    width=Cm(layout.get("header_image_width_cm")
                             or HEADER_IMAGE_WIDTH_CM))
            else:
                header_p.add_run(nome).bold = True
            if not validated:
                aviso = section.header.add_paragraph()
                aviso.alignment = WD_ALIGN_PARAGRAPH.CENTER
                aviso.add_run(DRAFT_BANNER).bold = True

            footer_p = section.footer.paragraphs[0]
            if FOOTER_IMAGE.exists():
                # A faixa sangra até as bordas: ocupa a página inteira e
                # recua a margem esquerda, senão fica encolhida no meio da
                # coluna de texto — foi assim que saiu na primeira versão.
                if layout.get("footer_full_page_width"):
                    largura_cm = Emu(section.page_width).cm
                else:
                    largura_cm = (layout.get("footer_image_width_cm")
                                  or Emu(section.page_width
                                         - section.left_margin
                                         - section.right_margin).cm)
                # A linha de status vem ANTES da faixa: depois da barra
                # azul ela fica solta no pé da página, fora do timbre.
                # Não é decoração — todo documento gerado tem de dizer que
                # aguarda validação humana. Na papelaria de Guilherme ela
                # não existe porque lá as peças já estão assinadas; aqui,
                # nunca estão.
                footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                footer_p.add_run(STATUS_LINE).font.size = Pt(6)
                faixa = section.footer.add_paragraph()
                faixa.alignment = WD_ALIGN_PARAGRAPH.LEFT
                faixa.paragraph_format.space_before = Pt(0)
                faixa.paragraph_format.space_after = Pt(0)
                if layout.get("footer_full_page_width"):
                    # Os dois recuos, não só o esquerdo: com a margem
                    # direita ainda valendo, o parágrafo continua limitado
                    # à coluna de texto e a faixa é empurrada para dentro.
                    # A barra azul vai de ponta a ponta na imagem — o vão
                    # branco era daqui.
                    faixa.paragraph_format.left_indent = Emu(
                        -section.left_margin)
                    faixa.paragraph_format.right_indent = Emu(
                        -section.right_margin)
                run_faixa = faixa.add_run()
                run_faixa.add_picture(str(FOOTER_IMAGE),
                                      width=Cm(largura_cm))
                if layout.get("footer_full_page_width"):
                    altura = Cm(largura_cm * FOOTER_ASPECT)
                    self._ancorar_na_pagina(
                        run_faixa, 0, int(section.page_height) - int(altura))
            else:
                footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                footer_p.add_run(STATUS_LINE)

    @staticmethod
    def _add_runs(paragraph, text: str, bold_fragments: list[str]) -> None:
        """Aplica negrito aos fragmentos indicados, mantendo texto editável."""
        remaining = text
        while remaining:
            positions = [(remaining.find(f), f) for f in bold_fragments
                         if f and f in remaining]
            positions = [(i, f) for i, f in positions if i >= 0]
            if not positions:
                paragraph.add_run(remaining)
                break
            i, frag = min(positions)
            if i > 0:
                paragraph.add_run(remaining[:i])
            paragraph.add_run(frag).bold = True
            remaining = remaining[i + len(frag):]

    @staticmethod
    def _add_image_with_caption(doc: Document, evidence: EvidenceItem,
                                caption: str) -> None:
        path = Path(evidence.storage_path)
        if not path.exists():
            raise FileNotFoundError(
                f"Arquivo de evidência ausente: {evidence.evidence_id}")
        with Image.open(path) as im:
            width_px, height_px = im.size
        # largura máxima útil ~16 cm; altura proporcional (sem deformação)
        max_width_cm = 16.0
        dpi = 96.0
        width_cm = min(max_width_cm, width_px / dpi * 2.54)
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        run.add_picture(str(path), width=Cm(width_cm))
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap_run = cap.add_run(caption)
        cap_run.font.size = Pt(9)
        cap_run.italic = True
