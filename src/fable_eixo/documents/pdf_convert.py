"""Conversão DOCX→PDF e inspeção (§14).

Ordem de preferência: 1) LibreOffice headless (contêiner cloud);
2) exportação via Google Drive/Docs somente com fidelidade comprovada;
3) sem opção gratuita fiel → ``BLOCKED_PDF_RUNTIME`` (DOCX entregue como
rascunho, PDF nunca representado como validado).

Conversão tecnicamente bem-sucedida ≠ fidelidade aprovada: a inspeção
mecânica (páginas, vazias, integridade) é registrada e a aprovação visual
final é humana.
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from pypdf import PdfReader

from ..domain.errors import BlockedPdfRuntime

CONVERT_TIMEOUT_SECONDS = 180


def soffice_available() -> bool:
    return shutil.which("soffice") is not None


def convert_docx_to_pdf(docx_path: str | Path, out_dir: str | Path) -> Path:
    """Converte via LibreOffice headless. Levanta BLOCKED_PDF_RUNTIME se o
    conversor não estiver disponível ou falhar."""
    docx = Path(docx_path)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    if not soffice_available():
        raise BlockedPdfRuntime(
            "LibreOffice headless indisponível neste runtime. O DOCX é "
            "entregue como rascunho; o PDF não foi gerado nem validado.",
            requirement="soffice",
        )
    # Perfil de usuário dedicado: evita conflito/perfil corrompido em
    # contêiner (execução como serviço). Exige o pacote libreoffice-writer
    # (filtros de importação DOCX), não apenas o core.
    profile = out / ".lo_profile"
    result = subprocess.run(
        ["soffice", "--headless",
         f"-env:UserInstallation=file://{profile.resolve()}",
         "--convert-to", "pdf", "--outdir", str(out.resolve()),
         str(docx.resolve())],
        capture_output=True, timeout=CONVERT_TIMEOUT_SECONDS,
    )
    pdf_path = out / (docx.stem + ".pdf")
    if result.returncode != 0 or not pdf_path.exists():
        raise BlockedPdfRuntime(
            "Falha na conversão DOCX→PDF pelo LibreOffice headless.",
            returncode=result.returncode,
            stderr=result.stderr.decode(errors="replace")[:500],
        )
    return pdf_path


@dataclass
class PdfInspection:
    page_count: int
    empty_pages: list[int] = field(default_factory=list)
    is_valid_pdf: bool = True
    notes: list[str] = field(default_factory=list)


def inspect_pdf(pdf_path: str | Path,
                expected_min_pages: int = 1) -> PdfInspection:
    """Inspeção página a página: integridade, contagem e páginas vazias."""
    reader = PdfReader(str(pdf_path))
    empty: list[int] = []
    for i, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        has_images = bool(getattr(page, "images", []))
        if not text and not has_images:
            empty.append(i)
    notes = []
    if len(reader.pages) < expected_min_pages:
        notes.append(
            f"PDF tem {len(reader.pages)} página(s); esperado mínimo "
            f"{expected_min_pages}.")
    return PdfInspection(
        page_count=len(reader.pages),
        empty_pages=empty,
        is_valid_pdf=True,
        notes=notes,
    )
