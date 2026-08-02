"""Teste: ausência de segredos e dados reais nos arquivos versionáveis."""

import importlib.util
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

FIXTURE_DIRS = ("tests/fixtures_fictitious/",)
BINARIOS_DE_CLIENTE = (".pdf", ".docx", ".xlsx")


def _carrega_scanner():
    """Importa scripts/secret_scan.py como módulo (não é um pacote)."""
    spec = importlib.util.spec_from_file_location(
        "secret_scan", REPO / "scripts" / "secret_scan.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True,
                   capture_output=True)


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


def test_nenhum_documento_de_cliente_versionado():
    """Regressão: 18 PDFs reais de clientes ficaram versionados em
    ``OPUS - OPOSIÇÕES/``, ``Notfy - NOTIFICAÇÕES/`` e ``CUMP - …/`` mesmo
    depois de entrarem no .gitignore — regra de ignore não desrastreia o
    que já está no índice."""
    saida = subprocess.run(["git", "ls-files", "-z"], cwd=REPO,
                           capture_output=True, text=True, check=True)
    versionados = [n for n in saida.stdout.split("\0") if n]
    proibidos = [n for n in versionados
                 if n.lower().endswith(BINARIOS_DE_CLIENTE)
                 and not n.startswith(FIXTURE_DIRS)]
    assert proibidos == [], (
        "documentos de cliente versionados; use git rm --cached: "
        f"{proibidos}")


def test_varredura_enxerga_caminho_com_acento(tmp_path, monkeypatch, capsys):
    """O git devolve caminho acentuado entre aspas e com escape octal.
    Foi assim que os PDFs passaram batido: o caminho escapado não existia
    no disco e a varredura pulava o arquivo em silêncio."""
    scanner = _carrega_scanner()
    _git("init", "-q", cwd=tmp_path)
    pasta = tmp_path / "OPUS - OPOSIÇÕES"
    pasta.mkdir()
    (pasta / "Oposição fictícia.pdf").write_bytes(b"%PDF-1.4 ficticio")
    _git("add", "-A", cwd=tmp_path)

    monkeypatch.setattr(scanner, "REPO", tmp_path)
    assert scanner.main() == 1
    saida = capsys.readouterr().out
    assert "OPUS - OPOSIÇÕES/Oposição fictícia.pdf" in saida
    assert "não permitido no Git" in saida


def test_varredura_aceita_fixture_ficticia(tmp_path, monkeypatch):
    """A regra não pode barrar as fixtures fictícias dos testes."""
    scanner = _carrega_scanner()
    _git("init", "-q", cwd=tmp_path)
    pasta = tmp_path / "tests" / "fixtures_fictitious"
    pasta.mkdir(parents=True)
    (pasta / "peticao.pdf").write_bytes(b"%PDF-1.4 ficticio")
    _git("add", "-A", cwd=tmp_path)

    monkeypatch.setattr(scanner, "REPO", tmp_path)
    assert scanner.main() == 0
