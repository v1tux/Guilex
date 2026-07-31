"""Ponta a ponta FICTÍCIO (mock_apol): RECEIVED → … → CLOSED.

Usa fixtures fictícias 'aprovadas' (office confirmado + timbre validado de
teste) exclusivamente para percorrer o fluxo completo. Em produção esses
itens permanecem bloqueados até as aprovações reais de Guilherme.
"""

from pathlib import Path

import pytest
from docx import Document

from fable_eixo.domain.schemas import (
    ApprovalDecision,
    Fact,
    FactType,
    MaterialClass,
    SourceType,
)
from fable_eixo.domain.states import CaseState
from fable_eixo.evidence.records import EvidenceRegistry
from fable_eixo.integrations.public_web.research import (
    FetchResult,
    ResearchService,
)
from tests.conftest import build_fict_draft_payload, make_fict_screenshot


@pytest.mark.e2e
def test_fluxo_completo_ficticio(service_e2e, fict_intake, fict_uploads,
                                 owner_ctx, tmp_path):
    service = service_e2e
    store = service.store

    # 1. intake + criação do caso
    case = service.create_case(fict_intake, actor=owner_ctx.user_email)
    assert case.state == CaseState.AUTH_REQUIRED.value

    # 2. APOL assistido: checklist + uploads fictícios (mock_apol)
    req = service.start_apol_collection(case.case_id,
                                        actor=owner_ctx.user_email)
    for item_id in ("peticao_oposicao", "extrato_processo",
                    "rpi_notificacao"):
        ev, refusal = service.apol.validate_uploaded_file(
            case.case_id, item_id, fict_uploads[item_id],
            MaterialClass.APOL_USER_EXPORT)
        assert refusal is None, refusal
    status = service.apol.get_collection_status(case.case_id, req.job_id)
    assert status.complete is True

    # 3. pesquisa pública (fetcher fictício) + captura integral + recorte
    research = ResearchService(store, fetcher=lambda u: FetchResult(
        final_url=u, status=200, content=b"<html>ficticio</html>",
        content_type="text/html"))
    src = research.register_source(
        case.case_id, "https://exemplo-ficticio.invalid/site-da-oposta",
        SourceType.SITE_OFICIAL_PARTE,
        page_title="Site fictício da Oposta",
        excerpt_paraphrase="A Oposta atua no ramo fictício A.")
    registry = EvidenceRegistry(store, tmp_path / "evd")
    shot = make_fict_screenshot(tmp_path / "site.png", "site-da-oposta")
    integral = registry.register_integral_capture(
        case.case_id, shot, url=src.final_url,
        page_title="Site fictício da Oposta", source_id=src.source_id)
    crop = registry.create_crop(integral, (0, 0, 800, 400),
                                description="Recorte fictício do site")
    store.transition_case(case.case_id, CaseState.PUBLIC_RESEARCH,
                          actor="runtime", summary="pesquisa fictícia",
                          job_id=req.job_id)

    # 4. normalização + fatos vinculados a evidências
    store.transition_case(case.case_id, CaseState.EVIDENCE_NORMALIZATION,
                          actor="runtime", summary="normalização")
    evidence_ids = [e["evidence_id"]
                    for e in store.get_records(case.case_id, "evidence")]
    service.dossier.add_fact(Fact(
        fact_id="FACT-001", case_id=case.case_id,
        statement="A petição de oposição fictícia foi recebida e é legível.",
        fact_type=FactType.FATO_COMPROVADO, essential=True,
        evidence_refs=[evidence_ids[0]]))
    service.dossier.add_fact(Fact(
        fact_id="FACT-002", case_id=case.case_id,
        statement="A Oposta atua no ramo fictício A.",
        fact_type=FactType.FATO_COMPROVADO, essential=True,
        evidence_refs=[crop.evidence_id]))
    store.transition_case(case.case_id, CaseState.EVIDENCE_REVIEW,
                          actor="runtime", summary="dossiê pronto")

    # 5. dossiê exportado e fatos essenciais prontos
    dossier = service.get_evidence_dossier(case.case_id)
    assert dossier["content"]["open_questions"]["essential_facts_ready"]
    assert Path(dossier["paths"]["report"]).exists()

    # 6. draft do Fable (fixture) + montagem + validação
    payload = build_fict_draft_payload(case.case_id, "999000001",
                                       image_evidence_id=crop.evidence_id)
    service.submit_draft_payload(case.case_id,
                                 payload.model_dump(mode="json"),
                                 actor="fable")
    result = service.build_documents(case.case_id, actor="runtime")
    assert Path(result["docx"]).exists()
    if result["pdf"]:  # LibreOffice presente na VM
        assert Path(result["pdf"]).exists()

    validation = service.validate_documents(case.case_id, actor="runtime")
    assert validation["ok"], validation["critical"]
    assert validation["status"] == "AGUARDANDO_VALIDACAO_HUMANA"
    case_now = store.get_case(case.case_id)
    assert case_now.state == CaseState.AWAITING_HUMAN_VALIDATION.value

    # 7. narrativa é editável e sem placeholder
    doc = Document(result["docx"])
    full_text = "\n".join(p.text for p in doc.paragraphs)
    assert "[INSERIR" not in full_text and "{{" not in full_text
    assert "Empresa Beta Fictícia" in full_text

    # 8. artefatos com link restrito (mock claramente não real)
    artifacts = service.get_artifacts(case.case_id)
    kinds = {a["kind"] for a in artifacts}
    assert "DOCX_REVISAO" in kinds and "RELATORIO_VALIDACAO" in kinds
    for a in artifacts:
        if a.get("restricted_link"):
            assert a["restricted_link"].startswith("mockdrive://restricted/")
            assert a["link_is_real"] is False

    # 9. decisão humana (LEGAL_OWNER) → DELIVERED → CLOSED
    service.record_human_decision(case.case_id, owner_ctx,
                                  ApprovalDecision.APROVADO.value,
                                  notes="aprovação fictícia de teste")
    final = store.get_case(case.case_id)
    assert final.state == CaseState.CLOSED.value

    # 10. trilha de auditoria completa e persistida
    trail = [t.next_state for t in store.get_transitions(case.case_id)]
    for expected in ("RECEIVED", "APOL_COLLECTION", "AUTOMATED_QA",
                     "AWAITING_HUMAN_VALIDATION", "DELIVERED", "CLOSED"):
        assert expected in trail
