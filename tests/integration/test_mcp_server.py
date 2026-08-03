"""Testes do Remote MCP: recusa não autenticada (401), rate limit,
ferramentas registradas e FEATURE_DISABLED do navegador cloud."""

import json
from contextlib import asynccontextmanager

import httpx
import pytest

from fable_eixo.remote_mcp.server import create_app
from fable_eixo.remote_mcp.tools import TOOL_ANNOTATIONS, FableTools
from tests.conftest import FICT_TOKEN


@pytest.fixture()
def app(service, authenticator):
    return create_app(FableTools(service), authenticator,
                      allowed_hosts=["testserver"])


@asynccontextmanager
async def running_client(app):
    """Cliente ASGI com lifespan do app MCP inicializado (o gerenciador de
    sessões streamable HTTP exige startup)."""
    inner = app.app  # Starlette por baixo do middleware de auth
    async with inner.router.lifespan_context(inner):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
                transport=transport, base_url="http://testserver") as client:
            yield client


MCP_HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json, text/event-stream",
}


def _rpc(method: str, params: dict | None = None, id_: int = 1) -> dict:
    return {"jsonrpc": "2.0", "id": id_, "method": method,
            "params": params or {}}


AUTH = {"Authorization": f"Bearer {FICT_TOKEN}"}

INIT_PARAMS = {
    "protocolVersion": "2025-06-18",
    "capabilities": {},
    "clientInfo": {"name": "teste", "version": "0"},
}


@pytest.mark.anyio
async def test_requisicao_nao_autenticada_rejeitada(app):
    async with running_client(app) as client:
        resp = await client.post("/mcp", json=_rpc("tools/list"),
                                 headers=MCP_HEADERS)
    assert resp.status_code == 401
    assert resp.json()["error"] == "UNAUTHORIZED"


@pytest.mark.anyio
async def test_health_check_publico_responde_200(app):
    """O provedor cloud exige 200 no health check; /mcp responde 401 por
    design, então a verificação de saúde tem rota própria e pública."""
    async with running_client(app) as client:
        resp = await client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    # não pode vazar configuração, segredo ou dado de caso
    assert set(body) == {"status", "service"}


@pytest.mark.anyio
async def test_token_invalido_rejeitado(app):
    async with running_client(app) as client:
        resp = await client.post(
            "/mcp", json=_rpc("tools/list"),
            headers={**MCP_HEADERS,
                     "Authorization": "Bearer token-invalido-xxxxxxxxxxxx"})
    assert resp.status_code == 401


@pytest.mark.anyio
async def test_tools_list_autenticado(app):
    async with running_client(app) as client:
        init = await client.post(
            "/mcp", json=_rpc("initialize", INIT_PARAMS),
            headers={**MCP_HEADERS, **AUTH})
        assert init.status_code == 200
        resp = await client.post(
            "/mcp", json=_rpc("tools/list", id_=2),
            headers={**MCP_HEADERS, **AUTH})
    assert resp.status_code == 200
    body = resp.json()
    names = {t["name"] for t in body["result"]["tools"]}
    assert names == set(TOOL_ANNOTATIONS.keys())
    # anotações leitura/escrita declaradas
    by_name = {t["name"]: t for t in body["result"]["tools"]}
    assert by_name["job_get_status"]["annotations"]["readOnlyHint"] is True
    assert by_name["document_build"]["annotations"]["readOnlyHint"] is False


@pytest.mark.anyio
async def test_apol_cloud_browser_start_feature_disabled(app):
    async with running_client(app) as client:
        await client.post(
            "/mcp", json=_rpc("initialize", INIT_PARAMS),
            headers={**MCP_HEADERS, **AUTH})
        resp = await client.post(
            "/mcp",
            json=_rpc("tools/call", {
                "name": "apol_cloud_browser_start",
                "arguments": {"case_id": "CASE-inexistente"}}, id_=3),
            headers={**MCP_HEADERS, **AUTH})
    assert resp.status_code == 200
    content = resp.json()["result"]["content"]
    payload = json.loads(content[0]["text"])
    assert payload["ok"] is False
    assert payload["error"]["code"] == "FEATURE_DISABLED"


def test_ferramentas_de_leitura_e_escrita_declaradas():
    read_only = {n for n, a in TOOL_ANNOTATIONS.items()
                 if a.get("readOnlyHint")}
    assert "fable_validate_intake" in read_only
    assert "case_get_artifacts" in read_only
    assert "case_record_human_decision" not in read_only


@pytest.fixture()
def anyio_backend():
    return "asyncio"


# -- descoberta dos valores aceitos -------------------------------------------------

@pytest.mark.anyio
async def test_schema_mostra_os_valores_aceitos_de_origem(app):
    """O Fable travou tentando adivinhar declared_origin. O schema precisa
    trazer o enum, para que ele nunca precise chutar."""
    async with running_client(app) as client:
        await client.post("/mcp", json=_rpc("initialize", INIT_PARAMS),
                          headers={**MCP_HEADERS, **AUTH})
        resp = await client.post("/mcp", json=_rpc("tools/list", id_=2),
                                 headers={**MCP_HEADERS, **AUTH})
    ferramentas = {t["name"]: t for t in resp.json()["result"]["tools"]}
    schema = json.dumps(ferramentas["apol_validate_uploaded_materials"])
    for valor in ("APOL_USER_EXPORT", "APOL_SCREENSHOT",
                  "INPI_PUBLIC_SOURCE", "USER_DECLARATION"):
        assert valor in schema, f"{valor} ausente do schema"


@pytest.mark.anyio
async def test_schema_mostra_os_tipos_de_fato(app):
    async with running_client(app) as client:
        await client.post("/mcp", json=_rpc("initialize", INIT_PARAMS),
                          headers={**MCP_HEADERS, **AUTH})
        resp = await client.post("/mcp", json=_rpc("tools/list", id_=2),
                                 headers={**MCP_HEADERS, **AUTH})
    ferramentas = {t["name"]: t for t in resp.json()["result"]["tools"]}
    schema = json.dumps(ferramentas["case_register_facts"])
    for valor in ("FATO_COMPROVADO", "ALEGACAO_OPOENTE", "PENDENCIA"):
        assert valor in schema


def test_origem_invalida_lista_os_valores_aceitos(service, owner_ctx,
                                                  fict_intake):
    """Mesmo se algum cliente enviar valor errado, a recusa precisa ensinar
    o certo — em vez do 'not a valid MaterialClass' cru."""
    tools = FableTools(service)
    case_id = tools.fable_create_case(owner_ctx, fict_intake)["case_id"]
    resposta = tools.apol_validate_uploaded_materials(owner_ctx, case_id, [{
        "item_id": "peticao_oposicao", "drive_file_id": "x",
        "declared_origin": "GOVERNMENT_PORTAL"}])
    assert resposta["ok"] is False
    assert "APOL_USER_EXPORT" in resposta["error"]["message"]
    assert resposta["error"]["details"]["valores_aceitos"]


# -- o invólucro MCP não pode divergir da ferramenta ---------------------------

@pytest.mark.anyio
async def test_schema_expoe_os_alvos_da_pesquisa_publica(app):
    """O invólucro do MCP tinha ficado com a assinatura antiga
    (`target_urls`) depois que a ferramenta ganhou alvos explícitos. O
    Fable via o schema velho, chamava sem CNPJ e recebia "não informado" —
    e o pior: `target_urls` caía em `opponent_cnpj` por posição."""
    async with running_client(app) as client:
        await client.post("/mcp", json=_rpc("initialize", INIT_PARAMS),
                          headers={**MCP_HEADERS, **AUTH})
        resp = await client.post("/mcp", json=_rpc("tools/list", id_=2),
                                 headers={**MCP_HEADERS, **AUTH})
    ferramentas = {t["name"]: t for t in resp.json()["result"]["tools"]}
    propriedades = (ferramentas["research_start"]["inputSchema"]
                    ["properties"])
    assert "target_urls" not in propriedades
    for alvo in ("opponent_cnpj", "mark_image_url", "client_mark",
                 "opponent_mark"):
        assert alvo in propriedades, f"{alvo} ausente do schema"
    schema = json.dumps(ferramentas["research_start"])
    for campo in ("sinal", "apresentacao", "classe_nice", "data_deposito"):
        assert campo in schema, f"{campo} ausente do schema do sinal"


@pytest.mark.anyio
async def test_todo_parametro_do_involucro_existe_na_ferramenta(app):
    """Guarda geral: cada parâmetro exposto pelo MCP tem de existir na
    ferramenta correspondente. Foi a ausência desta conferência que deixou
    `research_start` divergir em produção sem nenhum teste reclamar — os
    testes chamavam FableTools direto, nunca o invólucro."""
    import inspect

    from fable_eixo.remote_mcp.tools import FableTools

    async with running_client(app) as client:
        await client.post("/mcp", json=_rpc("initialize", INIT_PARAMS),
                          headers={**MCP_HEADERS, **AUTH})
        resp = await client.post("/mcp", json=_rpc("tools/list", id_=2),
                                 headers={**MCP_HEADERS, **AUTH})

    divergencias = []
    for ferramenta in resp.json()["result"]["tools"]:
        metodo = getattr(FableTools, ferramenta["name"], None)
        assert metodo is not None, f"{ferramenta['name']} sem implementação"
        aceitos = set(inspect.signature(metodo).parameters) - {"self", "ctx"}
        expostos = set(ferramenta["inputSchema"].get("properties") or {})
        sobrando = expostos - aceitos
        if sobrando:
            divergencias.append(f"{ferramenta['name']}: {sorted(sobrando)}")
    assert divergencias == [], (
        "o invólucro do MCP expõe parâmetros que a ferramenta não recebe: "
        + "; ".join(divergencias))


@pytest.mark.anyio
async def test_pesquisa_publica_recebe_os_alvos_pela_chamada_do_mcp(
        app, service, fict_intake):
    """Contrato ponta a ponta pela camada que o Fable usa de fato.

    O bug do invólucro só apareceu em produção porque os testes chamavam
    FableTools direto. Aqui a chamada entra pelo MCP, como entra a do
    Fable: se o alvo não chegar ao runner, a nota volta dizendo que o CNPJ
    não foi informado — que foi exatamente o sintoma relatado.
    """
    from fable_eixo.integrations.public_web.company_registry import (
        CompanyRegistryClient,
    )

    caso = service.create_case(fict_intake, actor="teste").case_id
    service.research._company = CompanyRegistryClient(
        transport=httpx.MockTransport(
            lambda r: httpx.Response(200, json={
                "razao_social": "BETA FICTICIA COMERCIO LTDA",
                "descricao_situacao_cadastral": "ATIVA",
                "nome_fantasia": "BETAMARK",
                "data_inicio_atividade": "2019-03-11",
                "cnae_fiscal": 4761003,
                "cnae_fiscal_descricao": "Comércio ficticio",
                "municipio": "FLORIANOPOLIS", "uf": "SC",
                "natureza_juridica": "206-2", "qsa": []})))

    async with running_client(app) as client:
        await client.post("/mcp", json=_rpc("initialize", INIT_PARAMS),
                          headers={**MCP_HEADERS, **AUTH})
        resp = await client.post("/mcp", json=_rpc("tools/call", {
            "name": "research_start",
            "arguments": {
                "case_id": caso,
                "opponent_cnpj": "11222333000181",
                "client_mark": {"sinal": "ALFAMARK TESTE",
                                "apresentacao": "Nominativa",
                                "classe_nice": "35",
                                "data_deposito": "2026-02-10"},
                "opponent_mark": {"sinal": "BETAMARK TESTE",
                                  "classe_nice": "35"}}}, id_=3),
                                 headers={**MCP_HEADERS, **AUTH})

    payload = json.loads(resp.json()["result"]["content"][0]["text"])
    assert payload["ok"] is True
    assert payload["source_id"], "o CNPJ não chegou ao runner"
    assert payload["comparison_id"], "os sinais não chegaram ao runner"
    assert not any("não informado" in n for n in payload["notes"])
