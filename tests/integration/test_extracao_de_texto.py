"""Extração do texto dos materiais recebidos.

Esta lacuna foi encontrada no primeiro ensaio real: o sistema validava os
PDFs mas nunca lia o conteúdo, então o Fable só tinha metadados e não
conseguia apurar fato algum — a única saída seria inventar, o que o MANIS
proíbe. O runtime extrai (trabalho determinístico); o Fable lê e interpreta.
"""

from __future__ import annotations

import pytest
from pypdf import PdfWriter

from fable_eixo.domain.schemas import EvidenceKind, MaterialClass
from fable_eixo.evidence.extraction import extract_pdf_text, extract_text
from fable_eixo.remote_mcp.tools import FableTools


def _pdf_com_texto(caminho, texto: str):
    """PDF real com texto embutido, gerado via LibreOffice.

    Pula o teste onde o conversor não estiver disponível, em vez de falhar
    por causa do ambiente.
    """
    import shutil
    import subprocess

    from docx import Document

    if shutil.which("soffice") is None:
        pytest.skip("LibreOffice indisponível para gerar PDF com texto")

    docx = caminho.with_suffix(".docx")
    doc = Document()
    for linha in texto.split("\n"):
        doc.add_paragraph(linha)
    doc.save(str(docx))
    subprocess.run(
        ["soffice", "--headless",
         f"-env:UserInstallation=file://{caminho.parent}/.lo",
         "--convert-to", "pdf", "--outdir", str(caminho.parent), str(docx)],
        capture_output=True, timeout=180, check=False)
    gerado = docx.with_suffix(".pdf")
    if gerado != caminho and gerado.exists():
        gerado.rename(caminho)
    if not caminho.exists():
        pytest.skip("conversão para PDF não produziu arquivo neste ambiente")
    return caminho


@pytest.fixture()
def pdf_da_oposicao(tmp_path):
    return _pdf_com_texto(tmp_path / "peticao_oposicao.pdf", (
        "PETICAO DE OPOSICAO FICTICIA\n"
        "Processo 999000001 - marca ALFAMARK TESTE\n"
        "A Opoente sustenta que os sinais compartilham o sufixo MARK\n"
        "e que ambos foram depositados na classe 35."))


def test_extrai_o_texto_do_pdf(pdf_da_oposicao):
    resultado = extract_pdf_text(pdf_da_oposicao)
    assert resultado.needs_ocr is False
    assert "ALFAMARK TESTE" in resultado.text
    assert "sufixo MARK" in resultado.text
    assert resultado.page_count >= 1


def test_pdf_sem_texto_avisa_que_precisa_de_ocr(tmp_path):
    """PDF digitalizado não pode devolver texto vazio como se o documento
    não tivesse conteúdo — precisa dizer que falta OCR."""
    caminho = tmp_path / "digitalizado.pdf"
    escritor = PdfWriter()
    escritor.add_blank_page(width=595, height=842)
    with open(caminho, "wb") as fh:
        escritor.write(fh)
    resultado = extract_pdf_text(caminho)
    assert resultado.needs_ocr is True
    assert "OCR" in resultado.note


def test_formato_sem_extracao_retorna_none(tmp_path):
    imagem = tmp_path / "captura.png"
    imagem.write_bytes(b"\x89PNG\r\n")
    assert extract_text(imagem, "image/png") is None


# -- integração com o fluxo ----------------------------------------------------

@pytest.fixture()
def caso_com_texto(service, drive, fict_intake, pdf_da_oposicao):
    case = service.create_case(fict_intake, actor="teste")
    service.start_apol_collection(case.case_id, actor="teste")
    drive.store_file(case.case_id, "01_apol", pdf_da_oposicao)
    arquivo = service.apol.list_uploaded_files(case.case_id)[0]
    evidencia, recusa = service.apol.validate_drive_file(
        case.case_id, "peticao_oposicao", arquivo["drive_file_id"],
        MaterialClass.APOL_USER_EXPORT)
    assert recusa is None, recusa
    return case.case_id, evidencia


def test_validacao_extrai_e_vincula_o_texto(service, caso_com_texto):
    case_id, original = caso_com_texto
    evidencias = service.store.get_records(case_id, "evidence")
    derivados = [e for e in evidencias
                 if e["kind"] == EvidenceKind.EXTRACTED_TEXT.value]
    assert len(derivados) == 1
    derivado = derivados[0]
    # derivado vinculado ao original, com hash próprio, sem sobrescrevê-lo
    assert derivado["derived_from"] == original.evidence_id
    assert derivado["sha256"] != original.sha256
    assert original.immutable is True


def test_fable_le_o_conteudo_pelo_mcp(service, owner_ctx, caso_com_texto):
    case_id, original = caso_com_texto
    tools = FableTools(service)
    resposta = tools.case_get_evidence_text(owner_ctx, case_id)
    assert resposta["ok"] and resposta["count"] == 1
    documento = resposta["documents"][0]
    assert "ALFAMARK TESTE" in documento["text"]
    assert documento["evidence_id"] == original.evidence_id
    assert documento["needs_ocr"] is False


def test_texto_de_uma_evidencia_especifica(service, owner_ctx,
                                           caso_com_texto):
    case_id, original = caso_com_texto
    tools = FableTools(service)
    resposta = tools.case_get_evidence_text(owner_ctx, case_id,
                                            original.evidence_id)
    assert resposta["ok"] and resposta["count"] == 1


def test_evidencia_sem_texto_explica_o_motivo(service, owner_ctx,
                                              caso_com_texto):
    case_id, _ = caso_com_texto
    tools = FableTools(service)
    resposta = tools.case_get_evidence_text(owner_ctx, case_id,
                                            "EVD-inexistente")
    assert resposta["ok"] is False
    assert "OCR" in resposta["error"]["message"]


def test_case_id_errado_nao_vira_documento_sem_texto(service, owner_ctx):
    """Um `case_id` inexistente devolvia `ok: true` com zero documentos, o
    que o Fable leria como "material sem texto" — erro de digitação
    disfarçado de conteúdo ausente."""
    resposta = FableTools(service).case_get_evidence_text(owner_ctx,
                                                          "CASE-nao-existe")
    assert resposta["ok"] is False
    assert "inexistente" in resposta["error"]["message"].lower()


def test_texto_sobrevive_ao_reinicio_do_runtime(service, caso_com_texto,
                                                tmp_path):
    """O texto vai para o store, não para o disco: o provedor cloud apaga o
    disco ao hibernar, e sem o texto o caso ficaria sem conteúdo."""
    case_id, _ = caso_com_texto
    registros = service.store.get_records(case_id, "evidence_text")
    assert registros and registros[0]["text"]
    assert registros[0]["char_count"] > 0


def test_pdf_malformado_nao_derruba_a_validacao(service, drive, fict_intake,
                                                owner_ctx, tmp_path):
    """Um arquivo fora do padrão não pode inutilizar o caso: a evidência
    continua registrada e o Fable é avisado de que falta o conteúdo."""
    from tests.conftest import make_fict_pdf

    case = service.create_case(fict_intake, actor="teste")
    service.start_apol_collection(case.case_id, actor="teste")
    drive.store_file(case.case_id, "01_apol",
                     make_fict_pdf(tmp_path / "quebrado.pdf", "minimo"))
    arquivo = service.apol.list_uploaded_files(case.case_id)[0]
    evidencia, recusa = service.apol.validate_drive_file(
        case.case_id, "peticao_oposicao", arquivo["drive_file_id"],
        MaterialClass.APOL_USER_EXPORT)

    assert recusa is None and evidencia is not None
    resposta = FableTools(service).case_get_evidence_text(owner_ctx,
                                                          case.case_id)
    documento = resposta["documents"][0]
    assert documento["needs_ocr"] is True
    assert documento["text"] == ""
    assert "não foi possível extrair" in documento["note"].lower()
