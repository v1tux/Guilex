"""Pesquisa pública ligada ao fluxo do caso.

Até aqui a ferramenta `research_start` só criava um job vazio: o Fable
pedia a investigação e não vinha nada. Agora ela coleta de verdade e grava
fonte, evidência e matriz no dossiê.

O que estes testes guardam: coleta parcial é declarada, nunca disfarçada de
completa.
"""

import httpx
import pytest

from fable_eixo.integrations.public_web.company_registry import (
    CompanyRegistryClient,
)
from fable_eixo.integrations.public_web.inpi_public import InpiPublicClient
from fable_eixo.remote_mcp.tools import FableTools

PNG = b"\x89PNG\r\n\x1a\n" + b"sinal ficticio da oponente"
URL_IMAGEM = "https://inpi.exemplo.ficticio/marcas/999000002.png"
CNPJ_FICTICIO = "11222333000181"

CADASTRO = {
    "razao_social": "BETA FICTICIA COMERCIO LTDA",
    "nome_fantasia": "BETAMARK",
    "descricao_situacao_cadastral": "ATIVA",
    "data_inicio_atividade": "2019-03-11",
    "cnae_fiscal": 4761003,
    "cnae_fiscal_descricao": "Comércio varejista de artigos de papelaria",
    "municipio": "FLORIANOPOLIS",
    "uf": "SC",
    "natureza_juridica": "206-2 - Sociedade Empresária Limitada",
    "qsa": [{"nome_socio": "FULANA FICTICIA",
             "qualificacao_socio": "49-Sócio-Administrador"}],
}

SINAL_CLIENTE = {"sinal": "ALFAMARK TESTE", "classe_nice": "35",
                 "apresentacao": "Mista", "titular": "Alfa Fictícia Ltda",
                 "especificacao": "Serviços de intermediação",
                 "data_deposito": "2024-05-10", "situacao": "Em exame"}
SINAL_OPONENTE = {"sinal": "BETAMARK TESTE", "classe_nice": "35",
                  "apresentacao": "Nominativa",
                  "titular": "Beta Fictícia Ltda",
                  "especificacao": "Comércio de papelaria",
                  "data_deposito": "2019-03-11",
                  "situacao": "Registro concedido"}


def _ligar_clientes(service, *, cadastro=CADASTRO, imagem=PNG,
                    status_cadastro=200, status_imagem=200):
    service.research._company = CompanyRegistryClient(
        transport=httpx.MockTransport(
            lambda r: httpx.Response(status_cadastro, json=cadastro)))
    service.research._inpi = InpiPublicClient(
        transport=httpx.MockTransport(
            lambda r: httpx.Response(status_imagem, content=imagem)))


@pytest.fixture()
def caso(service, fict_intake):
    return service.create_case(fict_intake, actor="teste").case_id


# -- coleta completa -----------------------------------------------------------

def test_coleta_registra_fonte_evidencia_e_matriz(service, caso):
    _ligar_clientes(service)
    resultado = service.run_public_research(
        caso, actor="teste", opponent_cnpj=CNPJ_FICTICIO,
        mark_image_url=URL_IMAGEM, client_mark=SINAL_CLIENTE,
        opponent_mark=SINAL_OPONENTE)

    assert resultado["source_id"].startswith("SRC-")
    assert resultado["image_evidence_id"].startswith("EVD-")
    assert resultado["comparison_id"].startswith("CMP-")
    assert resultado["notes"] == []


def test_imagem_entra_como_prova_imutavel_com_origem(service, caso):
    _ligar_clientes(service)
    resultado = service.run_public_research(
        caso, actor="teste", mark_image_url=URL_IMAGEM,
        client_mark=SINAL_CLIENTE, opponent_mark=SINAL_OPONENTE)

    evidencias = service.store.get_records(caso, "evidence")
    imagem = [e for e in evidencias
              if e["evidence_id"] == resultado["image_evidence_id"]][0]
    assert imagem["kind"] == "OFFICIAL_IMAGE"
    assert imagem["url"] == URL_IMAGEM
    assert imagem["immutable"] is True
    assert imagem["mime_type"] == "image/png"
    assert len(imagem["sha256"]) == 64
    # a automação não confirma autenticidade da fonte por conta própria
    assert imagem["authenticity_confirmed_by_automation"] is False


def test_matriz_fica_no_dossie_para_o_fable_ler(service, caso):
    _ligar_clientes(service)
    service.run_public_research(
        caso, actor="teste", mark_image_url=URL_IMAGEM,
        client_mark=SINAL_CLIENTE, opponent_mark=SINAL_OPONENTE)

    matrizes = service.store.get_records(caso, "comparison")
    assert len(matrizes) == 1
    matriz = matrizes[0]
    assert matriz["anteriority"]["earlier"] == "OPONENTE"
    assert matriz["textual_overlap"]["common_suffix"] == "AMARK TESTE"
    assert matriz["requires_legal_assessment"] is True


def test_cadastro_da_oponente_vira_fonte_citavel(service, caso):
    _ligar_clientes(service)
    service.run_public_research(caso, actor="teste",
                               opponent_cnpj=CNPJ_FICTICIO)
    fontes = service.store.get_records(caso, "source")
    assert fontes[0]["source_type"] == "REGISTRO_EMPRESARIAL"
    assert fontes[0]["apparent_owner"] == "BETA FICTICIA COMERCIO LTDA"
    assert fontes[0]["final_url"].endswith(CNPJ_FICTICIO)


# -- coleta parcial ------------------------------------------------------------

def test_falha_de_uma_fonte_nao_derruba_as_outras(service, caso):
    """Receita fora do ar não pode custar a imagem nem a matriz."""
    _ligar_clientes(service, status_cadastro=503)
    resultado = service.run_public_research(
        caso, actor="teste", opponent_cnpj=CNPJ_FICTICIO,
        mark_image_url=URL_IMAGEM, client_mark=SINAL_CLIENTE,
        opponent_mark=SINAL_OPONENTE)

    assert resultado["source_id"] is None
    assert resultado["image_evidence_id"] is not None
    assert resultado["comparison_id"] is not None
    assert any("não coletados" in n for n in resultado["notes"])


def test_pagina_de_erro_no_lugar_da_imagem_e_declarada(service, caso):
    _ligar_clientes(service, imagem=b"<html>erro</html>")
    resultado = service.run_public_research(
        caso, actor="teste", mark_image_url=URL_IMAGEM,
        client_mark=SINAL_CLIENTE, opponent_mark=SINAL_OPONENTE)
    assert resultado["image_evidence_id"] is None
    assert any("não é uma imagem" in n for n in resultado["notes"])
    assert service.store.get_records(caso, "evidence") == []


def test_ausencia_de_alvo_e_dita_e_nao_presumida(service, caso):
    """Sem CNPJ e sem imagem, o resultado precisa dizer o que não foi
    consultado — silêncio aqui vira "não achamos nada" na peça."""
    _ligar_clientes(service)
    resultado = service.run_public_research(caso, actor="teste")
    assert resultado["source_id"] is None
    assert resultado["image_evidence_id"] is None
    assert resultado["comparison_id"] is None
    assert len(resultado["notes"]) == 3
    assert any("CNPJ" in n for n in resultado["notes"])
    assert any("nada foi baixado" in n for n in resultado["notes"])


def test_matriz_incompleta_avisa_o_que_faltou(service, caso):
    _ligar_clientes(service)
    resultado = service.run_public_research(
        caso, actor="teste", mark_image_url=URL_IMAGEM,
        client_mark={"sinal": "ALFAMARK TESTE"},
        opponent_mark={"sinal": "BETAMARK TESTE"})
    assert any("Matriz comparativa incompleta" in n
               for n in resultado["notes"])


# -- pelo MCP ------------------------------------------------------------------

def test_fable_dispara_a_pesquisa_pela_ferramenta(service, owner_ctx, caso):
    _ligar_clientes(service)
    resposta = FableTools(service).research_start(
        owner_ctx, caso, opponent_cnpj=CNPJ_FICTICIO,
        mark_image_url=URL_IMAGEM, client_mark=SINAL_CLIENTE,
        opponent_mark=SINAL_OPONENTE)
    assert resposta["ok"] is True
    assert resposta["comparison_id"].startswith("CMP-")


def test_caso_inexistente_e_recusado(service, owner_ctx):
    resposta = FableTools(service).research_start(owner_ctx, "CASE-nao-existe")
    assert resposta["ok"] is False
    assert "inexistente" in resposta["error"]["message"].lower()


def test_job_fica_concluido_e_auditado(service, caso):
    _ligar_clientes(service)
    resultado = service.run_public_research(caso, actor="teste",
                                            opponent_cnpj=CNPJ_FICTICIO)
    job = service.store.get_job(resultado["job_id"])
    assert job["status"] == "DONE"
    assert "public_research" in job["checkpoint"]


# -- o que o Fable lê no dossiê ------------------------------------------------

def test_dossie_traz_a_matriz_em_texto_com_a_fronteira_dita(service, caso):
    """A tabela sozinha é lida como se tivesse concluído colidência. O
    aviso vai junto em toda leitura, não só no JSON."""
    _ligar_clientes(service)
    service.run_public_research(
        caso, actor="teste", opponent_cnpj=CNPJ_FICTICIO,
        mark_image_url=URL_IMAGEM, client_mark=SINAL_CLIENTE,
        opponent_mark=SINAL_OPONENTE)

    dossie = service.get_evidence_dossier(caso)
    relatorio = dossie["content"]["report"]
    assert "## Matriz comparativa" in relatorio
    assert "ALFAMARK TESTE" in relatorio and "BETAMARK TESTE" in relatorio
    assert "Depósito anterior: **OPONENTE**" in relatorio
    assert "insumo" in relatorio and "não foram avaliados aqui" in relatorio


def test_dossie_separa_o_cadastro_da_oponente(service, caso):
    _ligar_clientes(service)
    service.run_public_research(caso, actor="teste",
                               opponent_cnpj=CNPJ_FICTICIO)
    dossie = service.get_evidence_dossier(caso)
    cadastro = dossie["content"]["opponent_registry"]
    assert cadastro[0]["fields"]["razao_social"] == (
        "BETA FICTICIA COMERCIO LTDA")
    assert cadastro[0]["raw_sha256"]


def test_dossie_sem_pesquisa_diz_o_que_falta_rodar(service, caso):
    """Seção vazia sem explicação faz o Fable supor que não há o que
    comparar, em vez de rodar a coleta."""
    dossie = service.get_evidence_dossier(caso)
    assert "rode `research_start`" in dossie["content"]["report"]
    assert dossie["content"]["opponent_registry"] == []


def test_dado_nao_coletado_aparece_como_ausencia_no_relatorio(service, caso):
    _ligar_clientes(service)
    service.run_public_research(
        caso, actor="teste", client_mark={"sinal": "ALFAMARK TESTE"},
        opponent_mark={"sinal": "BETAMARK TESTE"})
    relatorio = service.get_evidence_dossier(caso)["content"]["report"]
    assert "**não coletado**" in relatorio
    assert "nunca divergência" in relatorio


def test_nota_da_imagem_nao_afirma_a_apresentacao_do_sinal(service, caso):
    """A redação anterior citava "marca nominativa" ao explicar a ausência,
    e o Fable leu como se o runtime tivesse apurado isso — e reportou a
    apresentação como confirmada. O runtime não tem como saber: não
    informar URL não diz nada sobre a forma de apresentação."""
    _ligar_clientes(service)
    resultado = service.run_public_research(
        caso, actor="teste", client_mark={"sinal": "ALFAMARK TESTE"},
        opponent_mark={"sinal": "BETAMARK TESTE"})
    nota = [n for n in resultado["notes"] if "imagem" in n][0]
    assert "nominativa" not in nota.lower()
    assert "Confirme a apresentação" in nota
