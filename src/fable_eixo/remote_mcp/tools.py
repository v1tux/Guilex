"""Implementação das 15 ferramentas do Remote MCP (§18).

Camada fina sobre o ``CaseService``: valida entrada, aplica autorização e
devolve respostas serializáveis. Ferramentas longas retornam ``job_id``
imediatamente; o progresso é consultado via ``job_get_status``.
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Optional

from ..domain.errors import FableError
from ..domain.schemas import MaterialClass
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
        for up in uploads:
            if up.get("drive_file_id"):
                evidence, refusal = self.service.apol.validate_drive_file(
                    case_id,
                    up["item_id"],
                    up["drive_file_id"],
                    MaterialClass(up["declared_origin"]),
                    up.get("description", ""),
                )
            else:
                evidence, refusal = self.service.apol.validate_uploaded_file(
                    case_id,
                    up["item_id"],
                    up["file_path"],
                    MaterialClass(up["declared_origin"]),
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

    def case_register_facts(self, ctx: AuthContext, case_id: str,
                            facts: list[dict]) -> dict:
        """Registra os fatos apurados pelo Fable, vinculando-os às provas."""
        try:
            return _ok(**self.service.register_facts(case_id, facts))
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
