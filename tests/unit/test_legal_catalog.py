"""Catálogo de referências jurídicas legível pelo Fable.

O primeiro ensaio completo saiu sem nenhuma fundamentação legal: o Fable
relatou "nenhuma entrada VERIFICADA disponível nesta sessão". O catálogo
existia desde o começo — faltava ferramenta para lê-lo. Ele preferiu
redigir sem citação a inventar uma, que é o comportamento certo, mas o
resultado é uma peça fraca por lacuna de arquitetura.
"""

from pathlib import Path

import pytest

from fable_eixo.evidence.legal_catalog import (
    LegalCatalogError,
    load_catalog,
)
from fable_eixo.remote_mcp.tools import FableTools

RAIZ = Path(__file__).resolve().parents[2]


def test_le_as_fontes_liberadas_do_catalogo():
    catalogo = load_catalog(RAIZ)
    ids = [s.source_id for s in catalogo.verified]
    assert ids == ["LEG-001", "LEG-002", "LEG-003", "LEG-004"]
    lpi = catalogo.verified[0]
    assert "9.279" in lpi.title
    assert lpi.url.startswith("https://www.planalto.gov.br")
    assert lpi.checked_at == "03/08/2026"  # revalidada por Guilherme
    assert lpi.citable is True


def test_itens_em_quarentena_vem_marcados_como_nao_citaveis():
    catalogo = load_catalog(RAIZ)
    assert len(catalogo.blocked) == 11
    assert all(s.citable is False for s in catalogo.blocked)


def test_transcricao_bloqueada_continua_bloqueada():
    """A transcrição atribuída a Denis Borges Barbosa está em quarentena por
    corrupção aparente do texto legado. Ela pode aparecer na lista — para
    Guilherme saber que está pendente —, nunca como citável."""
    catalogo = load_catalog(RAIZ)
    barbosa = [s for s in catalogo.blocked if "Barbosa" in s.reference]
    assert len(barbosa) == 1
    assert barbosa[0].citable is False
    assert "bloqueada" in barbosa[0].reason.lower()


def test_nenhum_bloqueado_vaza_para_a_lista_de_citaveis():
    catalogo = load_catalog(RAIZ)
    citaveis = {s.source_id for s in catalogo.verified}
    bloqueados = {s.source_id for s in catalogo.blocked}
    assert citaveis & bloqueados == set()
    assert all(s.source_id.startswith("LEG-") for s in catalogo.verified)


def test_saida_avisa_que_a_verificacao_e_fotografia_temporal():
    """"Conferido em julho" não é "conferido hoje"."""
    dados = load_catalog(RAIZ).to_dict()
    assert "Revalidar na fonte" in dados["revalidation_warning"]
    assert all(s["checked_at"] for s in dados["verified"])


def test_catalogo_ausente_explica_por_que_isso_importa(tmp_path):
    with pytest.raises(LegalCatalogError) as erro:
        load_catalog(tmp_path)
    assert "citação inventada" in str(erro.value)


def test_catalogo_sem_fonte_verificada_falha(tmp_path):
    """Tabela em formato inesperado não pode virar "não há fonte alguma"
    silenciosamente — isso faria toda peça sair sem fundamentação."""
    destino = tmp_path / "docs"
    destino.mkdir()
    (destino / "LEGAL_REFERENCE_CATALOG.md").write_text(
        "# Catálogo\n\n## Fontes VERIFICADA\n\ntexto sem tabela\n", "utf-8")
    with pytest.raises(LegalCatalogError) as erro:
        load_catalog(tmp_path)
    assert "formato da tabela" in str(erro.value)


# -- pelo MCP ------------------------------------------------------------------

def test_fable_carrega_o_catalogo_pela_ferramenta(service, owner_ctx):
    resposta = FableTools(service).legal_sources_list(owner_ctx)
    assert resposta["ok"] is True
    assert resposta["verified_count"] == 4
    assert resposta["blocked_count"] == 11
    assert "nunca para serem citados" in resposta["rule"]
    assert any("158" in s["title"] for s in resposta["verified"])
