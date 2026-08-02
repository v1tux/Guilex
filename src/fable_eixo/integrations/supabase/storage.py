"""Armazenamento de artefatos no Supabase Storage.

Substitui o Google Drive para guardar o que o sistema **produz** (DOCX,
PDF, relatório de validação). O Drive continua servindo para o que
Guilherme **envia**.

Por que a troca: conta de serviço do Google não tem cota de armazenamento
própria e não grava em Drive pessoal — o ensaio de 01/08/2026 redigiu a
peça inteira e só descobriu isso na hora de guardar o arquivo. A saída pelo
Google seria OAuth de usuário, com uma dança de credenciais no navegador. O
Supabase já está conectado e já tem armazenamento; o balde é criado pelo
próprio runtime, então não sobra nenhum passo manual.

Os links são **assinados e expiram**. Nenhum arquivo é público, em nenhum
momento: o balde nasce privado e o runtime não expõe rota que o torne
público.
"""

from __future__ import annotations

import mimetypes
from pathlib import Path
from typing import Optional

import httpx

from ...evidence.hashing import sha256_file
from ..google_drive.client import (
    CASE_SUBFOLDERS,
    DriveClient,
    DriveError,
    RemoteFile,
    StoredFile,
)

REQUEST_TIMEOUT_SECONDS = 120
BUCKET = "fable-artifacts"
# Uma hora: tempo de sobra para Guilherme abrir e baixar, curto o bastante
# para um link vazado não virar acesso permanente.
SIGNED_URL_TTL_SECONDS = 3600
CASE_PREFIX = "casos"


class SupabaseStorage(DriveClient):
    """Guarda artefatos do caso e devolve link assinado de curta duração."""

    def __init__(self, url: str, service_role_key: str,
                 transport: Optional[httpx.BaseTransport] = None,
                 bucket: str = BUCKET) -> None:
        self.base = url.rstrip("/")
        self.bucket = bucket
        self._public_base = f"{self.base}/storage/v1"
        self._client = httpx.Client(
            base_url=self._public_base,
            headers={
                "apikey": service_role_key,
                "Authorization": f"Bearer {service_role_key}",
            },
            timeout=REQUEST_TIMEOUT_SECONDS,
            transport=transport,
        )

    def close(self) -> None:
        self._client.close()

    # -- balde ---------------------------------------------------------------

    def ensure_bucket(self) -> dict:
        """Cria o balde privado se ainda não existir.

        Feito pelo runtime de propósito: era mais um passo manual na conta
        de Guilherme, e passo manual esquecido vira falha no fim do caso.
        """
        resposta = self._client.get(f"/bucket/{self.bucket}")
        if resposta.status_code == 200:
            dados = resposta.json()
            if dados.get("public"):
                raise DriveError(
                    f"O balde '{self.bucket}' está público. Artefato de caso "
                    "não pode ficar acessível por URL adivinhável — torne-o "
                    "privado no painel do Supabase antes de seguir.")
            return {"created": False, "bucket": self.bucket}

        criacao = self._client.post("/bucket", json={
            "id": self.bucket, "name": self.bucket, "public": False})
        if criacao.status_code >= 400:
            raise DriveError(
                f"Não foi possível criar o balde '{self.bucket}' "
                f"({criacao.status_code}): {criacao.text[:200]}")
        return {"created": True, "bucket": self.bucket}

    def check_access(self) -> dict:
        return self.ensure_bucket()

    # -- contrato DriveClient ------------------------------------------------

    def ensure_case_folders(self, case_id: str) -> str:
        """Storage é chave/valor: não há pasta a criar, o caminho basta."""
        return f"{CASE_PREFIX}/{case_id}"

    def store_file(self, case_id: str, subfolder: str,
                   local_path: str | Path) -> StoredFile:
        origem = Path(local_path)
        if not origem.exists():
            raise DriveError(f"Arquivo inexistente: {origem}")
        if subfolder not in CASE_SUBFOLDERS:
            raise DriveError(
                f"Subpasta desconhecida: {subfolder!r}. Aceitas: "
                f"{list(CASE_SUBFOLDERS)}")

        digest = sha256_file(origem)
        caminho = f"{CASE_PREFIX}/{case_id}/{subfolder}/{origem.name}"
        conteudo = origem.read_bytes()
        mime = mimetypes.guess_type(origem.name)[0] or \
            "application/octet-stream"

        resposta = self._client.post(
            f"/object/{self.bucket}/{caminho}",
            content=conteudo,
            headers={"Content-Type": mime,
                     # reenvio do mesmo artefato sobrescreve em vez de
                     # duplicar; o hash abaixo é quem identifica a versão
                     "x-upsert": "true"})
        if resposta.status_code >= 400:
            raise DriveError(
                f"Supabase Storage recusou a gravação de {origem.name} "
                f"({resposta.status_code}): {resposta.text[:200]}")

        return StoredFile(
            logical_path=caminho,
            file_id=caminho,
            sha256=digest,
            size_bytes=len(conteudo),
            restricted_link=self.get_restricted_link(caminho),
            link_is_real=True,
        )

    def get_restricted_link(self, file_id: str) -> str:
        """Link assinado e temporário. Nunca público."""
        resposta = self._client.post(
            f"/object/sign/{self.bucket}/{file_id}",
            json={"expiresIn": SIGNED_URL_TTL_SECONDS})
        if resposta.status_code >= 400:
            raise DriveError(
                f"Não foi possível assinar o link de {file_id} "
                f"({resposta.status_code}): {resposta.text[:200]}")
        assinado = resposta.json().get("signedURL") or \
            resposta.json().get("signedUrl")
        if not assinado:
            raise DriveError(
                f"Supabase não devolveu URL assinada para {file_id}; sem "
                "ela não há link legítimo a entregar.")
        return f"{self._public_base}{assinado}" if assinado.startswith("/") \
            else assinado

    def list_files(self, case_id: str, subfolder: str) -> list[RemoteFile]:
        prefixo = f"{CASE_PREFIX}/{case_id}/{subfolder}"
        resposta = self._client.post(
            f"/object/list/{self.bucket}",
            json={"prefix": prefixo, "limit": 200})
        if resposta.status_code >= 400:
            raise DriveError(
                f"Não foi possível listar {prefixo} "
                f"({resposta.status_code}): {resposta.text[:200]}")
        arquivos = []
        for item in resposta.json():
            nome = item.get("name")
            if not nome or item.get("id") is None:
                continue  # entrada de "pasta" virtual, não é arquivo
            metadata = item.get("metadata") or {}
            arquivos.append(RemoteFile(
                file_id=f"{prefixo}/{nome}",
                name=nome,
                mime_type=metadata.get("mimetype")
                or "application/octet-stream",
                size_bytes=int(metadata.get("size") or 0)))
        return arquivos

    def download(self, file_id: str) -> bytes:
        resposta = self._client.get(f"/object/{self.bucket}/{file_id}")
        if resposta.status_code >= 400:
            raise DriveError(
                f"Não foi possível baixar {file_id} "
                f"({resposta.status_code}): {resposta.text[:200]}")
        return resposta.content
