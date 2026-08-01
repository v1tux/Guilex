"""Servidor Remote MCP (streamable HTTP) com autenticação obrigatória.

- Transporte: streamable HTTP do SDK oficial ``mcp`` (compatível com os
  conectores personalizados do Claude Web).
- Autenticação do piloto: bearer token temporário verificado em middleware
  ASGI (401 sem/inválido; comparação em tempo constante; rate limit;
  auditoria redigida). Risco e migração para OAuth 2.0 documentados em
  docs/SECURITY_BOUNDARIES.md.
- Cada ferramenta declara se apenas lê ou altera dados (ToolAnnotations).
"""

from __future__ import annotations

import json
import logging
from typing import Optional

from mcp.server import MCPServer
from mcp.types import ToolAnnotations

from ..security.auth import AuthContext, Authenticator, RateLimiter
from ..security.redaction import redact
from .tools import TOOL_ANNOTATIONS, FableTools

logger = logging.getLogger("fable.remote_mcp")


def build_mcp_server(tools: FableTools,
                     get_context) -> MCPServer:
    """Registra as 15 ferramentas. ``get_context()`` devolve o AuthContext
    da requisição corrente (injetado pelo middleware)."""
    server = MCPServer(
        name="fable-eixo-manis",
        title="Fable + MANIS — automação assistiva (Eixo PI)",
        instructions=(
            "Ferramentas determinísticas do piloto MANIS. Toda peça sai com "
            "status AGUARDANDO_VALIDACAO_HUMANA; assinatura e protocolo são "
            "exclusivamente humanos."
        ),
        version="0.1.0",
    )

    def make(name: str, fn):
        ann = ToolAnnotations(**TOOL_ANNOTATIONS[name])

        # cada wrapper injeta o AuthContext e loga com redaction
        def _register(wrapped, tool_name=name, annotations=ann):
            server.add_tool(wrapped, name=tool_name, annotations=annotations)

        return _register

    ctx = get_context

    @make("fable_validate_intake", None)
    def fable_validate_intake(intake: dict) -> dict:
        """[leitura] Valida o intake mínimo do caso (schema estrito)."""
        return tools.fable_validate_intake(ctx(), intake)

    @make("fable_create_case", None)
    def fable_create_case(intake: dict) -> dict:
        """[escrita] Cria o caso e inicia o fluxo (estado RECEIVED→AUTH_REQUIRED)."""
        return tools.fable_create_case(ctx(), intake)

    @make("apol_create_upload_request", None)
    def apol_create_upload_request(case_id: str) -> dict:
        """[escrita] Cria a pasta de intake e a checklist do modo assistido."""
        return tools.apol_create_upload_request(ctx(), case_id)

    @make("apol_validate_uploaded_materials", None)
    def apol_validate_uploaded_materials(case_id: str,
                                         uploads: list[dict]) -> dict:
        """[escrita] Valida integridade/MIME/tamanho e registra evidências."""
        return tools.apol_validate_uploaded_materials(ctx(), case_id, uploads)

    @make("apol_get_collection_status", None)
    def apol_get_collection_status(case_id: str) -> dict:
        """[leitura] Status da coleta assistida (itens pendentes/recebidos)."""
        return tools.apol_get_collection_status(ctx(), case_id)

    @make("apol_cloud_browser_start", None)
    def apol_cloud_browser_start(case_id: str) -> dict:
        """[escrita] Interface futura — retorna FEATURE_DISABLED na fase 1."""
        return tools.apol_cloud_browser_start(ctx(), case_id)

    @make("research_start", None)
    def research_start(case_id: str,
                       target_urls: Optional[list[str]] = None) -> dict:
        """[escrita] Inicia investigação de fontes públicas; retorna job_id."""
        return tools.research_start(ctx(), case_id, target_urls)

    @make("job_get_status", None)
    def job_get_status(job_id: str) -> dict:
        """[leitura] Status/checkpoint de um job (ferramentas longas)."""
        return tools.job_get_status(ctx(), job_id)

    @make("case_get_evidence_dossier", None)
    def case_get_evidence_dossier(case_id: str) -> dict:
        """[leitura] Dossiê: fatos, fontes, evidências, comparativos, pendências."""
        return tools.case_get_evidence_dossier(ctx(), case_id)

    @make("case_submit_draft_payload", None)
    def case_submit_draft_payload(case_id: str, payload: dict) -> dict:
        """[escrita] Recebe o draft estruturado redigido pelo Fable."""
        return tools.case_submit_draft_payload(ctx(), case_id, payload)

    @make("document_build", None)
    def document_build(case_id: str) -> dict:
        """[escrita] Monta DOCX (e PDF quando disponível) da versão corrente."""
        return tools.document_build(ctx(), case_id)

    @make("document_validate", None)
    def document_validate(case_id: str) -> dict:
        """[escrita] Validação determinística + relatório; aplica o gate."""
        return tools.document_validate(ctx(), case_id)

    @make("case_get_artifacts", None)
    def case_get_artifacts(case_id: str) -> dict:
        """[leitura] Artefatos versionados com links restritos."""
        return tools.case_get_artifacts(ctx(), case_id)

    @make("case_record_human_decision", None)
    def case_record_human_decision(case_id: str, decision: str,
                                   notes: Optional[str] = None) -> dict:
        """[escrita] Registra decisão humana (somente LEGAL_OWNER)."""
        return tools.case_record_human_decision(ctx(), case_id, decision,
                                                notes)

    @make("case_cancel_job", None)
    def case_cancel_job(case_id: str, reason: str) -> dict:
        """[escrita] Cancela o caso/job com motivo auditado."""
        return tools.case_cancel_job(ctx(), case_id, reason)

    return server


class BearerAuthMiddleware:
    """Middleware ASGI: exige bearer token válido em todas as rotas MCP.

    401 sem token/inválido; 429 acima do rate limit. O AuthContext é
    disponibilizado via ``scope['fable_auth']`` e num holder por requisição.
    """

    def __init__(self, app, authenticator: Authenticator,
                 rate_limiter: RateLimiter | None = None,
                 context_holder: list | None = None) -> None:
        self.app = app
        self.authenticator = authenticator
        self.rate_limiter = rate_limiter or RateLimiter()
        self.context_holder = context_holder if context_holder is not None \
            else []

    # Rotas públicas de verificação de saúde. Não expõem dados de casos,
    # configuração ou segredos — apenas indicam que o processo está de pé
    # (exigência dos provedores cloud, que esperam HTTP 200 no health check).
    HEALTH_PATHS = frozenset({"/health", "/healthz"})

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        if scope.get("path") in self.HEALTH_PATHS:
            await _json_response(send, 200, {
                "status": "ok",
                "service": "fable-eixo-manis",
            })
            return
        headers = {k.decode().lower(): v.decode()
                   for k, v in scope.get("headers", [])}
        auth_header = headers.get("authorization", "")
        token = auth_header[7:] if auth_header.lower().startswith(
            "bearer ") else None
        try:
            ctx = self.authenticator.authenticate(token)
        except Exception:
            logger.warning(redact(
                f"Requisição não autenticada recusada em "
                f"{scope.get('path')}"))
            await _json_response(send, 401, {
                "error": "UNAUTHORIZED",
                "message": "Autenticação obrigatória (bearer token)."})
            return
        if not self.rate_limiter.check(ctx.user_email):
            await _json_response(send, 429, {
                "error": "RATE_LIMITED",
                "message": "Limite de requisições excedido."})
            return
        scope["fable_auth"] = ctx
        self.context_holder.clear()
        self.context_holder.append(ctx)
        await self.app(scope, receive, send)


async def _json_response(send, status: int, body: dict) -> None:
    payload = json.dumps(body).encode()
    await send({
        "type": "http.response.start",
        "status": status,
        "headers": [(b"content-type", b"application/json"),
                    (b"content-length", str(len(payload)).encode())],
    })
    await send({"type": "http.response.body", "body": payload})


def create_app(tools: FableTools, authenticator: Authenticator,
               allowed_hosts: Optional[list[str]] = None):
    """App ASGI completo: MCP streamable HTTP + auth + rate limit.

    ``allowed_hosts``: hosts aceitos pela proteção anti DNS-rebinding do
    transporte (em produção, o domínio HTTPS público do serviço; vem de
    FABLE_MCP_ALLOWED_HOSTS quando não informado).
    """
    import os

    from mcp.server.transport_security import TransportSecuritySettings

    holder: list[AuthContext] = []

    def get_context() -> AuthContext:
        if not holder:
            raise RuntimeError("AuthContext ausente — middleware não rodou")
        return holder[0]

    if allowed_hosts is None:
        env_hosts = os.environ.get("FABLE_MCP_ALLOWED_HOSTS", "")
        allowed_hosts = [h.strip() for h in env_hosts.split(",") if h.strip()]
    security = TransportSecuritySettings(
        enable_dns_rebinding_protection=bool(allowed_hosts),
        allowed_hosts=allowed_hosts or [],
    )
    server = build_mcp_server(tools, get_context)
    inner = server.streamable_http_app(stateless_http=True,
                                       json_response=True,
                                       transport_security=security)
    return BearerAuthMiddleware(inner, authenticator,
                                context_holder=holder)
