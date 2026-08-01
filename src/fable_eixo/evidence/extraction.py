"""Extração determinística do texto dos materiais recebidos.

Sem isto, o Fable recebe apenas metadados (hash, tamanho, MIME) e não tem
como apurar fato nenhum sobre o conteúdo — restaria inventar, o que o
MANIS proíbe. A extração é trabalho determinístico do runtime; a leitura e
a interpretação continuam sendo do Fable.

O texto extraído é um **derivado**: não substitui nem altera o original,
tem hash próprio e aponta para a evidência de origem.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

MAX_CHARS = 200_000
# Abaixo disso por página, o PDF provavelmente é digitalizado (imagem).
MIN_CHARS_POR_PAGINA = 40


@dataclass
class ExtractionResult:
    text: str
    page_count: int
    char_count: int
    truncated: bool
    needs_ocr: bool
    note: str

    def to_dict(self) -> dict:
        return {
            "text": self.text,
            "page_count": self.page_count,
            "char_count": self.char_count,
            "truncated": self.truncated,
            "needs_ocr": self.needs_ocr,
            "note": self.note,
        }


def extract_pdf_text(path: str | Path) -> ExtractionResult:
    """Extrai o texto embutido do PDF. Não faz OCR.

    PDF digitalizado (sem texto embutido) é reportado com
    ``needs_ocr=True`` e nota explícita, em vez de devolver texto vazio
    como se o documento não tivesse conteúdo.
    """
    reader = PdfReader(str(path))
    paginas = []
    for numero, pagina in enumerate(reader.pages, start=1):
        conteudo = (pagina.extract_text() or "").strip()
        paginas.append(f"--- página {numero} ---\n{conteudo}")
    texto = "\n\n".join(paginas).strip()

    truncado = len(texto) > MAX_CHARS
    if truncado:
        texto = texto[:MAX_CHARS] + "\n\n[...texto truncado...]"

    total_paginas = len(reader.pages) or 1
    sem_texto = len(texto.replace("--- página", "").strip()) < (
        MIN_CHARS_POR_PAGINA * total_paginas)

    if sem_texto:
        nota = ("Sem texto extraível — o documento provavelmente é "
                "digitalizado (imagem). Este runtime não executa OCR: o "
                "conteúdo precisa ser fornecido de outra forma antes de "
                "sustentar qualquer fato.")
    elif truncado:
        nota = (f"Texto extraído e truncado em {MAX_CHARS} caracteres; "
                "o original permanece íntegro.")
    else:
        nota = "Texto embutido extraído integralmente (sem OCR)."

    return ExtractionResult(
        text=texto,
        page_count=len(reader.pages),
        char_count=len(texto),
        truncated=truncado,
        needs_ocr=sem_texto,
        note=nota,
    )


def extract_text(path: str | Path, mime_type: str) -> ExtractionResult | None:
    """Extrai texto quando o formato permite. Retorna ``None`` quando não
    há extração possível (por exemplo, imagens sem OCR disponível)."""
    if mime_type == "application/pdf":
        return extract_pdf_text(path)
    if mime_type in ("text/plain", "text/csv"):
        conteudo = Path(path).read_text("utf-8", errors="replace")
        truncado = len(conteudo) > MAX_CHARS
        return ExtractionResult(
            text=conteudo[:MAX_CHARS], page_count=1,
            char_count=min(len(conteudo), MAX_CHARS), truncated=truncado,
            needs_ocr=False, note="Arquivo de texto lido diretamente.")
    return None
