"""Testes: intake válido, intake sem processo, módulo não implementado e
máquina de estados."""

import pytest
from pydantic import ValidationError

from fable_eixo.domain.errors import BlockedMissingData, NotImplementedModule
from fable_eixo.domain.states import (
    CaseState,
    InvalidTransition,
    assert_transition,
    can_transition,
)


def test_intake_valido(service, fict_intake):
    intake = service.validate_intake(fict_intake)
    assert intake.process_number == "999000001"
    assert intake.piece_type.value == "MANIS"


def test_intake_sem_processo(service, fict_intake):
    data = dict(fict_intake)
    del data["process_number"]
    with pytest.raises(ValidationError):
        service.validate_intake(data)


def test_intake_processo_invalido(service, fict_intake):
    data = dict(fict_intake, process_number="ABC-INVALIDO")
    with pytest.raises(ValidationError):
        service.validate_intake(data)


def test_intake_campo_desconhecido_rejeitado(service, fict_intake):
    data = dict(fict_intake, campo_inventado="x")
    with pytest.raises(ValidationError):
        service.validate_intake(data)


@pytest.mark.parametrize("module", ["OPUS", "CUMP", "NULLUS", "NOTFY", "REX"])
def test_tipo_de_peca_nao_implementado(service, fict_intake, module):
    data = dict(fict_intake, piece_type=module)
    with pytest.raises(NotImplementedModule) as exc:
        service.validate_intake(data)
    assert exc.value.code == "NOT_IMPLEMENTED"


def test_intake_sem_autorizacao_bloqueia(service, fict_intake):
    data = dict(fict_intake, authorization_to_collect=False)
    with pytest.raises(BlockedMissingData):
        service.validate_intake(data)


def test_caminho_feliz_da_maquina_de_estados():
    assert can_transition(CaseState.RECEIVED, CaseState.INTAKE_VALIDATION)
    assert can_transition(CaseState.AUTOMATED_QA,
                          CaseState.AWAITING_HUMAN_VALIDATION)
    assert can_transition(CaseState.AWAITING_HUMAN_VALIDATION,
                          CaseState.DELIVERED)
    assert can_transition(CaseState.DELIVERED, CaseState.CLOSED)


def test_transicao_invalida_rejeitada():
    with pytest.raises(InvalidTransition):
        assert_transition(CaseState.RECEIVED,
                          CaseState.AWAITING_HUMAN_VALIDATION)


def test_nao_existe_estado_pronto_para_assinatura():
    assert "PRONTO_PARA_ASSINATURA" not in CaseState.__members__


def test_estados_terminais_sem_saida():
    assert not can_transition(CaseState.CLOSED, CaseState.LEGAL_DRAFTING)
    assert not can_transition(CaseState.CANCELLED, CaseState.RECEIVED)


def test_bloqueio_retomavel():
    assert can_transition(CaseState.BLOCKED_MISSING_DATA,
                          CaseState.APOL_COLLECTION)
    assert can_transition(CaseState.FAILED_VALIDATION,
                          CaseState.LEGAL_DRAFTING)


def test_transicoes_sao_auditadas(service, fict_intake):
    case = service.create_case(fict_intake, actor="teste")
    transitions = service.store.get_transitions(case.case_id)
    states = [t.next_state for t in transitions]
    assert states == ["RECEIVED", "INTAKE_VALIDATION", "AUTH_REQUIRED"]
    assert all(t.actor for t in transitions)
    assert all(t.occurred_at for t in transitions)
