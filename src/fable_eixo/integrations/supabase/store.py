"""Persistência no Supabase (produção) — mesmo contrato do ``CaseStore``.

Acesso pela API REST (PostgREST) com a chave ``service_role``, que existe
exclusivamente no backend cloud autenticado. Nenhuma credencial é devolvida
ao Fable, ao navegador ou aos artefatos.

Mapeamento de registros:
- entidades com tabela própria em ``0001_init.sql`` (fontes, evidências,
  fatos, comparações, findings, correções) vão para suas tabelas tipadas,
  o que as torna consultáveis no painel do Supabase;
- registros auxiliares (checklist do APOL, draft payload, conflitos de
  fonte) vão para a tabela genérica ``records`` de ``0002_generic_records``.
"""

from __future__ import annotations

from typing import Any, Optional

import httpx

from ...domain.schemas import (
    ApprovalDecision,
    ArtifactRecord,
    AuditEvent,
    CaseIntake,
    CaseRecord,
    CorrectionRecord,
    HumanApproval,
    Role,
)
from ...domain.states import CaseState
from ...jobs.store import new_id, perform_transition
from ...security.redaction import redact

REQUEST_TIMEOUT_SECONDS = 30

# kind lógico -> (tabela tipada, coluna de identificador)
_TYPED_TABLES: dict[str, tuple[str, str]] = {
    "source": ("sources", "source_id"),
    "evidence": ("evidence_items", "evidence_id"),
    "fact": ("facts", "fact_id"),
    "comparison": ("comparisons", "comparison_id"),
    "finding": ("validation_findings", "finding_id"),
    "correction": ("corrections", "correction_id"),
}

# colunas obrigatórias extraídas do payload ao gravar em tabela tipada
_EXTRA_COLUMNS: dict[str, dict[str, str]] = {
    "evidence_items": {"sha256": "sha256"},
    "validation_findings": {"severity": "severity"},
}


class SupabaseError(RuntimeError):
    """Falha de comunicação com o Supabase, com detalhe já redigido."""


class SupabaseCaseStore:
    def __init__(self, url: str, service_role_key: str,
                 transport: Optional[httpx.BaseTransport] = None) -> None:
        base = url.rstrip("/")
        self._client = httpx.Client(
            base_url=f"{base}/rest/v1",
            headers={
                "apikey": service_role_key,
                "Authorization": f"Bearer {service_role_key}",
                "Content-Type": "application/json",
                "Prefer": "return=representation",
            },
            timeout=REQUEST_TIMEOUT_SECONDS,
            transport=transport,
        )

    def close(self) -> None:
        self._client.close()

    def check_connectivity(self) -> dict:
        """Consulta trivial para confirmar credencial e schema no arranque.

        Não interrompe o serviço em caso de falha: o resultado é registrado
        no log para diagnóstico (ver docs/DEPLOYMENT_GUIDE.md). Detecta o
        caso comum de migration ausente.
        """
        self._select("cases", {"select": "case_id", "limit": "1"})
        missing = []
        for table in ("records", "transitions", "human_approvals"):
            try:
                self._select(table, {"select": "*", "limit": "1"})
            except SupabaseError:
                missing.append(table)
        return {"ok": not missing, "missing_tables": missing}

    # -- primitivas REST -------------------------------------------------------

    def _request(self, method: str, table: str,
                 params: Optional[dict] = None,
                 json: Any = None,
                 prefer: Optional[str] = None) -> list[dict]:
        headers = {"Prefer": prefer} if prefer else None
        response = self._client.request(method, f"/{table}", params=params,
                                        json=json, headers=headers)
        if response.status_code >= 400:
            raise SupabaseError(redact(
                f"Supabase respondeu {response.status_code} em "
                f"{method} {table}: {response.text[:300]}"))
        if not response.content:
            return []
        data = response.json()
        return data if isinstance(data, list) else [data]

    def _select(self, table: str, params: dict) -> list[dict]:
        return self._request("GET", table, params=params)

    def _insert(self, table: str, row: dict) -> dict:
        rows = self._request("POST", table, json=row)
        return rows[0] if rows else row

    def _upsert(self, table: str, row: dict) -> dict:
        rows = self._request("POST", table, json=row,
                             prefer="return=representation,"
                                    "resolution=merge-duplicates")
        return rows[0] if rows else row

    def _update(self, table: str, params: dict, changes: dict) -> list[dict]:
        return self._request("PATCH", table, params=params, json=changes)

    # -- casos -----------------------------------------------------------------

    def create_case(self, intake: CaseIntake) -> CaseRecord:
        case = CaseRecord(
            case_id=new_id("CASE"),
            piece_type=intake.piece_type,
            state=CaseState.RECEIVED.value,
            intake=intake,
        )
        self._insert("cases", {
            "case_id": case.case_id,
            "piece_type": case.piece_type.value,
            "state": case.state,
            "intake": intake.model_dump(mode="json"),
            "record": case.model_dump(mode="json"),
            "current_artifact_version": 0,
        })
        self.audit(case.case_id, None, None, CaseState.RECEIVED.value,
                   actor="system", summary="Caso criado a partir do intake")
        return case

    def get_case(self, case_id: str) -> Optional[CaseRecord]:
        rows = self._select("cases", {"case_id": f"eq.{case_id}",
                                      "select": "record"})
        if not rows:
            return None
        return CaseRecord.model_validate(rows[0]["record"])

    def update_case(self, case: CaseRecord) -> None:
        self._update("cases", {"case_id": f"eq.{case.case_id}"}, {
            "state": case.state,
            "record": case.model_dump(mode="json"),
            "current_artifact_version": case.current_artifact_version,
            "deadline_confirmed_by_human": case.deadline_confirmed_by_human,
        })

    def transition_case(self, case_id: str, target: CaseState, *,
                        actor: str, summary: str,
                        job_id: Optional[str] = None,
                        files_produced: Optional[list[str]] = None,
                        error: Optional[dict] = None) -> CaseRecord:
        return perform_transition(
            self, case_id, target, actor=actor, summary=summary,
            job_id=job_id, files_produced=files_produced, error=error)

    # -- jobs retomáveis ---------------------------------------------------------

    def create_job(self, case_id: str, kind: str,
                   idempotency_key: Optional[str] = None) -> str:
        if idempotency_key:
            existing = self._select("jobs", {
                "idempotency_key": f"eq.{idempotency_key}",
                "select": "job_id"})
            if existing:
                return existing[0]["job_id"]
        job_id = new_id("JOB")
        self._insert("jobs", {
            "job_id": job_id, "case_id": case_id, "kind": kind,
            "status": "RUNNING", "idempotency_key": idempotency_key,
            "checkpoint": {},
        })
        return job_id

    def get_job(self, job_id: str) -> Optional[dict]:
        rows = self._select("jobs", {"job_id": f"eq.{job_id}",
                                     "select": "*"})
        if not rows:
            return None
        job = dict(rows[0])
        job["checkpoint"] = job.get("checkpoint") or {}
        return job

    def set_job_status(self, job_id: str, status: str,
                       progress: Optional[str] = None,
                       error: Optional[dict] = None) -> None:
        changes: dict[str, Any] = {"status": status, "error": error}
        if progress is not None:
            changes["progress"] = progress
        self._update("jobs", {"job_id": f"eq.{job_id}"}, changes)

    def step_done(self, job_id: str, step: str) -> bool:
        job = self.get_job(job_id)
        return bool(job and job["checkpoint"].get(step))

    def mark_step(self, job_id: str, step: str, result: Any = True) -> None:
        job = self.get_job(job_id)
        if job is None:
            raise KeyError(f"Job inexistente: {job_id}")
        checkpoint = job["checkpoint"]
        checkpoint[step] = result
        self._update("jobs", {"job_id": f"eq.{job_id}"},
                     {"checkpoint": checkpoint})

    # -- registros ----------------------------------------------------------------

    def put_record(self, case_id: str, kind: str, record_id: str,
                   payload: dict | str) -> None:
        import json as _json
        data = _json.loads(payload) if isinstance(payload, str) else payload
        typed = _TYPED_TABLES.get(kind)
        if typed is None:
            self._upsert("records", {
                "case_id": case_id, "kind": kind, "record_id": record_id,
                "record": data,
            })
            return
        table, id_column = typed
        row = {id_column: record_id, "case_id": case_id, "record": data}
        for column, source_key in _EXTRA_COLUMNS.get(table, {}).items():
            row[column] = data.get(source_key) or ""
        self._upsert(table, row)

    def get_records(self, case_id: str, kind: str) -> list[dict]:
        typed = _TYPED_TABLES.get(kind)
        if typed is None:
            rows = self._select("records", {
                "case_id": f"eq.{case_id}", "kind": f"eq.{kind}",
                "select": "record", "order": "record_id.asc"})
        else:
            table, id_column = typed
            rows = self._select(table, {
                "case_id": f"eq.{case_id}", "select": "record",
                "order": f"{id_column}.asc"})
        return [r["record"] for r in rows]

    def get_record(self, case_id: str, kind: str,
                   record_id: str) -> Optional[dict]:
        typed = _TYPED_TABLES.get(kind)
        if typed is None:
            rows = self._select("records", {
                "case_id": f"eq.{case_id}", "kind": f"eq.{kind}",
                "record_id": f"eq.{record_id}", "select": "record"})
        else:
            table, id_column = typed
            rows = self._select(table, {
                id_column: f"eq.{record_id}", "select": "record"})
        return rows[0]["record"] if rows else None

    # -- artefatos versionados ------------------------------------------------------

    def add_artifact(self, artifact: ArtifactRecord) -> None:
        # versões anteriores do mesmo tipo são preservadas como SUPERSEDED
        previous = self._select("artifacts", {
            "case_id": f"eq.{artifact.case_id}",
            "kind": f"eq.{artifact.kind.value}",
            "status": "neq.SUPERSEDED",
            "select": "artifact_id,record"})
        for row in previous:
            record = dict(row["record"])
            record["status"] = "SUPERSEDED"
            self._update("artifacts",
                         {"artifact_id": f"eq.{row['artifact_id']}"},
                         {"status": "SUPERSEDED", "record": record})
        self._insert("artifacts", {
            "artifact_id": artifact.artifact_id,
            "case_id": artifact.case_id,
            "kind": artifact.kind.value,
            "version": artifact.version,
            "status": artifact.status.value,
            "sha256": artifact.sha256,
            "drive_file_id": artifact.drive_file_id,
            "record": artifact.model_dump(mode="json"),
        })

    def get_artifacts(self, case_id: str,
                      include_superseded: bool = True) -> list[ArtifactRecord]:
        params = {"case_id": f"eq.{case_id}", "select": "record",
                  "order": "version.asc"}
        if not include_superseded:
            params["status"] = "neq.SUPERSEDED"
        rows = self._select("artifacts", params)
        return [ArtifactRecord.model_validate(r["record"]) for r in rows]

    # -- aprovações e correções -------------------------------------------------------

    def record_approval(self, approval: HumanApproval) -> None:
        # o trigger enforce_legal_owner_approval recusa qualquer papel que
        # não seja LEGAL_OWNER, mesmo que o backend erre
        self._insert("human_approvals", {
            "approval_id": approval.approval_id,
            "case_id": approval.case_id,
            "user_email": approval.user_email,
            "user_role": approval.user_role.value,
            "decision": approval.decision.value,
            "artifact_version": approval.artifact_version,
            "notes": approval.notes,
            "decided_at": approval.decided_at,
        })

    def get_approvals(self, case_id: str) -> list[HumanApproval]:
        rows = self._select("human_approvals", {
            "case_id": f"eq.{case_id}", "select": "*",
            "order": "decided_at.asc"})
        return [
            HumanApproval(
                approval_id=r["approval_id"],
                case_id=r["case_id"],
                user_email=r["user_email"],
                user_role=Role(r["user_role"]),
                decision=ApprovalDecision(r["decision"]),
                artifact_version=r["artifact_version"],
                notes=r.get("notes"),
                decided_at=r["decided_at"],
            )
            for r in rows
        ]

    def record_correction(self, corr: CorrectionRecord) -> None:
        self.put_record(corr.case_id, "correction", corr.correction_id,
                        corr.model_dump(mode="json"))

    # -- estado do OAuth -----------------------------------------------------------------

    def oauth_put(self, kind: str, key: str, record: dict) -> None:
        self._upsert("oauth_records",
                     {"kind": kind, "key": key, "record": record})

    def oauth_get(self, kind: str, key: str) -> Optional[dict]:
        rows = self._select("oauth_records", {
            "kind": f"eq.{kind}", "key": f"eq.{key}", "select": "record"})
        return rows[0]["record"] if rows else None

    def oauth_delete(self, kind: str, key: str) -> None:
        self._request("DELETE", "oauth_records",
                      params={"kind": f"eq.{kind}", "key": f"eq.{key}"})

    # -- auditoria ---------------------------------------------------------------------

    def audit(self, case_id: str, job_id: Optional[str],
              previous_state: Optional[str], next_state: str, *,
              actor: str, summary: str,
              files_produced: Optional[list[str]] = None,
              error: Optional[dict] = None) -> None:
        self._insert("transitions", {
            "case_id": case_id,
            "job_id": job_id,
            "previous_state": previous_state,
            "next_state": next_state,
            "actor": actor,
            "summary_redacted": redact(summary),
            "files_produced": files_produced or [],
            "error": error,
        })

    def get_transitions(self, case_id: str) -> list[AuditEvent]:
        rows = self._select("transitions", {
            "case_id": f"eq.{case_id}", "select": "*", "order": "id.asc"})
        return [
            AuditEvent(
                audit_id=str(r["id"]),
                case_id=r["case_id"],
                job_id=r.get("job_id"),
                previous_state=r.get("previous_state"),
                next_state=r["next_state"],
                occurred_at=r["occurred_at"],
                actor=r["actor"],
                summary_redacted=r["summary_redacted"],
                files_produced=r.get("files_produced") or [],
                error=r.get("error"),
            )
            for r in rows
        ]
