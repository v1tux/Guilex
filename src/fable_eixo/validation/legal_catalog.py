"""Catálogo jurídico: única porta de entrada de citações na peça.

Somente entradas com status ``VERIFICADA`` podem ser citadas. Itens
``PENDENTE``/``BLOQUEADA`` (quarentena) são recusados pelo validador.
"""

from __future__ import annotations

from pathlib import Path

import yaml

DEFAULT_CATALOG = Path(__file__).resolve().parents[3] / \
    "modules" / "manis" / "references" / "legal_catalog.yaml"


class LegalCatalog:
    def __init__(self, catalog_path: str | Path = DEFAULT_CATALOG) -> None:
        data = yaml.safe_load(Path(catalog_path).read_text("utf-8"))
        self.entries: dict[str, dict] = data.get("entries", {})

    def status_of(self, catalog_ref: str) -> str:
        entry = self.entries.get(catalog_ref)
        if entry is None:
            return "DESCONHECIDA"
        return str(entry.get("status", "PENDENTE"))

    def is_citable(self, catalog_ref: str) -> bool:
        return self.status_of(catalog_ref) == "VERIFICADA"
