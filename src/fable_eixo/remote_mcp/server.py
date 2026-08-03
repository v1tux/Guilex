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

from ..domain.schemas import Role
from ..security.auth import AuthContext, Authenticator, RateLimiter
from ..security.redaction import redact
from .tools import (
    TOOL_ANNOTATIONS,
    FableTools,
    FactDeclaration,
    MarkData,
    UploadDeclaration,
)

logger = logging.getLogger("fable.remote_mcp")


def build_mcp_server(tools: FableTools, get_context,
                     oauth_provider=None,
                     auth_settings=None) -> MCPServer:
    """Registra as 15 ferramentas. ``get_context()`` devolve o AuthContext
    da requisição corrente."""
    server = MCPServer(
        name="fable-eixo-manis",
        title="Fable + MANIS — automação assistiva (Eixo PI)",
        instructions=(
            "Ferramentas determinísticas do piloto MANIS. Toda peça sai com "
            "status AGUARDANDO_VALIDACAO_HUMANA; assinatura e protocolo são "
            "exclusivamente humanos."
        ),
        version="0.1.0",
        auth_server_provider=oauth_provider,
        auth=auth_settings,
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

    @make("apol_list_uploaded_files", None)
    def apol_list_uploaded_files(case_id: str) -> dict:
        """[leitura] Lista os materiais que Guilherme enviou à pasta do caso."""
        return tools.apol_list_uploaded_files(ctx(), case_id)

    @make("apol_validate_uploaded_materials", None)
    def apol_validate_uploaded_materials(
            case_id: str, uploads: list[UploadDeclaration]) -> dict:
        """[escrita] Valida integridade/MIME/tamanho e registra evidências.

        Use o `drive_file_id` obtido em `apol_list_uploaded_files`. Os
        valores aceitos de `declared_origin` estão no schema:
        APOL_USER_EXPORT (exportação do APOL feita por Guilherme),
        APOL_SCREENSHOT (captura de tela do APOL),
        INPI_PUBLIC_SOURCE (fonte pública do INPI),
        USER_DECLARATION (declaração do próprio usuário).
        """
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
                       opponent_cnpj: Optional[str] = None,
                       mark_image_url: Optional[str] = None,
                       client_mark: Optional[MarkData] = None,
                       opponent_mark: Optional[MarkData] = None) -> dict:
        """[escrita] Coleta as fontes públicas do caso — sem APOL, sem login.

        `opponent_cnpj`: traz razão social, situação cadastral, CNAE e
        quadro societário da oponente na base pública da Receita.
        `mark_image_url`: baixa a imagem oficial do sinal da oponente e a
        registra como prova, com hash e origem.
        `client_mark`/`opponent_mark`: dados dos dois sinais, para a matriz
        comparativa.

        **Passe os alvos explicitamente.** Esta ferramenta não garimpa CNPJ
        nos fatos do dossiê: fato registrado é interpretação, alvo de
        consulta é instrução — deduzir um do outro consultaria número
        errado sem ninguém ter pedido.

        Cada coleta é independente: o que falhar volta em `notes` com o
        motivo. Leia as notas antes de seguir; coleta parcial não pode ser
        apresentada como completa.
        """
        return tools.research_start(
            ctx(), case_id,
            opponent_cnpj=opponent_cnpj,
            mark_image_url=mark_image_url,
            client_mark=(client_mark.model_dump(mode="json",
                                                exclude_none=True)
                         if client_mark is not None else None),
            opponent_mark=(opponent_mark.model_dump(mode="json",
                                                    exclude_none=True)
                           if opponent_mark is not None else None))

    @make("job_get_status", None)
    def job_get_status(job_id: str) -> dict:
        """[leitura] Status/checkpoint de um job (ferramentas longas)."""
        return tools.job_get_status(ctx(), job_id)

    @make("case_get_evidence_text", None)
    def case_get_evidence_text(case_id: str,
                               evidence_id: Optional[str] = None) -> dict:
        """[leitura] Texto extraído dos materiais recebidos — leia daqui.

        Este é o conteúdo real dos documentos (petição da oposição, extrato
        do processo, RPI). Use-o para apurar os fatos: nunca deduza conteúdo
        a partir de nome de arquivo ou metadado. Sem `evidence_id`, devolve
        todos. Documento digitalizado aparece com `needs_ocr: true` e sem
        texto — nesse caso, peça o conteúdo a Guilherme.
        """
        return tools.case_get_evidence_text(ctx(), case_id, evidence_id)

    @make("legal_sources_list", None)
    def legal_sources_list() -> dict:
        """[leitura] Fontes jurídicas liberadas para citação.

        Devolve o catálogo verificado (LPI art. 158 §1º, Manual de Marcas,
        item 5.11 da disponibilidade, código da petição) com URL e data de
        consulta. **Só cite o que vier com `citable: true`.**

        Os itens em quarentena vêm junto, com `citable: false` e o motivo,
        para você saber o que está pendente e explicar a Guilherme — nunca
        para citar. A verificação é fotografia temporal: revalide na fonte
        antes de peça real.
        """
        return tools.legal_sources_list(ctx())

    @make("letterhead_audit", None)
    def letterhead_audit() -> dict:
        """[leitura] Mede o layout dos modelos aprovados no Drive.

        Lê os DOCX de `00_REFERENCIAS_E_MODELOS` e devolve margens, tamanho
        de página, fontes e presença de cabeçalho/rodapé e imagens — o que
        é preciso para construir o timbre canônico.

        **Só estrutura sai daqui.** Os modelos são peças reais de clientes:
        nenhum texto do corpo, nome, número de processo ou prova entra no
        relatório. Arquivo cujo hash não bate com nenhum modelo aprovado
        aparece marcado; quem decide se é versão nova ou arquivo errado é
        Guilherme.
        """
        return tools.letterhead_audit(ctx())

    @make("case_register_facts", None)
    def case_register_facts(case_id: str,
                            facts: list[FactDeclaration]) -> dict:
        """[escrita] Registra fatos apurados, cada um ligado às suas provas.

        Os valores aceitos de `fact_type` estão no schema: FATO_COMPROVADO,
        ALEGACAO_CLIENTE, ALEGACAO_OPOENTE, INFERENCIA_TECNICA,
        ENTENDIMENTO_JURIDICO, PONTO_CONTROVERTIDO e PENDENCIA. Fato que
        cite prova inexistente é recusado.
        """
        return tools.case_register_facts(ctx(), case_id, facts)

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
    """Middleware ASGI: rate limit, rota pública de saúde e resolução da
    identidade a partir do token estático.

    Com OAuth habilitado (``enforce=False``), quem recusa requisições sem
    token é o próprio SDK do MCP — que responde 401 com o cabeçalho
    ``WWW-Authenticate`` necessário para o Claude Web descobrir o servidor
    de autorização. Sem OAuth, este middleware exige o token estático.
    """

    def __init__(self, app, authenticator: Authenticator,
                 rate_limiter: RateLimiter | None = None,
                 context_holder: list | None = None,
                 enforce: bool = True) -> None:
        self.app = app
        self.authenticator = authenticator
        self.rate_limiter = rate_limiter or RateLimiter()
        self.context_holder = context_holder if context_holder is not None \
            else []
        self.enforce = enforce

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
            if self.enforce:
                logger.warning(redact(
                    f"Requisição não autenticada recusada em "
                    f"{scope.get('path')}"))
                await _json_response(send, 401, {
                    "error": "UNAUTHORIZED",
                    "message": "Autenticação obrigatória (bearer token)."})
                return
            # OAuth habilitado: a decisão de autenticação é do SDK
            ctx = None
        limiter_key = ctx.user_email if ctx else (
            scope.get("client") or ("desconhecido",))[0]
        if not self.rate_limiter.check(str(limiter_key)):
            await _json_response(send, 429, {
                "error": "RATE_LIMITED",
                "message": "Limite de requisições excedido."})
            return
        if ctx is not None:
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
               allowed_hosts: Optional[list[str]] = None,
               oauth_provider=None,
               public_url: Optional[str] = None):
    """App ASGI completo: MCP streamable HTTP + auth + rate limit.

    ``allowed_hosts``: hosts aceitos pela proteção anti DNS-rebinding do
    transporte (em produção, o domínio HTTPS público do serviço; vem de
    FABLE_MCP_ALLOWED_HOSTS quando não informado).

    ``oauth_provider`` + ``public_url``: habilitam o OAuth 2.1 exigido pelo
    conector do Claude Web (descoberta, registro dinâmico de cliente e
    authorization code com PKCE). Sem eles, o serviço aceita apenas o token
    estático — suficiente para desenvolvimento e scripts do operador.
    """
    import os

    from mcp.server.auth.settings import (
        AuthSettings,
        ClientRegistrationOptions,
        RevocationOptions,
    )
    from mcp.server.transport_security import TransportSecuritySettings
    from starlette.responses import HTMLResponse, RedirectResponse

    from ..security.oauth import MCP_SCOPE, render_consent_page

    holder: list[AuthContext] = []

    def get_context() -> AuthContext:
        """Identidade da requisição corrente: primeiro o token validado
        pelo SDK (fluxo OAuth), depois o resolvido pelo middleware."""
        try:
            from mcp.server.auth.middleware.auth_context import (
                get_access_token,
            )
            token = get_access_token()
        except Exception:  # pragma: no cover - contexto ausente
            token = None
        if token is not None and token.subject:
            return AuthContext(user_email=token.subject, role=Role.LEGAL_OWNER)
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

    auth_settings = None
    if oauth_provider is not None and public_url:
        auth_settings = AuthSettings(
            issuer_url=public_url,
            resource_server_url=public_url,
            client_registration_options=ClientRegistrationOptions(
                enabled=True,
                valid_scopes=[MCP_SCOPE],
                default_scopes=[MCP_SCOPE],
            ),
            revocation_options=RevocationOptions(enabled=True),
            required_scopes=[MCP_SCOPE],
        )

    server = build_mcp_server(tools, get_context, oauth_provider,
                              auth_settings)

    if oauth_provider is not None:
        @server.custom_route("/consent", methods=["GET"])
        async def consent_form(request):
            request_id = request.query_params.get("req", "")
            return HTMLResponse(render_consent_page(request_id))

        @server.custom_route("/consent", methods=["POST"])
        async def consent_submit(request):
            form = await request.form()
            request_id = str(form.get("req", ""))
            ok, destino = oauth_provider.complete_consent(
                request_id, str(form.get("token", "")))
            if not ok:
                logger.warning(redact(
                    f"Consentimento recusado: {destino}"))
                return HTMLResponse(
                    render_consent_page(request_id, erro=destino),
                    status_code=400)
            return RedirectResponse(destino, status_code=302)

    inner = server.streamable_http_app(stateless_http=True,
                                       json_response=True,
                                       transport_security=security)
    return BearerAuthMiddleware(inner, authenticator,
                                context_holder=holder,
                                enforce=oauth_provider is None)
