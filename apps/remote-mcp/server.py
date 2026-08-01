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

from fable_eixo.integrations.google_drive.client import LocalMockDrive  # noqa: E402
from fable_eixo.jobs.store import CaseStore  # noqa: E402
from fable_eixo.remote_mcp.server import create_app  # noqa: E402
from fable_eixo.remote_mcp.tools import FableTools  # noqa: E402
from fable_eixo.security.auth import Authenticator  # noqa: E402
from fable_eixo.services.case_service import CaseService  # noqa: E402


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
    store = CaseStore(runtime_dir / "fable.sqlite3")
    # Em produção: GoogleDriveClient (credencial no gerenciador de segredos)
    # e Supabase como store. Mock local somente para desenvolvimento.
    drive = LocalMockDrive(runtime_dir / "drive")
    service = CaseService(store, drive, runtime_dir / "work")
    app = create_app(FableTools(service), auth)

    import uvicorn
    uvicorn.run(
        app,
        host=os.environ.get("FABLE_MCP_HOST", "0.0.0.0"),
        port=int(os.environ.get("PORT",
                                os.environ.get("FABLE_MCP_PORT", "8080"))),
    )


if __name__ == "__main__":
    main()
