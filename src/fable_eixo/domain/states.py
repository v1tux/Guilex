"""Máquina de estados obrigatória do fluxo operacional (Prompt Mestre, §7).

Não existe estado ``PRONTO_PARA_ASSINATURA``: o teto automático é
``AWAITING_HUMAN_VALIDATION`` e o encerramento exige decisão humana.
"""

from __future__ import annotations

from enum import Enum


class CaseState(str, Enum):
    RECEIVED = "RECEIVED"
    INTAKE_VALIDATION = "INTAKE_VALIDATION"
    AUTH_REQUIRED = "AUTH_REQUIRED"
    APOL_COLLECTION = "APOL_COLLECTION"
    PUBLIC_RESEARCH = "PUBLIC_RESEARCH"
    EVIDENCE_NORMALIZATION = "EVIDENCE_NORMALIZATION"
    EVIDENCE_REVIEW = "EVIDENCE_REVIEW"
    LEGAL_DRAFTING = "LEGAL_DRAFTING"
    DOCUMENT_ASSEMBLY = "DOCUMENT_ASSEMBLY"
    AUTOMATED_QA = "AUTOMATED_QA"
    AWAITING_HUMAN_VALIDATION = "AWAITING_HUMAN_VALIDATION"
    DELIVERED = "DELIVERED"
    CLOSED = "CLOSED"

    # Bloqueios
    BLOCKED_AUTH = "BLOCKED_AUTH"
    BLOCKED_CAPTCHA_OR_2FA = "BLOCKED_CAPTCHA_OR_2FA"
    BLOCKED_MISSING_DATA = "BLOCKED_MISSING_DATA"
    BLOCKED_SOURCE_CONFLICT = "BLOCKED_SOURCE_CONFLICT"
    LEGAL_REVIEW_REQUIRED = "LEGAL_REVIEW_REQUIRED"

    # Falhas
    FAILED_APOL_COLLECTION = "FAILED_APOL_COLLECTION"
    FAILED_PUBLIC_RESEARCH = "FAILED_PUBLIC_RESEARCH"
    FAILED_DOCUMENT_GENERATION = "FAILED_DOCUMENT_GENERATION"
    FAILED_VALIDATION = "FAILED_VALIDATION"
    CANCELLED = "CANCELLED"


HAPPY_PATH: list[CaseState] = [
    CaseState.RECEIVED,
    CaseState.INTAKE_VALIDATION,
    CaseState.AUTH_REQUIRED,
    CaseState.APOL_COLLECTION,
    CaseState.PUBLIC_RESEARCH,
    CaseState.EVIDENCE_NORMALIZATION,
    CaseState.EVIDENCE_REVIEW,
    CaseState.LEGAL_DRAFTING,
    CaseState.DOCUMENT_ASSEMBLY,
    CaseState.AUTOMATED_QA,
    CaseState.AWAITING_HUMAN_VALIDATION,
    CaseState.DELIVERED,
    CaseState.CLOSED,
]

BLOCKED_STATES = {
    CaseState.BLOCKED_AUTH,
    CaseState.BLOCKED_CAPTCHA_OR_2FA,
    CaseState.BLOCKED_MISSING_DATA,
    CaseState.BLOCKED_SOURCE_CONFLICT,
    CaseState.LEGAL_REVIEW_REQUIRED,
}

FAILED_STATES = {
    CaseState.FAILED_APOL_COLLECTION,
    CaseState.FAILED_PUBLIC_RESEARCH,
    CaseState.FAILED_DOCUMENT_GENERATION,
    CaseState.FAILED_VALIDATION,
}

TERMINAL_STATES = {CaseState.CLOSED, CaseState.CANCELLED}

# Transições do caminho feliz e desvios permitidos a partir de cada estado.
_TRANSITIONS: dict[CaseState, set[CaseState]] = {
    CaseState.RECEIVED: {CaseState.INTAKE_VALIDATION},
    CaseState.INTAKE_VALIDATION: {
        CaseState.AUTH_REQUIRED,
        CaseState.BLOCKED_MISSING_DATA,
    },
    CaseState.AUTH_REQUIRED: {
        CaseState.APOL_COLLECTION,
        CaseState.BLOCKED_AUTH,
    },
    CaseState.APOL_COLLECTION: {
        CaseState.PUBLIC_RESEARCH,
        CaseState.BLOCKED_MISSING_DATA,
        CaseState.BLOCKED_CAPTCHA_OR_2FA,
        CaseState.FAILED_APOL_COLLECTION,
    },
    CaseState.PUBLIC_RESEARCH: {
        CaseState.EVIDENCE_NORMALIZATION,
        CaseState.BLOCKED_SOURCE_CONFLICT,
        CaseState.FAILED_PUBLIC_RESEARCH,
    },
    CaseState.EVIDENCE_NORMALIZATION: {CaseState.EVIDENCE_REVIEW},
    CaseState.EVIDENCE_REVIEW: {
        CaseState.LEGAL_DRAFTING,
        CaseState.BLOCKED_MISSING_DATA,
        CaseState.LEGAL_REVIEW_REQUIRED,
    },
    CaseState.LEGAL_DRAFTING: {
        CaseState.DOCUMENT_ASSEMBLY,
        CaseState.LEGAL_REVIEW_REQUIRED,
    },
    CaseState.DOCUMENT_ASSEMBLY: {
        CaseState.AUTOMATED_QA,
        CaseState.FAILED_DOCUMENT_GENERATION,
    },
    CaseState.AUTOMATED_QA: {
        CaseState.AWAITING_HUMAN_VALIDATION,
        CaseState.FAILED_VALIDATION,
        CaseState.LEGAL_REVIEW_REQUIRED,
    },
    CaseState.AWAITING_HUMAN_VALIDATION: {
        CaseState.DELIVERED,
        # correções solicitadas por Guilherme geram nova versão
        CaseState.LEGAL_DRAFTING,
    },
    CaseState.DELIVERED: {CaseState.CLOSED, CaseState.LEGAL_DRAFTING},
    CaseState.CLOSED: set(),
    CaseState.CANCELLED: set(),
}


def allowed_next(state: CaseState) -> set[CaseState]:
    """Estados alcançáveis a partir de ``state``.

    Estados de bloqueio/falha são retomáveis: voltam para qualquer estado do
    caminho feliz não terminal (a retomada real usa o checkpoint do job para
    não repetir etapas concluídas). Todo estado não terminal pode ser
    cancelado.
    """
    if state in TERMINAL_STATES:
        return set()
    if state in BLOCKED_STATES or state in FAILED_STATES:
        resumable = set(HAPPY_PATH) - TERMINAL_STATES - {CaseState.RECEIVED}
        return resumable | {CaseState.CANCELLED}
    return _TRANSITIONS.get(state, set()) | {CaseState.CANCELLED}


def can_transition(current: CaseState, target: CaseState) -> bool:
    return target in allowed_next(current)


class InvalidTransition(Exception):
    def __init__(self, current: CaseState, target: CaseState) -> None:
        super().__init__(
            f"Transição inválida: {current.value} -> {target.value}"
        )
        self.current = current
        self.target = target


def assert_transition(current: CaseState, target: CaseState) -> None:
    if not can_transition(current, target):
        raise InvalidTransition(current, target)
