"""Teste da seleção de backend de persistência no entrypoint do runtime."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]


def _load_entrypoint():
    spec = importlib.util.spec_from_file_location(
        "fable_entrypoint", REPO / "apps" / "remote-mcp" / "server.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["fable_entrypoint"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def entrypoint():
    return _load_entrypoint()


@pytest.fixture(scope="module")
def rsa_private() -> str:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode()


def test_usa_supabase_quando_configurado(entrypoint, monkeypatch, tmp_path):
    monkeypatch.setenv("SUPABASE_URL", "https://ficticio.supabase.co")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "chave-ficticia-teste")
    store = entrypoint.build_store(tmp_path)
    from fable_eixo.integrations.supabase.store import SupabaseCaseStore
    assert isinstance(store, SupabaseCaseStore)
    store.close()


@pytest.mark.parametrize("placeholder", ["PENDENTE", "", "  ", "TODO"])
def test_placeholder_nao_conta_como_configurado(entrypoint, monkeypatch,
                                                tmp_path, placeholder):
    """Valores digitados só para destravar o formulário do provedor não
    podem ser confundidos com configuração real."""
    monkeypatch.setenv("SUPABASE_URL", placeholder)
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", placeholder)
    store = entrypoint.build_store(tmp_path)
    from fable_eixo.jobs.store import CaseStore
    assert isinstance(store, CaseStore)
    store.close()


def test_sem_variaveis_cai_no_store_local(entrypoint, monkeypatch, tmp_path):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    store = entrypoint.build_store(tmp_path)
    from fable_eixo.jobs.store import CaseStore
    assert isinstance(store, CaseStore)
    store.close()


def test_aviso_de_store_efemero_e_exibido(entrypoint, monkeypatch, tmp_path,
                                          capsys):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    store = entrypoint.build_store(tmp_path)
    aviso = capsys.readouterr().err
    assert "EFÊMERO" in aviso
    assert "caso real" in aviso
    store.close()


# -- seleção do armazenamento de binários -----------------------------------------

DRIVE_VARS = ["GOOGLE_DRIVE_ROOT_FOLDER_ID", "GOOGLE_DRIVE_CREDENTIALS_REF",
              "GOOGLE_OAUTH_CLIENT_ID", "GOOGLE_OAUTH_CLIENT_SECRET",
              "GOOGLE_OAUTH_REFRESH_TOKEN"]


def _clear_drive_env(monkeypatch):
    for var in DRIVE_VARS:
        monkeypatch.delenv(var, raising=False)


def test_sem_credencial_usa_drive_simulado(entrypoint, monkeypatch, tmp_path,
                                           capsys):
    _clear_drive_env(monkeypatch)
    drive = entrypoint.build_drive(tmp_path)
    from fable_eixo.integrations.google_drive.client import LocalMockDrive
    assert isinstance(drive, LocalMockDrive)
    assert "não são reais" in capsys.readouterr().err


def _stub_drive_access(entrypoint, monkeypatch, recusa_de_escrita=None):
    """Evita chamada de rede nas duas verificações de arranque do Drive."""
    monkeypatch.setattr(entrypoint.GoogleDriveClient, "check_access",
                        lambda self: {"id": "pasta-ficticia",
                                      "name": "FABLE_EIXO"})
    monkeypatch.setattr(entrypoint.GoogleDriveClient, "check_write_access",
                        lambda self: recusa_de_escrita)


def test_conta_de_servico_configurada_usa_drive_real(entrypoint, monkeypatch,
                                                     tmp_path, rsa_private):
    _clear_drive_env(monkeypatch)
    _stub_drive_access(entrypoint, monkeypatch)
    credencial = tmp_path / "sa.json"
    credencial.write_text(json.dumps({
        "client_email": "fable@projeto-ficticio.iam.gserviceaccount.com",
        "private_key": rsa_private}))
    monkeypatch.setenv("GOOGLE_DRIVE_ROOT_FOLDER_ID", "pasta-ficticia")
    monkeypatch.setenv("GOOGLE_DRIVE_CREDENTIALS_REF", str(credencial))
    drive = entrypoint.build_drive(tmp_path)
    from fable_eixo.integrations.google_drive.client import GoogleDriveClient
    assert isinstance(drive, GoogleDriveClient)
    drive.close()


def test_oauth_de_usuario_configurado_usa_drive_real(entrypoint, monkeypatch,
                                                     tmp_path):
    _clear_drive_env(monkeypatch)
    _stub_drive_access(entrypoint, monkeypatch)
    monkeypatch.setenv("GOOGLE_DRIVE_ROOT_FOLDER_ID", "pasta-ficticia")
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_ID", "id-ficticio")
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_SECRET", "segredo-ficticio")
    monkeypatch.setenv("GOOGLE_OAUTH_REFRESH_TOKEN", "refresh-ficticio")
    drive = entrypoint.build_drive(tmp_path)
    from fable_eixo.integrations.google_drive.client import GoogleDriveClient
    assert isinstance(drive, GoogleDriveClient)
    drive.close()


def test_gravacao_recusada_avisa_no_arranque(entrypoint, monkeypatch,
                                             tmp_path, capsys):
    """Cenário do ensaio de 01/08/2026: a conta de serviço lê a pasta mas
    não grava. O serviço continua de pé — coleta e leitura funcionam —,
    porém o log tem de dizer que os artefatos não poderão ser guardados,
    em vez de deixar a descoberta para o fim do caso."""
    _clear_drive_env(monkeypatch)
    _stub_drive_access(entrypoint, monkeypatch,
                       recusa_de_escrita="cota da conta de serviço; use OAuth")
    monkeypatch.setenv("GOOGLE_DRIVE_ROOT_FOLDER_ID", "pasta-ficticia")
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_ID", "id-ficticio")
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_SECRET", "segredo-ficticio")
    monkeypatch.setenv("GOOGLE_OAUTH_REFRESH_TOKEN", "refresh-ficticio")
    drive = entrypoint.build_drive(tmp_path)
    erro = capsys.readouterr().err
    assert "gravação no Drive foi recusada" in erro
    assert "use OAuth" in erro
    from fable_eixo.integrations.google_drive.client import GoogleDriveClient
    assert isinstance(drive, GoogleDriveClient)
    drive.close()


def test_credencial_invalida_nao_derruba_o_servico(entrypoint, monkeypatch,
                                                   tmp_path, capsys):
    """Falha de credencial precisa avisar alto e claro, mas o serviço deve
    continuar de pé para que o operador consiga diagnosticar."""
    _clear_drive_env(monkeypatch)
    monkeypatch.setenv("GOOGLE_DRIVE_ROOT_FOLDER_ID", "pasta-ficticia")
    monkeypatch.setenv("GOOGLE_DRIVE_CREDENTIALS_REF",
                       str(tmp_path / "inexistente.json"))
    drive = entrypoint.build_drive(tmp_path)
    from fable_eixo.integrations.google_drive.client import LocalMockDrive
    assert isinstance(drive, LocalMockDrive)
    assert "ERRO ao configurar o Google Drive" in capsys.readouterr().err


def test_pasta_inacessivel_avisa_e_nao_derruba(entrypoint, monkeypatch,
                                               tmp_path, rsa_private, capsys):
    """Se a pasta não estiver compartilhada, o serviço sobe avisando que os
    links não serão reais — em vez de falhar só no meio de um caso."""
    _clear_drive_env(monkeypatch)
    credencial = tmp_path / "sa.json"
    credencial.write_text(json.dumps({
        "client_email": "fable@projeto-ficticio.iam.gserviceaccount.com",
        "private_key": rsa_private}))
    monkeypatch.setenv("GOOGLE_DRIVE_ROOT_FOLDER_ID", "pasta-ficticia")
    monkeypatch.setenv("GOOGLE_DRIVE_CREDENTIALS_REF", str(credencial))

    from fable_eixo.integrations.google_drive.client import DriveError

    def recusa(self):
        raise DriveError("A pasta pasta-ficticia não está acessível.")

    monkeypatch.setattr(entrypoint.GoogleDriveClient, "check_access", recusa)
    drive = entrypoint.build_drive(tmp_path)
    from fable_eixo.integrations.google_drive.client import LocalMockDrive
    assert isinstance(drive, LocalMockDrive)
    erro = capsys.readouterr().err
    assert "não está acessível" in erro
    assert "NÃO serão reais" in erro
