"""Validação determinística (§15.1).

Cada verificação gera ``ValidationFinding`` com severidade. Gate: somente
peça sem BLOCKER/HIGH pode receber ``AGUARDANDO_VALIDACAO_HUMANA`` — e mesmo
assim nunca é classificada como assinada ou protocolável.
"""

from __future__ import annotations

import re
import zipfile
from pathlib import Path

from docx import Document
from PIL import Image

from ..domain.schemas import (
    DraftPayload,
    EvidenceItem,
    Severity,
    ValidationFinding,
)
from ..jobs.store import CaseStore, new_id
from .legal_catalog import LegalCatalog
from ..documents.docx_builder import (
    LETTERHEAD_STATUS_FILE,
    STATUS_LINE,
    letterhead_validated,
)
from ..documents.office_config import OfficeConfig
from ..documents.pdf_convert import PdfInspection
from ..security.redaction import redact

# Placeholders não resolvidos: [ALGO], {{algo}}, <ALGO>, TODO/FIXME.
_PLACEHOLDER_PATTERNS = [
    re.compile(r"\[[A-ZÀ-Ü][A-ZÀ-Ü0-9 _/-]{2,}\]"),
    re.compile(r"\{\{[^}]+\}\}"),
    re.compile(r"(?i)\b(TODO|FIXME|XXX|PREENCHER|INSERIR AQUI)\b"),
]

_SECRET_PATTERNS = [
    re.compile(r"eyJ[A-Za-z0-9_\-]{10,}\."),
    re.compile(r"(?i)(api[_-]?key|service_role|senha|password)\s*[:=]"),
]


class DeterministicValidator:
    def __init__(self, store: CaseStore,
                 catalog: LegalCatalog | None = None,
                 office: OfficeConfig | None = None,
                 letterhead_file=LETTERHEAD_STATUS_FILE) -> None:
        self.store = store
        self.catalog = catalog or LegalCatalog()
        self.office = office or OfficeConfig.load()
        self.letterhead_file = letterhead_file

    # ------------------------------------------------------------------

    def validate_case(
        self,
        case_id: str,
        payload: DraftPayload,
        docx_path: str | Path | None = None,
        pdf_inspection: PdfInspection | None = None,
        expected_pages: int | None = None,
    ) -> list[ValidationFinding]:
        findings: list[ValidationFinding] = []

        def add(severity: Severity, category: str, message: str,
                check: str, location: str | None = None) -> None:
            f = ValidationFinding(
                finding_id=new_id("FND"), case_id=case_id,
                severity=severity, category=category,
                message=redact(message), location=location, check_name=check)
            findings.append(f)
            self.store.put_record(case_id, "finding", f.finding_id,
                                  f.model_dump(mode="json"))

        case = self.store.get_case(case_id)
        evidence = {e["evidence_id"]: e
                    for e in self.store.get_records(case_id, "evidence")}
        facts = self.store.get_records(case_id, "fact")

        # 1. consistência do número de processo
        if case is not None:
            proc = case.intake.process_number
            header_text = " ".join(
                f"{h.label} {h.value}" for h in payload.header_table)
            if proc and proc not in header_text:
                add(Severity.BLOCKER, "consistencia",
                    f"Número do processo {proc} ausente da tabela de "
                    "cabeçalho da peça.", "process_number_consistency")

        # 2. partes consistentes (Oposta = cliente)
        if case is not None:
            client = case.intake.client_party_name
            if client and client not in payload.qualification_paragraph:
                add(Severity.HIGH, "consistencia",
                    "Qualificação não menciona a parte cliente informada "
                    f"no intake ({client}).", "party_consistency")

        # 3. placeholders (data por extenso pendente é BLOCKER)
        all_text = self._payload_text(payload)
        for pattern in _PLACEHOLDER_PATTERNS:
            for match in pattern.findall(all_text):
                add(Severity.BLOCKER, "placeholder",
                    f"Placeholder não resolvido: {match}",
                    "placeholder_scan")

        # 4. fatos materiais sem evidência
        for f in facts:
            needs = f["fact_type"] in ("FATO_COMPROVADO", "ALEGACAO_CLIENTE",
                                       "ALEGACAO_OPOENTE")
            if needs and not f.get("evidence_refs"):
                add(Severity.BLOCKER, "evidencia",
                    f"Fato {f['fact_id']} sem evidência vinculada: "
                    f"{f['statement'][:80]}", "fact_evidence_link")

        # 5. referências de evidência existentes + arquivos presentes + hash
        for section in list(payload.sections) + [payload.requests_section]:
            for para in section.paragraphs:
                for ref in para.evidence_refs:
                    if ref not in evidence:
                        add(Severity.BLOCKER, "evidencia",
                            f"Parágrafo referencia evidência inexistente "
                            f"{ref}.", "evidence_ref_exists",
                            location=section.heading)
            for img in section.images:
                ev = evidence.get(img.evidence_id)
                if ev is None:
                    add(Severity.BLOCKER, "evidencia",
                        f"Imagem referencia evidência inexistente "
                        f"{img.evidence_id}.", "image_evidence_exists",
                        location=section.heading)
                    continue
                p = Path(ev["storage_path"])
                if not p.exists():
                    add(Severity.BLOCKER, "evidencia",
                        f"Arquivo da evidência {img.evidence_id} ausente.",
                        "evidence_file_exists")
                elif not ev.get("sha256"):
                    add(Severity.BLOCKER, "evidencia",
                        f"Evidência {img.evidence_id} sem hash registrado.",
                        "evidence_hash_registered")

        # 6. citações — somente VERIFICADA
        for cit in payload.citations:
            if not self.catalog.is_citable(cit.catalog_ref):
                add(Severity.BLOCKER, "citacao",
                    f"Citação {cit.citation_id} usa referência "
                    f"{cit.catalog_ref} com status "
                    f"{self.catalog.status_of(cit.catalog_ref)} — somente "
                    "VERIFICADA pode entrar na peça.",
                    "citation_status_check")

        # 7. dados oficiais confirmados
        if self.office.blocks_final:
            add(Severity.HIGH, "configuracao",
                "Dados oficiais do escritório ainda não confirmados por "
                "Guilherme (validation_status != CONFIRMED_BY_GUILHERME): "
                "apenas rascunho técnico é permitido.",
                "office_data_confirmed")

        # 8. timbre validado
        if not letterhead_validated(self.letterhead_file):
            add(Severity.HIGH, "timbre",
                "Timbre canônico não validado "
                "(BLOCKED_MISSING_OR_INVALID_LETTERHEAD): saída permitida "
                "somente como rascunho técnico.", "letterhead_validated")

        # 9. DOCX íntegro + imagens sem deformação + status humano presente
        if docx_path is not None:
            findings.extend(self._check_docx(case_id, Path(docx_path), add))

        # 10. PDF íntegro / páginas
        if pdf_inspection is not None:
            if pdf_inspection.empty_pages:
                add(Severity.HIGH, "pdf",
                    f"PDF contém página(s) vazia(s): "
                    f"{pdf_inspection.empty_pages}", "pdf_empty_pages")
            if expected_pages and pdf_inspection.page_count != expected_pages:
                add(Severity.HIGH, "pdf",
                    f"PDF tem {pdf_inspection.page_count} páginas; "
                    f"esperadas {expected_pages}.", "pdf_page_count")

        # 11. segredos em artefatos
        for pattern in _SECRET_PATTERNS:
            if pattern.search(all_text):
                add(Severity.BLOCKER, "seguranca",
                    "Padrão de segredo detectado no conteúdo da peça.",
                    "secret_in_artifact")

        return findings

    # ------------------------------------------------------------------

    def _check_docx(self, case_id: str, docx_path: Path, add) -> list:
        extra: list[ValidationFinding] = []
        if not docx_path.exists():
            add(Severity.BLOCKER, "docx", "Arquivo DOCX ausente.",
                "docx_exists")
            return extra
        if not zipfile.is_zipfile(docx_path):
            add(Severity.BLOCKER, "docx",
                "DOCX corrompido (não é um pacote válido).",
                "docx_integrity")
            return extra
        doc = Document(str(docx_path))
        # status de validação humana presente (rodapé)
        footer_text = " ".join(
            p.text for s in doc.sections for p in s.footer.paragraphs)
        if STATUS_LINE not in footer_text:
            add(Severity.BLOCKER, "docx",
                "Documento sem o status AGUARDANDO_VALIDACAO_HUMANA no "
                "rodapé.", "human_validation_status_present")
        # imagens: deformação (razão de aspecto embutida vs. original)
        for shape in doc.inline_shapes:
            try:
                ratio_doc = shape.width / shape.height
            except ZeroDivisionError:
                ratio_doc = 0
            blob = shape._inline.graphic.graphicData.pic.blipFill.blip.embed
            part = doc.part.related_parts[blob]
            from io import BytesIO
            with Image.open(BytesIO(part.blob)) as im:
                ratio_src = im.width / im.height
            if ratio_src and abs(ratio_doc - ratio_src) / ratio_src > 0.02:
                add(Severity.HIGH, "imagem",
                    "Imagem incorporada com deformação (razão de aspecto "
                    f"divergente: doc {ratio_doc:.3f} vs original "
                    f"{ratio_src:.3f}).", "image_aspect_ratio")
        return extra

    @staticmethod
    def _payload_text(payload: DraftPayload) -> str:
        parts = [payload.addressing, payload.title or "",
                 payload.qualification_paragraph]
        for h in payload.header_table:
            parts += [h.label, h.value]
        for section in list(payload.sections) + [payload.requests_section]:
            parts.append(section.heading)
            for para in section.paragraphs:
                parts.append(para.text)
            for tbl in section.tables:
                parts += tbl.header
                for row in tbl.rows:
                    parts += row
            for img in section.images:
                parts.append(img.caption)
        parts.append(payload.signature_date_text or "")
        return "\n".join(parts)


def gate_awaiting_human_validation(
        findings: list[ValidationFinding]) -> tuple[bool, list[str]]:
    """True somente sem BLOCKER/HIGH. Nunca produz status de assinatura."""
    critical = [f"{f.severity.value}: {f.message}" for f in findings
                if f.severity in (Severity.BLOCKER, Severity.HIGH)]
    return (not critical, critical)
