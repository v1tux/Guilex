"""Adaptador Supabase (produção) — mesmo contrato do CaseStore.

O projeto Supabase separado do Axis ainda não existe
(``BLOCKED_SUPABASE_PROJECT``). Este módulo documenta o contrato REST e as
regras de segurança; os testes usam o ``CaseStore`` SQLite, e as migrations
equivalentes estão em ``supabase/migrations/``.

Regras inegociáveis:
- ``service_role`` existe apenas no backend cloud autenticado (variável no
  gerenciador de segredos); nunca é enviada ao navegador, ao Fable, ao
  GitHub ou a artefatos;
- todas as tabelas operam com RLS ativo;
- aprovação jurídica só grava com papel LEGAL_OWNER (política + trigger).
"""

from __future__ import annotations

import os


class SupabaseConfigError(RuntimeError):
    pass


def load_backend_config() -> dict:
    """Carrega configuração do backend a partir do ambiente (produção).
    Falha explícita quando incompleta — nunca degrada silenciosamente."""
    url = os.environ.get("SUPABASE_URL")
    service_role = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not service_role:
        raise SupabaseConfigError(
            "SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY ausentes do ambiente do "
            "backend. Estado: BLOCKED_SUPABASE_PROJECT — ver "
            "docs/BLOCKERS_AND_GAPS.md item 5."
        )
    return {"url": url, "service_role_present": True}
