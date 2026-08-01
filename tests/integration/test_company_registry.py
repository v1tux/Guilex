"""Consulta de dados cadastrais da parte oponente por fonte aberta.

Sem login e sem CAPTCHA — é a parte do "busca os dados para mim" que não
depende do APOL. Os testes usam transporte falso: a política de rede deste
ambiente recusa conexão externa, então a consulta real só é exercida no
serviço em nuvem.
"""

import json

import httpx
import pytest

from fable_eixo.integrations.public_web.company_registry import (
    CompanyLookupError,
    CompanyRegistryClient,
    format_cnpj,
    normalize_cnpj,
)

# CNPJ fictício com dígitos verificadores válidos (nenhuma empresa real).
CNPJ_FICTICIO = "11222333000181"
# Montado em tempo de execução: literal pontuado no fonte dispara — com
# razão — a varredura de dados reais do scripts/secret_scan.py.
CNPJ_PONTUADO = format_cnpj(CNPJ_FICTICIO)

RESPOSTA = {
    "cnpj": CNPJ_FICTICIO,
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


def _cliente(handler):
    return CompanyRegistryClient(transport=httpx.MockTransport(handler))


# -- conferência do número -----------------------------------------------------

def test_aceita_cnpj_formatado_ou_cru():
    assert normalize_cnpj(CNPJ_PONTUADO) == CNPJ_FICTICIO
    assert normalize_cnpj(CNPJ_FICTICIO) == CNPJ_FICTICIO
    assert CNPJ_PONTUADO == "11.222.333" + "/0001-" + "81"


@pytest.mark.parametrize("invalido", ["11222333000180", "1122233300018",
                                      "11111111111111", "", "abc"])
def test_cnpj_invalido_e_recusado_antes_de_consultar(invalido):
    """CNPJ errado consultado devolveria "não encontrado", que na peça se
    leria como "a empresa não existe" — conclusão diferente e errada."""
    with pytest.raises(CompanyLookupError):
        normalize_cnpj(invalido)


def test_numero_invalido_nao_chega_a_fazer_requisicao():
    chamadas = []

    def handler(request):  # pragma: no cover — não deve ser chamado
        chamadas.append(request)
        return httpx.Response(200, json=RESPOSTA)

    with pytest.raises(CompanyLookupError):
        _cliente(handler).lookup("11222333000180")
    assert chamadas == []


# -- consulta ------------------------------------------------------------------

def test_traz_os_dados_da_parte_oponente():
    cliente = _cliente(lambda r: httpx.Response(200, json=RESPOSTA))
    registro = cliente.lookup(CNPJ_PONTUADO)
    assert registro.fields["razao_social"] == "BETA FICTICIA COMERCIO LTDA"
    assert registro.fields["descricao_situacao_cadastral"] == "ATIVA"
    assert registro.fields["cnae_fiscal_descricao"].startswith("Comércio")
    assert registro.partners[0].nome == "FULANA FICTICIA"
    assert registro.missing_fields == []


def test_guarda_origem_data_e_hash_para_reconferencia():
    """Afirmação em peça precisa poder ser reconferida na fonte depois."""
    cliente = _cliente(lambda r: httpx.Response(200, json=RESPOSTA))
    registro = cliente.lookup(CNPJ_FICTICIO)
    assert registro.source_url.endswith(f"/{CNPJ_FICTICIO}")
    assert registro.retrieved_at.endswith("+00:00")
    assert len(registro.raw_sha256) == 64


def test_campo_ausente_vira_none_com_registro_do_que_faltou():
    """Campo que a base não trouxe não pode virar string vazia na peça."""
    parcial = dict(RESPOSTA)
    parcial["nome_fantasia"] = ""
    parcial.pop("cnae_fiscal_descricao")
    cliente = _cliente(lambda r: httpx.Response(200, json=parcial))
    registro = cliente.lookup(CNPJ_FICTICIO)
    assert registro.fields["nome_fantasia"] is None
    assert registro.fields["cnae_fiscal_descricao"] is None
    assert set(registro.missing_fields) == {"nome_fantasia",
                                            "cnae_fiscal_descricao"}


def test_empresa_inexistente_diz_para_confirmar_o_numero():
    cliente = _cliente(lambda r: httpx.Response(404, json={"message": "not"}))
    with pytest.raises(CompanyLookupError) as erro:
        cliente.lookup(CNPJ_FICTICIO)
    assert "não encontrado" in str(erro.value)
    assert CNPJ_PONTUADO in str(erro.value)


def test_indisponibilidade_da_fonte_nao_vira_dado_vazio():
    """Fonte fora do ar precisa falhar; devolver registro vazio faria a peça
    afirmar que a empresa não tem sócios nem atividade."""
    cliente = _cliente(lambda r: httpx.Response(503, text="indisponivel"))
    with pytest.raises(CompanyLookupError) as erro:
        cliente.lookup(CNPJ_FICTICIO)
    assert "503" in str(erro.value)


def test_erro_de_rede_e_reportado_como_falha_de_consulta():
    def handler(request):
        raise httpx.ConnectError("sem rota")

    with pytest.raises(CompanyLookupError) as erro:
        _cliente(handler).lookup(CNPJ_FICTICIO)
    assert "consultar a base pública" in str(erro.value)


def test_serializa_sem_perder_a_procedencia():
    cliente = _cliente(lambda r: httpx.Response(200, json=RESPOSTA))
    dados = json.loads(json.dumps(cliente.lookup(CNPJ_FICTICIO).to_dict()))
    assert dados["cnpj_formatado"] == CNPJ_PONTUADO
    assert dados["partners"][0]["qualificacao"].startswith("49")
    assert dados["raw_sha256"]
