"""Fluxo OAuth 2.1 exigido pelo conector do Claude Web.

Percorre o caminho real do cliente: descoberta dos metadados, registro
dinâmico (RFC 7591), autorização com PKCE, consentimento humano, troca do
código por token e uso do token nas ferramentas MCP.
"""

from __future__ import annotations

import base64
import hashlib
import json
import secrets
from contextlib import asynccontextmanager

import httpx
import pytest

from fable_eixo.remote_mcp.server import create_app
from fable_eixo.remote_mcp.tools import FableTools
from fable_eixo.security.oauth import FableOAuthProvider
from tests.conftest import FICT_OWNER_EMAIL, FICT_TOKEN

# O SDK exige issuer HTTPS, salvo loopback — em produção é o
# domínio HTTPS do provedor cloud.
PUBLIC_URL = "http://localhost"
REDIRECT_URI = "https://claude.ai/api/mcp/auth_callback"


@pytest.fixture()
def anyio_backend():
    return "asyncio"


@pytest.fixture()
def oauth_provider(store):
    return FableOAuthProvider(store, FICT_TOKEN, FICT_OWNER_EMAIL, PUBLIC_URL)


@pytest.fixture()
def oauth_app(service, authenticator, oauth_provider):
    return create_app(FableTools(service), authenticator,
                      allowed_hosts=["localhost"],
                      oauth_provider=oauth_provider,
                      public_url=PUBLIC_URL)


@asynccontextmanager
async def running_client(app):
    inner = app.app
    async with inner.router.lifespan_context(inner):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
                transport=transport, base_url=PUBLIC_URL,
                follow_redirects=False) as client:
            yield client


def pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(64)
    digest = hashlib.sha256(verifier.encode()).digest()
    challenge = base64.urlsafe_b64encode(digest).decode().rstrip("=")
    return verifier, challenge


async def register_client(client: httpx.AsyncClient) -> dict:
    resp = await client.post("/register", json={
        "client_name": "Claude (teste)",
        "redirect_uris": [REDIRECT_URI],
        "grant_types": ["authorization_code", "refresh_token"],
        "response_types": ["code"],
        "token_endpoint_auth_method": "client_secret_post",
    })
    assert resp.status_code in (200, 201), resp.text
    return resp.json()


async def obter_codigo(client: httpx.AsyncClient, registro: dict,
                       challenge: str, token: str = FICT_TOKEN) -> str:
    autorizacao = await client.get("/authorize", params={
        "response_type": "code",
        "client_id": registro["client_id"],
        "redirect_uri": REDIRECT_URI,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "state": "estado-ficticio",
    })
    assert autorizacao.status_code == 302
    consentimento = httpx.URL(autorizacao.headers["location"])
    resposta = await client.post("/consent", data={
        "req": consentimento.params["req"], "token": token})
    assert resposta.status_code == 302, resposta.text
    destino = httpx.URL(resposta.headers["location"])
    assert destino.params["state"] == "estado-ficticio"
    return destino.params["code"]


# -- descoberta -----------------------------------------------------------------

@pytest.mark.anyio
async def test_metadados_do_recurso_protegido(oauth_app):
    """É por aqui que o Claude Web descobre onde fica o login."""
    async with running_client(oauth_app) as client:
        resp = await client.get("/.well-known/oauth-protected-resource")
    assert resp.status_code == 200
    assert resp.json()["authorization_servers"]


@pytest.mark.anyio
async def test_metadados_do_servidor_de_autorizacao(oauth_app):
    async with running_client(oauth_app) as client:
        resp = await client.get("/.well-known/oauth-authorization-server")
    assert resp.status_code == 200
    dados = resp.json()
    assert dados["registration_endpoint"].endswith("/register")
    assert "S256" in dados["code_challenge_methods_supported"]


@pytest.mark.anyio
async def test_mcp_sem_token_indica_como_autenticar(oauth_app):
    async with running_client(oauth_app) as client:
        resp = await client.post("/mcp", json={
            "jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
            headers={"Content-Type": "application/json",
                     "Accept": "application/json, text/event-stream"})
    assert resp.status_code == 401
    assert "WWW-Authenticate" in resp.headers


# -- registro e autorização --------------------------------------------------------

@pytest.mark.anyio
async def test_registro_dinamico_de_cliente(oauth_app, store):
    async with running_client(oauth_app) as client:
        registro = await register_client(client)
    assert registro["client_id"]
    # persistido: hibernação do provedor não quebra o conector
    assert store.oauth_get("client", registro["client_id"]) is not None


@pytest.mark.anyio
async def test_autorizacao_leva_a_tela_de_consentimento(oauth_app):
    _, challenge = pkce_pair()
    async with running_client(oauth_app) as client:
        registro = await register_client(client)
        resp = await client.get("/authorize", params={
            "response_type": "code",
            "client_id": registro["client_id"],
            "redirect_uri": REDIRECT_URI,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "state": "estado-ficticio",
        })
        assert resp.status_code == 302
        destino = httpx.URL(resp.headers["location"])
        assert destino.path == "/consent"
        pagina = await client.get(str(destino))
    assert pagina.status_code == 200
    assert "Autorizar" in pagina.text
    # a página não pode vazar o token nem embutir segredo
    assert FICT_TOKEN not in pagina.text


@pytest.mark.anyio
async def test_token_errado_no_consentimento_e_recusado(oauth_app):
    _, challenge = pkce_pair()
    async with running_client(oauth_app) as client:
        registro = await register_client(client)
        autorizacao = await client.get("/authorize", params={
            "response_type": "code", "client_id": registro["client_id"],
            "redirect_uri": REDIRECT_URI, "code_challenge": challenge,
            "code_challenge_method": "S256", "state": "x"})
        req = httpx.URL(autorizacao.headers["location"]).params["req"]
        resp = await client.post("/consent", data={
            "req": req, "token": "token-errado"})
    assert resp.status_code == 400
    assert "Token inválido" in resp.text


@pytest.mark.anyio
async def test_pedido_de_consentimento_e_de_uso_unico(oauth_app):
    _, challenge = pkce_pair()
    async with running_client(oauth_app) as client:
        registro = await register_client(client)
        autorizacao = await client.get("/authorize", params={
            "response_type": "code", "client_id": registro["client_id"],
            "redirect_uri": REDIRECT_URI, "code_challenge": challenge,
            "code_challenge_method": "S256", "state": "x"})
        req = httpx.URL(autorizacao.headers["location"]).params["req"]
        primeira = await client.post("/consent",
                                     data={"req": req, "token": FICT_TOKEN})
        segunda = await client.post("/consent",
                                    data={"req": req, "token": FICT_TOKEN})
    assert primeira.status_code == 302
    assert segunda.status_code == 400


# -- token e uso ---------------------------------------------------------------------

@pytest.mark.anyio
async def test_fluxo_completo_ate_usar_as_ferramentas(oauth_app):
    verifier, challenge = pkce_pair()
    async with running_client(oauth_app) as client:
        registro = await register_client(client)
        codigo = await obter_codigo(client, registro, challenge)

        troca = await client.post("/token", data={
            "grant_type": "authorization_code",
            "code": codigo,
            "redirect_uri": REDIRECT_URI,
            "client_id": registro["client_id"],
            "client_secret": registro.get("client_secret", ""),
            "code_verifier": verifier,
        })
        assert troca.status_code == 200, troca.text
        tokens = troca.json()
        assert tokens["token_type"].lower() == "bearer"

        cabecalho = {"Authorization": f"Bearer {tokens['access_token']}",
                     "Content-Type": "application/json",
                     "Accept": "application/json, text/event-stream"}
        await client.post("/mcp", headers=cabecalho, json={
            "jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
                "protocolVersion": "2025-06-18", "capabilities": {},
                "clientInfo": {"name": "teste", "version": "0"}}})
        lista = await client.post("/mcp", headers=cabecalho, json={
            "jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
    assert lista.status_code == 200
    nomes = {t["name"] for t in lista.json()["result"]["tools"]}
    assert "fable_create_case" in nomes


@pytest.mark.anyio
async def test_codigo_de_autorizacao_nao_pode_ser_reutilizado(oauth_app):
    verifier, challenge = pkce_pair()
    async with running_client(oauth_app) as client:
        registro = await register_client(client)
        codigo = await obter_codigo(client, registro, challenge)
        dados = {"grant_type": "authorization_code", "code": codigo,
                 "redirect_uri": REDIRECT_URI,
                 "client_id": registro["client_id"],
                 "client_secret": registro.get("client_secret", ""),
                 "code_verifier": verifier}
        primeira = await client.post("/token", data=dados)
        segunda = await client.post("/token", data=dados)
    assert primeira.status_code == 200
    assert segunda.status_code == 400


@pytest.mark.anyio
async def test_pkce_incorreto_e_rejeitado(oauth_app):
    _, challenge = pkce_pair()
    outro_verifier, _ = pkce_pair()
    async with running_client(oauth_app) as client:
        registro = await register_client(client)
        codigo = await obter_codigo(client, registro, challenge)
        resp = await client.post("/token", data={
            "grant_type": "authorization_code", "code": codigo,
            "redirect_uri": REDIRECT_URI,
            "client_id": registro["client_id"],
            "client_secret": registro.get("client_secret", ""),
            "code_verifier": outro_verifier})
    assert resp.status_code == 400
    assert "verifier" in resp.text


@pytest.mark.anyio
async def test_refresh_token_renova_e_rotaciona(oauth_app):
    verifier, challenge = pkce_pair()
    async with running_client(oauth_app) as client:
        registro = await register_client(client)
        codigo = await obter_codigo(client, registro, challenge)
        tokens = (await client.post("/token", data={
            "grant_type": "authorization_code", "code": codigo,
            "redirect_uri": REDIRECT_URI,
            "client_id": registro["client_id"],
            "client_secret": registro.get("client_secret", ""),
            "code_verifier": verifier})).json()

        renovacao = await client.post("/token", data={
            "grant_type": "refresh_token",
            "refresh_token": tokens["refresh_token"],
            "client_id": registro["client_id"],
            "client_secret": registro.get("client_secret", "")})
        assert renovacao.status_code == 200, renovacao.text
        novos = renovacao.json()
        assert novos["access_token"] != tokens["access_token"]

        # o refresh token antigo não vale mais (rotação)
        reuso = await client.post("/token", data={
            "grant_type": "refresh_token",
            "refresh_token": tokens["refresh_token"],
            "client_id": registro["client_id"],
            "client_secret": registro.get("client_secret", "")})
    assert reuso.status_code == 400


@pytest.mark.anyio
async def test_token_estatico_continua_valido_para_o_operador(oauth_app):
    """Scripts e testes do próprio operador seguem funcionando sem OAuth."""
    async with running_client(oauth_app) as client:
        cabecalho = {"Authorization": f"Bearer {FICT_TOKEN}",
                     "Content-Type": "application/json",
                     "Accept": "application/json, text/event-stream"}
        await client.post("/mcp", headers=cabecalho, json={
            "jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
                "protocolVersion": "2025-06-18", "capabilities": {},
                "clientInfo": {"name": "teste", "version": "0"}}})
        resp = await client.post("/mcp", headers=cabecalho, json={
            "jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
    assert resp.status_code == 200


@pytest.mark.anyio
async def test_identidade_do_aprovador_vem_do_token(oauth_app, service):
    """A decisão jurídica precisa ficar registrada no e-mail correto."""
    verifier, challenge = pkce_pair()
    async with running_client(oauth_app) as client:
        registro = await register_client(client)
        codigo = await obter_codigo(client, registro, challenge)
        tokens = (await client.post("/token", data={
            "grant_type": "authorization_code", "code": codigo,
            "redirect_uri": REDIRECT_URI,
            "client_id": registro["client_id"],
            "client_secret": registro.get("client_secret", ""),
            "code_verifier": verifier})).json()
        cabecalho = {"Authorization": f"Bearer {tokens['access_token']}",
                     "Content-Type": "application/json",
                     "Accept": "application/json, text/event-stream"}
        await client.post("/mcp", headers=cabecalho, json={
            "jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
                "protocolVersion": "2025-06-18", "capabilities": {},
                "clientInfo": {"name": "teste", "version": "0"}}})
        criacao = await client.post("/mcp", headers=cabecalho, json={
            "jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {
                "name": "fable_create_case", "arguments": {"intake": {
                    "piece_type": "MANIS", "process_number": "999000001",
                    "client_party_name": "Empresa Alfa Fictícia Ltda",
                    "objective": "teste de identidade",
                    "authorization_to_collect": True}}}})
    resultado = json.loads(criacao.json()["result"]["content"][0]["text"])
    assert resultado["ok"] is True
    trilha = service.store.get_transitions(resultado["case_id"])
    assert any(t.actor == FICT_OWNER_EMAIL for t in trilha)
