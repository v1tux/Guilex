"""O caminho que o Fable percorre de verdade, só com as ferramentas MCP.

Este teste existe porque o fluxo quebrava exatamente aqui: depois da
coleta, o caso ficava parado em APOL_COLLECTION e nenhuma ferramenta o
levava adiante — a validação tentava um salto de estado inválido e
estourava. Um caso fictício percorre agora do intake ao encerramento sem
que ninguém mexa no estado por fora.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from fable_eixo.domain.states import CaseState
from fable_eixo.remote_mcp.tools import FableTools
from tests.conftest import build_fict_draft_payload, make_fict_pdf


@pytest.fixture()
def tools_e2e(service_e2e):
    return FableTools(service_e2e), service_e2e


def _enviar_para_o_drive(service, drive, case_id, tmp_path):
    origem = tmp_path / "enviados"
    origem.mkdir(exist_ok=True)
    for nome, texto in [("peticao_oposicao.pdf", "peticao ficticia"),
                        ("extrato_processo.pdf", "extrato ficticio"),
                        ("rpi.pdf", "rpi ficticia")]:
        drive.store_file(case_id, "01_apol",
                         make_fict_pdf(origem / nome, texto))


def test_fluxo_completo_apenas_com_ferramentas_mcp(tools_e2e, drive,
                                                   owner_ctx, fict_intake,
                                                   tmp_path):
    tools, service = tools_e2e

    # 1. intake e criação
    assert tools.fable_validate_intake(owner_ctx, fict_intake)["ok"]
    criacao = tools.fable_create_case(owner_ctx, fict_intake)
    case_id = criacao["case_id"]

    # 2. coleta assistida
    pedido = tools.apol_create_upload_request(owner_ctx, case_id)
    assert pedido["ok"] and pedido["checklist"]
    _enviar_para_o_drive(service, drive, case_id, tmp_path)

    listagem = tools.apol_list_uploaded_files(owner_ctx, case_id)
    assert listagem["count"] == 3
    mapa = {"peticao_oposicao.pdf": "peticao_oposicao",
            "extrato_processo.pdf": "extrato_processo",
            "rpi.pdf": "rpi_notificacao"}
    validacao = tools.apol_validate_uploaded_materials(owner_ctx, case_id, [
        {"item_id": mapa[a["name"]], "drive_file_id": a["drive_file_id"],
         "declared_origin": "APOL_USER_EXPORT"}
        for a in listagem["files"]])
    assert validacao["collection_complete"] is True
    evidencias = [r["evidence_id"] for r in validacao["results"]]

    # 3. fatos ligados às provas
    fatos = tools.case_register_facts(owner_ctx, case_id, [{
        "fact_id": "FACT-001",
        "statement": "A petição de oposição foi recebida e é legível.",
        "fact_type": "FATO_COMPROVADO", "essential": True,
        "evidence_refs": [evidencias[0]]}])
    assert fatos["fatos_essenciais_prontos"] is True

    dossie = tools.case_get_evidence_dossier(owner_ctx, case_id)
    assert dossie["ok"]

    # 4. redação, montagem e validação — sem tocar no estado por fora
    payload = build_fict_draft_payload(case_id, "999000001")
    envio = tools.case_submit_draft_payload(
        owner_ctx, case_id, payload.model_dump(mode="json"))
    assert envio["ok"], envio

    montagem = tools.document_build(owner_ctx, case_id)
    assert montagem["ok"], montagem
    assert Path(montagem["docx"]).exists()

    resultado = tools.document_validate(owner_ctx, case_id)
    assert resultado["ok"], resultado
    assert resultado["status"] == "AGUARDANDO_VALIDACAO_HUMANA"

    artefatos = tools.case_get_artifacts(owner_ctx, case_id)
    assert any(a["kind"] == "DOCX_REVISAO" for a in artefatos["artifacts"])

    # 5. decisão humana encerra o caso
    decisao = tools.case_record_human_decision(
        owner_ctx, case_id, "APROVADO", notes="aprovação fictícia")
    assert decisao["ok"], decisao
    assert service.store.get_case(case_id).state == CaseState.CLOSED.value

    # 6. a trilha de auditoria registra todas as etapas do caminho feliz
    trilha = [t.next_state for t in service.store.get_transitions(case_id)]
    for esperado in ("RECEIVED", "INTAKE_VALIDATION", "AUTH_REQUIRED",
                     "APOL_COLLECTION", "PUBLIC_RESEARCH",
                     "EVIDENCE_NORMALIZATION", "EVIDENCE_REVIEW",
                     "LEGAL_DRAFTING", "DOCUMENT_ASSEMBLY", "AUTOMATED_QA",
                     "AWAITING_HUMAN_VALIDATION", "DELIVERED", "CLOSED"):
        assert esperado in trilha, f"faltou {esperado} na trilha: {trilha}"


def test_etapas_atravessadas_declaram_que_nao_tiveram_trabalho(
        tools_e2e, drive, owner_ctx, fict_intake, tmp_path):
    """Atravessar PUBLIC_RESEARCH sem pesquisa é aceitável, mas a auditoria
    precisa dizer isso — não pode parecer que houve investigação."""
    tools, service = tools_e2e
    case_id = tools.fable_create_case(owner_ctx, fict_intake)["case_id"]
    tools.apol_create_upload_request(owner_ctx, case_id)
    payload = build_fict_draft_payload(case_id, "999000001")
    tools.case_submit_draft_payload(owner_ctx, case_id,
                                    payload.model_dump(mode="json"))

    pesquisa = [t for t in service.store.get_transitions(case_id)
                if t.next_state == "PUBLIC_RESEARCH"]
    assert pesquisa, "a etapa precisa constar da trilha"
    assert "nenhuma pendência registrada" in pesquisa[0].summary_redacted


def test_caso_bloqueado_e_retomado_com_salto_auditado(tools_e2e, owner_ctx,
                                                      fict_intake):
    tools, service = tools_e2e
    case_id = tools.fable_create_case(owner_ctx, fict_intake)["case_id"]
    tools.apol_create_upload_request(owner_ctx, case_id)  # → APOL_COLLECTION
    service.store.transition_case(
        case_id, CaseState.BLOCKED_MISSING_DATA, actor="teste",
        summary="faltou documento essencial")

    service._advance_to(case_id, CaseState.LEGAL_DRAFTING, actor="teste")
    trilha = service.store.get_transitions(case_id)
    retomada = [t for t in trilha if "Retomada após" in t.summary_redacted]
    assert retomada and retomada[0].next_state == "LEGAL_DRAFTING"
