"""Implementação das 15 ferramentas do Remote MCP (§18).

Camada fina sobre o ``CaseService``: valida entrada, aplica autorização e
devolve respostas serializáveis. Ferramentas longas retornam ``job_id``
imediatamente; o progresso é consultado via ``job_get_status``.
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Optional

from pydantic import BaseModel, Field

from ..domain.errors import FableError
from ..domain.schemas import FactType, MaterialClass


class UploadDeclaration(BaseModel):
    """Um material enviado à pasta do caso, com a origem declarada.

    Tipado de propósito: assim o schema da ferramenta mostra ao Fable os
    valores aceitos de ``declared_origin``, em vez de deixá-lo adivinhar.
    """

    item_id: str = Field(
        description="Item da checklist ao qual o arquivo corresponde "
                    "(ex.: peticao_oposicao, extrato_processo, "
                    "rpi_notificacao)")
    declared_origin: MaterialClass = Field(
        description="Procedência do material, declarada por quem enviou")
    drive_file_id: Optional[str] = Field(
        default=None,
        description="ID do arquivo na pasta do caso (via "
                    "apol_list_uploaded_files) — caminho normal")
    file_path: Optional[str] = Field(
        default=None,
        description="Caminho local; uso interno do runtime, não do Fable")
    description: str = ""


class FactDeclaration(BaseModel):
    """Fato apurado pelo Fable, com as provas que o sustentam."""

    fact_id: str = Field(description="Identificador estável, ex.: FACT-001")
    statement: str = Field(description="O fato em uma frase")
    fact_type: FactType = Field(
        description="Natureza do fato — não confundir prova com alegação")
    essential: bool = Field(
        default=False,
        description="Se a peça não se sustenta sem ele")
    evidence_refs: list[str] = Field(
        default_factory=list,
        description="EVD-… que sustentam o fato; prova inexistente é "
                    "recusada")
    pending_reason: Optional[str] = None
    approved_as_pending_by: Optional[str] = None
from ..integrations.apol.cloud_browser import ApolCloudBrowserAdapter
from ..security.auth import AuthContext
from ..services.case_service import CaseService

# Anotações de leitura/escrita por ferramenta (declaração exigida pela §18).
TOOL_ANNOTATIONS: dict[str, dict] = {
    "fable_create_case": {"readOnlyHint": False},
    "fable_validate_intake": {"readOnlyHint": True},
    "apol_create_upload_request": {"readOnlyHint": False},
    "apol_list_uploaded_files": {"readOnlyHint": True},
    "apol_validate_uploaded_materials": {"readOnlyHint": False},
    "apol_get_collection_status": {"readOnlyHint": True},
    "case_get_evidence_text": {"readOnlyHint": True},
    "case_register_facts": {"readOnlyHint": False},
    "apol_cloud_browser_start": {"readOnlyHint": False},
    "research_start": {"readOnlyHint": False},
    "job_get_status": {"readOnlyHint": True},
    "case_get_evidence_dossier": {"readOnlyHint": True},
    "case_submit_draft_payload": {"readOnlyHint": False},
    "document_build": {"readOnlyHint": False},
    "document_validate": {"readOnlyHint": False},
    "case_get_artifacts": {"readOnlyHint": True},
    "case_record_human_decision": {"readOnlyHint": False},
    "case_cancel_job": {"readOnlyHint": False},
}


def _err(exc: FableError) -> dict:
    return {"ok": False, "error": exc.to_dict()}


def _ok(**data) -> dict:
    return {"ok": True, **data}


class FableTools:
    def __init__(self, service: CaseService) -> None:
        self.service = service
        self.cloud_browser = ApolCloudBrowserAdapter()

    # -- intake / caso --------------------------------------------------------

    def fable_validate_intake(self, ctx: AuthContext, intake: dict) -> dict:
        try:
            validated = self.service.validate_intake(intake)
            return _ok(intake=validated.model_dump(mode="json"))
        except FableError as exc:
            return _err(exc)

    def fable_create_case(self, ctx: AuthContext, intake: dict) -> dict:
        try:
            case = self.service.create_case(intake, actor=ctx.user_email)
            return _ok(case_id=case.case_id, state=case.state)
        except FableError as exc:
            return _err(exc)

    # -- APOL -------------------------------------------------------------------

    def apol_create_upload_request(self, ctx: AuthContext,
                                   case_id: str) -> dict:
        try:
            req = self.service.start_apol_collection(case_id,
                                                     actor=ctx.user_email)
            return _ok(
                job_id=req.job_id,
                intake_folder=req.intake_folder,
                instructions=req.instructions,
                checklist=[asdict(i) for i in req.checklist],
            )
        except FableError as exc:
            return _err(exc)

    def apol_list_uploaded_files(self, ctx: AuthContext,
                                 case_id: str) -> dict:
        arquivos = self.service.apol.list_uploaded_files(case_id)
        return _ok(files=arquivos, count=len(arquivos))

    def apol_validate_uploaded_materials(
        self, ctx: AuthContext, case_id: str, uploads: list[dict],
    ) -> dict:
        """``uploads``: [{item_id, drive_file_id | file_path,
        declared_origin, description?}]"""
        results = []
        for bruto in uploads:
            up = bruto if isinstance(bruto, dict) else bruto.model_dump(
                mode="json")
            try:
                origem = MaterialClass(up["declared_origin"])
            except ValueError:
                return _err(FableError(
                    f"Origem declarada inválida: "
                    f"{up.get('declared_origin')!r}. Valores aceitos: "
                    f"{[m.value for m in MaterialClass]}",
                    valores_aceitos=[m.value for m in MaterialClass]))
            if up.get("drive_file_id"):
                evidence, refusal = self.service.apol.validate_drive_file(
                    case_id, up["item_id"], up["drive_file_id"], origem,
                    up.get("description", ""),
                )
            else:
                evidence, refusal = self.service.apol.validate_uploaded_file(
                    case_id, up["item_id"], up["file_path"], origem,
                    up.get("description", ""),
                )
            results.append({
                "item_id": up["item_id"],
                "accepted": evidence is not None,
                "evidence_id": evidence.evidence_id if evidence else None,
                "refusal_reason": refusal,
            })
        status = self.service.apol.get_collection_status(case_id, "")
        return _ok(results=results, collection_complete=status.complete,
                   missing_essential=status.missing_essential,
                   notes=status.notes)

    def apol_get_collection_status(self, ctx: AuthContext,
                                   case_id: str) -> dict:
        status = self.service.apol.get_collection_status(case_id, "")
        return _ok(**asdict(status))

    def apol_cloud_browser_start(self, ctx: AuthContext,
                                 case_id: str) -> dict:
        try:
            self.cloud_browser.start()
            return _ok()  # pragma: no cover — inalcançável na fase 1
        except FableError as exc:
            return _err(exc)  # FEATURE_DISABLED

    # -- pesquisa / jobs -----------------------------------------------------------

    def research_start(self, ctx: AuthContext, case_id: str,
                       target_urls: Optional[list[str]] = None) -> dict:
        job_id = self.service.store.create_job(
            case_id, "public_research",
            idempotency_key=f"research-{case_id}")
        self.service.store.set_job_status(
            job_id, "PENDING",
            progress="Investigação registrada; execução no worker cloud")
        return _ok(job_id=job_id,
                   note="Ferramenta longa: consulte job_get_status")

    def job_get_status(self, ctx: AuthContext, job_id: str) -> dict:
        job = self.service.store.get_job(job_id)
        if job is None:
            return _err(FableError("Job inexistente", job_id=job_id))
        return _ok(job_id=job_id, status=job["status"],
                   progress=job.get("progress"),
                   checkpoint_steps=sorted(job["checkpoint"].keys()),
                   error=job.get("error"))

    # -- dossiê / draft / documentos ---------------------------------------------------

    def case_get_evidence_text(self, ctx: AuthContext, case_id: str,
                               evidence_id: Optional[str] = None) -> dict:
        """Texto extraído dos materiais — é o que o Fable lê para apurar."""
        try:
            return _ok(**self.service.get_evidence_text(case_id,
                                                        evidence_id))
        except FableError as exc:
            return _err(exc)

    def case_register_facts(self, ctx: AuthContext, case_id: str,
                            facts: list) -> dict:
        """Registra os fatos apurados pelo Fable, vinculando-os às provas."""
        normalizados = [f if isinstance(f, dict)
                        else f.model_dump(mode="json", exclude_none=True)
                        for f in facts]
        try:
            return _ok(**self.service.register_facts(case_id, normalizados))
        except FableError as exc:
            return _err(exc)

    def case_get_evidence_dossier(self, ctx: AuthContext,
                                  case_id: str) -> dict:
        try:
            return _ok(**self.service.get_evidence_dossier(case_id))
        except FableError as exc:
            return _err(exc)

    def case_submit_draft_payload(self, ctx: AuthContext, case_id: str,
                                  payload: dict) -> dict:
        try:
            validated = self.service.submit_draft_payload(
                case_id, payload, actor=ctx.user_email)
            return _ok(sections=len(validated.sections))
        except FableError as exc:
            return _err(exc)

    def document_build(self, ctx: AuthContext, case_id: str) -> dict:
        try:
            return _ok(**self.service.build_documents(
                case_id, actor=ctx.user_email))
        except FableError as exc:
            return _err(exc)

    def document_validate(self, ctx: AuthContext, case_id: str) -> dict:
        try:
            return _ok(**self.service.validate_documents(
                case_id, actor=ctx.user_email))
        except FableError as exc:
            return _err(exc)

    def case_get_artifacts(self, ctx: AuthContext, case_id: str) -> dict:
        return _ok(artifacts=self.service.get_artifacts(case_id))

    # -- decisão humana / cancelamento ----------------------------------------------

    def case_record_human_decision(self, ctx: AuthContext, case_id: str,
                                   decision: str,
                                   notes: Optional[str] = None) -> dict:
        try:
            return _ok(approval=self.service.record_human_decision(
                case_id, ctx, decision, notes))
        except FableError as exc:
            return _err(exc)

    def case_cancel_job(self, ctx: AuthContext, case_id: str,
                        reason: str) -> dict:
        try:
            return _ok(**self.service.cancel_job(
                case_id, actor=ctx.user_email, reason=reason))
        except FableError as exc:
            return _err(exc)
