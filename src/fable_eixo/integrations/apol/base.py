"""Contrato comum dos adaptadores APOL (Prompt Mestre, §9).

Fase 1: somente ``ApolAssistedUploadAdapter`` está habilitado.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class ChecklistItemStatus(str, Enum):
    PENDENTE = "PENDENTE"
    RECEBIDO = "RECEBIDO"
    INVALIDO = "INVALIDO"


@dataclass
class ChecklistItem:
    """Item da checklist de coleta apresentada a Guilherme, em linguagem
    simples e com o porquê de cada material."""

    item_id: str
    title: str
    why_needed: str            # explicação em linguagem acessível
    essential: bool
    accepted_formats: list[str]
    status: ChecklistItemStatus = ChecklistItemStatus.PENDENTE
    evidence_id: Optional[str] = None
    note: Optional[str] = None


@dataclass
class CollectionRequest:
    case_id: str
    job_id: str
    intake_folder: str         # pasta restrita no Drive (00_intake/01_apol)
    instructions: str          # texto pronto para o Fable exibir
    checklist: list[ChecklistItem] = field(default_factory=list)


@dataclass
class CollectionStatus:
    case_id: str
    job_id: str
    complete: bool
    missing_essential: list[str]
    received: list[str]
    invalid: list[str]
    notes: list[str] = field(default_factory=list)


class ApolAdapter(abc.ABC):
    """Contrato comum aos modos APOL_ASSISTED_UPLOAD e APOL_CLOUD_BROWSER."""

    mode: str
    enabled: bool

    @abc.abstractmethod
    def create_collection_request(self, case_id: str,
                                  job_id: str) -> CollectionRequest:
        ...

    @abc.abstractmethod
    def get_collection_status(self, case_id: str,
                              job_id: str) -> CollectionStatus:
        ...
