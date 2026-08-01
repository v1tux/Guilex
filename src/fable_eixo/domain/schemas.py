"""Schemas versionados do domínio (Prompt Mestre, §8).

Regras transversais:
- validação estrita (``extra="forbid"``);
- campo desconhecido = ``None`` com motivo em ``null_reasons`` — nunca
  preenchido com suposição;
- nenhum schema possui campo de assinatura gráfica ou protocolo.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

SCHEMA_VERSION = "1.0.0"


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class PieceType(str, Enum):
    MANIS = "MANIS"   # Manifestação à oposição — ÚNICO módulo ativo
    OPUS = "OPUS"     # NOT_IMPLEMENTED nesta fase
    CUMP = "CUMP"     # NOT_IMPLEMENTED nesta fase
    NULLUS = "NULLUS" # NOT_IMPLEMENTED nesta fase
    NOTFY = "NOTFY"   # NOT_IMPLEMENTED nesta fase
    REX = "REX"       # NOT_IMPLEMENTED nesta fase


class Role(str, Enum):
    LEGAL_OWNER = "LEGAL_OWNER"     # Guilherme — único aprovador jurídico
    SYSTEM_ADMIN = "SYSTEM_ADMIN"   # administração técnica, sem aprovação


class PartyRole(str, Enum):
    OPOSTA = "OPOSTA"     # cliente/manifestante
    OPOENTE = "OPOENTE"   # quem apresentou a oposição


class MarkPresentation(str, Enum):
    NOMINATIVA = "NOMINATIVA"
    MISTA = "MISTA"
    FIGURATIVA = "FIGURATIVA"
    TRIDIMENSIONAL = "TRIDIMENSIONAL"
    POSICAO = "POSICAO"


class MaterialClass(str, Enum):
    APOL_USER_EXPORT = "APOL_USER_EXPORT"
    APOL_SCREENSHOT = "APOL_SCREENSHOT"
    INPI_PUBLIC_SOURCE = "INPI_PUBLIC_SOURCE"
    USER_DECLARATION = "USER_DECLARATION"


class SourceType(str, Enum):
    INPI_OFICIAL = "INPI_OFICIAL"
    RPI = "RPI"
    LEGISLACAO = "LEGISLACAO"
    MANUAL_INPI = "MANUAL_INPI"
    DECISAO_JUDICIAL = "DECISAO_JUDICIAL"
    SITE_OFICIAL_PARTE = "SITE_OFICIAL_PARTE"
    PERFIL_OFICIAL = "PERFIL_OFICIAL"
    MARKETPLACE = "MARKETPLACE"
    REGISTRO_EMPRESARIAL = "REGISTRO_EMPRESARIAL"
    ARQUIVO_HISTORICO = "ARQUIVO_HISTORICO"
    OUTRA_PUBLICA = "OUTRA_PUBLICA"


class ConfidenceLevel(str, Enum):
    ALTA = "ALTA"
    MEDIA = "MEDIA"
    BAIXA = "BAIXA"


class EvidenceKind(str, Enum):
    INTEGRAL_CAPTURE = "INTEGRAL_CAPTURE"   # captura integral imutável
    DERIVED_CROP = "DERIVED_CROP"           # recorte derivado
    DERIVED_REDACTION = "DERIVED_REDACTION" # cópia redigida
    UPLOADED_DOCUMENT = "UPLOADED_DOCUMENT" # arquivo enviado no modo assistido
    OCR_TEXT = "OCR_TEXT"                   # texto obtido por OCR (derivado)
    EXTRACTED_TEXT = "EXTRACTED_TEXT"       # texto embutido extraído (derivado)
    OFFICIAL_IMAGE = "OFFICIAL_IMAGE"       # imagem oficial de sinal marcário


class FactType(str, Enum):
    FATO_COMPROVADO = "FATO_COMPROVADO"
    ALEGACAO_CLIENTE = "ALEGACAO_CLIENTE"
    ALEGACAO_OPOENTE = "ALEGACAO_OPOENTE"
    INFERENCIA_TECNICA = "INFERENCIA_TECNICA"
    ENTENDIMENTO_JURIDICO = "ENTENDIMENTO_JURIDICO"
    PONTO_CONTROVERTIDO = "PONTO_CONTROVERTIDO"
    PENDENCIA = "PENDENCIA"


class Severity(str, Enum):
    BLOCKER = "BLOCKER"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


class ArtifactKind(str, Enum):
    DOCX_REVISAO = "DOCX_REVISAO"
    PDF_REVISAO = "PDF_REVISAO"
    RELATORIO_VALIDACAO = "RELATORIO_VALIDACAO"
    PACOTE_EVIDENCIAS = "PACOTE_EVIDENCIAS"


class ArtifactStatus(str, Enum):
    RASCUNHO_TECNICO = "RASCUNHO_TECNICO"
    AGUARDANDO_VALIDACAO_HUMANA = "AGUARDANDO_VALIDACAO_HUMANA"
    SUPERSEDED = "SUPERSEDED"
    REJEITADO = "REJEITADO"


class ApprovalDecision(str, Enum):
    APROVADO = "APROVADO"
    CORRECOES_SOLICITADAS = "CORRECOES_SOLICITADAS"
    REJEITADO = "REJEITADO"


class CitationStatus(str, Enum):
    VERIFICADA = "VERIFICADA"
    PENDENTE = "PENDENTE"
    BLOQUEADA = "BLOQUEADA"


# ---------------------------------------------------------------------------
# 1. case_intake
# ---------------------------------------------------------------------------

class CaseIntake(StrictModel):
    schema_version: str = SCHEMA_VERSION
    piece_type: PieceType
    process_number: str = Field(min_length=6, max_length=20,
                                description="Número do processo no INPI")
    client_party_name: str = Field(min_length=2)
    client_role: PartyRole = PartyRole.OPOSTA
    objective: str = Field(min_length=5)
    authorization_to_collect: bool

    # Desejáveis — None quando desconhecidos, com motivo em null_reasons
    client_mark: Optional[str] = None
    opponent_mark: Optional[str] = None
    opposition_number: Optional[str] = None
    nice_class: Optional[str] = None
    holder_name: Optional[str] = None
    opponent_name: Optional[str] = None
    rpi_number: Optional[str] = None
    rpi_date: Optional[str] = None
    known_deadline: Optional[str] = None
    official_sites: list[str] = Field(default_factory=list)
    client_evidence_notes: Optional[str] = None
    strategic_notes: Optional[str] = None
    null_reasons: dict[str, str] = Field(default_factory=dict)

    @field_validator("process_number")
    @classmethod
    def _digits_only(cls, v: str) -> str:
        cleaned = v.replace(".", "").replace("-", "").strip()
        if not cleaned.isdigit():
            raise ValueError(
                "process_number deve conter apenas dígitos "
                "(número de processo do INPI)"
            )
        return cleaned


# ---------------------------------------------------------------------------
# 2. party / 3. mark_record / 4. procedural_event
# ---------------------------------------------------------------------------

class Party(StrictModel):
    schema_version: str = SCHEMA_VERSION
    party_id: str
    case_id: str
    role: PartyRole
    name: str
    qualification: Optional[str] = None
    address: Optional[str] = None
    is_eixo_client: bool = False
    null_reasons: dict[str, str] = Field(default_factory=dict)


class MarkRecord(StrictModel):
    schema_version: str = SCHEMA_VERSION
    mark_id: str
    case_id: str
    owner_role: PartyRole
    process_number: Optional[str] = None
    mark_name: Optional[str] = None
    presentation: Optional[MarkPresentation] = None
    nature: Optional[str] = None
    nice_class: Optional[str] = None
    specification: Optional[str] = None
    holder: Optional[str] = None
    attorney: Optional[str] = None
    filing_date: Optional[str] = None
    current_status: Optional[str] = None
    official_image_evidence_id: Optional[str] = None
    null_reasons: dict[str, str] = Field(default_factory=dict)


class ProceduralEvent(StrictModel):
    schema_version: str = SCHEMA_VERSION
    event_id: str
    case_id: str
    event_type: str
    description: str
    rpi_number: Optional[str] = None
    event_date: Optional[str] = None
    source_id: Optional[str] = None
    evidence_refs: list[str] = Field(default_factory=list)
    null_reasons: dict[str, str] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# 5. source_record — todos os campos da §10
# ---------------------------------------------------------------------------

class SourceRecord(StrictModel):
    schema_version: str = SCHEMA_VERSION
    source_id: str  # SRC-001…
    case_id: str
    final_url: str
    domain: str
    page_title: Optional[str] = None
    source_type: SourceType
    apparent_owner: Optional[str] = None
    accessed_at: str
    content_date: Optional[str] = None
    relevant_excerpt_paraphrase: Optional[str] = None
    thesis_relation: Optional[str] = None
    confidence: ConfidenceLevel = ConfidenceLevel.MEDIA
    integral_screenshot_evidence_id: Optional[str] = None
    crop_evidence_id: Optional[str] = None
    requires_login: bool = False
    dynamic_content_note: Optional[str] = None
    null_reasons: dict[str, str] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# 6. evidence_item
# ---------------------------------------------------------------------------

class EvidenceItem(StrictModel):
    schema_version: str = SCHEMA_VERSION
    evidence_id: str  # EVD-001…
    case_id: str
    kind: EvidenceKind
    description: str
    file_name: str
    mime_type: str
    size_bytes: int = Field(ge=0)
    sha256: str = Field(min_length=64, max_length=64)
    storage_path: str  # caminho lógico (Drive path/ID em produção)
    origin_class: Optional[MaterialClass] = None
    source_id: Optional[str] = None
    captured_at: Optional[str] = None
    url: Optional[str] = None
    immutable: bool = False  # True para capturas integrais
    derived_from: Optional[str] = None  # EVD do original (recorte/redação/OCR)
    transformation_note: Optional[str] = None
    supports_facts: list[str] = Field(default_factory=list)
    # Uploads assistidos: a automação NÃO confirmou autenticidade interna
    # do APOL — origem declarada pelo usuário autorizado.
    authenticity_confirmed_by_automation: bool = False
    null_reasons: dict[str, str] = Field(default_factory=dict)


class Fact(StrictModel):
    schema_version: str = SCHEMA_VERSION
    fact_id: str  # FACT-001…
    case_id: str
    statement: str
    fact_type: FactType
    essential: bool = False
    evidence_refs: list[str] = Field(default_factory=list)
    pending_reason: Optional[str] = None
    approved_as_pending_by: Optional[str] = None


# ---------------------------------------------------------------------------
# 7. comparison_record
# ---------------------------------------------------------------------------

class ComparisonRecord(StrictModel):
    schema_version: str = SCHEMA_VERSION
    comparison_id: str
    case_id: str
    factor: str  # ex.: "conjunto visual", "fonética", "público-alvo"
    oposta_value: Optional[str] = None
    opoente_value: Optional[str] = None
    analysis: Optional[str] = None
    evidence_refs: list[str] = Field(default_factory=list)
    null_reasons: dict[str, str] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# 8. draft_payload — saída estruturada do Fable para o montador
# ---------------------------------------------------------------------------

class Citation(StrictModel):
    citation_id: str
    catalog_ref: str          # ex.: LEG-001 (catálogo jurídico)
    status: CitationStatus
    text: str
    footnote: Optional[str] = None


class DraftTable(StrictModel):
    title: Optional[str] = None
    header: list[str]
    rows: list[list[str]]


class DraftImage(StrictModel):
    evidence_id: str
    caption: str              # legenda com EVD-ID, descrição, URL, data


class DraftParagraph(StrictModel):
    text: str
    evidence_refs: list[str] = Field(default_factory=list)
    citation_ids: list[str] = Field(default_factory=list)
    bold_runs: list[str] = Field(default_factory=list)


class DraftSection(StrictModel):
    heading: str
    level: int = Field(default=1, ge=1, le=3)
    paragraphs: list[DraftParagraph] = Field(default_factory=list)
    tables: list[DraftTable] = Field(default_factory=list)
    images: list[DraftImage] = Field(default_factory=list)


class HeaderTableEntry(StrictModel):
    label: str
    value: str


class DraftPayload(StrictModel):
    schema_version: str = SCHEMA_VERSION
    case_id: str
    piece_type: PieceType = PieceType.MANIS
    addressing: str
    title: Optional[str] = None
    header_table: list[HeaderTableEntry] = Field(default_factory=list)
    qualification_paragraph: str
    sections: list[DraftSection]
    requests_section: DraftSection
    citations: list[Citation] = Field(default_factory=list)
    signature_city: Optional[str] = None
    signature_date_text: Optional[str] = None
    open_pendencies: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# 9. validation_finding / 10. artifact_record
# ---------------------------------------------------------------------------

class ValidationFinding(StrictModel):
    schema_version: str = SCHEMA_VERSION
    finding_id: str
    case_id: str
    severity: Severity
    category: str
    message: str
    location: Optional[str] = None
    check_name: str
    created_at: str = Field(default_factory=utcnow_iso)


class ArtifactRecord(StrictModel):
    schema_version: str = SCHEMA_VERSION
    artifact_id: str
    case_id: str
    kind: ArtifactKind
    version: int = Field(ge=1)
    file_name: str
    mime_type: str
    size_bytes: int = Field(ge=0)
    sha256: str = Field(min_length=64, max_length=64)
    storage_path: str
    drive_file_id: Optional[str] = None
    restricted_link: Optional[str] = None
    status: ArtifactStatus
    created_at: str = Field(default_factory=utcnow_iso)
    null_reasons: dict[str, str] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# 11. human_approval / 12. audit_event / 13. correction_record
# ---------------------------------------------------------------------------

class HumanApproval(StrictModel):
    schema_version: str = SCHEMA_VERSION
    approval_id: str
    case_id: str
    user_email: str
    user_role: Role  # somente LEGAL_OWNER pode aprovar (validado no serviço)
    decision: ApprovalDecision
    artifact_version: int
    notes: Optional[str] = None
    decided_at: str = Field(default_factory=utcnow_iso)


class AuditEvent(StrictModel):
    schema_version: str = SCHEMA_VERSION
    audit_id: str
    case_id: str
    job_id: Optional[str] = None
    previous_state: Optional[str] = None
    next_state: Optional[str] = None
    occurred_at: str = Field(default_factory=utcnow_iso)
    actor: str
    summary_redacted: str
    files_produced: list[str] = Field(default_factory=list)
    error: Optional[dict] = None


class CorrectionRecord(StrictModel):
    schema_version: str = SCHEMA_VERSION
    correction_id: str
    case_id: str
    version_from: int
    version_to: int
    requested_by: str
    description: str
    applied_at: Optional[str] = None


# ---------------------------------------------------------------------------
# case_record — agregado do caso
# ---------------------------------------------------------------------------

class CaseRecord(StrictModel):
    schema_version: str = SCHEMA_VERSION
    case_id: str
    piece_type: PieceType
    state: str
    intake: CaseIntake
    created_at: str = Field(default_factory=utcnow_iso)
    updated_at: str = Field(default_factory=utcnow_iso)
    current_artifact_version: int = 0
    deadline_confirmed_by_human: bool = False
    notes: Optional[str] = None
