"""Testes do APOL: checklist assistida, uploads inválidos, navegador cloud
desativado e bloqueio seguro de CAPTCHA/2FA."""

import pytest

from fable_eixo.domain.errors import (
    BlockedApolInteractiveAuth,
    BlockedCaptchaOr2FA,
    FeatureDisabled,
)
from fable_eixo.domain.schemas import MaterialClass
from fable_eixo.integrations.apol.cloud_browser import ApolCloudBrowserAdapter


@pytest.fixture()
def case_with_checklist(service, fict_intake):
    case = service.create_case(fict_intake, actor="teste")
    req = service.start_apol_collection(case.case_id, actor="teste")
    return case, req


def test_checklist_upload_assistido(case_with_checklist):
    case, req = case_with_checklist
    ids = {i.item_id for i in req.checklist}
    assert {"peticao_oposicao", "extrato_processo",
            "rpi_notificacao"} <= ids
    # linguagem acessível: todo item explica o porquê
    assert all(len(i.why_needed) > 20 for i in req.checklist)
    # nunca solicita credenciais
    text = (req.instructions + " ".join(
        i.title + i.why_needed for i in req.checklist)).lower()
    assert "senha" not in text.replace("sua senha ou código", "")
    assert "cookie" not in text
    assert "2fa" not in text


def test_upload_valido_gera_evidencia(case_with_checklist, service,
                                      fict_uploads):
    case, _ = case_with_checklist
    ev, refusal = service.apol.validate_uploaded_file(
        case.case_id, "peticao_oposicao",
        fict_uploads["peticao_oposicao"],
        MaterialClass.APOL_USER_EXPORT)
    assert refusal is None
    assert ev.sha256 and ev.immutable
    # registro explícito: autenticidade interna do APOL não confirmada
    assert ev.authenticity_confirmed_by_automation is False


def test_upload_idempotente_nao_duplica(case_with_checklist, service,
                                        fict_uploads):
    case, _ = case_with_checklist
    ev1, _ = service.apol.validate_uploaded_file(
        case.case_id, "peticao_oposicao", fict_uploads["peticao_oposicao"],
        MaterialClass.APOL_USER_EXPORT)
    ev2, _ = service.apol.validate_uploaded_file(
        case.case_id, "peticao_oposicao", fict_uploads["peticao_oposicao"],
        MaterialClass.APOL_USER_EXPORT)
    assert ev1.evidence_id == ev2.evidence_id
    evidences = service.store.get_records(case.case_id, "evidence")
    assert len(evidences) == 1


def test_upload_ilegivel_recusado(case_with_checklist, service, tmp_path):
    case, _ = case_with_checklist
    bad = tmp_path / "vazio.pdf"
    bad.write_bytes(b"x")  # abaixo do tamanho mínimo
    ev, refusal = service.apol.validate_uploaded_file(
        case.case_id, "peticao_oposicao", bad,
        MaterialClass.APOL_USER_EXPORT)
    assert ev is None and "ilegível" in refusal


def test_upload_conteudo_nao_corresponde_ao_formato(case_with_checklist,
                                                    service, tmp_path):
    case, _ = case_with_checklist
    fake = tmp_path / "falso.pdf"
    fake.write_bytes(b"NAO E PDF" * 100)
    ev, refusal = service.apol.validate_uploaded_file(
        case.case_id, "peticao_oposicao", fake,
        MaterialClass.APOL_USER_EXPORT)
    assert ev is None and "ilegível" in refusal.lower() or "corresponde" in refusal


def test_coleta_incompleta_bloqueia(case_with_checklist, service,
                                    fict_uploads):
    case, req = case_with_checklist
    service.apol.validate_uploaded_file(
        case.case_id, "peticao_oposicao", fict_uploads["peticao_oposicao"],
        MaterialClass.APOL_USER_EXPORT)
    status = service.apol.get_collection_status(case.case_id, req.job_id)
    assert status.complete is False
    assert len(status.missing_essential) == 2  # extrato + RPI


def test_navegador_cloud_desativado():
    adapter = ApolCloudBrowserAdapter()
    assert adapter.enabled is False
    with pytest.raises(FeatureDisabled) as exc:
        adapter.start()
    assert exc.value.code == "FEATURE_DISABLED"
    assert exc.value.details["phase_1_mode"] == "APOL_ASSISTED_UPLOAD"


def test_captcha_2fa_bloqueio_seguro_no_adaptador_futuro():
    # Simulação de estado com CAPTCHA: sem canal humano aprovado →
    # BLOCKED_APOL_INTERACTIVE_AUTH; com canal → BLOCKED_CAPTCHA_OR_2FA.
    sem_canal = ApolCloudBrowserAdapter(
        human_intervention_channel_available=False,
        mock_page_state={"captcha": True})
    with pytest.raises(BlockedApolInteractiveAuth):
        sem_canal._simulate_session()

    com_canal = ApolCloudBrowserAdapter(
        human_intervention_channel_available=True,
        mock_page_state={"two_fa": True})
    with pytest.raises(BlockedCaptchaOr2FA):
        com_canal._simulate_session()
