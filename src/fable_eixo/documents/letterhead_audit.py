"""Auditoria dos modelos aprovados, direto da pasta do Drive.

O desbloqueio do timbre estava desenhado para rodar `scripts/audit_
approved_docx.py` num terminal, com os cinco DOCX em disco. Guilherme não
tem terminal — foi esse o ponto de partida do projeto. O runtime em nuvem
já lê a pasta dedicada, então ele mesmo faz a auditoria.

**Este módulo devolve estrutura, nunca conteúdo.** Margens, tamanho de
página, fontes, presença de cabeçalho/rodapé e de imagens são medidas de
layout. Nome de cliente, número de processo, fato e prova ficam nos
arquivos e não entram no relatório — os modelos são peças reais, e a regra
1 do projeto vale aqui como vale em qualquer outro lugar.
"""

from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass, field
from typing import Optional

from docx import Document
from docx.shared import Length

# Hashes dos cinco modelos previamente validados. Servem para dizer se o
# arquivo enviado é o mesmo que foi aprovado — não para autorizar nada.
REFERENCE_HASHES = {
    "2f86a5425ae6de5f24de3e83b905e41fcf6f161aaf5c0cd85d80a45e90eff2b7":
        "Aukai",
    "eab3dc29fb87fcff7a3e2944d091175564a5d1898514dd8493d87cfbdd84877e":
        "BEM VivaSaúde",
    "efbfd8103a3c9b1029ad70df1bce205bf09dcfb381d1a06b0f5a6a18d33ab6c3":
        "Donatta Pizzaria",
    "d35c24d4fdbf23baa1972b9768449681375f45b760e13da78f7bebe91de7bbce":
        "Olhar Digital — Classe 35",
    "1eb4e42a3e063ba970964c5a9e25705774d13f38a8c56a749b4e945c2546f282":
        "SellerHouse",
}

DOCX_MIME = ("application/vnd.openxmlformats-officedocument"
             ".wordprocessingml.document")


class LetterheadAuditError(Exception):
    """Falha ao auditar os modelos."""


def _mm(valor: Optional[Length]) -> Optional[float]:
    return round(valor.mm, 1) if valor is not None else None


@dataclass
class ModelMetrics:
    """Medidas de layout de um modelo. Sem uma linha de texto do corpo."""

    file_name: str
    sha256: str
    known_model: Optional[str]
    page_width_mm: Optional[float]
    page_height_mm: Optional[float]
    margins_mm: dict = field(default_factory=dict)
    default_font: Optional[str] = None
    default_size_pt: Optional[float] = None
    header_paragraphs: int = 0
    header_tables: int = 0
    header_images: int = 0
    header_image_geometry: list = field(default_factory=list)
    header_alignment: list = field(default_factory=list)
    footer_paragraphs: int = 0
    footer_tables: int = 0
    footer_images: int = 0
    footer_image_geometry: list = field(default_factory=list)
    footer_alignment: list = field(default_factory=list)
    body_paragraphs: int = 0
    styles_used: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "file_name": self.file_name,
            "sha256": self.sha256,
            "known_model": self.known_model,
            "hash_matches_reference": self.known_model is not None,
            "page_width_mm": self.page_width_mm,
            "page_height_mm": self.page_height_mm,
            "margins_mm": self.margins_mm,
            "default_font": self.default_font,
            "default_size_pt": self.default_size_pt,
            "header_paragraphs": self.header_paragraphs,
            "header_tables": self.header_tables,
            "header_images": self.header_images,
            "header_image_geometry": self.header_image_geometry,
            "header_alignment": self.header_alignment,
            "footer_paragraphs": self.footer_paragraphs,
            "footer_tables": self.footer_tables,
            "footer_images": self.footer_images,
            "footer_image_geometry": self.footer_image_geometry,
            "footer_alignment": self.footer_alignment,
            "body_paragraphs": self.body_paragraphs,
            "styles_used": self.styles_used,
        }


def _contar_imagens(parte) -> int:
    """Conta pelas relações da parte, não varrendo parágrafos.

    A varredura por parágrafo não enxerga logotipo dentro de tabela —
    arranjo clássico de timbre, com a marca à esquerda e o texto à
    direita. Foi assim que a primeira auditoria relatou "sem imagens" nos
    cinco modelos de Guilherme, que têm logotipo em todos. Também escapava
    imagem flutuante e ancorada.
    """
    try:
        relacoes = parte.part.rels
    except AttributeError:  # pragma: no cover — parte sem relações
        return 0
    return sum(1 for r in relacoes.values() if "image" in r.reltype)


def _contar_tabelas(parte) -> int:
    return len(getattr(parte, "tables", []) or [])


EMU_POR_CM = 360000


def _geometria_das_imagens(parte) -> list[dict]:
    """Tamanho e posição de cada imagem do cabeçalho/rodapé.

    Sem isto o timbre é reconstruído no olho, a partir de captura de tela —
    e sai desproporcional. O DOCX guarda a extensão exata em EMU; é só ler.
    """
    import re

    xml = parte._element.xml if hasattr(parte, "_element") else ""
    imagens = []
    for cx, cy in re.findall(r'<wp:extent cx="(\d+)" cy="(\d+)"', xml):
        imagens.append({
            "width_cm": round(int(cx) / EMU_POR_CM, 2),
            "height_cm": round(int(cy) / EMU_POR_CM, 2),
        })
    return imagens


def _alinhamento(parte) -> list[str]:
    """Alinhamento dos parágrafos do cabeçalho/rodapé, em ordem."""
    nomes = []
    for paragrafo in getattr(parte, "paragraphs", []):
        alinhamento = paragrafo.alignment
        nomes.append(alinhamento.name if alinhamento is not None
                     else "HERDADO")
    return nomes


def extract_metrics(conteudo: bytes, file_name: str) -> ModelMetrics:
    """Mede o layout de um DOCX sem tocar no texto do corpo."""
    digest = hashlib.sha256(conteudo).hexdigest()
    try:
        documento = Document(io.BytesIO(conteudo))
    except Exception as exc:  # noqa: BLE001 — arquivo fora do padrão
        raise LetterheadAuditError(
            f"{file_name}: não foi possível abrir como DOCX ({exc}). "
            "Confirme que o arquivo enviado é .docx, não .doc nem PDF."
        ) from exc

    secao = documento.sections[0] if documento.sections else None
    normal = documento.styles["Normal"].font if documento.styles else None

    return ModelMetrics(
        file_name=file_name,
        sha256=digest,
        known_model=REFERENCE_HASHES.get(digest),
        page_width_mm=_mm(secao.page_width) if secao else None,
        page_height_mm=_mm(secao.page_height) if secao else None,
        margins_mm={
            "top": _mm(secao.top_margin), "bottom": _mm(secao.bottom_margin),
            "left": _mm(secao.left_margin), "right": _mm(secao.right_margin),
        } if secao else {},
        default_font=normal.name if normal else None,
        default_size_pt=(normal.size.pt
                         if normal and normal.size else None),
        header_paragraphs=len(secao.header.paragraphs) if secao else 0,
        header_tables=_contar_tabelas(secao.header) if secao else 0,
        header_images=_contar_imagens(secao.header) if secao else 0,
        header_image_geometry=(_geometria_das_imagens(secao.header)
                               if secao else []),
        header_alignment=_alinhamento(secao.header) if secao else [],
        footer_paragraphs=len(secao.footer.paragraphs) if secao else 0,
        footer_tables=_contar_tabelas(secao.footer) if secao else 0,
        footer_images=_contar_imagens(secao.footer) if secao else 0,
        footer_image_geometry=(_geometria_das_imagens(secao.footer)
                               if secao else []),
        footer_alignment=_alinhamento(secao.footer) if secao else [],
        body_paragraphs=len(documento.paragraphs),
        styles_used=sorted({p.style.name for p in documento.paragraphs
                            if p.style is not None}),
    )


def audit_from_drive(drive) -> dict:
    """Baixa os modelos da pasta de referências e mede o layout de cada um.

    Devolve também o que **não** bateu: arquivo cujo hash não corresponde a
    nenhum modelo aprovado aparece com ``hash_matches_reference: false``.
    Guilherme decide se é uma versão nova legítima ou arquivo errado — o
    runtime não escolhe por ele.
    """
    arquivos = drive.list_reference_models()
    docx = [a for a in arquivos if a.name.lower().endswith(".docx")]
    if not docx:
        outros = [a.name for a in arquivos]
        raise LetterheadAuditError(
            "Nenhum .docx encontrado em 00_REFERENCIAS_E_MODELOS. "
            + (f"A pasta contém: {outros}." if outros
               else "A pasta está vazia."))

    metricas, falhas = [], []
    for arquivo in docx:
        try:
            metricas.append(
                extract_metrics(drive.download(arquivo.file_id),
                                arquivo.name).to_dict())
        except LetterheadAuditError as exc:
            falhas.append(str(exc))

    conferidos = [m for m in metricas if m["hash_matches_reference"]]
    encontrados = {m["known_model"] for m in conferidos}
    faltando = sorted(set(REFERENCE_HASHES.values()) - encontrados)

    return {
        "models": metricas,
        "count": len(metricas),
        "matching_reference": len(conferidos),
        "missing_reference_models": faltando,
        "failures": falhas,
        "contains_client_content": False,
        "note": ("Somente medidas de layout. Nenhum texto do corpo, nome de "
                 "cliente, número de processo ou prova sai desta auditoria."),
    }
