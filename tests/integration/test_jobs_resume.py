"""Testes: persistência/retomada de job, idempotência e runtime reiniciado
retomando pelo store (sem depender da VM)."""

from fable_eixo.jobs.store import CaseStore
from fable_eixo.domain.schemas import CaseIntake


def _intake():
    return CaseIntake(
        piece_type="MANIS", process_number="999000001",
        client_party_name="Empresa Alfa Fictícia Ltda",
        objective="teste de retomada", authorization_to_collect=True)


def test_job_idempotente(store):
    case = store.create_case(_intake())
    j1 = store.create_job(case.case_id, "document_build",
                          idempotency_key="k1")
    j2 = store.create_job(case.case_id, "document_build",
                          idempotency_key="k1")
    assert j1 == j2


def test_checkpoint_evita_repetir_etapas(store):
    case = store.create_case(_intake())
    job = store.create_job(case.case_id, "pipeline")
    assert store.step_done(job, "etapa1") is False
    store.mark_step(job, "etapa1", {"resultado": "ok"})
    assert store.step_done(job, "etapa1") is True
    # etapa2 continua pendente
    assert store.step_done(job, "etapa2") is False


def test_runtime_reiniciado_retoma_pelo_banco(tmp_path):
    db = tmp_path / "resume.sqlite3"
    store1 = CaseStore(db)
    case = store1.create_case(_intake())
    job = store1.create_job(case.case_id, "pipeline",
                            idempotency_key="restart-1")
    store1.mark_step(job, "docx_v1", "/caminho/ficticio.docx")
    store1.close()  # simula queda da VM

    store2 = CaseStore(db)  # novo processo/instância
    job2 = store2.create_job(case.case_id, "pipeline",
                             idempotency_key="restart-1")
    assert job2 == job
    assert store2.step_done(job2, "docx_v1") is True
    recovered = store2.get_job(job2)
    assert recovered["checkpoint"]["docx_v1"] == "/caminho/ficticio.docx"
    # o caso também está lá, com auditoria
    assert store2.get_case(case.case_id) is not None
    assert store2.get_transitions(case.case_id)


def test_aprovacao_gera_nova_versao_preservando_anterior(
        service_e2e, fict_intake, owner_ctx):
    from tests.conftest import build_fict_draft_payload
    from fable_eixo.domain.schemas import ApprovalDecision

    service = service_e2e
    case = service.create_case(fict_intake, actor="teste")
    service.start_apol_collection(case.case_id, actor="teste")
    # avança manualmente até EVIDENCE_REVIEW para o teste
    from fable_eixo.domain.states import CaseState
    for st in (CaseState.PUBLIC_RESEARCH, CaseState.EVIDENCE_NORMALIZATION,
               CaseState.EVIDENCE_REVIEW):
        service.store.transition_case(case.case_id, st, actor="teste",
                                      summary="avanço de teste")
    payload = build_fict_draft_payload(case.case_id, "999000001")
    service.submit_draft_payload(case.case_id,
                                 payload.model_dump(mode="json"),
                                 actor="teste")
    r1 = service.build_documents(case.case_id, actor="teste")
    assert r1["version"] == 1
    service.validate_documents(case.case_id, actor="teste")

    # Guilherme pede correções → nova versão; v1 preservada como SUPERSEDED
    service.record_human_decision(
        case.case_id, owner_ctx,
        ApprovalDecision.CORRECOES_SOLICITADAS.value,
        notes="corrigir seção fictícia 2")
    r2 = service.build_documents(case.case_id, actor="teste")
    assert r2["version"] == 2
    arts = service.store.get_artifacts(case.case_id)
    versions = {(a.kind.value, a.version, a.status.value) for a in arts}
    docx_v1 = [v for v in versions
               if v[0] == "DOCX_REVISAO" and v[1] == 1]
    assert docx_v1 and docx_v1[0][2] == "SUPERSEDED"
    assert any(v[0] == "DOCX_REVISAO" and v[1] == 2 for v in versions)
    # correção registrada
    corrections = service.store.get_records(case.case_id, "correction")
    assert corrections and corrections[0]["version_to"] == 2
