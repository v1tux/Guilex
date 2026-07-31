"""Fonte canônica única dos dados oficiais do escritório
(config/dados_oficiais_escritorio.json).

Enquanto ``validation_status != CONFIRMED_BY_GUILHERME``, somente rascunhos
técnicos são permitidos e a montagem de versão final é bloqueada.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

DEFAULT_CONFIG = Path(__file__).resolve().parents[3] / "config" / \
    "dados_oficiais_escritorio.json"

CONFIRMED = "CONFIRMED_BY_GUILHERME"


@dataclass
class OfficeConfig:
    raw: dict

    @classmethod
    def load(cls, path: str | Path = DEFAULT_CONFIG) -> "OfficeConfig":
        return cls(raw=json.loads(Path(path).read_text("utf-8")))

    @property
    def confirmed(self) -> bool:
        return self.raw.get("validation_status") == CONFIRMED

    @property
    def blocks_final(self) -> bool:
        return (not self.confirmed
                and bool(self.raw.get("block_final_document_when_unconfirmed",
                                      True)))

    @property
    def lawyer_name(self) -> str:
        return self.raw["responsible_lawyer"]["name"]

    @property
    def professional_block_lines(self) -> list[str]:
        lawyer = self.raw["responsible_lawyer"]
        return [
            f"{lawyer['name']} - {lawyer['professional_title']}",
            f"OAB/PR {lawyer['oab_pr']}",
            f"OAB/SC {lawyer['oab_sc']}",
        ]

    @property
    def signature_city(self) -> str:
        return self.raw["signature_block"]["city"]

    @property
    def graphic_signature_prohibited(self) -> bool:
        sig = self.raw["signature_block"]
        # Proibição dupla: configuração + política. Nunca inserir assinatura
        # gráfica/certificado mesmo que a configuração seja editada.
        return (not sig.get("insert_graphic_signature", False)) or True
