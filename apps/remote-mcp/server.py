#!/usr/bin/env python3
"""Entrypoint do Remote MCP Server (runtime cloud).

Uso (local/teste):
    FABLE_MCP_AUTH_TOKEN=<token forte> LEGAL_OWNER_EMAIL=<email> \
        python apps/remote-mcp/server.py

Em produção, o provedor cloud injeta os segredos pelo gerenciador de
segredos e publica o serviço em HTTPS. Nunca rode sem token configurado.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from fable_eixo.integrations.google_drive.client import (  # noqa: E402
    GoogleDriveClient,
    LocalMockDrive,
)
from fable_eixo.integrations.google_drive.credentials import (  # noqa: E402
    OAuthUserCredentials,
    ServiceAccountCredentials,
)
from fable_eixo.integrations.supabase.storage import (  # noqa: E402
    SupabaseStorage,
)
from fable_eixo.integrations.supabase.store import SupabaseCaseStore  # noqa: E402
from fable_eixo.jobs.store import CaseStore  # noqa: E402
from fable_eixo.remote_mcp.server import create_app  # noqa: E402
from fable_eixo.remote_mcp.tools import FableTools  # noqa: E402
from fable_eixo.security.auth import Authenticator  # noqa: E402
from fable_eixo.services.case_service import CaseService  # noqa: E402

PLACEHOLDER_VALUES = {"", "PENDENTE", "TODO", "CHANGEME"}


def _configured(name: str) -> str:
    """Valor de ambiente já configurado de verdade (ignora placeholders
    usados no formulário de criação do provedor cloud)."""
    value = os.environ.get(name, "").strip()
    return "" if value.upper() in PLACEHOLDER_VALUES else value


def build_store(runtime_dir: Path):
    """Supabase quando configurado; store local (efêmero) caso contrário.

    O aviso é explícito porque, em provedor com disco efêmero, o store
    local perde os casos a cada reinício/hibernação.
    """
    url = _configured("SUPABASE_URL")
    key = _configured("SUPABASE_SERVICE_ROLE_KEY")
    if url and key:
        store = SupabaseCaseStore(url, key)
        try:
            result = store.check_connectivity()
        except Exception as exc:  # noqa: BLE001 — diagnóstico no log
            print(f"[fable] ERRO ao conectar no Supabase: {exc}",
                  file=sys.stderr)
            print("[fable] Verifique SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY "
                  "e se as migrations foram aplicadas.", file=sys.stderr)
        else:
            if result["missing_tables"]:
                print(f"[fable] ATENÇÃO: tabelas ausentes no Supabase: "
                      f"{result['missing_tables']}. Aplique as migrations "
                      f"de supabase/migrations/.", file=sys.stderr)
            else:
                print("[fable] Supabase conectado e schema conferido")
        print(f"[fable] Estado persistido no Supabase ({url})")
        return store
    print(
        "[fable] AVISO: SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY não "
        "configurados — usando store local EFÊMERO. Casos serão perdidos "
        "no próximo reinício. Não use para caso real.",
        file=sys.stderr,
    )
    runtime_dir.mkdir(parents=True, exist_ok=True)
    return CaseStore(runtime_dir / "fable.sqlite3")


def build_artifact_storage():
    """Onde ficam os artefatos que o sistema produz (DOCX, PDF, relatório).

    Preferido: Supabase Storage. Conta de serviço do Google não tem cota
    própria e não grava em Drive pessoal — no ensaio de 01/08/2026 a peça
    inteira foi redigida e só na hora de guardar o arquivo isso apareceu.
    Devolve ``None`` quando não configurado, e aí o Drive segue no papel.
    """
    url = _configured("SUPABASE_URL")
    chave = _configured("SUPABASE_SERVICE_ROLE_KEY")
    if not (url and chave):
        return None
    try:
        storage = SupabaseStorage(url, chave)
        resultado = storage.ensure_bucket()
        estado = "criado" if resultado["created"] else "já existia"
        print(f"[fable] Artefatos no Supabase Storage; balde "
              f"'{resultado['bucket']}' {estado} (privado, links assinados "
              f"com validade)")
        return storage
    except Exception as exc:  # noqa: BLE001 — diagnóstico no log
        print(f"[fable] ERRO ao preparar o Supabase Storage: {exc}",
              file=sys.stderr)
        print("[fable] Os artefatos do caso voltam para o Drive, que pode "
              "recusar a gravação por cota da conta de serviço.",
              file=sys.stderr)
        return None


def build_drive(runtime_dir: Path):
    """Drive dedicado quando configurado; mock local caso contrário.

    Ordem: conta de serviço (acesso limitado ao que for compartilhado com
    ela) e, como alternativa, OAuth de usuário — necessário quando a conta
    pessoal recusa gravação por cota da conta de serviço.
    """
    root_folder = _configured("GOOGLE_DRIVE_ROOT_FOLDER_ID")
    credentials_ref = _configured("GOOGLE_DRIVE_CREDENTIALS_REF")
    oauth_client_id = _configured("GOOGLE_OAUTH_CLIENT_ID")

    if root_folder and (credentials_ref or oauth_client_id):
        try:
            if credentials_ref:
                credentials = ServiceAccountCredentials.from_file(
                    credentials_ref)
                modo = "conta de serviço"
            else:
                credentials = OAuthUserCredentials(
                    oauth_client_id,
                    _configured("GOOGLE_OAUTH_CLIENT_SECRET"),
                    _configured("GOOGLE_OAUTH_REFRESH_TOKEN"))
                modo = "OAuth de usuário"
            drive = GoogleDriveClient(credentials, root_folder)
            pasta = drive.check_access()
            print(f"[fable] Google Drive dedicado conectado ({modo}); "
                  f"pasta raiz '{pasta.get('name')}' ({root_folder}) "
                  f"acessível")
            # Ler a pasta não prova que dá para gravar nela. Sem esta sonda,
            # a recusa por cota só aparecia ao guardar o DOCX, com o caso
            # inteiro já redigido.
            recusa = drive.check_write_access()
            if recusa:
                print(f"[fable] ATENÇÃO: leitura OK, mas a gravação no Drive "
                      f"foi recusada — os artefatos do caso não poderão ser "
                      f"guardados. {recusa}", file=sys.stderr)
            else:
                print("[fable] Gravação no Drive conferida (arquivo de "
                      "sonda criado e apagado)")
            return drive
        except Exception as exc:  # noqa: BLE001 — diagnóstico no log
            print(f"[fable] ERRO ao configurar o Google Drive: {exc}",
                  file=sys.stderr)
            print("[fable] Caindo para armazenamento local simulado — os "
                  "links de artefato NÃO serão reais.", file=sys.stderr)
    else:
        print("[fable] AVISO: Google Drive não configurado — armazenamento "
              "local simulado. Links de artefato não são reais; não use "
              "para caso real.", file=sys.stderr)
    return LocalMockDrive(runtime_dir / "drive")


def main() -> None:
    auth = Authenticator.from_env()
    if not auth.user_registry:
        print(
            "ERRO: FABLE_MCP_AUTH_TOKEN (>=32 chars) e LEGAL_OWNER_EMAIL "
            "são obrigatórios. O servidor não sobe sem autenticação.",
            file=sys.stderr,
        )
        raise SystemExit(2)

    runtime_dir = Path(os.environ.get("FABLE_RUNTIME_DIR",
                                      REPO_ROOT / "runtime"))
    runtime_dir.mkdir(parents=True, exist_ok=True)
    store = build_store(runtime_dir)
    drive = build_drive(runtime_dir)
    artifact_storage = build_artifact_storage()

    # OAuth 2.1: exigido pelo conector do Claude Web (o cliente registra-se
    # dinamicamente e faz authorization code com PKCE). Sem a URL pública,
    # o serviço aceita apenas o token estático.
    public_url = _configured("FABLE_MCP_PUBLIC_URL")
    oauth_provider = None
    if public_url:
        from fable_eixo.security.oauth import FableOAuthProvider
        oauth_provider = FableOAuthProvider(
            store,
            os.environ.get("FABLE_MCP_AUTH_TOKEN", ""),
            os.environ.get("LEGAL_OWNER_EMAIL", ""),
            public_url,
        )
        print(f"[fable] OAuth habilitado para o conector do Claude Web "
              f"({public_url})")
    else:
        print("[fable] AVISO: FABLE_MCP_PUBLIC_URL não configurada — o "
              "conector do Claude Web não conseguirá autenticar (só o "
              "token estático funciona).", file=sys.stderr)
    service = CaseService(store, drive, runtime_dir / "work",
                          artifact_storage=artifact_storage)
    app = create_app(FableTools(service), auth,
                     oauth_provider=oauth_provider,
                     public_url=public_url or None)

    import uvicorn
    uvicorn.run(
        app,
        host=os.environ.get("FABLE_MCP_HOST", "0.0.0.0"),
        port=int(os.environ.get("PORT",
                                os.environ.get("FABLE_MCP_PORT", "8080"))),
    )


if __name__ == "__main__":
    main()
