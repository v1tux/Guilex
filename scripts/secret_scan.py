#!/usr/bin/env python3
"""Varredura de segredos e dados reais antes de commit/PR.

Sai com código 1 se encontrar padrão suspeito em arquivos versionáveis.
Uso: python scripts/secret_scan.py
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

PATTERNS: list[tuple[str, re.Pattern]] = [
    ("chave privada", re.compile(r"-----BEGIN (RSA |EC )?PRIVATE KEY-----")),
    ("JWT", re.compile(r"eyJ[A-Za-z0-9_\-]{20,}\.[A-Za-z0-9_\-]{20,}\.")),
    ("service_role atribuída", re.compile(
        r"(?i)service_role[\"']?\s*[:=]\s*[\"'][A-Za-z0-9_\-\.]{20,}")),
    ("token/segredo atribuído", re.compile(
        r"(?i)(api[_-]?key|auth[_-]?token|secret|senha|password)[\"']?\s*[:=]"
        r"\s*[\"'][^\"'\s]{16,}[\"']")),
    ("AWS key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("Google OAuth secret", re.compile(r"GOCSPX-[A-Za-z0-9_\-]{10,}")),
    ("CPF formatado", re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")),
    ("CNPJ formatado", re.compile(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b")),
]

ALLOWED_SUFFIXES = {".md", ".py", ".yaml", ".yml", ".json", ".sql", ".toml",
                    ".txt", ".example", ".gitignore", ".cfg", ".ini"}

BINARY_FORBIDDEN = {".docx", ".pdf", ".xlsx", ".zip", ".png", ".jpg",
                    ".jpeg", ".p12", ".pem", ".key", ".sqlite3", ".db"}

# Diretórios com binários permitidos.
#  - fixtures de teste geradas, com dados claramente fictícios;
#  - identidade visual do escritório (logotipo do cabeçalho e faixa do
#    rodapé). São do próprio escritório, não de cliente, e o template
#    precisa deles para renderizar o timbre. Versionados aqui, o timbre não
#    depende de leitura do Drive na hora de gerar a peça.
FIXTURE_DIRS = {"tests/fixtures_fictitious", "templates/manis/assets"}


def tracked_and_staged_files() -> list[Path]:
    """Arquivos versionados ou prestes a ser versionados.

    O ``-z`` não é detalhe de estilo: sem ele o git devolve caminhos com
    acento entre aspas e com escapes octais (``OPOSI\\303\\207\\303\\225ES``).
    O caminho escapado não existe no disco, a varredura pulava o arquivo e
    18 PDFs reais de clientes ficaram versionados sem que o CI reclamasse.
    """
    out = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=REPO, capture_output=True, text=True, check=True)
    return [REPO / nome for nome in out.stdout.split("\0") if nome]


def main() -> int:
    problems: list[str] = []
    for path in tracked_and_staged_files():
        rel = path.relative_to(REPO).as_posix()
        suffix = path.suffix.lower()
        # Extensão e nome são conferidos antes de tocar no disco: a regra
        # vale pelo que está no índice, mesmo que o arquivo não esteja aqui.
        if suffix in BINARY_FORBIDDEN:
            in_fixture = any(rel.startswith(d) for d in FIXTURE_DIRS)
            if not in_fixture:
                problems.append(
                    f"{rel}: binário {suffix} não permitido no Git "
                    "(documentos/segredos vivem no Drive dedicado)")
            continue
        if path.name == ".env":
            problems.append(f"{rel}: arquivo .env nunca pode ser versionado")
            continue
        if not path.exists():
            continue
        try:
            text = path.read_text("utf-8", errors="ignore")
        except (OSError, IsADirectoryError):
            continue
        for label, pattern in PATTERNS:
            for m in pattern.finditer(text):
                line = text[:m.start()].count("\n") + 1
                problems.append(f"{rel}:{line}: possível {label}")
    if problems:
        print("FALHOU — possíveis segredos/dados reais encontrados:")
        for p in problems:
            print(f"  - {p}")
        return 1
    print("OK — nenhum padrão de segredo ou dado real detectado.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
