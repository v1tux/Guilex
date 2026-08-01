"""Sessão de navegador no APOL — login com usuário e senha.

Guilherme autorizou a automação do APOL em 01/08/2026, alterando a regra 4
do projeto (antes: `APOL_CLOUD_BROWSER` permanentemente desativado). O que
**não** mudou, e não muda:

* CAPTCHA e 2FA continuam sem contorno. Se aparecerem, a sessão para em
  `BLOCKED_CAPTCHA_OR_2FA` e o caso volta ao upload assistido.
* As credenciais vêm do cofre do provedor cloud (`APOL_USERNAME`,
  `APOL_PASSWORD`) e nunca entram em Git, log, chat, screenshot ou artefato.
* Nenhum ato jurídico externo: a sessão **lê**. Peticionar, assinar e
  protocolar seguem sendo exclusivamente humanos.

Sobre os seletores: este runtime foi construído sem acesso de rede ao
APOL — a política do ambiente de desenvolvimento recusa toda conexão
externa. Por isso **nenhum seletor é inventado aqui**: eles vivem em
`config/apol_selectors.json`, começam vazios e são preenchidos a partir do
que `describe_login_page()` relatar na primeira execução real. Seletor
faltando produz erro explícito, nunca um chute silencioso.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Protocol

from ...domain.errors import BlockedCaptchaOr2FA, FableError

# Marcas de desafio interativo. Presença de qualquer uma interrompe a
# sessão: o runtime não resolve, não terceiriza e não tenta adivinhar.
CAPTCHA_MARKERS = ("recaptcha", "g-recaptcha", "hcaptcha", "captcha",
                   "turnstile")
TWO_FA_MARKERS = ("código de verificação", "codigo de verificacao",
                  "autenticação em duas etapas", "token de acesso",
                  "verification code")

SELECTOR_FILE = "config/apol_selectors.json"

# Campos que nunca podem ser lidos, registrados ou fotografados.
SECRET_FIELD_TYPES = ("password",)


class ApolSessionError(FableError):
    """Falha de sessão que não é desafio interativo."""


@dataclass(frozen=True)
class ApolCredentials:
    """Usuário e senha do APOL, vindos do cofre do provedor cloud."""

    username: str
    password: str = field(repr=False)

    @classmethod
    def from_env(cls, env: Optional[dict] = None) -> "ApolCredentials":
        origem = os.environ if env is None else env
        usuario = (origem.get("APOL_USERNAME") or "").strip()
        senha = origem.get("APOL_PASSWORD") or ""
        if not usuario or not senha:
            faltando = [n for n, v in (("APOL_USERNAME", usuario),
                                       ("APOL_PASSWORD", senha)) if not v]
            raise ApolSessionError(
                "Credenciais do APOL não configuradas no cofre do provedor "
                f"cloud: {faltando}. Elas nunca devem ser pedidas no chat "
                "nem gravadas no repositório.",
                missing=faltando)
        return cls(username=usuario, password=senha)

    def __str__(self) -> str:  # evita vazamento em f-string/log
        return f"ApolCredentials(username={self.username!r}, password=***)"


class PageDriver(Protocol):
    """Subconjunto do Playwright de que a sessão precisa.

    Existe para que os testes rodem sem navegador e para que a troca de
    biblioteca não force reescrever a lógica de login.
    """

    def goto(self, url: str) -> None: ...
    def content(self) -> str: ...
    def fill(self, selector: str, value: str) -> None: ...
    def click(self, selector: str) -> None: ...
    def query_all(self, selector: str) -> list[dict]: ...
    def screenshot(self, path: str) -> None: ...


def load_selectors(repo_root: str | Path,
                   arquivo: str = SELECTOR_FILE) -> dict:
    caminho = Path(repo_root) / arquivo
    if not caminho.exists():
        raise ApolSessionError(
            f"Mapa de seletores ausente: {caminho}. Ele é preenchido a "
            "partir do relatório de describe_login_page() na primeira "
            "execução real.", arquivo=str(caminho))
    return json.loads(caminho.read_text("utf-8"))


def detect_challenge(html: str) -> Optional[str]:
    """Devolve o tipo de desafio interativo encontrado, ou ``None``."""
    texto = html.lower()
    if any(marca in texto for marca in CAPTCHA_MARKERS):
        return "CAPTCHA"
    if any(marca in texto for marca in TWO_FA_MARKERS):
        return "2FA"
    return None


class ApolBrowserSession:
    """Login e leitura no APOL. Não peticiona, não assina, não protocola."""

    def __init__(self, driver: PageDriver, selectors: dict,
                 credentials: ApolCredentials) -> None:
        self.driver = driver
        self.selectors = selectors
        self.credentials = credentials

    # -- diagnóstico ---------------------------------------------------------

    def describe_login_page(self) -> dict:
        """Fotografia da estrutura da página de login, sem valor algum.

        É o que substitui o chute: a primeira execução real relata os
        campos existentes e o mapa de seletores é preenchido a partir daí.
        Campos de senha aparecem pelo nome, nunca pelo conteúdo.
        """
        url = self._url("login")
        self.driver.goto(url)
        campos = []
        for elemento in self.driver.query_all("input, select, button"):
            tipo = (elemento.get("type") or "").lower()
            campos.append({
                "tag": elemento.get("tag"),
                "type": tipo,
                "name": elemento.get("name"),
                "id": elemento.get("id"),
                "label": elemento.get("label"),
                # valor jamais é copiado; para senha nem se cogita
                "is_secret": tipo in SECRET_FIELD_TYPES,
            })
        return {"url": url, "fields": campos,
                "challenge": detect_challenge(self.driver.content())}

    # -- login ---------------------------------------------------------------

    def login(self) -> dict:
        """Autentica com usuário e senha; para em qualquer desafio."""
        self.driver.goto(self._url("login"))
        desafio = detect_challenge(self.driver.content())
        if desafio:
            raise BlockedCaptchaOr2FA(
                f"{desafio} detectado na página de login do APOL. O runtime "
                "não contorna desafio interativo. Colete os materiais pelo "
                "modo assistido (APOL_ASSISTED_UPLOAD) nesta rodada.",
                challenge=desafio, stage="login")

        self.driver.fill(self._selector("username_field"),
                         self.credentials.username)
        self.driver.fill(self._selector("password_field"),
                         self.credentials.password)
        self.driver.click(self._selector("submit_button"))

        html = self.driver.content()
        desafio = detect_challenge(html)
        if desafio:
            raise BlockedCaptchaOr2FA(
                f"{desafio} apresentado após o envio das credenciais. "
                "Nenhuma tentativa de contorno foi feita.",
                challenge=desafio, stage="pos_login")
        if not self._logged_in(html):
            raise ApolSessionError(
                "O APOL não confirmou a autenticação. Confira "
                "APOL_USERNAME/APOL_PASSWORD no cofre do provedor cloud; "
                "a senha não é lida nem exibida por este runtime.",
                stage="pos_login")
        return {"authenticated": True}

    def _logged_in(self, html: str) -> bool:
        marca = self.selectors.get("logged_in_marker")
        if not marca:
            raise ApolSessionError(
                "Falta 'logged_in_marker' em config/apol_selectors.json — "
                "sem ele não há como afirmar que o login funcionou, e "
                "supor que funcionou é pior do que falhar.")
        return marca.lower() in html.lower()

    # -- infraestrutura ------------------------------------------------------

    def _url(self, chave: str) -> str:
        url = (self.selectors.get("urls") or {}).get(chave)
        if not url:
            raise ApolSessionError(
                f"URL '{chave}' não mapeada em {SELECTOR_FILE}. Nenhum "
                "endereço do APOL é presumido por este runtime.",
                chave=chave)
        return url

    def _selector(self, chave: str) -> str:
        seletor = (self.selectors.get("selectors") or {}).get(chave)
        if not seletor:
            raise ApolSessionError(
                f"Seletor '{chave}' não mapeado em {SELECTOR_FILE}. Rode o "
                "diagnóstico (describe_login_page) na primeira execução "
                "real e preencha o mapa com o que ele relatar.",
                chave=chave)
        return seletor
