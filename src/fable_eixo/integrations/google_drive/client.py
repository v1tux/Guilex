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
import mimetypes
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import httpx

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

# Conta de serviço não tem cota própria de armazenamento: ela lê a pasta
# compartilhada, cria pastas (que não ocupam cota) e falha só na hora de
# gravar arquivo. O Google devolve isso ora pelo `reason`, ora só no texto.
QUOTA_MARKERS = ("storageQuotaExceeded",
                 "Service Accounts do not have storage quota")

QUOTA_HINT = (
    "O Drive recusou a gravação porque a conta de serviço não tem cota de "
    "armazenamento própria — ela consegue ler a pasta e criar subpastas, "
    "mas não consegue gravar arquivo em Drive pessoal. Não há como "
    "contornar do lado do runtime. Saídas: (a) configurar o modo OAuth de "
    "usuário (GOOGLE_OAUTH_CLIENT_ID/SECRET/REFRESH_TOKEN), em que os "
    "arquivos passam a ser gravados na cota de Guilherme; ou (b) usar um "
    "Drive compartilhado, o que exige Google Workspace. Ver "
    "docs/DEPLOYMENT_GUIDE.md, etapa B.")

# Nome do arquivo de sonda de escrita, criado e apagado na verificação.
WRITE_PROBE_NAME = ".fable_write_probe"


@dataclass
class StoredFile:
    logical_path: str
    file_id: str
    sha256: str
    size_bytes: int
    restricted_link: str
    link_is_real: bool


@dataclass
class RemoteFile:
    """Arquivo encontrado na pasta do caso (enviado por Guilherme)."""

    file_id: str
    name: str
    mime_type: str
    size_bytes: int


class DriveClient(abc.ABC):
    @abc.abstractmethod
    def ensure_case_folders(self, case_id: str) -> str: ...

    @abc.abstractmethod
    def store_file(self, case_id: str, subfolder: str,
                   local_path: str | Path) -> StoredFile: ...

    @abc.abstractmethod
    def get_restricted_link(self, file_id: str) -> str: ...

    @abc.abstractmethod
    def list_files(self, case_id: str,
                   subfolder: str) -> list[RemoteFile]: ...

    @abc.abstractmethod
    def download(self, file_id: str) -> bytes: ...

    def list_reference_models(self) -> list[RemoteFile]:
        """Modelos aprovados em ``00_REFERENCIAS_E_MODELOS``.

        Padrão que recusa: nem todo armazenamento guarda os modelos, e
        devolver lista vazia faria a auditoria do timbre concluir que
        Guilherme não enviou nada.
        """
        raise DriveError(
            f"{type(self).__name__} não guarda os modelos aprovados — eles "
            "vivem na pasta de referências do Drive dedicado.")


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

    def list_reference_models(self) -> list[RemoteFile]:
        return self._listar(self.root / "00_REFERENCIAS_E_MODELOS")

    def list_files(self, case_id: str, subfolder: str) -> list[RemoteFile]:
        return self._listar(
            self.root / "01_EM_PROCESSAMENTO" / case_id / subfolder)

    def _listar(self, folder: Path) -> list[RemoteFile]:
        if not folder.exists():
            return []
        arquivos = []
        for p in sorted(folder.iterdir()):
            if not p.is_file():
                continue
            mime, _ = mimetypes.guess_type(str(p))
            arquivos.append(RemoteFile(
                file_id=f"mockdrive-{sha256_file(p)[:16]}",
                name=p.name,
                mime_type=mime or "application/octet-stream",
                size_bytes=p.stat().st_size))
        return arquivos

    def download(self, file_id: str) -> bytes:
        for path in self.root.rglob("*"):
            if path.is_file() and \
                    f"mockdrive-{sha256_file(path)[:16]}" == file_id:
                return path.read_bytes()
        raise FileNotFoundError(f"Arquivo inexistente no mock: {file_id}")


DRIVE_API = "https://www.googleapis.com/drive/v3"
DRIVE_UPLOAD_API = "https://www.googleapis.com/upload/drive/v3"
FOLDER_MIME = "application/vnd.google-apps.folder"


class DriveError(RuntimeError):
    """Falha na API do Drive, com detalhe suficiente para diagnóstico."""


class GoogleDriveClient(DriveClient):
    """Armazenamento real no Drive dedicado.

    Segurança:
    - **nunca** altera permissões de arquivo (não chama ``permissions``):
      os artefatos herdam o acesso restrito da pasta dedicada, e nenhum
      link público permanente é criado;
    - grava apenas dentro da pasta raiz configurada;
    - deduplica por SHA-256 registrado em ``appProperties``, evitando
      duplicar binários grandes a cada reprocessamento.
    """

    def __init__(self, credentials, root_folder_id: str,
                 transport: Optional[httpx.BaseTransport] = None) -> None:
        if not root_folder_id:
            raise DriveError(
                "GOOGLE_DRIVE_ROOT_FOLDER_ID não configurado (ID da pasta "
                "FABLE_EIXO no Drive dedicado).")
        self.credentials = credentials
        self.root_folder_id = root_folder_id
        self._client = httpx.Client(timeout=120, transport=transport)
        self._folder_cache: dict[tuple[str, str], str] = {}

    def close(self) -> None:
        self._client.close()

    def check_access(self) -> dict:
        """Confere no arranque que a credencial é válida e que a pasta raiz
        está de fato acessível (o esquecimento mais comum é não compartilhar
        a pasta com a conta de serviço). Somente leitura."""
        try:
            data = self._request(
                "GET", f"{DRIVE_API}/files/{self.root_folder_id}",
                headers=self._headers(),
                params={"fields": "id,name,mimeType",
                        "supportsAllDrives": "true"})
        except DriveError as exc:
            if "404" in str(exc):
                raise DriveError(
                    f"A pasta {self.root_folder_id} não está acessível. "
                    "Confirme o ID e compartilhe a pasta FABLE_EIXO com o "
                    "e-mail da conta de serviço (permissão Editor)."
                ) from exc
            raise
        if data.get("mimeType") != FOLDER_MIME:
            raise DriveError(
                f"O ID {self.root_folder_id} não é uma pasta. Use o ID que "
                "aparece na URL ao abrir a pasta FABLE_EIXO.")
        return data

    def check_write_access(self) -> Optional[str]:
        """Grava e apaga um arquivo mínimo, devolvendo o motivo da recusa.

        Ler a pasta não prova que dá para gravar nela: no ensaio, o arranque
        acusou "Drive conectado" e a falha de cota só apareceu ao guardar o
        DOCX, depois do caso inteiro pronto. Devolve ``None`` quando a
        gravação funciona.
        """
        file_id = None
        try:
            criado = self._request(
                "POST", f"{DRIVE_API}/files",
                headers=self._headers(**{"Content-Type": "application/json"}),
                params={"fields": "id", "supportsAllDrives": "true"},
                json={"name": WRITE_PROBE_NAME,
                      "parents": [self.root_folder_id]})
            file_id = criado["id"]
            self._request(
                "PATCH", f"{DRIVE_UPLOAD_API}/files/{file_id}",
                headers=self._headers(**{"Content-Type": "text/plain"}),
                params={"uploadType": "media", "fields": "id",
                        "supportsAllDrives": "true"},
                content=b"fable")
        except DriveError as exc:
            return str(exc)
        finally:
            if file_id:
                self._delete_quietly(file_id)
        return None

    def _delete_quietly(self, file_id: str) -> None:
        """A sonda não pode deixar lixo na pasta de Guilherme; se o apagar
        falhar, o problema já foi reportado por quem chamou."""
        try:
            self._request("DELETE", f"{DRIVE_API}/files/{file_id}",
                          headers=self._headers(),
                          params={"supportsAllDrives": "true"})
        except DriveError:
            pass

    # -- infraestrutura --------------------------------------------------------

    def _headers(self, **extra: str) -> dict:
        headers = {"Authorization": f"Bearer "
                                    f"{self.credentials.access_token()}"}
        headers.update(extra)
        return headers

    def _request(self, method: str, url: str, **kwargs) -> dict:
        response = self._client.request(method, url, **kwargs)
        if response.status_code >= 400:
            corpo = response.text
            # A procura é no corpo inteiro, não no trecho exibido: o Google
            # repete a mensagem longa antes do campo `reason`, e truncar
            # antes da busca escondia justamente o erro de cota — foi assim
            # que o ensaio recebeu um 403 cru, sem instrução de correção.
            if any(marca in corpo for marca in QUOTA_MARKERS):
                raise DriveError(QUOTA_HINT)
            raise DriveError(
                f"Drive respondeu {response.status_code} em {method} "
                f"{url.rsplit('/', 1)[-1]}: {corpo[:300]}")
        return response.json() if response.content else {}

    # -- pastas -----------------------------------------------------------------

    def _find_child(self, parent_id: str, name: str) -> Optional[str]:
        cached = self._folder_cache.get((parent_id, name))
        if cached:
            return cached
        escaped = name.replace("'", "\\'")
        query = (f"'{parent_id}' in parents and name = '{escaped}' and "
                 f"mimeType = '{FOLDER_MIME}' and trashed = false")
        data = self._request(
            "GET", f"{DRIVE_API}/files",
            headers=self._headers(),
            params={"q": query, "fields": "files(id,name)",
                    "supportsAllDrives": "true",
                    "includeItemsFromAllDrives": "true"})
        files = data.get("files") or []
        if not files:
            return None
        self._folder_cache[(parent_id, name)] = files[0]["id"]
        return files[0]["id"]

    def _ensure_folder(self, parent_id: str, name: str) -> str:
        existing = self._find_child(parent_id, name)
        if existing:
            return existing
        created = self._request(
            "POST", f"{DRIVE_API}/files",
            headers=self._headers(**{"Content-Type": "application/json"}),
            params={"fields": "id", "supportsAllDrives": "true"},
            json={"name": name, "mimeType": FOLDER_MIME,
                  "parents": [parent_id]})
        self._folder_cache[(parent_id, name)] = created["id"]
        return created["id"]

    def ensure_case_folders(self, case_id: str) -> str:
        processing = self._ensure_folder(self.root_folder_id,
                                         "01_EM_PROCESSAMENTO")
        case_folder = self._ensure_folder(processing, case_id)
        for sub in CASE_SUBFOLDERS:
            self._ensure_folder(case_folder, sub)
        return case_folder

    # -- arquivos ------------------------------------------------------------------

    def store_file(self, case_id: str, subfolder: str,
                   local_path: str | Path) -> StoredFile:
        src = Path(local_path)
        if not src.exists():
            raise DriveError(f"Arquivo inexistente: {src}")
        digest = sha256_file(src)
        case_folder = self.ensure_case_folders(case_id)
        folder_id = self._ensure_folder(case_folder, subfolder)

        existing = self._find_file(folder_id, src.name)
        if existing and (existing.get("appProperties") or {}).get(
                "sha256") == digest:
            # mesmo conteúdo já enviado: não duplica binário
            return self._stored(existing, digest, src, folder_id)

        metadata = {
            "name": src.name,
            "parents": [folder_id],
            "appProperties": {"sha256": digest, "case_id": case_id},
        }
        created = self._request(
            "POST", f"{DRIVE_API}/files",
            headers=self._headers(**{"Content-Type": "application/json"}),
            params={"fields": "id", "supportsAllDrives": "true"},
            json=metadata)
        file_id = created["id"]
        uploaded = self._request(
            "PATCH", f"{DRIVE_UPLOAD_API}/files/{file_id}",
            headers=self._headers(**{
                "Content-Type": _mime_for(src)}),
            params={"uploadType": "media",
                    "fields": "id,name,size,webViewLink,appProperties",
                    "supportsAllDrives": "true"},
            content=src.read_bytes())
        return self._stored(uploaded, digest, src, folder_id)

    def _find_file(self, folder_id: str, name: str) -> Optional[dict]:
        escaped = name.replace("'", "\\'")
        query = (f"'{folder_id}' in parents and name = '{escaped}' and "
                 f"trashed = false")
        data = self._request(
            "GET", f"{DRIVE_API}/files",
            headers=self._headers(),
            params={"q": query,
                    "fields": "files(id,name,size,webViewLink,appProperties)",
                    "supportsAllDrives": "true",
                    "includeItemsFromAllDrives": "true"})
        files = data.get("files") or []
        return files[0] if files else None

    def _stored(self, file_data: dict, digest: str, src: Path,
                folder_id: str) -> StoredFile:
        file_id = file_data["id"]
        return StoredFile(
            logical_path=f"{folder_id}/{src.name}",
            file_id=file_id,
            sha256=digest,
            size_bytes=int(file_data.get("size") or src.stat().st_size),
            restricted_link=(file_data.get("webViewLink")
                             or self.get_restricted_link(file_id)),
            link_is_real=True,
        )

    def get_restricted_link(self, file_id: str) -> str:
        """Link de visualização. O acesso continua restrito a quem já tem
        permissão na pasta — nenhuma permissão é criada por este cliente."""
        return f"https://drive.google.com/file/d/{file_id}/view"

    # -- leitura do que Guilherme enviou ---------------------------------------------

    def list_reference_models(self) -> list[RemoteFile]:
        """Modelos aprovados na pasta de referências, na raiz do Drive."""
        pasta = self._find_child(self.root_folder_id,
                                 "00_REFERENCIAS_E_MODELOS")
        if not pasta:
            raise DriveError(
                "Pasta '00_REFERENCIAS_E_MODELOS' não encontrada dentro de "
                f"{self.root_folder_id}. Crie-a na raiz FABLE_EIXO e envie "
                "os modelos aprovados para lá.")
        return self._listar_pasta(pasta)

    def list_files(self, case_id: str, subfolder: str) -> list[RemoteFile]:
        """Lista o que foi enviado à pasta do caso (modo assistido)."""
        case_folder = self.ensure_case_folders(case_id)
        folder_id = self._ensure_folder(case_folder, subfolder)
        return self._listar_pasta(folder_id)

    def _listar_pasta(self, folder_id: str) -> list[RemoteFile]:
        data = self._request(
            "GET", f"{DRIVE_API}/files",
            headers=self._headers(),
            params={"q": f"'{folder_id}' in parents and trashed = false",
                    "fields": "files(id,name,mimeType,size)",
                    "orderBy": "name",
                    "supportsAllDrives": "true",
                    "includeItemsFromAllDrives": "true"})
        return [
            RemoteFile(file_id=f["id"], name=f["name"],
                       mime_type=f.get("mimeType", ""),
                       size_bytes=int(f.get("size") or 0))
            for f in (data.get("files") or [])
            if f.get("mimeType") != FOLDER_MIME
        ]

    def download(self, file_id: str) -> bytes:
        response = self._client.get(
            f"{DRIVE_API}/files/{file_id}",
            headers=self._headers(),
            params={"alt": "media", "supportsAllDrives": "true"})
        if response.status_code >= 400:
            raise DriveError(
                f"Falha ao baixar {file_id} do Drive "
                f"({response.status_code}): {response.text[:200]}")
        return response.content


def _mime_for(path: Path) -> str:
    guessed, _ = mimetypes.guess_type(str(path))
    return guessed or "application/octet-stream"
