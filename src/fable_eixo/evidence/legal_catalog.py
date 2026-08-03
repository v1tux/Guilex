"""Catálogo de referências jurídicas, legível pelo Fable.

O primeiro ensaio completo saiu **sem nenhuma fundamentação legal**: o
Fable relatou "nenhuma entrada VERIFICADA disponível nesta sessão". O
catálogo existia em `docs/LEGAL_REFERENCE_CATALOG.md` desde o começo, mas
ele não tinha ferramenta para lê-lo — e, corretamente, preferiu redigir sem
citação a inventar uma.

O catálogo em Markdown continua sendo a fonte única. Este módulo apenas o
lê, para que não exista uma segunda lista de fontes que possa divergir da
que os humanos revisam.

Duas regras que este módulo carrega:

* **Só entra em peça o que está `VERIFICADA`.** Os itens em quarentena são
  devolvidos com ``citable: False`` e o motivo — inclusive a transcrição
  atribuída a Denis Borges Barbosa, bloqueada por corrupção aparente do
  texto legado. Devolvê-los é transparência, não permissão.
* **A verificação é uma fotografia temporal.** Cada item vem com a data de
  consulta e o aviso de revalidação, porque "conferido em julho" não é
  "conferido hoje".
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

CATALOG_FILE = "docs/LEGAL_REFERENCE_CATALOG.md"

AVISO_REVALIDACAO = (
    "Fotografia temporal: conferida na data de consulta indicada. "
    "Revalidar na fonte antes da primeira peça real e sempre que houver "
    "indício de mudança.")


class LegalCatalogError(Exception):
    """Catálogo ausente ou ilegível."""


@dataclass
class LegalSource:
    source_id: str
    title: str
    url: Optional[str]
    subject: str
    checked_at: str
    validity_note: str
    citable: bool = True

    def to_dict(self) -> dict:
        return {"source_id": self.source_id, "title": self.title,
                "url": self.url, "subject": self.subject,
                "checked_at": self.checked_at,
                "validity_note": self.validity_note,
                "citable": self.citable}


@dataclass
class BlockedSource:
    source_id: str
    reference: str
    kind: str
    reason: str
    citable: bool = False

    def to_dict(self) -> dict:
        return {"source_id": self.source_id, "reference": self.reference,
                "kind": self.kind, "reason": self.reason,
                "citable": self.citable}


@dataclass
class Catalog:
    verified: list[LegalSource] = field(default_factory=list)
    blocked: list[BlockedSource] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "verified": [s.to_dict() for s in self.verified],
            "verified_count": len(self.verified),
            "blocked": [s.to_dict() for s in self.blocked],
            "blocked_count": len(self.blocked),
            "revalidation_warning": AVISO_REVALIDACAO,
            "rule": ("Somente itens com citable=true podem entrar em peça. "
                     "Os bloqueados aparecem aqui para você saber o que "
                     "está pendente e explicar a Guilherme — nunca para "
                     "serem citados."),
        }


def _linhas_da_tabela(bloco: str) -> list[list[str]]:
    linhas = []
    for linha in bloco.splitlines():
        linha = linha.strip()
        if not linha.startswith("|"):
            continue
        celulas = [c.strip() for c in linha.strip("|").split("|")]
        # cabeçalho e separador da tabela Markdown
        if not celulas or celulas[0] in ("ID", "") or set(celulas[0]) <= {"-"}:
            continue
        linhas.append(celulas)
    return linhas


def _secao(texto: str, titulo_contem: str) -> str:
    partes = re.split(r"^## ", texto, flags=re.MULTILINE)
    for parte in partes:
        if titulo_contem.lower() in parte.splitlines()[0].lower():
            return parte
    return ""


def load_catalog(repo_root: str | Path,
                 arquivo: str = CATALOG_FILE) -> Catalog:
    caminho = Path(repo_root) / arquivo
    if not caminho.exists():
        raise LegalCatalogError(
            f"Catálogo de referências não encontrado em {caminho}. Sem ele "
            "não há fonte liberada, e peça sem fundamentação é melhor que "
            "peça com citação inventada.")
    texto = caminho.read_text("utf-8")

    verificadas = []
    for celulas in _linhas_da_tabela(_secao(texto, "VERIFICADA")):
        if len(celulas) < 6:
            continue
        sid, titulo, url, assunto, data, validade = celulas[:6]
        verificadas.append(LegalSource(
            source_id=sid, title=titulo,
            url=url if url.startswith("http") else None,
            subject=assunto, checked_at=data, validity_note=validade))

    bloqueadas = []
    for celulas in _linhas_da_tabela(_secao(texto, "Quarentena")):
        if len(celulas) < 4:
            continue
        sid, referencia, tipo, observacao = celulas[:4]
        bloqueadas.append(BlockedSource(
            source_id=sid, reference=referencia, kind=tipo,
            reason=observacao.replace("**", "")))

    if not verificadas:
        raise LegalCatalogError(
            "Nenhuma fonte VERIFICADA encontrada no catálogo — confira o "
            f"formato da tabela em {arquivo}.")
    return Catalog(verified=verificadas, blocked=bloqueadas)
