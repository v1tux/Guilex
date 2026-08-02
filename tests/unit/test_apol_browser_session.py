"""Sessão de navegador no APOL (login com usuário e senha).

Guilherme autorizou a automação em 01/08/2026. O que estes testes guardam
é o que **não** foi autorizado junto: contornar CAPTCHA/2FA, presumir
seletor, vazar senha ou dar login por certo sem confirmação.
"""

import json

import pytest

from fable_eixo.domain.errors import BlockedCaptchaOr2FA
from fable_eixo.integrations.apol.browser_session import (
    ApolBrowserSession,
    ApolCredentials,
    ApolSessionError,
    detect_challenge,
    load_selectors,
)

MAPA_COMPLETO = {
    "urls": {"login": "https://apol.exemplo.ficticio/login"},
    "selectors": {"username_field": "#usuario",
                  "password_field": "#senha",
                  "submit_button": "#entrar"},
    "logged_in_marker": "Meus processos",
}


class FakePage:
    """Navegador de mentira: guarda o que foi preenchido e clicado."""

    def __init__(self, paginas: list[str], campos=None) -> None:
        self._paginas = list(paginas)
        self._atual = self._paginas.pop(0)
        self.preenchidos: dict[str, str] = {}
        self.cliques: list[str] = []
        self.visitou: list[str] = []
        self._campos = campos or []

    def goto(self, url: str) -> None:
        self.visitou.append(url)

    def content(self) -> str:
        return self._atual

    def fill(self, selector: str, value: str) -> None:
        self.preenchidos[selector] = value

    def click(self, selector: str) -> None:
        self.cliques.append(selector)
        if self._paginas:
            self._atual = self._paginas.pop(0)

    def query_all(self, selector: str) -> list[dict]:
        return self._campos

    def screenshot(self, path: str) -> None:
        pass


@pytest.fixture()
def credenciais():
    return ApolCredentials.from_env({"APOL_USERNAME": "usuario-ficticio",
                                     "APOL_PASSWORD": "senha-ficticia"})


# -- credenciais ---------------------------------------------------------------

def test_credencial_ausente_aponta_o_que_falta():
    with pytest.raises(ApolSessionError) as erro:
        ApolCredentials.from_env({"APOL_USERNAME": "so-o-usuario"})
    assert "APOL_PASSWORD" in str(erro.value)


def test_senha_nao_aparece_ao_imprimir_a_credencial(credenciais):
    """Credencial impressa em log ou f-string não pode vazar a senha."""
    assert "senha-ficticia" not in repr(credenciais)
    assert "senha-ficticia" not in str(credenciais)
    assert "usuario-ficticio" in str(credenciais)


# -- desafios interativos ------------------------------------------------------

@pytest.mark.parametrize("html,esperado", [
    ('<div class="g-recaptcha"></div>', "CAPTCHA"),
    ("<p>Informe o código de verificação enviado</p>", "2FA"),
    ("<h1>Meus processos</h1>", None),
])
def test_reconhece_desafio_interativo(html, esperado):
    assert detect_challenge(html) == esperado


def test_captcha_no_login_bloqueia_sem_tentar_contornar(credenciais):
    page = FakePage(['<div id="captcha"></div>'])
    sessao = ApolBrowserSession(page, MAPA_COMPLETO, credenciais)
    with pytest.raises(BlockedCaptchaOr2FA) as erro:
        sessao.login()
    assert "APOL_ASSISTED_UPLOAD" in str(erro.value)
    # nada foi preenchido: a senha nem chegou a ser digitada
    assert page.preenchidos == {}


def test_desafio_depois_do_envio_tambem_bloqueia(credenciais):
    page = FakePage(["<form>login</form>",
                     "<p>Autenticação em duas etapas</p>"])
    sessao = ApolBrowserSession(page, MAPA_COMPLETO, credenciais)
    with pytest.raises(BlockedCaptchaOr2FA) as erro:
        sessao.login()
    assert erro.value.to_dict()["details"]["stage"] == "pos_login"


# -- login ---------------------------------------------------------------------

def test_login_bem_sucedido_preenche_e_confirma(credenciais):
    page = FakePage(["<form>login</form>", "<h1>Meus processos</h1>"])
    sessao = ApolBrowserSession(page, MAPA_COMPLETO, credenciais)
    assert sessao.login() == {"authenticated": True}
    assert page.preenchidos["#usuario"] == "usuario-ficticio"
    assert page.cliques == ["#entrar"]


def test_login_sem_confirmacao_falha_em_vez_de_supor(credenciais):
    """Página que não traz a marca de autenticado pode ser erro de senha ou
    sessão expirada; seguir adiante criaria caso a partir de nada."""
    page = FakePage(["<form>login</form>", "<p>Usuário ou senha inválidos</p>"])
    sessao = ApolBrowserSession(page, MAPA_COMPLETO, credenciais)
    with pytest.raises(ApolSessionError) as erro:
        sessao.login()
    assert "não confirmou a autenticação" in str(erro.value)
    assert "senha-ficticia" not in str(erro.value)


# -- ausência de mapa ----------------------------------------------------------

def test_seletor_nao_mapeado_falha_explicito(credenciais):
    mapa = {"urls": MAPA_COMPLETO["urls"], "selectors": {},
            "logged_in_marker": "Meus processos"}
    page = FakePage(["<form>login</form>"])
    with pytest.raises(ApolSessionError) as erro:
        ApolBrowserSession(page, mapa, credenciais).login()
    assert "username_field" in str(erro.value)


def test_url_nao_mapeada_falha_explicito(credenciais):
    mapa = dict(MAPA_COMPLETO, urls={})
    page = FakePage(["<form>login</form>"])
    with pytest.raises(ApolSessionError) as erro:
        ApolBrowserSession(page, mapa, credenciais).login()
    assert "login" in str(erro.value)


def test_sem_marca_de_autenticado_recusa_dar_login_por_certo(credenciais):
    mapa = dict(MAPA_COMPLETO)
    mapa.pop("logged_in_marker")
    page = FakePage(["<form>login</form>", "<h1>qualquer coisa</h1>"])
    with pytest.raises(ApolSessionError) as erro:
        ApolBrowserSession(page, mapa, credenciais).login()
    assert "logged_in_marker" in str(erro.value)


# -- diagnóstico ---------------------------------------------------------------

def test_diagnostico_relata_estrutura_sem_valores(credenciais):
    """É o que substitui o chute de seletor: a primeira execução real
    relata os campos existentes, e nenhum valor sai junto."""
    campos = [
        {"tag": "input", "type": "text", "name": "usuario", "id": "usuario",
         "label": "Usuário", "value": "nao-deve-vazar"},
        {"tag": "input", "type": "password", "name": "senha", "id": "senha",
         "label": "Senha", "value": "nao-deve-vazar"},
    ]
    page = FakePage(["<form>login</form>"], campos=campos)
    relatorio = ApolBrowserSession(page, MAPA_COMPLETO,
                                   credenciais).describe_login_page()
    assert relatorio["challenge"] is None
    assert [c["name"] for c in relatorio["fields"]] == ["usuario", "senha"]
    assert [c["is_secret"] for c in relatorio["fields"]] == [False, True]
    assert "nao-deve-vazar" not in json.dumps(relatorio)


# -- mapa versionado -----------------------------------------------------------

def test_mapa_do_repositorio_comeca_vazio_e_sem_segredo(tmp_path):
    """O mapa versionado não pode conter endereço presumido nem credencial."""
    from pathlib import Path
    raiz = Path(__file__).resolve().parents[2]
    mapa = load_selectors(raiz)
    assert mapa["status"] == "NAO_MAPEADO"
    assert mapa["urls"]["login"] is None
    assert mapa["confirmation"]["checked_against_real_page"] is False


def test_mapa_ausente_explica_como_preencher(tmp_path):
    with pytest.raises(ApolSessionError) as erro:
        load_selectors(tmp_path)
    assert "describe_login_page" in str(erro.value)
