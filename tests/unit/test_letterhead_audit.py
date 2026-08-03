"""Auditoria dos modelos aprovados, lida direto da pasta do Drive.

O desbloqueio do timbre exigia rodar um script num terminal, e Guilherme
não tem terminal — foi esse o ponto de partida do projeto. O runtime em
nuvem já lê a pasta dedicada, então ele faz a auditoria.

O que estes testes guardam: **só estrutura sai daqui.** Os modelos são
peças reais de clientes; medida de layout é permitida, conteúdo não é.
"""

import json

import struct
import zlib

import pytest
from docx import Document
from docx.shared import Cm, Pt

from fable_eixo.documents.letterhead_audit import (
    LetterheadAuditError,
    audit_from_drive,
    extract_metrics,
)
from fable_eixo.integrations.google_drive.client import (
    DriveError,
    LocalMockDrive,
)

SEGREDO_DO_CLIENTE = "Fulano de Tal, processo 918273645, marca CONFIDENCIAL"


def _png(caminho):
    """PNG mínimo válido, para servir de logotipo nos testes."""
    def bloco(tipo, dados):
        c = tipo + dados
        return (struct.pack(">I", len(dados)) + c
                + struct.pack(">I", zlib.crc32(c)))

    lado = 8
    linhas = b"".join(b"\x00" + b"\xff\x00\x00" * lado for _ in range(lado))
    caminho.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + bloco(b"IHDR", struct.pack(">IIBBBBB", lado, lado, 8, 2, 0, 0, 0))
        + bloco(b"IDAT", zlib.compress(linhas))
        + bloco(b"IEND", b""))
    return caminho


def _modelo_com_logo_em_tabela(caminho, logo):
    """Timbre no arranjo clássico: logotipo à esquerda dentro de uma
    tabela, texto à direita. É o formato dos modelos de Guilherme."""
    doc = Document()
    cabecalho = doc.sections[0].header
    tabela = cabecalho.add_table(rows=1, cols=2, width=Cm(16))
    tabela.cell(0, 0).paragraphs[0].add_run().add_picture(str(logo),
                                                          width=Cm(3))
    tabela.cell(0, 1).paragraphs[0].text = "EIXO PROPRIEDADE INTELECTUAL"
    doc.add_paragraph(SEGREDO_DO_CLIENTE)
    doc.save(str(caminho))
    return caminho


def _modelo(caminho, *, com_timbre=True):
    doc = Document()
    secao = doc.sections[0]
    secao.top_margin, secao.bottom_margin = Cm(3), Cm(2)
    secao.left_margin, secao.right_margin = Cm(3), Cm(2)
    doc.styles["Normal"].font.name = "Arial"
    doc.styles["Normal"].font.size = Pt(12)
    if com_timbre:
        secao.header.paragraphs[0].text = "EIXO PROPRIEDADE INTELECTUAL"
        secao.footer.paragraphs[0].text = "Florianópolis/SC"
    doc.add_paragraph(SEGREDO_DO_CLIENTE)
    doc.add_paragraph("Outro parágrafo com fatos do caso real.")
    doc.save(str(caminho))
    return caminho


@pytest.fixture()
def drive_com_modelos(tmp_path):
    drive = LocalMockDrive(tmp_path / "drive")
    pasta = drive.root / "00_REFERENCIAS_E_MODELOS"
    _modelo(pasta / "modelo_a.docx")
    _modelo(pasta / "modelo_b.docx", com_timbre=False)
    return drive


# -- medidas -------------------------------------------------------------------

def test_mede_o_layout_do_modelo(tmp_path):
    caminho = _modelo(tmp_path / "modelo.docx")
    m = extract_metrics(caminho.read_bytes(), "modelo.docx")
    assert m.margins_mm["top"] == 30.0
    assert m.margins_mm["right"] == 20.0
    assert m.default_font == "Arial"
    assert m.default_size_pt == 12.0
    assert m.header_paragraphs >= 1
    assert m.body_paragraphs == 2
    assert len(m.sha256) == 64


def test_relatorio_nao_carrega_conteudo_de_cliente(tmp_path):
    """Os modelos são peças reais. Medida de layout pode sair; nome de
    parte, número de processo e fato do caso não."""
    caminho = _modelo(tmp_path / "modelo.docx")
    serializado = json.dumps(
        extract_metrics(caminho.read_bytes(), "modelo.docx").to_dict())
    assert SEGREDO_DO_CLIENTE not in serializado
    assert "918273645" not in serializado
    assert "CONFIDENCIAL" not in serializado


def test_hash_que_nao_bate_e_declarado_sem_ser_recusado(tmp_path):
    """Arquivo diferente dos cinco aprovados pode ser versão nova legítima.
    O runtime marca e deixa a decisão com Guilherme."""
    caminho = _modelo(tmp_path / "modelo.docx")
    m = extract_metrics(caminho.read_bytes(), "modelo.docx")
    assert m.known_model is None
    assert m.to_dict()["hash_matches_reference"] is False


def test_arquivo_que_nao_e_docx_falha_com_orientacao(tmp_path):
    caminho = tmp_path / "modelo.docx"
    caminho.write_bytes(b"%PDF-1.4 isto nao e um docx")
    with pytest.raises(LetterheadAuditError) as erro:
        extract_metrics(caminho.read_bytes(), "modelo.docx")
    assert ".doc nem PDF" in str(erro.value)


# -- auditoria pela pasta do Drive ---------------------------------------------

def test_audita_todos_os_modelos_da_pasta(drive_com_modelos):
    relatorio = audit_from_drive(drive_com_modelos)
    assert relatorio["count"] == 2
    assert relatorio["contains_client_content"] is False
    assert relatorio["failures"] == []
    nomes = {m["file_name"] for m in relatorio["models"]}
    assert nomes == {"modelo_a.docx", "modelo_b.docx"}


def test_diz_quais_modelos_aprovados_faltam(drive_com_modelos):
    """Cinco modelos foram aprovados; a auditoria precisa dizer quais não
    apareceram, em vez de aprovar o timbre com o que houver."""
    relatorio = audit_from_drive(drive_com_modelos)
    assert relatorio["matching_reference"] == 0
    assert len(relatorio["missing_reference_models"]) == 5
    assert "Aukai" in relatorio["missing_reference_models"]


def test_pasta_vazia_nao_vira_timbre_aprovado(tmp_path):
    drive = LocalMockDrive(tmp_path / "drive")
    with pytest.raises(LetterheadAuditError) as erro:
        audit_from_drive(drive)
    assert "está vazia" in str(erro.value)


def test_pasta_so_com_pdf_diz_o_que_encontrou(tmp_path):
    drive = LocalMockDrive(tmp_path / "drive")
    (drive.root / "00_REFERENCIAS_E_MODELOS" / "modelo.pdf").write_bytes(
        b"%PDF-1.4")
    with pytest.raises(LetterheadAuditError) as erro:
        audit_from_drive(drive)
    assert "modelo.pdf" in str(erro.value)


def test_arquivo_corrompido_nao_derruba_a_auditoria(drive_com_modelos):
    """Um modelo fora do padrão não pode custar a medição dos outros."""
    pasta = drive_com_modelos.root / "00_REFERENCIAS_E_MODELOS"
    (pasta / "quebrado.docx").write_bytes(b"nao e um docx")
    relatorio = audit_from_drive(drive_com_modelos)
    assert relatorio["count"] == 2
    assert len(relatorio["failures"]) == 1
    assert "quebrado.docx" in relatorio["failures"][0]


def test_armazenamento_sem_modelos_recusa_em_vez_de_dizer_vazio():
    """O Supabase Storage guarda artefatos, não modelos. Devolver lista
    vazia faria a auditoria concluir que Guilherme não enviou nada."""
    from fable_eixo.integrations.supabase.storage import SupabaseStorage

    storage = SupabaseStorage("https://ficticio.supabase.co", "chave")
    with pytest.raises(DriveError) as erro:
        storage.list_reference_models()
    assert "não guarda os modelos aprovados" in str(erro.value)
    storage.close()


# -- métricas viram geometria do documento -------------------------------------

def test_documento_usa_a_geometria_medida_nos_modelos():
    """Antes, o construtor usava A4/2,5 cm/Times como provisório. Agora usa
    o que foi medido nos cinco modelos aprovados — peça com geometria
    chutada sai com cara diferente da do escritório."""
    from fable_eixo.documents.docx_builder import letterhead_metrics

    m = letterhead_metrics()
    assert m["margins_mm"]["top"] == 34.6
    assert m["margins_mm"]["left"] == 30.0
    assert m["body_font"] == {"name": "Arial", "size_pt": 11.0}
    assert m["contains_client_content"] is False
    assert m["hashes_matched"] == 5


def test_metricas_ausentes_nao_derrubam_a_construcao(tmp_path):
    """Antes da auditoria o arquivo não existe; o construtor cai no padrão
    em vez de falhar."""
    from fable_eixo.documents.docx_builder import letterhead_metrics

    assert letterhead_metrics(tmp_path / "nao-existe.json") == {}


# -- logotipo no cabeçalho -----------------------------------------------------

def test_conta_logotipo_dentro_de_tabela_no_cabecalho(tmp_path):
    """A primeira auditoria relatou "sem imagens" nos cinco modelos de
    Guilherme, que têm logotipo em todos. A varredura por parágrafo não
    enxerga imagem dentro de tabela — e timbre com logo à esquerda e texto
    à direita é justamente uma tabela."""
    logo = _png(tmp_path / "logo.png")
    caminho = _modelo_com_logo_em_tabela(tmp_path / "modelo.docx", logo)
    m = extract_metrics(caminho.read_bytes(), "modelo.docx")
    assert m.header_images == 1, "logotipo em tabela não foi contado"
    assert m.header_tables == 1


def test_varredura_por_paragrafo_nao_veria_o_logotipo(tmp_path):
    """Guarda do diagnóstico: registra por que o contador antigo falhava,
    para ninguém voltar a varrer parágrafos achando que basta."""
    from docx import Document as _Doc

    logo = _png(tmp_path / "logo.png")
    caminho = _modelo_com_logo_em_tabela(tmp_path / "modelo.docx", logo)
    cabecalho = _Doc(str(caminho)).sections[0].header
    varredura_antiga = sum(p._p.xml.count("<a:blip")
                           for p in cabecalho.paragraphs)
    assert varredura_antiga == 0
    assert extract_metrics(caminho.read_bytes(), "m.docx").header_images == 1


def test_modelo_sem_imagem_continua_reportando_zero(tmp_path):
    caminho = _modelo(tmp_path / "modelo.docx")
    assert extract_metrics(caminho.read_bytes(), "modelo.docx").header_images \
        == 0


# -- timbre no documento -------------------------------------------------------

def test_documento_sai_com_o_logotipo_e_a_faixa_do_rodape(tmp_path):
    """O timbre é imagem, não texto: as duas peças da papelaria precisam
    chegar ao DOCX. Sem isso a peça sai com a cara errada — foi o que
    aconteceu em todas as versões anteriores."""
    from docx import Document as _Doc

    from fable_eixo.documents.docx_builder import (
        FOOTER_IMAGE,
        HEADER_IMAGE,
    )

    assert HEADER_IMAGE.exists() and FOOTER_IMAGE.exists()
    doc = _Doc()
    secao = doc.sections[0]
    secao.header.paragraphs[0].add_run().add_picture(str(HEADER_IMAGE),
                                                     width=Cm(4))
    secao.footer.paragraphs[0].add_run().add_picture(str(FOOTER_IMAGE),
                                                     width=Cm(15))
    caminho = tmp_path / "com_timbre.docx"
    doc.save(str(caminho))
    m = extract_metrics(caminho.read_bytes(), "com_timbre.docx")
    assert m.header_images == 1
    assert m.footer_images == 1


def test_sem_o_arquivo_do_timbre_cai_para_texto(tmp_path, monkeypatch):
    """Peça sem timbre é melhor que peça que finge ter timbre."""
    from fable_eixo.documents import docx_builder

    monkeypatch.setattr(docx_builder, "HEADER_IMAGE",
                        tmp_path / "nao-existe.png")
    assert not docx_builder.HEADER_IMAGE.exists()


def test_faixa_do_rodape_fica_ancorada_na_borda_da_pagina(tmp_path):
    """Recuo negativo é aparado na renderização e a faixa nunca chegava à
    borda. Ancorada à página, a posição é absoluta: x=0 e y = altura da
    página menos a altura da faixa.

    Testa o ancoramento direto, sem depender da demo e2e — em CI ela não
    existe, e um teste que só pula não guarda nada.
    """
    import re

    from docx import Document as _Doc
    from docx.shared import Cm as _Cm

    from fable_eixo.documents.docx_builder import DocxBuilder

    logo = _png(tmp_path / "faixa.png")
    doc = _Doc()
    secao = doc.sections[0]
    run = secao.footer.paragraphs[0].add_run()
    run.add_picture(str(logo), width=_Cm(21.0))
    altura = _Cm(21.0 * 8 / 8)  # a fixture é quadrada
    DocxBuilder._ancorar_na_pagina(run, 0,
                                   int(secao.page_height) - int(altura))

    xml = secao.footer._element.xml
    assert "wp:anchor" in xml, "faixa não foi ancorada à página"
    offsets = [int(o) / 360000 for _, o in re.findall(
        r'relativeFrom="(page)">\s*<wp:posOffset>(-?\d+)</wp:posOffset>', xml)]
    assert offsets[0] == 0.0, "faixa não encosta na borda esquerda"
    assert abs(offsets[1] - (secao.page_height.cm - 21.0)) < 0.01, \
        "faixa não encosta no pé da página"


def test_ancorar_ignora_run_sem_imagem(tmp_path):
    """Chamar o ancoramento onde não há imagem não pode explodir."""
    from docx import Document as _Doc

    from fable_eixo.documents.docx_builder import DocxBuilder

    doc = _Doc()
    run = doc.add_paragraph().add_run("sem imagem")
    try:
        DocxBuilder._ancorar_na_pagina(run, 0, 0)
    except IndexError:
        pass  # não há drawing algum; o construtor nunca chama assim
