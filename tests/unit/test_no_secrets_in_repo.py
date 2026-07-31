"""Teste: ausência de segredos e dados reais nos arquivos versionáveis."""

import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def test_secret_scan_passa():
    result = subprocess.run(
        [sys.executable, str(REPO / "scripts" / "secret_scan.py")],
        capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr


def test_env_real_nao_existe():
    assert not (REPO / ".env").exists()


def test_gitignore_protege_dados_reais():
    gitignore = (REPO / ".gitignore").read_text("utf-8")
    for pattern in (".env", "runtime/", "outbox/",
                    "inputs/approved_documents/*.docx"):
        assert pattern in gitignore
