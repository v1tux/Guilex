"""Armazenamento de binários no Google Drive dedicado (estrutura FABLE_EIXO).

``DriveClient`` é o contrato. ``LocalMockDrive`` reproduz a estrutura de
pastas em disco para desenvolvimento/testes — os "links restritos" gerados
pelo mock são claramente marcados como NÃO REAIS. O adaptador real
(``GoogleDriveClient``) depende de credencial OAuth/conta de serviço com
escopo mínimo (``drive.file``) restrita à pasta dedicada — pendente:
``BLOCKED_DRIVE_DEDICATED`` em docs/BLOCKERS_AND_GAPS.md.
"""

from __future__ import annotations

import abc
import shutil
from dataclasses import dataclass
from pathlib import Path

from ...evidence.hashing import sha256_file

FOLDER_LAYOUT = [
    "00_REFERENCIAS_E_MODELOS",
    "01_EM_PROCESSAMENTO",
    "02_AGUARDANDO_GUILHERME",
    "03_FINALIZADOS",
    "99_QUARENTENA",
]

CASE_SUBFOLDERS = [
    "00_intake", "01_apol", "02_fontes_publicas",
    "03_evidencias", "04_rascunhos", "05_validacao",
]


@dataclass
class StoredFile:
    logical_path: str
    file_id: str
    sha256: str
    size_bytes: int
    restricted_link: str
    link_is_real: bool


class DriveClient(abc.ABC):
    @abc.abstractmethod
    def ensure_case_folders(self, case_id: str) -> str: ...

    @abc.abstractmethod
    def store_file(self, case_id: str, subfolder: str,
                   local_path: str | Path) -> StoredFile: ...

    @abc.abstractmethod
    def get_restricted_link(self, file_id: str) -> str: ...


class LocalMockDrive(DriveClient):
    """Mock local. Nunca usar em produção; links não são reais."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root) / "FABLE_EIXO"
        for folder in FOLDER_LAYOUT:
            (self.root / folder).mkdir(parents=True, exist_ok=True)

    def ensure_case_folders(self, case_id: str) -> str:
        base = self.root / "01_EM_PROCESSAMENTO" / case_id
        for sub in CASE_SUBFOLDERS:
            (base / sub).mkdir(parents=True, exist_ok=True)
        return str(base)

    def store_file(self, case_id: str, subfolder: str,
                   local_path: str | Path) -> StoredFile:
        src = Path(local_path)
        dest_dir = self.root / "01_EM_PROCESSAMENTO" / case_id / subfolder
        dest_dir.mkdir(parents=True, exist_ok=True)
        digest = sha256_file(src)
        dest = dest_dir / src.name
        # versionamento lógico por hash: mesmo conteúdo não é duplicado
        if dest.exists() and sha256_file(dest) == digest:
            pass
        else:
            shutil.copy2(src, dest)
        file_id = f"mockdrive-{digest[:16]}"
        return StoredFile(
            logical_path=str(dest.relative_to(self.root)),
            file_id=file_id,
            sha256=digest,
            size_bytes=dest.stat().st_size,
            restricted_link=self.get_restricted_link(file_id),
            link_is_real=False,
        )

    def get_restricted_link(self, file_id: str) -> str:
        # Claramente um mock: o adaptador real devolverá link restrito do
        # Drive (permissão por usuário, nunca público permanente).
        return f"mockdrive://restricted/{file_id}"


class GoogleDriveClient(DriveClient):  # pragma: no cover - requer credencial
    """Adaptador real — implementação mínima documentada, dependente de
    credencial configurada no gerenciador de segredos do provedor cloud.
    Mantido como interface até BLOCKED_DRIVE_DEDICATED ser resolvido."""

    def __init__(self, credentials_ref: str, root_folder_id: str) -> None:
        raise NotImplementedError(
            "GoogleDriveClient requer credencial OAuth/conta de serviço "
            "com escopo mínimo drive.file, configurada no provedor cloud "
            "(ver docs/BLOCKERS_AND_GAPS.md item 6)."
        )

    def ensure_case_folders(self, case_id: str) -> str: ...
    def store_file(self, case_id: str, subfolder: str,
                   local_path: str | Path) -> StoredFile: ...
    def get_restricted_link(self, file_id: str) -> str: ...
