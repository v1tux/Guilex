"""Autenticação e autorização do runtime.

Piloto: bearer token temporário (risco documentado em
docs/SECURITY_BOUNDARIES.md — alvo é OAuth 2.0 do conector). Comparação em
tempo constante; papéis vêm de configuração externa, nunca hardcoded.
"""

from __future__ import annotations

import hmac
import os
import time
from dataclasses import dataclass, field

from ..domain.errors import ForbiddenError, UnauthorizedError
from ..domain.schemas import Role

MIN_TOKEN_LENGTH = 32


@dataclass
class AuthContext:
    user_email: str
    role: Role


@dataclass
class Authenticator:
    """Valida tokens e resolve papéis a partir de configuração externa.

    ``user_registry``: token -> (email, papel). Em produção os tokens vivem
    no gerenciador de segredos do provedor; aqui apenas a verificação.
    """

    user_registry: dict[str, tuple[str, Role]] = field(default_factory=dict)

    @classmethod
    def from_env(cls) -> "Authenticator":
        token = os.environ.get("FABLE_MCP_AUTH_TOKEN", "")
        email = os.environ.get("LEGAL_OWNER_EMAIL", "")
        registry: dict[str, tuple[str, Role]] = {}
        if token and email and len(token) >= MIN_TOKEN_LENGTH:
            registry[token] = (email, Role.LEGAL_OWNER)
        return cls(user_registry=registry)

    def authenticate(self, presented_token: str | None) -> AuthContext:
        if not presented_token:
            raise UnauthorizedError("Requisição sem token de autenticação")
        for token, (email, role) in self.user_registry.items():
            if hmac.compare_digest(presented_token, token):
                return AuthContext(user_email=email, role=role)
        raise UnauthorizedError("Token inválido")

    @staticmethod
    def require_legal_owner(ctx: AuthContext) -> None:
        """Aprovação jurídica, liberação de assinatura e decisão final são
        exclusivas do LEGAL_OWNER (Guilherme)."""
        if ctx.role != Role.LEGAL_OWNER:
            raise ForbiddenError(
                "Somente o LEGAL_OWNER pode aprovar juridicamente, liberar "
                "assinatura ou registrar decisão final",
                role=ctx.role.value,
            )


class RateLimiter:
    """Rate limit simples em memória por chave (token/IP)."""

    def __init__(self, max_calls: int = 60, window_seconds: int = 60) -> None:
        self.max_calls = max_calls
        self.window = window_seconds
        self._calls: dict[str, list[float]] = {}

    def check(self, key: str) -> bool:
        now = time.monotonic()
        calls = [t for t in self._calls.get(key, []) if now - t < self.window]
        if len(calls) >= self.max_calls:
            self._calls[key] = calls
            return False
        calls.append(now)
        self._calls[key] = calls
        return True
