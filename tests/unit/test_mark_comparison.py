"""Matriz comparativa entre o sinal da cliente e o da oponente.

O que estes testes guardam é a fronteira: a matriz põe os dados lado a
lado e calcula o que é aritmética; ela não conclui colidência nem risco de
confusão. Número de similaridade calculado aqui viraria, na peça, uma
conclusão com cara de prova.
"""

from fable_eixo.evidence.mark_comparison import (
    build_comparison,
    common_prefix,
    common_suffix,
    normalize_sign,
)

CLIENTE = {
    "sinal": "ALFAMARK TESTE",
    "apresentacao": "Mista",
    "classe_nice": "35",
    "especificacao": "Serviços de intermediação comercial",
    "titular": "Alfa Fictícia Ltda",
    "data_deposito": "2024-05-10",
    "situacao": "Em exame",
}

OPONENTE = {
    "sinal": "BETAMARK TESTE",
    "apresentacao": "Nominativa",
    "classe_nice": "35",
    "especificacao": "Comércio varejista de papelaria",
    "titular": "Beta Fictícia Ltda",
    "data_deposito": "2019-03-11",
    "situacao": "Registro concedido",
}


# -- normalização --------------------------------------------------------------

def test_normaliza_para_comparar_texto():
    assert normalize_sign("Café  Açaí") == "CAFE ACAI"
    assert normalize_sign(None) is None


def test_prefixo_e_sufixo_comuns():
    # "AMARK", não "MARK": os dois têm o A antes. O módulo relata o trecho
    # que de fato coincide, não o que se supõe coincidir.
    assert common_suffix("ALFAMARK", "BETAMARK") == "AMARK"
    assert common_prefix("MARCASUL", "MARCANORTE") == "MARCA"
    assert common_prefix("ALFA", "BETA") == ""


def test_sufixo_comum_ignora_acento_e_caixa():
    assert common_suffix("Alfamárk", "betamark") == "AMARK"


# -- matriz --------------------------------------------------------------------

def test_poe_os_dois_sinais_lado_a_lado():
    matriz = build_comparison(CLIENTE, OPONENTE, ["EVD-001", "EVD-002"])
    por_campo = {linha["field_id"]: linha for linha in matriz["rows"]}
    assert por_campo["classe_nice"]["match"] is True
    assert por_campo["sinal"]["match"] is False
    assert por_campo["sinal"]["client_value"] == "ALFAMARK TESTE"
    assert por_campo["sinal"]["opponent_value"] == "BETAMARK TESTE"
    assert por_campo["classe_nice"]["evidence_refs"] == ["EVD-001",
                                                          "EVD-002"]


def test_relata_o_trecho_de_texto_em_comum():
    matriz = build_comparison(CLIENTE, OPONENTE)
    assert matriz["textual_overlap"]["common_suffix"] == "AMARK TESTE"
    assert matriz["textual_overlap"]["common_prefix"] == ""


def test_anterioridade_e_data_comparada_com_data():
    matriz = build_comparison(CLIENTE, OPONENTE)
    assert matriz["anteriority"]["earlier"] == "OPONENTE"
    assert matriz["anteriority"]["days_apart"] > 1800


def test_anterioridade_aceita_data_em_formato_brasileiro():
    matriz = build_comparison(dict(CLIENTE, data_deposito="10/05/2024"),
                              dict(OPONENTE, data_deposito="11/03/2019"))
    assert matriz["anteriority"]["earlier"] == "OPONENTE"


def test_mesma_data_de_deposito_e_dita_explicitamente():
    matriz = build_comparison(dict(CLIENTE, data_deposito="2024-05-10"),
                              dict(OPONENTE, data_deposito="2024-05-10"))
    assert matriz["anteriority"]["earlier"] == "MESMA_DATA"
    assert matriz["anteriority"]["days_apart"] == 0


# -- ausências -----------------------------------------------------------------

def test_dado_ausente_vira_none_e_nunca_divergencia():
    """"Não sei" e "são diferentes" são coisas distintas: tratar ausência
    como divergência inverteria o argumento da peça."""
    matriz = build_comparison(dict(CLIENTE, classe_nice=None), OPONENTE)
    por_campo = {linha["field_id"]: linha for linha in matriz["rows"]}
    assert por_campo["classe_nice"]["match"] is None
    assert "supor" in por_campo["classe_nice"]["note"]
    assert "classe_nice" in matriz["missing_fields"]


def test_campo_que_nao_veio_na_coleta_e_tratado_como_ausente():
    matriz = build_comparison({"sinal": "ALFAMARK TESTE"},
                              {"sinal": "BETAMARK TESTE"})
    assert set(matriz["missing_fields"]) == {
        "apresentacao", "classe_nice", "especificacao", "titular",
        "data_deposito", "situacao"}


def test_sem_data_dos_dois_lados_nao_ha_anterioridade():
    matriz = build_comparison(dict(CLIENTE, data_deposito=None), OPONENTE)
    assert matriz["anteriority"]["earlier"] is None
    assert "supor" in matriz["anteriority"]["reason"]


def test_sem_sinal_nao_ha_trecho_em_comum_inventado():
    matriz = build_comparison(dict(CLIENTE, sinal=None), OPONENTE)
    assert matriz["textual_overlap"]["common_suffix"] is None
    assert matriz["textual_overlap"]["note"]


# -- fronteira do juízo jurídico -----------------------------------------------

def test_matriz_nao_conclui_colidencia():
    """A matriz é insumo do Fable, não parecer. Se algum dia alguém
    adicionar aqui um escore de similaridade, este teste cai — e é para
    cair."""
    matriz = build_comparison(CLIENTE, OPONENTE)
    assert matriz["requires_legal_assessment"] is True
    assert "colidencia" in matriz["not_assessed_here"]
    serializado = str(matriz).lower()
    for proibido in ("risco de confus", "colid", "similaridade",
                     "score", "probabilidade"):
        assert proibido not in serializado.replace("colidencia", "")
