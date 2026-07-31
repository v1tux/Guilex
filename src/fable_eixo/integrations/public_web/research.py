"""Investigação de fontes públicas (§10).

Resultados de busca são meios de descoberta, não prova final: cada fonte é
registrada com URL final, domínio, título, tipo, responsável aparente,
data/hora, paráfrase, relação com a tese, confiança e vínculos de captura.

Divergência entre fontes sobre o mesmo campo material nunca é resolvida
silenciosamente: as duas origens são preservadas e o caso vai a
``BLOCKED_SOURCE_CONFLICT`` para decisão de Guilherme.
"""

from __future__ import annotations

import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Callable, Optional

from ...domain.errors import BlockedSourceConflict, FableError
from ...domain.schemas import (
    ConfidenceLevel,
    SourceRecord,
    SourceType,
    utcnow_iso,
)
from ...jobs.store import CaseStore, new_id

FETCH_TIMEOUT_SECONDS = 30


class SourceUnavailable(FableError):
    code = "FAILED_PUBLIC_RESEARCH"


@dataclass
class FetchResult:
    final_url: str
    status: int
    content: bytes
    content_type: str


Fetcher = Callable[[str], FetchResult]


def default_fetcher(url: str) -> FetchResult:
    """Fetch real por urllib (usado apenas no runtime cloud; testes usam
    fetchers de fixture)."""
    req = urllib.request.Request(url, headers={"User-Agent": "FableEixo/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT_SECONDS) as r:
            return FetchResult(
                final_url=r.geturl(), status=r.status, content=r.read(),
                content_type=r.headers.get("Content-Type", ""))
    except (urllib.error.URLError, TimeoutError) as exc:
        raise SourceUnavailable(
            "Fonte pública indisponível", url=url, reason=str(exc)) from exc


class ResearchService:
    def __init__(self, store: CaseStore,
                 fetcher: Optional[Fetcher] = None) -> None:
        self.store = store
        self.fetcher = fetcher or default_fetcher

    def register_source(
        self,
        case_id: str,
        url: str,
        source_type: SourceType,
        *,
        page_title: Optional[str] = None,
        apparent_owner: Optional[str] = None,
        excerpt_paraphrase: Optional[str] = None,
        thesis_relation: Optional[str] = None,
        confidence: ConfidenceLevel = ConfidenceLevel.MEDIA,
        fetch: bool = True,
    ) -> SourceRecord:
        final_url = url
        if fetch:
            result = self.fetcher(url)  # levanta SourceUnavailable se falhar
            if result.status >= 400:
                raise SourceUnavailable(
                    "Fonte pública indisponível", url=url,
                    status=result.status)
            final_url = result.final_url
        record = SourceRecord(
            source_id=new_id("SRC"),
            case_id=case_id,
            final_url=final_url,
            domain=urllib.parse.urlparse(final_url).netloc,
            page_title=page_title,
            source_type=source_type,
            apparent_owner=apparent_owner,
            accessed_at=utcnow_iso(),
            relevant_excerpt_paraphrase=excerpt_paraphrase,
            thesis_relation=thesis_relation,
            confidence=confidence,
        )
        self.store.put_record(case_id, "source", record.source_id,
                              record.model_dump(mode="json"))
        return record

    # -- conflito entre fontes -----------------------------------------------------

    def assert_field_consistency(self, case_id: str, field_name: str,
                                 claims: list[tuple[str, str]]) -> str:
        """``claims``: lista de (source_id, valor) para o mesmo campo
        material. Valores distintos → conflito registrado + bloqueio."""
        values = {v.strip() for _, v in claims if v and v.strip()}
        if len(values) <= 1:
            return next(iter(values), "")
        conflict = {
            "field": field_name,
            "claims": [{"source_id": s, "value": v} for s, v in claims],
            "detected_at": utcnow_iso(),
            "resolution": "PENDENTE_DECISAO_GUILHERME",
        }
        self.store.put_record(case_id, "source_conflict",
                              f"{field_name}-{new_id('CONF')}", conflict)
        raise BlockedSourceConflict(
            f"Fontes divergem sobre '{field_name}'. As duas origens foram "
            "preservadas; decisão humana necessária.",
            field=field_name,
            values=sorted(values),
        )
