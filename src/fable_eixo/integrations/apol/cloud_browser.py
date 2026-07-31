"""APOL_CLOUD_BROWSER — interface FUTURA e DESATIVADA (§9.2).

Contratos, Page Objects e mocks existem para permitir testes de estado, mas
``enabled`` é ``False`` e qualquer tentativa de uso retorna
``FEATURE_DISABLED``. CAPTCHA e 2FA jamais são contornados: em simulação, o
adaptador para em ``BLOCKED_CAPTCHA_OR_2FA`` e exige canal seguro de
intervenção humana (inexistente nesta fase →
``BLOCKED_APOL_INTERACTIVE_AUTH``).

Pré-requisitos para habilitar (todos comprovados e aprovados por Guilherme):
1. navegador cloud persistente/fluxo de sessão compatível com o APOL;
2. canal seguro de intervenção humana para login, CAPTCHA e 2FA;
3. proibição de bypass/terceirização/resolução automática de CAPTCHA;
4. segredos cifrados fora do Git, logs e chat;
5. isolamento por usuário/caso e expiração controlada de sessão;
6. remoção de campos sensíveis antes de screenshots/diagnóstico;
7. conformidade com termos do APOL e sigilo profissional;
8. custo e cotas formalmente aceitos.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ...domain.errors import (
    BlockedApolInteractiveAuth,
    BlockedCaptchaOr2FA,
    FeatureDisabled,
)
from .base import ApolAdapter, CollectionRequest, CollectionStatus


class SessionState(str, Enum):
    NOT_STARTED = "NOT_STARTED"
    AWAITING_HUMAN_LOGIN = "AWAITING_HUMAN_LOGIN"
    CAPTCHA_DETECTED = "CAPTCHA_DETECTED"
    TWO_FA_DETECTED = "TWO_FA_DETECTED"
    AUTHENTICATED = "AUTHENTICATED"
    EXPIRED = "EXPIRED"


@dataclass
class ApolLoginPage:
    """Page Object (contrato futuro). Nenhum seletor real é assumido aqui —
    serão mapeados apenas quando a infraestrutura for aprovada."""

    def detect_challenge(self, page_state: dict) -> SessionState:
        if page_state.get("captcha"):
            return SessionState.CAPTCHA_DETECTED
        if page_state.get("two_fa"):
            return SessionState.TWO_FA_DETECTED
        if page_state.get("authenticated"):
            return SessionState.AUTHENTICATED
        return SessionState.AWAITING_HUMAN_LOGIN


@dataclass
class ApolProcessPage:
    """Page Object para extração de dados processuais (contrato futuro)."""

    def extract_process_data(self, page_state: dict) -> dict:
        raise FeatureDisabled(
            "APOL_CLOUD_BROWSER desativado na fase 1", mode="APOL_CLOUD_BROWSER"
        )


class ApolCloudBrowserAdapter(ApolAdapter):
    mode = "APOL_CLOUD_BROWSER"
    enabled = False  # NÃO habilitar sem aprovação formal (ver docstring)

    def __init__(self, human_intervention_channel_available: bool = False,
                 mock_page_state: dict | None = None) -> None:
        self._channel = human_intervention_channel_available
        self._mock_page_state = mock_page_state or {}
        self._login_page = ApolLoginPage()

    def start(self) -> dict:
        """Ferramenta apol_cloud_browser_start — fase 1: sempre desativada."""
        if not self.enabled:
            raise FeatureDisabled(
                "APOL_CLOUD_BROWSER está desativado na fase 1. Use o modo "
                "APOL_ASSISTED_UPLOAD: autentique-se no APOL pelo seu "
                "navegador e envie os materiais à pasta do caso no Drive.",
                mode=self.mode,
                phase_1_mode="APOL_ASSISTED_UPLOAD",
            )
        return self._simulate_session()  # pragma: no cover (fase futura)

    def _simulate_session(self) -> dict:
        """Fluxo de estado usado pelos testes do adaptador futuro (mock).
        Nunca resolve CAPTCHA/2FA: bloqueia com segurança."""
        state = self._login_page.detect_challenge(self._mock_page_state)
        if state in (SessionState.CAPTCHA_DETECTED,
                     SessionState.TWO_FA_DETECTED):
            if not self._channel:
                raise BlockedApolInteractiveAuth(
                    "CAPTCHA/2FA detectado e não existe canal seguro de "
                    "intervenção humana aprovado. Caso permanece no modo "
                    "assistido.",
                    session_state=state.value,
                )
            raise BlockedCaptchaOr2FA(
                "CAPTCHA/2FA detectado: aguardando intervenção humana pelo "
                "canal seguro. Nenhuma tentativa de contorno será feita.",
                session_state=state.value,
            )
        return {"session_state": state.value}

    def create_collection_request(self, case_id: str,
                                  job_id: str) -> CollectionRequest:
        raise FeatureDisabled(
            "APOL_CLOUD_BROWSER desativado na fase 1", mode=self.mode)

    def get_collection_status(self, case_id: str,
                              job_id: str) -> CollectionStatus:
        raise FeatureDisabled(
            "APOL_CLOUD_BROWSER desativado na fase 1", mode=self.mode)
