"""OAuth 2.1 do Remote MCP — exigido pelo conector do Claude Web.

O conector personalizado do Claude não aceita token estático: ele descobre
o servidor de autorização, registra-se dinamicamente (RFC 7591) e executa o
fluxo de authorization code com PKCE. O SDK do MCP expõe os endpoints; este
módulo implementa o provedor.

Decisões de segurança do piloto:
- **um único usuário**: a tela de consentimento pede o token de acesso do
  serviço (o mesmo ``FABLE_MCP_AUTH_TOKEN``, que só Guilherme possui). Ele
  funciona como senha de uso único do fluxo — nunca é gravado no navegador
  nem devolvido ao cliente;
- **estado persistido**: clientes, códigos e tokens vivem no store (Supabase
  em produção). Sem isso, a hibernação do provedor cloud quebraria o
  conector já configurado;
- **códigos de vida curta** e uso único; tokens de acesso expiram e podem
  ser renovados por refresh token;
- comparação de segredos em tempo constante.
"""

from __future__ import annotations

import hmac
import secrets
import time
from typing import Any, Optional
from urllib.parse import urlencode

from mcp.server.auth.provider import (
    AccessToken,
    AuthorizationCode,
    AuthorizationParams,
    OAuthAuthorizationServerProvider,
    RefreshToken,
)
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken

MCP_SCOPE = "fable:manis"
AUTH_CODE_TTL_SECONDS = 300          # 5 min
ACCESS_TOKEN_TTL_SECONDS = 3600      # 1 h
REFRESH_TOKEN_TTL_SECONDS = 60 * 60 * 24 * 30  # 30 dias
PENDING_TTL_SECONDS = 600            # 10 min para concluir o consentimento


def _now() -> int:
    return int(time.time())


class FableOAuthProvider(OAuthAuthorizationServerProvider):
    """Provedor OAuth de usuário único, com estado no store."""

    def __init__(self, store: Any, static_token: str, owner_email: str,
                 public_url: str) -> None:
        self.store = store
        self._static_token = static_token
        self.owner_email = owner_email
        self.public_url = public_url.rstrip("/")

    # -- clientes (registro dinâmico) -------------------------------------------

    async def get_client(self, client_id: str
                         ) -> Optional[OAuthClientInformationFull]:
        record = self.store.oauth_get("client", client_id)
        return OAuthClientInformationFull.model_validate(record) \
            if record else None

    async def register_client(self,
                              client_info: OAuthClientInformationFull) -> None:
        self.store.oauth_put("client", client_info.client_id,
                             client_info.model_dump(mode="json"))

    # -- autorização --------------------------------------------------------------

    async def authorize(self, client: OAuthClientInformationFull,
                        params: AuthorizationParams) -> str:
        """Guarda o pedido e manda o navegador para a tela de consentimento
        — nenhum código é emitido antes da autenticação humana."""
        request_id = secrets.token_urlsafe(24)
        self.store.oauth_put("pending", request_id, {
            "client_id": client.client_id,
            "redirect_uri": str(params.redirect_uri),
            "redirect_uri_provided_explicitly":
                params.redirect_uri_provided_explicitly,
            "code_challenge": params.code_challenge,
            "state": params.state,
            "scopes": params.scopes or [MCP_SCOPE],
            "resource": params.resource,
            "expires_at": _now() + PENDING_TTL_SECONDS,
        })
        return f"{self.public_url}/consent?{urlencode({'req': request_id})}"

    def complete_consent(self, request_id: str,
                         presented_token: str) -> tuple[bool, str]:
        """Chamado pela tela de consentimento. Retorna (ok, destino):
        em caso de sucesso, a URL de redirecionamento com o código."""
        pending = self.store.oauth_get("pending", request_id)
        if pending is None:
            return False, "Pedido de autorização não encontrado ou já usado."
        if pending["expires_at"] < _now():
            self.store.oauth_delete("pending", request_id)
            return False, "Pedido de autorização expirado. Tente novamente."
        if not self._token_matches(presented_token):
            return False, "Token inválido."

        self.store.oauth_delete("pending", request_id)  # uso único
        code = secrets.token_urlsafe(32)
        self.store.oauth_put("code", code, {
            "code": code,
            "client_id": pending["client_id"],
            "redirect_uri": pending["redirect_uri"],
            "redirect_uri_provided_explicitly":
                pending["redirect_uri_provided_explicitly"],
            "code_challenge": pending["code_challenge"],
            "scopes": pending["scopes"],
            "resource": pending.get("resource"),
            "expires_at": _now() + AUTH_CODE_TTL_SECONDS,
        })
        query = {"code": code}
        if pending.get("state"):
            query["state"] = pending["state"]
        separator = "&" if "?" in pending["redirect_uri"] else "?"
        return True, f"{pending['redirect_uri']}{separator}{urlencode(query)}"

    def _token_matches(self, presented: str) -> bool:
        return bool(presented) and hmac.compare_digest(
            presented.strip(), self._static_token)

    # -- códigos ---------------------------------------------------------------------

    async def load_authorization_code(
            self, client: OAuthClientInformationFull,
            authorization_code: str) -> Optional[AuthorizationCode]:
        record = self.store.oauth_get("code", authorization_code)
        if record is None or record["client_id"] != client.client_id:
            return None
        if record["expires_at"] < _now():
            self.store.oauth_delete("code", authorization_code)
            return None
        return AuthorizationCode(
            code=record["code"],
            scopes=record["scopes"],
            expires_at=record["expires_at"],
            client_id=record["client_id"],
            code_challenge=record["code_challenge"],
            redirect_uri=record["redirect_uri"],
            redirect_uri_provided_explicitly=record[
                "redirect_uri_provided_explicitly"],
            resource=record.get("resource"),
            subject=self.owner_email,
        )

    async def exchange_authorization_code(
            self, client: OAuthClientInformationFull,
            authorization_code: AuthorizationCode) -> OAuthToken:
        # código é de uso único
        self.store.oauth_delete("code", authorization_code.code)
        return self._issue_tokens(client.client_id, authorization_code.scopes,
                                  authorization_code.resource)

    # -- tokens -----------------------------------------------------------------------

    def _issue_tokens(self, client_id: str, scopes: list[str],
                      resource: Optional[str] = None) -> OAuthToken:
        access = secrets.token_urlsafe(32)
        refresh = secrets.token_urlsafe(32)
        self.store.oauth_put("access", access, {
            "token": access, "client_id": client_id, "scopes": scopes,
            "expires_at": _now() + ACCESS_TOKEN_TTL_SECONDS,
            "resource": resource, "subject": self.owner_email,
        })
        self.store.oauth_put("refresh", refresh, {
            "token": refresh, "client_id": client_id, "scopes": scopes,
            "expires_at": _now() + REFRESH_TOKEN_TTL_SECONDS,
            "subject": self.owner_email,
        })
        return OAuthToken(
            access_token=access, token_type="Bearer",
            expires_in=ACCESS_TOKEN_TTL_SECONDS,
            scope=" ".join(scopes), refresh_token=refresh)

    async def load_access_token(self, token: str) -> Optional[AccessToken]:
        # o token estático continua válido para scripts e testes do próprio
        # operador; o Claude Web usa os tokens emitidos pelo fluxo OAuth
        if self._token_matches(token):
            return AccessToken(
                token=token, client_id="operador-local", scopes=[MCP_SCOPE],
                expires_at=None, subject=self.owner_email)
        record = self.store.oauth_get("access", token)
        if record is None:
            return None
        if record["expires_at"] < _now():
            self.store.oauth_delete("access", token)
            return None
        return AccessToken(
            token=record["token"], client_id=record["client_id"],
            scopes=record["scopes"], expires_at=record["expires_at"],
            resource=record.get("resource"), subject=record.get("subject"))

    async def load_refresh_token(self, client: OAuthClientInformationFull,
                                 refresh_token: str
                                 ) -> Optional[RefreshToken]:
        record = self.store.oauth_get("refresh", refresh_token)
        if record is None or record["client_id"] != client.client_id:
            return None
        if record["expires_at"] < _now():
            self.store.oauth_delete("refresh", refresh_token)
            return None
        return RefreshToken(
            token=record["token"], client_id=record["client_id"],
            scopes=record["scopes"], expires_at=record["expires_at"],
            subject=record.get("subject"))

    async def exchange_refresh_token(self, client: OAuthClientInformationFull,
                                     refresh_token: RefreshToken,
                                     scopes: list[str]) -> OAuthToken:
        self.store.oauth_delete("refresh", refresh_token.token)  # rotação
        return self._issue_tokens(client.client_id,
                                  scopes or refresh_token.scopes)

    async def revoke_token(self, token) -> None:
        value = getattr(token, "token", token)
        for kind in ("access", "refresh"):
            self.store.oauth_delete(kind, value)

    async def exchange_identity_assertion(self, client, params) -> OAuthToken:
        raise NotImplementedError(
            "Fluxo de identity assertion não habilitado neste piloto.")


CONSENT_PAGE = """<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Autorizar acesso — Fable + MANIS</title>
<style>
 body{{font-family:system-ui,sans-serif;background:#f6f6f7;margin:0;
      display:flex;min-height:100vh;align-items:center;
      justify-content:center;color:#1f2328}}
 .card{{background:#fff;padding:2rem;border-radius:12px;max-width:30rem;
        box-shadow:0 1px 3px rgba(0,0,0,.12);width:calc(100% - 2rem)}}
 h1{{font-size:1.15rem;margin:0 0 .5rem}}
 p{{font-size:.9rem;line-height:1.5;color:#57606a}}
 input{{width:100%;padding:.6rem;font-size:1rem;margin:.75rem 0;
        border:1px solid #d0d7de;border-radius:6px;box-sizing:border-box}}
 button{{width:100%;padding:.65rem;font-size:1rem;background:#1f6feb;
         color:#fff;border:0;border-radius:6px;cursor:pointer}}
 .erro{{background:#ffebe9;border:1px solid #ffc1bc;padding:.6rem;
        border-radius:6px;font-size:.85rem;margin-bottom:1rem}}
 .rodape{{font-size:.78rem;color:#57606a;margin-top:1rem}}
</style></head><body><div class="card">
<h1>Autorizar o Fable a usar a automação MANIS</h1>
{erro}
<p>Cole o token de acesso do serviço para liberar a conexão. Ele não fica
salvo no navegador e não é enviado ao Claude — serve apenas para confirmar
que é você.</p>
<form method="post" action="/consent">
  <input type="hidden" name="req" value="{req}">
  <input type="password" name="token" placeholder="Token de acesso"
         autocomplete="off" autofocus required>
  <button type="submit">Autorizar</button>
</form>
<p class="rodape">Automação assistiva: nenhuma peça é assinada ou
protocolada automaticamente.</p>
</div></body></html>"""


def render_consent_page(request_id: str, erro: Optional[str] = None) -> str:
    bloco = f'<div class="erro">{erro}</div>' if erro else ""
    return CONSENT_PAGE.format(req=request_id, erro=bloco)
