"""Redação de logs e resumos — nenhum segredo ou dado pessoal desnecessário
pode chegar a logs, auditoria, artefatos ou respostas ao Fable."""

from __future__ import annotations

import re

_PATTERNS: list[tuple[re.Pattern, str]] = [
    # tokens/chaves comuns (JWT, bearer, chaves longas)
    (re.compile(r"eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{5,}\.[A-Za-z0-9_\-]{5,}"),
     "[REDACTED_JWT]"),
    (re.compile(r"(?i)(bearer\s+)[A-Za-z0-9_\-\.=]{16,}"), r"\1[REDACTED]"),
    (re.compile(r"(?i)((?:api[_-]?key|token|secret|senha|password|service_role)"
                r"\s*[:=]\s*)\S+"), r"\1[REDACTED]"),
    (re.compile(r"\b[A-Za-z0-9_\-]{40,}\b"), "[REDACTED_LONG_TOKEN]"),
    # CPF e CNPJ (formatados) — minimização de dados pessoais
    (re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"), "[CPF_REDIGIDO]"),
    (re.compile(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b"), "[CNPJ_REDIGIDO]"),
    # e-mails que não sejam do domínio operacional
    (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b"), "[EMAIL_REDIGIDO]"),
]

# E-mails operacionais autorizados a aparecer em auditoria (papéis, não
# segredos). Mantido mínimo.
_ALLOWED_EMAILS: set[str] = set()


def allow_email(email: str) -> None:
    _ALLOWED_EMAILS.add(email.lower())


def redact(text: str) -> str:
    if not text:
        return text
    preserved: dict[str, str] = {}
    for i, email in enumerate(sorted(_ALLOWED_EMAILS)):
        token = f"\x00ALLOWED{i}\x00"
        if email in text.lower():
            # preserva na forma original encontrada (case-insensitive)
            pattern = re.compile(re.escape(email), re.IGNORECASE)
            text = pattern.sub(token, text)
            preserved[token] = email
    for pattern, repl in _PATTERNS:
        text = pattern.sub(repl, text)
    for token, email in preserved.items():
        text = text.replace(token, email)
    return text
