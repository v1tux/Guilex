"""Credenciais do Google Drive dedicado.

Dois modos, ambos com o segredo vivendo apenas no gerenciador de segredos
do provedor cloud (nunca no Git, no chat ou em artefatos):

1. ``ServiceAccountCredentials`` — conta de serviço (fluxo JWT bearer).
   **Preferido**: a conta de serviço só enxerga o que for explicitamente
   compartilhado com ela, então compartilhar apenas a pasta ``FABLE_EIXO``
   limita o acesso àquela pasta, mesmo com escopo amplo de API.
2. ``OAuthUserCredentials`` — refresh token de usuário. Alternativa para
   quando a conta de serviço não consegue gravar (contas pessoais podem
   recusar upload por cota da conta de serviço). Concede acesso mais amplo
   à conta, por isso é a segunda opção.
"""

from __future__ import annotations

import abc
import json
import time
from pathlib import Path
from typing import Optional

import httpx
import jwt

GOOGLE_TOKEN_URI = "https://oauth2.googleapis.com/token"
# Escopo de arquivos do Drive. Com conta de serviço, o alcance real é
# limitado ao que foi compartilhado com ela (a pasta dedicada).
DRIVE_SCOPE = "https://www.googleapis.com/auth/drive"
JWT_BEARER_GRANT = "urn:ietf:params:oauth:grant-type:jwt-bearer"
TOKEN_LIFETIME_SECONDS = 3600
RENEW_MARGIN_SECONDS = 120


class CredentialError(RuntimeError):
    """Falha de configuração ou de obtenção de token."""


def _diagnose_missing(file_path: Path) -> str:
    """Diagnóstico do caminho errado: lista os NOMES de arquivo presentes no
    diretório (nunca o conteúdo), para que o operador veja de imediato qual
    nome usar em GOOGLE_DRIVE_CREDENTIALS_REF."""
    parent = file_path.parent
    if not parent.exists():
        return (f"O diretório {parent} não existe — confirme que o Secret "
                f"File foi realmente criado e que houve novo deploy.")
    nomes = sorted(p.name for p in parent.iterdir() if p.is_file())
    if not nomes:
        return (f"O diretório {parent} está vazio — o Secret File não foi "
                f"criado ou o deploy é anterior à criação dele.")
    return f"Arquivos encontrados em {parent}: {nomes}. Use um destes nomes."


class GoogleCredentials(abc.ABC):
    """Fonte de access tokens de curta duração para a API do Drive."""

    def __init__(self, transport: Optional[httpx.BaseTransport] = None,
                 token_uri: str = GOOGLE_TOKEN_URI) -> None:
        self.token_uri = token_uri
        self._client = httpx.Client(timeout=30, transport=transport)
        self._token: Optional[str] = None
        self._expires_at: float = 0.0

    def close(self) -> None:
        self._client.close()

    def access_token(self) -> str:
        if self._token and time.time() < self._expires_at:
            return self._token
        payload = self._token_request_payload()
        response = self._client.post(self.token_uri, data=payload)
        if response.status_code >= 400:
            # o corpo do erro do Google não contém o segredo enviado
            raise CredentialError(
                f"Google recusou a autenticação ({response.status_code}): "
                f"{response.text[:200]}")
        data = response.json()
        if "access_token" not in data:
            raise CredentialError(
                "Resposta de token sem access_token — verifique a "
                "credencial configurada.")
        self._token = data["access_token"]
        expires_in = int(data.get("expires_in", TOKEN_LIFETIME_SECONDS))
        self._expires_at = time.time() + expires_in - RENEW_MARGIN_SECONDS
        return self._token

    @abc.abstractmethod
    def _token_request_payload(self) -> dict: ...


class ServiceAccountCredentials(GoogleCredentials):
    def __init__(self, info: dict, scope: str = DRIVE_SCOPE,
                 transport: Optional[httpx.BaseTransport] = None) -> None:
        missing = [k for k in ("client_email", "private_key")
                   if not info.get(k)]
        if missing:
            raise CredentialError(
                f"JSON da conta de serviço sem campos obrigatórios: "
                f"{missing}")
        super().__init__(transport=transport,
                         token_uri=info.get("token_uri", GOOGLE_TOKEN_URI))
        self.client_email = info["client_email"]
        self._private_key = info["private_key"]
        self.scope = scope

    @classmethod
    def from_file(cls, path: str | Path, **kwargs) -> "ServiceAccountCredentials":
        file_path = Path(path)
        if not file_path.exists():
            raise CredentialError(
                f"Arquivo de credencial não encontrado: {file_path}. "
                f"{_diagnose_missing(file_path)} No provedor cloud, crie um "
                "Secret File com o JSON da conta de serviço e aponte "
                "GOOGLE_DRIVE_CREDENTIALS_REF para o caminho montado.")
        try:
            info = json.loads(file_path.read_text("utf-8"))
        except json.JSONDecodeError as exc:
            raise CredentialError(
                f"Credencial em {file_path} não é um JSON válido — cole o "
                f"conteúdo completo do arquivo baixado do Google Cloud "
                f"(erro na linha {exc.lineno}).") from exc
        return cls(info, **kwargs)

    def _token_request_payload(self) -> dict:
        now = int(time.time())
        assertion = jwt.encode(
            {
                "iss": self.client_email,
                "scope": self.scope,
                "aud": self.token_uri,
                "iat": now,
                "exp": now + TOKEN_LIFETIME_SECONDS,
            },
            self._private_key,
            algorithm="RS256",
        )
        return {"grant_type": JWT_BEARER_GRANT, "assertion": assertion}


class OAuthUserCredentials(GoogleCredentials):
    def __init__(self, client_id: str, client_secret: str,
                 refresh_token: str,
                 transport: Optional[httpx.BaseTransport] = None) -> None:
        if not (client_id and client_secret and refresh_token):
            raise CredentialError(
                "client_id, client_secret e refresh_token são obrigatórios "
                "no modo OAuth de usuário.")
        super().__init__(transport=transport)
        self._client_id = client_id
        self._client_secret = client_secret
        self._refresh_token = refresh_token

    def _token_request_payload(self) -> dict:
        return {
            "client_id": self._client_id,
            "client_secret": self._client_secret,
            "refresh_token": self._refresh_token,
            "grant_type": "refresh_token",
        }
