"""Evidências: captura integral imutável + derivados vinculados (§10).

Regras aplicadas:
- a captura integral é registrada primeiro, com URL, título, data/hora e
  SHA-256, e é imutável;
- recortes/redações/OCR são derivados com hash próprio e ``derived_from``;
- um derivado nunca substitui, sobrescreve ou apaga o original.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PIL import Image

from ..domain.errors import FableError
from ..domain.schemas import EvidenceItem, EvidenceKind, MaterialClass, utcnow_iso
from ..jobs.store import CaseStore, new_id
from .hashing import sha256_file


class ImmutableEvidenceError(FableError):
    code = "IMMUTABLE_EVIDENCE_VIOLATION"


class EvidenceRegistry:
    def __init__(self, store: CaseStore, evidence_root: str | Path) -> None:
        self.store = store
        self.root = Path(evidence_root)
        self.root.mkdir(parents=True, exist_ok=True)

    # -- captura integral -------------------------------------------------------

    def register_integral_capture(
        self,
        case_id: str,
        image_path: str | Path,
        *,
        url: str,
        page_title: str,
        source_id: Optional[str] = None,
        description: str = "",
        origin_class: MaterialClass = MaterialClass.INPI_PUBLIC_SOURCE,
    ) -> EvidenceItem:
        path = Path(image_path)
        if not path.exists():
            raise FableError("Arquivo de captura inexistente", path=str(path))
        evidence = EvidenceItem(
            evidence_id=new_id("EVD"),
            case_id=case_id,
            kind=EvidenceKind.INTEGRAL_CAPTURE,
            description=description or f"Captura integral: {page_title}",
            file_name=path.name,
            mime_type="image/png",
            size_bytes=path.stat().st_size,
            sha256=sha256_file(path),
            storage_path=str(path),
            origin_class=origin_class,
            source_id=source_id,
            captured_at=utcnow_iso(),
            url=url,
            immutable=True,
        )
        self.store.put_record(case_id, "evidence", evidence.evidence_id,
                              evidence.model_dump(mode="json"))
        return evidence

    # -- derivados ---------------------------------------------------------------

    def create_crop(
        self,
        original: EvidenceItem,
        box: tuple[int, int, int, int],
        *,
        description: str,
    ) -> EvidenceItem:
        """Gera recorte derivado legível. Nunca altera o original."""
        self._assert_integral(original)
        src = Path(original.storage_path)
        original_hash_before = sha256_file(src)
        out_path = self.root / f"{original.evidence_id}_crop_{new_id('C')}.png"
        with Image.open(src) as img:
            cropped = img.crop(box)
            if cropped.width < 50 or cropped.height < 20:
                raise FableError(
                    "Recorte pequeno demais para ser legível",
                    width=cropped.width, height=cropped.height)
            cropped.save(out_path, "PNG")
        # invariante: o original permanece byte a byte idêntico
        if sha256_file(src) != original_hash_before:
            raise ImmutableEvidenceError(
                "O arquivo original foi alterado durante o recorte")
        return self._register_derived(
            original, out_path, EvidenceKind.DERIVED_CROP, description,
            transformation_note=f"Recorte da região {box} da captura integral",
        )

    def create_redacted_copy(
        self,
        original: EvidenceItem,
        boxes: list[tuple[int, int, int, int]],
        *,
        description: str,
        reason: str,
    ) -> EvidenceItem:
        """Cópia derivada com tarjas para ocultar dado pessoal irrelevante.
        O original integral é preservado em armazenamento restrito."""
        self._assert_integral(original)
        src = Path(original.storage_path)
        out_path = self.root / f"{original.evidence_id}_red_{new_id('R')}.png"
        with Image.open(src) as img:
            copy = img.copy()
            from PIL import ImageDraw
            draw = ImageDraw.Draw(copy)
            for box in boxes:
                draw.rectangle(box, fill=(0, 0, 0))
            copy.save(out_path, "PNG")
        return self._register_derived(
            original, out_path, EvidenceKind.DERIVED_REDACTION, description,
            transformation_note=f"Redação de {len(boxes)} região(ões): {reason}",
        )

    def _register_derived(self, original: EvidenceItem, path: Path,
                          kind: EvidenceKind, description: str,
                          transformation_note: str) -> EvidenceItem:
        derived = EvidenceItem(
            evidence_id=new_id("EVD"),
            case_id=original.case_id,
            kind=kind,
            description=description,
            file_name=path.name,
            mime_type="image/png",
            size_bytes=path.stat().st_size,
            sha256=sha256_file(path),
            storage_path=str(path),
            origin_class=original.origin_class,
            source_id=original.source_id,
            captured_at=original.captured_at,
            url=original.url,
            immutable=False,
            derived_from=original.evidence_id,
            transformation_note=transformation_note,
        )
        self.store.put_record(original.case_id, "evidence",
                              derived.evidence_id,
                              derived.model_dump(mode="json"))
        return derived

    @staticmethod
    def _assert_integral(original: EvidenceItem) -> None:
        if original.kind != EvidenceKind.INTEGRAL_CAPTURE:
            raise FableError(
                "Derivados só podem ser criados a partir da captura "
                "integral original",
                kind=original.kind.value,
            )
