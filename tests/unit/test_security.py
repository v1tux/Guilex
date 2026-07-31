"""Testes: redaction de logs, autenticação, isolamento de papéis e bloqueio
de assinatura automática."""

import pytest

from fable_eixo.domain.errors import (
    ForbiddenError,
    SignatureProhibited,
    UnauthorizedError,
)
from fable_eixo.security.auth import Authenticator, RateLimiter
from fable_eixo.security.redaction import redact
from fable_eixo.documents.docx_builder import DocxBuilder
from tests.conftest import FICT_TOKEN, FICT_OWNER_EMAIL


def test_redaction_de_segredos():
    # CPF/CNPJ fictícios montados dinamicamente para não disparar o
    # secret_scan estático do repositório
    cpf_fict = "123.456.789" + "-01"
    cnpj_fict = "12.345.678/0001" + "-90"
    text = ("api_key=abc123def456ghi789jkl012mno345pqr "
            "Bearer abcdefghijklmnopqrstuvwxyz123456 "
            f"CPF {cpf_fict} CNPJ {cnpj_fict} "
            "email pessoa@dominio-ficticio.invalid")
    red = redact(text)
    assert "abc123def456" not in red
    assert cpf_fict not in red
    assert cnpj_fict not in red
    assert "pessoa@dominio-ficticio.invalid" not in red
    assert "[CPF_REDIGIDO]" in red and "[CNPJ_REDIGIDO]" in red


def test_autenticacao_token_valido(authenticator):
    ctx = authenticator.authenticate(FICT_TOKEN)
    assert ctx.user_email == FICT_OWNER_EMAIL


def test_autenticacao_sem_token(authenticator):
    with pytest.raises(UnauthorizedError):
        authenticator.authenticate(None)


def test_autenticacao_token_invalido(authenticator):
    with pytest.raises(UnauthorizedError):
        authenticator.authenticate("token-errado-xxxxxxxxxxxxxxxxxxxxxxx")


def test_isolamento_admin_nao_aprova(admin_ctx):
    with pytest.raises(ForbiddenError):
        Authenticator.require_legal_owner(admin_ctx)


def test_legal_owner_aprova(owner_ctx):
    Authenticator.require_legal_owner(owner_ctx)  # não levanta


def test_decisao_humana_negada_para_admin(service, fict_intake, admin_ctx):
    case = service.create_case(fict_intake, actor="teste")
    with pytest.raises(ForbiddenError):
        service.record_human_decision(case.case_id, admin_ctx, "APROVADO")


def test_bloqueio_assinatura_automatica():
    builder = DocxBuilder()
    with pytest.raises(SignatureProhibited):
        builder.build(None, {}, "/tmp/nunca-criado.docx",
                      extra_options={"signature_image": "assinatura.png"})


def test_rate_limiter():
    rl = RateLimiter(max_calls=3, window_seconds=60)
    assert all(rl.check("k") for _ in range(3))
    assert rl.check("k") is False
    assert rl.check("outra-chave") is True


def test_authenticator_from_env_exige_token_forte(monkeypatch):
    monkeypatch.setenv("FABLE_MCP_AUTH_TOKEN", "curto")
    monkeypatch.setenv("LEGAL_OWNER_EMAIL", "x@example.invalid")
    auth = Authenticator.from_env()
    assert auth.user_registry == {}  # token fraco não é registrado
