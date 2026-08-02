"""Serviço orquestrador do ciclo de vida do caso MANIS.

Implementa as operações determinísticas chamadas pelas ferramentas MCP.
O raciocínio jurídico não acontece aqui: o Fable produz o draft payload.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from ..domain.errors import (
    BlockedMissingData,
    FableError,
    NotImplementedModule,
)
from ..domain.schemas import (
    ApprovalDecision,
    ArtifactKind,
    ArtifactRecord,
    ArtifactStatus,
    CaseIntake,
    CaseRecord,
    CorrectionRecord,
    DraftPayload,
    EvidenceItem,
    HumanApproval,
    PieceType,
    Role,
    Severity,
    utcnow_iso,
)
from ..domain.states import (
    BLOCKED_STATES,
    FAILED_STATES,
    HAPPY_PATH,
    CaseState,
)
from ..documents.docx_builder import DocxBuilder
from ..documents.pdf_convert import (
    BlockedPdfRuntime,
    convert_docx_to_pdf,
    inspect_pdf,
)
from ..evidence.dossier import DossierBuilder
from ..evidence.hashing import sha256_file
from ..integrations.apol.assisted_upload import ApolAssistedUploadAdapter
from ..integrations.google_drive.client import DriveClient
from ..jobs.store import CaseStore, new_id
from ..security.auth import AuthContext, Authenticator
from ..validation.deterministic import (
    DeterministicValidator,
    gate_awaiting_human_validation,
)

ACTIVE_MODULES = {PieceType.MANIS}


class CaseService:
    def __init__(self, store: CaseStore, drive: DriveClient,
                 work_root: str | Path, *,
                 office=None, letterhead_file=None,
                 artifact_storage: Optional[DriveClient] = None) -> None:
        self.store = store
        self.drive = drive
        # Onde ficam os artefatos que o sistema produz. Separado do Drive
        # porque o que Guilherme envia e o que o sistema devolve não
        # precisam morar no mesmo lugar — e a conta de serviço do Google
        # lê bem, mas não grava em Drive pessoal.
        self.artifact_storage = artifact_storage or drive
        self.work_root = Path(work_root)
        self.work_root.mkdir(parents=True, exist_ok=True)
        self.apol = ApolAssistedUploadAdapter(
            store, self.work_root / "intake", drive=drive)
        self.dossier = DossierBuilder(store)
        from ..documents.docx_builder import LETTERHEAD_STATUS_FILE
        from ..documents.office_config import OfficeConfig
        self.office = office or OfficeConfig.load()
        self.letterhead_file = letterhead_file or LETTERHEAD_STATUS_FILE
        self.validator = DeterministicValidator(
            store, office=self.office, letterhead_file=self.letterhead_file)
        from .research_service import PublicResearchRunner
        self.research = PublicResearchRunner(store, drive, self.work_root)

    # -- pesquisa pública ------------------------------------------------------

    def run_public_research(self, case_id: str, actor: str, **alvos) -> dict:
        """Coleta as fontes públicas do caso (sem APOL, sem login).

        ``alvos``: opponent_cnpj, mark_image_url, client_mark,
        opponent_mark. Cada coleta é independente — o que falhar vira nota
        com motivo, e o que der certo fica registrado no dossiê.
        """
        if self.store.get_case(case_id) is None:
            raise FableError("Caso inexistente", case_id=case_id)
        job_id = self.store.create_job(
            case_id, "public_research",
            idempotency_key=f"research-{case_id}")
        resultado = self.research.run(case_id, job_id, **alvos)
        estado = self.store.get_case(case_id).state
        self.store.audit(
            case_id, job_id, estado, estado, actor=actor,
            summary=(f"Pesquisa pública: fonte={resultado['source_id']} "
                     f"imagem={resultado['image_evidence_id']} "
                     f"matriz={resultado['comparison_id']} "
                     f"({len(resultado['notes'])} observação(ões))"))
        return resultado

    # -- intake ----------------------------------------------------------------

    def validate_intake(self, intake_data: dict) -> CaseIntake:
        intake = CaseIntake.model_validate(intake_data)  # estrito
        if intake.piece_type not in ACTIVE_MODULES:
            raise NotImplementedModule(
                f"O módulo {intake.piece_type.value} está registrado, porém "
                "desativado nesta fase. Somente MANIS está ativo.",
                module=intake.piece_type.value,
            )
        if not intake.authorization_to_collect:
            raise BlockedMissingData(
                "Sem autorização para iniciar a coleta. Confirme a "
                "autorização para prosseguir.")
        return intake

    def create_case(self, intake_data: dict, actor: str) -> CaseRecord:
        intake = self.validate_intake(intake_data)
        case = self.store.create_case(intake)
        self.store.transition_case(
            case.case_id, CaseState.INTAKE_VALIDATION, actor=actor,
            summary="Intake validado (schema estrito, módulo MANIS ativo)")
        self.store.transition_case(
            case.case_id, CaseState.AUTH_REQUIRED, actor=actor,
            summary="Aguardando coleta assistida: Guilherme autentica-se no "
                    "APOL diretamente (modo APOL_ASSISTED_UPLOAD)")
        self.drive.ensure_case_folders(case.case_id)
        return self.store.get_case(case.case_id)

    # -- APOL assistido -----------------------------------------------------------

    def start_apol_collection(self, case_id: str, actor: str):
        job_id = self.store.create_job(
            case_id, "apol_assisted_upload",
            idempotency_key=f"apol-{case_id}")
        case = self.store.get_case(case_id)
        if case and case.state == CaseState.AUTH_REQUIRED.value:
            self.store.transition_case(
                case_id, CaseState.APOL_COLLECTION, actor=actor,
                job_id=job_id,
                summary="Checklist de coleta criada; aguardando uploads")
        return self.apol.create_collection_request(case_id, job_id)

    # -- avanço do fluxo -----------------------------------------------------------

    def _advance_to(self, case_id: str, target: CaseState, *,
                    actor: str) -> None:
        """Percorre o caminho feliz até ``target``, registrando cada etapa.

        As etapas intermediárias sem trabalho registrado (por exemplo, um
        caso que não precisou de pesquisa pública) são atravessadas com
        auditoria explícita dizendo isso — nunca em silêncio. Sem este
        avanço, o caso ficaria preso em APOL_COLLECTION e a validação
        tentaria um salto inválido de estado.
        """
        case = self.store.get_case(case_id)
        if case is None:
            raise FableError("Caso inexistente", case_id=case_id)
        atual = CaseState(case.state)
        if atual == target:
            return
        if atual in BLOCKED_STATES or atual in FAILED_STATES:
            # retomada explícita: um único salto auditado
            self.store.transition_case(
                case_id, target, actor=actor,
                summary=f"Retomada após {atual.value}")
            return
        if atual not in HAPPY_PATH or target not in HAPPY_PATH:
            return
        inicio, fim = HAPPY_PATH.index(atual), HAPPY_PATH.index(target)
        if fim <= inicio:
            return
        for etapa in HAPPY_PATH[inicio + 1:fim + 1]:
            self.store.transition_case(
                case_id, etapa, actor=actor,
                summary=f"Etapa {etapa.value} alcançada; nenhuma pendência "
                        f"registrada nas etapas anteriores")

    # -- leitura do conteúdo -------------------------------------------------------

    def get_evidence_text(self, case_id: str,
                          evidence_id: Optional[str] = None) -> dict:
        """Devolve o texto extraído dos materiais, para o Fable ler.

        Sem isto o Fable só teria metadados e não conseguiria apurar fato
        algum sobre o conteúdo — restaria inventar, o que é proibido.
        """
        if self.store.get_case(case_id) is None:
            # Sem isto, um case_id errado devolvia "nenhum documento" — o
            # Fable leria como material sem texto e pediria o conteúdo a
            # Guilherme, escondendo um simples erro de digitação.
            raise FableError("Caso inexistente", case_id=case_id)
        registros = self.store.get_records(case_id, "evidence_text")
        if evidence_id:
            registros = [r for r in registros
                         if r["evidence_id"] == evidence_id
                         or r.get("derived_evidence_id") == evidence_id]
            if not registros:
                raise FableError(
                    "Não há texto extraído para esta evidência. Materiais "
                    "digitalizados (imagem) não têm texto embutido e este "
                    "runtime não executa OCR.",
                    evidence_id=evidence_id)
        pendentes_de_ocr = [r["evidence_id"] for r in registros
                            if r.get("needs_ocr")]
        return {
            "documents": registros,
            "count": len(registros),
            "needs_ocr": pendentes_de_ocr,
        }

    # -- fatos do dossiê ---------------------------------------------------------

    def register_facts(self, case_id: str, facts: list[dict]) -> dict:
        """Registra os fatos apurados pelo Fable, exigindo que cada
        referência de prova exista (§11: todo fato material aponta para
        evidência, e toda evidência lista os fatos que sustenta)."""
        from ..domain.schemas import Fact

        conhecidas = {e["evidence_id"]
                      for e in self.store.get_records(case_id, "evidence")}
        registrados, recusados = [], []
        for bruto in facts:
            dados = dict(bruto, case_id=case_id)
            try:
                fato = Fact.model_validate(dados)
            except Exception as exc:  # noqa: BLE001 — devolvido ao Fable
                recusados.append({"fact": bruto.get("fact_id"),
                                  "motivo": str(exc)[:200]})
                continue
            faltando = [r for r in fato.evidence_refs if r not in conhecidas]
            if faltando:
                recusados.append({
                    "fact": fato.fact_id,
                    "motivo": f"evidência inexistente: {faltando}"})
                continue
            self.dossier.add_fact(fato)
            registrados.append(fato.fact_id)
        pronto, pendentes = self.dossier.essential_facts_ready(case_id)
        return {"registrados": registrados, "recusados": recusados,
                "fatos_essenciais_prontos": pronto,
                "pendencias": pendentes}

    # -- dossiê ---------------------------------------------------------------------

    def get_evidence_dossier(self, case_id: str) -> dict:
        out_dir = self.work_root / "dossier" / case_id
        paths = self.dossier.export(case_id, out_dir)
        content = {}
        for key, p in paths.items():
            text = Path(p).read_text("utf-8")
            if p.endswith(".json"):
                content[key] = json.loads(text)
            else:
                content[key] = text
        return {"paths": paths, "content": content}

    # -- draft + documentos -----------------------------------------------------------

    def submit_draft_payload(self, case_id: str, payload_data: dict,
                             actor: str) -> DraftPayload:
        payload = DraftPayload.model_validate(payload_data)
        if payload.case_id != case_id:
            raise FableError("case_id do payload difere do caso",
                             payload_case=payload.case_id)
        # gate: fatos essenciais comprovados ou pendência aprovada
        ready, pending = self.dossier.essential_facts_ready(case_id)
        if not ready:
            raise BlockedMissingData(
                "Fatos essenciais não comprovados nem aprovados como "
                "pendência por Guilherme.", pending=pending)
        self.store.put_record(case_id, "draft_payload", "current",
                              payload.model_dump(mode="json"))
        self._advance_to(case_id, CaseState.LEGAL_DRAFTING, actor=actor)
        self.store.audit(
            case_id, None, CaseState.LEGAL_DRAFTING.value,
            CaseState.LEGAL_DRAFTING.value, actor=actor,
            summary="Draft payload estruturado recebido do Fable")
        return payload

    def build_documents(self, case_id: str, actor: str) -> dict:
        """Job retomável: DOCX → PDF → armazenamento no Drive.

        Cada etapa registra checkpoint; reexecução não repete etapas
        concluídas.
        """
        job_id = self.store.create_job(
            case_id, "document_build",
            idempotency_key=f"docbuild-{case_id}-"
            f"{self._next_version(case_id)}")
        payload_data = self.store.get_record(case_id, "draft_payload",
                                             "current")
        if payload_data is None:
            raise BlockedMissingData("Nenhum draft payload submetido")
        payload = DraftPayload.model_validate(payload_data)
        version = self._next_version(case_id)
        out_dir = self.work_root / "documents" / case_id / f"v{version}"
        out_dir.mkdir(parents=True, exist_ok=True)

        self._advance_to(case_id, CaseState.DOCUMENT_ASSEMBLY, actor=actor)

        evidence_by_id = {
            e["evidence_id"]: EvidenceItem.model_validate(e)
            for e in self.store.get_records(case_id, "evidence")
        }

        docx_path = out_dir / f"manifestacao_{case_id}_revisao.docx"
        if not self.store.step_done(job_id, f"docx_v{version}"):
            builder = DocxBuilder(self.office, self.letterhead_file)
            builder.build(payload, evidence_by_id, docx_path)
            self.store.mark_step(job_id, f"docx_v{version}", str(docx_path))
        else:
            docx_path = Path(
                self.store.get_job(job_id)["checkpoint"][f"docx_v{version}"])

        pdf_path: Optional[Path] = None
        pdf_error: Optional[dict] = None
        if not self.store.step_done(job_id, f"pdf_v{version}"):
            try:
                pdf_path = convert_docx_to_pdf(docx_path, out_dir)
                self.store.mark_step(job_id, f"pdf_v{version}",
                                     str(pdf_path))
            except BlockedPdfRuntime as exc:
                pdf_error = exc.to_dict()
                self.store.mark_step(job_id, f"pdf_v{version}_blocked",
                                     pdf_error)
        else:
            pdf_path = Path(
                self.store.get_job(job_id)["checkpoint"][f"pdf_v{version}"])

        artifacts = []
        artifacts.append(self._register_artifact(
            case_id, ArtifactKind.DOCX_REVISAO, version, docx_path,
            "application/vnd.openxmlformats-officedocument."
            "wordprocessingml.document"))
        if pdf_path is not None:
            artifacts.append(self._register_artifact(
                case_id, ArtifactKind.PDF_REVISAO, version, pdf_path,
                "application/pdf"))

        case = self.store.get_case(case_id)
        case.current_artifact_version = version
        self.store.update_case(case)
        self.store.set_job_status(job_id, "DONE")
        return {
            "job_id": job_id,
            "version": version,
            "docx": str(docx_path),
            "pdf": str(pdf_path) if pdf_path else None,
            "pdf_blocked": pdf_error,
            "artifacts": [a.model_dump(mode="json") for a in artifacts],
        }

    def validate_documents(self, case_id: str, actor: str) -> dict:
        payload_data = self.store.get_record(case_id, "draft_payload",
                                             "current")
        if payload_data is None:
            raise BlockedMissingData("Nenhum draft payload submetido")
        payload = DraftPayload.model_validate(payload_data)
        case = self.store.get_case(case_id)
        version = case.current_artifact_version
        arts = {a.kind: a for a in self.store.get_artifacts(case_id)
                if a.version == version}
        docx_art = arts.get(ArtifactKind.DOCX_REVISAO)
        pdf_art = arts.get(ArtifactKind.PDF_REVISAO)
        pdf_inspection = None
        if pdf_art is not None:
            pdf_inspection = inspect_pdf(pdf_art.storage_path)

        self._advance_to(case_id, CaseState.AUTOMATED_QA, actor=actor)

        findings = self.validator.validate_case(
            case_id, payload,
            docx_path=docx_art.storage_path if docx_art else None,
            pdf_inspection=pdf_inspection,
        )
        ok, critical = gate_awaiting_human_validation(findings)

        report_path = (self.work_root / "documents" / case_id /
                       f"v{version}" / f"relatorio_validacao_{case_id}.md")
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(
            self._render_validation_report(case_id, version, findings, ok,
                                           pdf_inspection),
            "utf-8")
        self._register_artifact(case_id, ArtifactKind.RELATORIO_VALIDACAO,
                                version, report_path, "text/markdown")

        if ok:
            self.store.transition_case(
                case_id, CaseState.AWAITING_HUMAN_VALIDATION, actor=actor,
                summary="Sem achados BLOCKER/HIGH: aguardando validação "
                        "humana de Guilherme",
                files_produced=[str(report_path)])
        else:
            self.store.transition_case(
                case_id, CaseState.FAILED_VALIDATION, actor=actor,
                summary=f"{len(critical)} achado(s) crítico(s) impedem a "
                        "entrega",
                error={"critical_findings": critical[:20]})
        return {
            "ok": ok,
            "critical": critical,
            "findings": [f.model_dump(mode="json") for f in findings],
            "report": str(report_path),
            "status": ("AGUARDANDO_VALIDACAO_HUMANA" if ok
                       else "FAILED_VALIDATION"),
        }

    # -- artefatos e decisão humana -------------------------------------------------

    def get_artifacts(self, case_id: str) -> list[dict]:
        out = []
        for art in self.store.get_artifacts(case_id):
            stored = None
            if Path(art.storage_path).exists():
                subfolder = ("05_validacao"
                             if art.kind == ArtifactKind.RELATORIO_VALIDACAO
                             else "04_rascunhos")
                stored = self.artifact_storage.store_file(
                    case_id, subfolder, art.storage_path)
            d = art.model_dump(mode="json")
            if stored:
                d["restricted_link"] = stored.restricted_link
                d["link_is_real"] = stored.link_is_real
                d["drive_file_id"] = stored.file_id
            out.append(d)
        return out

    def record_human_decision(
        self,
        case_id: str,
        ctx: AuthContext,
        decision: str,
        notes: Optional[str] = None,
    ) -> dict:
        # somente LEGAL_OWNER decide juridicamente
        Authenticator.require_legal_owner(ctx)
        case = self.store.get_case(case_id)
        if case is None:
            raise FableError("Caso inexistente", case_id=case_id)
        dec = ApprovalDecision(decision)
        approval = HumanApproval(
            approval_id=new_id("APR"),
            case_id=case_id,
            user_email=ctx.user_email,
            user_role=Role(ctx.role),
            decision=dec,
            artifact_version=case.current_artifact_version,
            notes=notes,
        )
        self.store.record_approval(approval)
        if dec == ApprovalDecision.APROVADO:
            self.store.transition_case(
                case_id, CaseState.DELIVERED, actor=ctx.user_email,
                summary=f"Versão {case.current_artifact_version} aprovada "
                        "por decisão humana")
            self.store.transition_case(
                case_id, CaseState.CLOSED, actor=ctx.user_email,
                summary="Caso encerrado após decisão humana registrada")
        elif dec == ApprovalDecision.CORRECOES_SOLICITADAS:
            corr = CorrectionRecord(
                correction_id=new_id("COR"),
                case_id=case_id,
                version_from=case.current_artifact_version,
                version_to=case.current_artifact_version + 1,
                requested_by=ctx.user_email,
                description=notes or "Correções solicitadas",
                applied_at=None,
            )
            self.store.record_correction(corr)
            self.store.transition_case(
                case_id, CaseState.LEGAL_DRAFTING, actor=ctx.user_email,
                summary="Correções solicitadas: nova versão será gerada, "
                        "preservando a anterior")
        else:
            self.store.transition_case(
                case_id, CaseState.CANCELLED, actor=ctx.user_email,
                summary="Peça rejeitada por decisão humana")
        return approval.model_dump(mode="json")

    def cancel_job(self, case_id: str, actor: str, reason: str) -> dict:
        self.store.transition_case(
            case_id, CaseState.CANCELLED, actor=actor,
            summary=f"Cancelado: {reason[:200]}")
        return {"case_id": case_id, "state": CaseState.CANCELLED.value}

    # -- auxiliares ---------------------------------------------------------------

    def _next_version(self, case_id: str) -> int:
        case = self.store.get_case(case_id)
        return (case.current_artifact_version if case else 0) + 1

    def _register_artifact(self, case_id: str, kind: ArtifactKind,
                           version: int, path: Path,
                           mime: str) -> ArtifactRecord:
        art = ArtifactRecord(
            artifact_id=new_id("ART"),
            case_id=case_id,
            kind=kind,
            version=version,
            file_name=path.name,
            mime_type=mime,
            size_bytes=path.stat().st_size,
            sha256=sha256_file(path),
            storage_path=str(path),
            status=ArtifactStatus.RASCUNHO_TECNICO,
        )
        self.store.add_artifact(art)
        return art

    @staticmethod
    def _render_validation_report(case_id: str, version: int, findings,
                                  ok: bool, pdf_inspection) -> str:
        lines = [
            f"# Relatório de validação — {case_id} (versão {version})",
            "",
            f"Data: {utcnow_iso()}",
            f"Resultado do gate: "
            f"{'AGUARDANDO_VALIDACAO_HUMANA' if ok else 'BLOQUEADO'}",
            "",
            "Este documento é uma automação assistiva. A revisão, a "
            "assinatura e o protocolo são exclusivamente humanos "
            "(Guilherme).",
            "",
            f"## Achados ({len(findings)})",
            "",
        ]
        order = {Severity.BLOCKER: 0, Severity.HIGH: 1, Severity.MEDIUM: 2,
                 Severity.LOW: 3, Severity.INFO: 4}
        for f in sorted(findings, key=lambda x: order[x.severity]):
            lines.append(f"- **{f.severity.value}** [{f.category}] "
                         f"{f.message} (check: `{f.check_name}`)")
        if not findings:
            lines.append("- Nenhum achado.")
        if pdf_inspection:
            lines += ["", "## Inspeção do PDF", "",
                      f"- Páginas: {pdf_inspection.page_count}",
                      f"- Páginas vazias: "
                      f"{pdf_inspection.empty_pages or 'nenhuma'}"]
        return "\n".join(lines)
