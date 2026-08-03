"""Testes de geração documental: DOCX editável, PDF via LibreOffice,
placeholder remanescente, imagem deformada, timbre bloqueado."""

import shutil

import pytest
import json

from docx import Document

from fable_eixo.documents.docx_builder import (
    DRAFT_BANNER,
    STATUS_LINE,
    DocxBuilder,
)
from fable_eixo.documents.pdf_convert import (
    convert_docx_to_pdf,
    inspect_pdf,
    soffice_available,
)
from fable_eixo.domain.schemas import (
    EvidenceItem,
    EvidenceKind,
    Severity,
)
from fable_eixo.validation.deterministic import (
    DeterministicValidator,
    gate_awaiting_human_validation,
)
from tests.conftest import build_fict_draft_payload, make_fict_screenshot


@pytest.fixture()
def built_case(service, fict_intake, tmp_path):
    case = service.create_case(fict_intake, actor="teste")
    shot = make_fict_screenshot(tmp_path / "marca.png", "marca-ficticia")
    ev = EvidenceItem(
        evidence_id="EVD-000000000001", case_id=case.case_id,
        kind=EvidenceKind.OFFICIAL_IMAGE,
        description="Imagem fictícia do sinal",
        file_name="marca.png", mime_type="image/png",
        size_bytes=shot.stat().st_size,
        sha256="a" * 64, storage_path=str(shot))
    service.store.put_record(case.case_id, "evidence", ev.evidence_id,
                             ev.model_dump(mode="json"))
    payload = build_fict_draft_payload(case.case_id, "999000001",
                                       image_evidence_id=ev.evidence_id)
    return case, payload, {ev.evidence_id: ev}


def test_geracao_docx_editavel(built_case, tmp_path):
    case, payload, evidence = built_case
    out = tmp_path / "saida.docx"
    DocxBuilder().build(payload, evidence, out)
    doc = Document(str(out))
    texts = [p.text for p in doc.paragraphs]
    # narrativa editável (texto real, não imagem)
    assert any("MANIFESTAÇÃO À OPOSIÇÃO" in t for t in texts)
    assert any("Empresa Alfa Fictícia" in t for t in texts)
    # tabela de cabeçalho editável
    assert doc.tables and doc.tables[0].rows[0].cells[0].text == "PROCESSO N°"
    # bloco profissional canônico + espaço de assinatura, sem imagem de assinatura
    assert any("Guilherme Stefanello - Advogado" in t for t in texts)
    assert any(t.startswith("____") for t in texts)
    # o status vai em todo documento, validado ou não
    footer = " ".join(p.text for s in doc.sections
                      for p in s.footer.paragraphs)
    assert STATUS_LINE in footer


def test_aviso_de_rascunho_aparece_enquanto_o_timbre_nao_for_validado(
        built_case, tmp_path):
    """O aviso é do timbre, não do documento: com o timbre aprovado por
    Guilherme ele some, e a peça sai com a papelaria oficial. Antes disso,
    tem de estar visível no cabeçalho."""
    _, payload, evidence = built_case
    bloqueado = tmp_path / "status_bloqueado.json"
    bloqueado.write_text(json.dumps(
        {"status": "BLOCKED_MISSING_OR_INVALID_LETTERHEAD"}), "utf-8")

    saida = tmp_path / "rascunho.docx"
    DocxBuilder(letterhead_file=bloqueado).build(payload, evidence, saida)
    cabecalho = " ".join(p.text for s in Document(str(saida)).sections
                         for p in s.header.paragraphs)
    assert DRAFT_BANNER in cabecalho


def test_timbre_validado_nao_carrega_aviso_de_rascunho(built_case, tmp_path):
    _, payload, evidence = built_case
    validado = tmp_path / "status_validado.json"
    validado.write_text(json.dumps({"status": "VALIDATED"}), "utf-8")

    saida = tmp_path / "final.docx"
    DocxBuilder(letterhead_file=validado).build(payload, evidence, saida)
    cabecalho = " ".join(p.text for s in Document(str(saida)).sections
                         for p in s.header.paragraphs)
    assert DRAFT_BANNER not in cabecalho


def test_placeholder_remanescente_detectado(built_case, service):
    case, payload, _ = built_case
    payload.sections[0].paragraphs[0].text += " [INSERIR IMAGENS]"
    findings = service.validator.validate_case(case.case_id, payload)
    assert any(f.check_name == "placeholder_scan"
               and f.severity == Severity.BLOCKER for f in findings)


def test_citacao_nao_verificada_bloqueia(built_case, service):
    case, payload, _ = built_case
    payload.citations[0].catalog_ref = "PEND-003"  # quarentena (Barbosa)
    findings = service.validator.validate_case(case.case_id, payload)
    assert any(f.check_name == "citation_status_check"
               and f.severity == Severity.BLOCKER for f in findings)


def test_numero_processo_inconsistente_bloqueia(built_case, service):
    case, payload, _ = built_case
    payload.header_table[0].value = "888999777"  # diverge do intake
    findings = service.validator.validate_case(case.case_id, payload)
    assert any(f.check_name == "process_number_consistency"
               for f in findings)


def test_imagem_deformada_detectada(built_case, service, tmp_path):
    case, payload, evidence = built_case
    out = tmp_path / "deformado.docx"
    DocxBuilder().build(payload, evidence, out)
    # deforma a imagem embutida alterando a altura no XML
    doc = Document(str(out))
    shape = doc.inline_shapes[0]
    shape.height = int(shape.height * 2)  # quebra a razão de aspecto
    doc.save(str(out))
    findings = service.validator.validate_case(case.case_id, payload,
                                               docx_path=out)
    assert any(f.check_name == "image_aspect_ratio" for f in findings)


def test_gate_bloqueia_com_blocker():
    from fable_eixo.domain.schemas import ValidationFinding
    f = ValidationFinding(
        finding_id="FND-x", case_id="CASE-x", severity=Severity.BLOCKER,
        category="teste", message="bloqueio fictício", check_name="t")
    ok, critical = gate_awaiting_human_validation([f])
    assert ok is False and critical


@pytest.mark.skipif(not soffice_available(),
                    reason="LibreOffice indisponível (BLOCKED_PDF_RUNTIME)")
def test_conversao_pdf_e_inspecao(built_case, tmp_path):
    case, payload, evidence = built_case
    docx = tmp_path / "para_pdf.docx"
    DocxBuilder().build(payload, evidence, docx)
    pdf = convert_docx_to_pdf(docx, tmp_path)
    inspection = inspect_pdf(pdf)
    assert inspection.page_count >= 1
    assert inspection.empty_pages == []


def test_pdf_bloqueado_sem_libreoffice(built_case, tmp_path, monkeypatch):
    from fable_eixo.documents import pdf_convert
    from fable_eixo.domain.errors import BlockedPdfRuntime
    monkeypatch.setattr(pdf_convert.shutil, "which", lambda _: None)
    with pytest.raises(BlockedPdfRuntime):
        pdf_convert.convert_docx_to_pdf(tmp_path / "x.docx", tmp_path)
