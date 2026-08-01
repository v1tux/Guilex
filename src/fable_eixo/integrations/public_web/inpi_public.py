"""Consulta pública do INPI — dados do processo e imagem do sinal.

É a fonte original dos dados que o APOL espelha: número do processo,
marca, classe, titular, situação e a **imagem do sinal marcário** quando a
marca é figurativa ou mista. Tudo público, sem login e sem CAPTCHA.

A imagem da oponente é prova, não ilustração: por isso ela é baixada,
conferida byte a byte, hasheada e registrada como ``OFFICIAL_IMAGE`` com
URL de origem e data/hora. Nada de print solto colado na peça.

Sobre endereços e seletores: valem as mesmas regras da sessão do APOL —
este runtime foi construído sem acesso de rede ao INPI (a política do
ambiente de desenvolvimento recusa toda conexão externa), então **nada é
presumido**. O mapa fica em ``config/inpi_public_map.json``, começa vazio e
falha de forma explícita até ser preenchido a partir de uma execução real.

O runtime coleta e prova a procedência. Julgar semelhança entre sinais é
trabalho do Fable e de Guilherme, não deste módulo.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import httpx

TIMEOUT_SECONDS = 60
# Uma imagem de marca não passa disso; acima é engano de URL ou armadilha.
MAX_IMAGE_BYTES = 10 * 1024 * 1024

# Assinatura real do arquivo. O tipo declarado pelo servidor não basta: a
# falha comum é responder 200 com uma página de erro em HTML, que salva
# como "imagem" e vira prova de nada.
IMAGE_MAGIC: tuple[tuple[bytes, str], ...] = (
    (b"\x89PNG\r\n\x1a\n", "image/png"),
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"GIF87a", "image/gif"),
    (b"GIF89a", "image/gif"),
    (b"BM", "image/bmp"),
    (b"II*\x00", "image/tiff"),
    (b"MM\x00*", "image/tiff"),
)

MAP_FILE = "config/inpi_public_map.json"

# Campos que a peça pode citar do processo. O que não estiver aqui não é
# lido, e o que vier vazio vira None com registro do que faltou.
CAMPOS_DO_PROCESSO = (
    "numero_processo", "marca", "apresentacao", "natureza", "situacao",
    "titular", "classe_nice", "especificacao", "data_deposito",
)


class InpiPublicError(Exception):
    """Falha de consulta pública ou material que não confere."""


@dataclass
class DownloadedImage:
    """Imagem oficial do sinal, com a procedência que a torna prova."""

    content: bytes = field(repr=False)
    mime_type: str
    sha256: str
    size_bytes: int
    source_url: str
    retrieved_at: str

    def to_evidence(self) -> dict:
        """Payload para registro como evidência ``OFFICIAL_IMAGE``."""
        return {
            "kind": "OFFICIAL_IMAGE",
            "mime_type": self.mime_type,
            "sha256": self.sha256,
            "size_bytes": self.size_bytes,
            "source_url": self.source_url,
            "retrieved_at": self.retrieved_at,
        }


@dataclass
class MarkRecord:
    """Dados do processo como constam na base pública."""

    source_url: str
    retrieved_at: str
    raw_sha256: str
    fields: dict = field(default_factory=dict)
    missing_fields: list[str] = field(default_factory=list)
    image: Optional[DownloadedImage] = None

    def to_dict(self) -> dict:
        return {
            "source_url": self.source_url,
            "retrieved_at": self.retrieved_at,
            "raw_sha256": self.raw_sha256,
            "fields": self.fields,
            "missing_fields": self.missing_fields,
            "image": self.image.to_evidence() if self.image else None,
        }


def sniff_image_type(conteudo: bytes) -> Optional[str]:
    for assinatura, mime in IMAGE_MAGIC:
        if conteudo.startswith(assinatura):
            return mime
    return None


def load_map(repo_root: str | Path, arquivo: str = MAP_FILE) -> dict:
    caminho = Path(repo_root) / arquivo
    if not caminho.exists():
        raise InpiPublicError(
            f"Mapa da busca pública ausente: {caminho}. Ele é preenchido a "
            "partir de uma execução real, nunca presumido.",
            )
    return json.loads(caminho.read_text("utf-8"))


def _agora() -> str:
    return datetime.now(timezone.utc).isoformat()


class InpiPublicClient:
    def __init__(self, transport: Optional[httpx.BaseTransport] = None,
                 mapa: Optional[dict] = None) -> None:
        self.mapa = mapa or {}
        self._client = httpx.Client(timeout=TIMEOUT_SECONDS,
                                    transport=transport,
                                    follow_redirects=True)

    def close(self) -> None:
        self._client.close()

    # -- imagem do sinal -----------------------------------------------------

    def download_mark_image(self, url: str) -> DownloadedImage:
        """Baixa a imagem oficial do sinal e comprova que é uma imagem."""
        if not url:
            raise InpiPublicError(
                "URL da imagem do sinal não informada. Marca nominativa não "
                "tem imagem — nesse caso não há o que baixar, e a ausência "
                "precisa ficar registrada como ausência.")
        try:
            resposta = self._client.get(url)
        except httpx.HTTPError as exc:
            raise InpiPublicError(
                f"Não foi possível baixar a imagem do sinal: {exc}") from exc
        if resposta.status_code >= 400:
            raise InpiPublicError(
                f"INPI respondeu {resposta.status_code} ao baixar a imagem "
                f"do sinal ({url}).")

        conteudo = resposta.content
        if not conteudo:
            raise InpiPublicError(
                f"A imagem do sinal veio vazia ({url}); arquivo de zero byte "
                "não prova nada.")
        if len(conteudo) > MAX_IMAGE_BYTES:
            raise InpiPublicError(
                f"Imagem do sinal maior que o limite de "
                f"{MAX_IMAGE_BYTES // (1024 * 1024)} MB — confirme a URL.")

        mime = sniff_image_type(conteudo)
        if mime is None:
            declarado = resposta.headers.get("content-type", "não informado")
            raise InpiPublicError(
                "O conteúdo baixado não é uma imagem (o servidor declarou "
                f"'{declarado}'). O caso comum é o INPI devolver uma página "
                "de erro com status 200; guardar isso como prova da marca "
                "seria falsificar a evidência.")

        return DownloadedImage(
            content=conteudo,
            mime_type=mime,
            sha256=hashlib.sha256(conteudo).hexdigest(),
            size_bytes=len(conteudo),
            source_url=str(resposta.url),
            retrieved_at=_agora(),
        )

    # -- dados do processo ---------------------------------------------------

    def parse_process_fields(self, dados: dict, source_url: str,
                             bruto: str) -> MarkRecord:
        """Normaliza os campos do processo, marcando o que não veio.

        Recebe o dicionário já extraído da página: a extração em si depende
        do mapa de seletores, que só é preenchido contra a página real.
        """
        campos, ausentes = {}, []
        for nome in CAMPOS_DO_PROCESSO:
            valor = dados.get(nome)
            if isinstance(valor, str):
                valor = valor.strip()
            if valor in (None, "", []):
                campos[nome] = None
                ausentes.append(nome)
            else:
                campos[nome] = valor
        return MarkRecord(
            source_url=source_url,
            retrieved_at=_agora(),
            raw_sha256=hashlib.sha256(bruto.encode("utf-8")).hexdigest(),
            fields=campos,
            missing_fields=ausentes,
        )

    def process_url(self, numero_processo: str) -> str:
        modelo = (self.mapa.get("urls") or {}).get("process_detail")
        if not modelo:
            raise InpiPublicError(
                f"URL 'process_detail' não mapeada em {MAP_FILE}. Nenhum "
                "endereço do INPI é presumido por este runtime.")
        return modelo.replace("{numero}", numero_processo)
