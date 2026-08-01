"""Teste da seleção de backend de persistência no entrypoint do runtime."""

import importlib.util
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
