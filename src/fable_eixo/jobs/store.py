"""Store de casos e jobs retomáveis.

Contrato único (`CaseStore`) com implementação SQLite para desenvolvimento e
testes. Em produção o mesmo contrato é servido pelo Supabase (Postgres) —
migrations equivalentes em ``supabase/migrations/``. Nenhum job depende da
permanência da VM: todo estado, checkpoint e auditoria vive no banco.
"""

from __future__ import annotations

import functools
import json
import sqlite3
import threading
import uuid
from pathlib import Path
from typing import Optional

from ..domain.schemas import (
    ArtifactRecord,
    AuditEvent,
    CaseIntake,
    CaseRecord,
    CorrectionRecord,
    HumanApproval,
)
from ..domain.states import CaseState, assert_transition
from ..security.redaction import redact

_SCHEMA = """
CREATE TABLE IF NOT EXISTS cases (
    case_id TEXT PRIMARY KEY,
    state TEXT NOT NULL,
    json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS jobs (
    job_id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL REFERENCES cases(case_id),
    kind TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'RUNNING',
    idempotency_key TEXT UNIQUE,
    checkpoint TEXT NOT NULL DEFAULT '{}',
    progress TEXT,
    error TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS transitions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    job_id TEXT,
    previous_state TEXT,
    next_state TEXT NOT NULL,
    occurred_at TEXT NOT NULL DEFAULT (datetime('now')),
    actor TEXT NOT NULL,
    summary_redacted TEXT NOT NULL,
    files_produced TEXT NOT NULL DEFAULT '[]',
    error TEXT
);
CREATE TABLE IF NOT EXISTS records (
    case_id TEXT NOT NULL,
    kind TEXT NOT NULL,       -- source|evidence|fact|comparison|finding|event|party|mark|correction
    record_id TEXT NOT NULL,
    json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (case_id, kind, record_id)
);
CREATE TABLE IF NOT EXISTS artifacts (
    artifact_id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    version INTEGER NOT NULL,
    status TEXT NOT NULL,
    json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS approvals (
    approval_id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL,
    json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS oauth_records (
    kind TEXT NOT NULL,       -- client|pending|code|access|refresh
    key TEXT NOT NULL,
    json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (kind, key)
);
"""


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


def perform_transition(
    store,
    case_id: str,
    target: CaseState,
    *,
    actor: str,
    summary: str,
    job_id: Optional[str] = None,
    files_produced: Optional[list[str]] = None,
    error: Optional[dict] = None,
) -> CaseRecord:
    """Transição validada + auditoria (§7), compartilhada por todos os
    backends de persistência. Exige apenas ``get_case``, ``update_case`` e
    ``audit`` no store."""
    case = store.get_case(case_id)
    if case is None:
        raise KeyError(f"Caso inexistente: {case_id}")
    current = CaseState(case.state)
    assert_transition(current, target)
    case.state = target.value
    store.update_case(case)
    store.audit(case_id, job_id, current.value, target.value,
                actor=actor, summary=summary,
                files_produced=files_produced or [], error=error)
    return case


def _synchronized(method):
    """Serializa o acesso à conexão SQLite.

    O servidor MCP executa as ferramentas em threads do pool, e uma conexão
    SQLite não pode ser usada na thread em que não foi criada. Abrimos a
    conexão com ``check_same_thread=False`` e protegemos cada operação com
    um lock reentrante.
    """

    @functools.wraps(method)
    def wrapper(self, *args, **kwargs):
        with self._lock:
            return method(self, *args, **kwargs)

    return wrapper


class CaseStore:
    """Implementação SQLite do contrato de persistência."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = str(db_path)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    # -- casos ---------------------------------------------------------------

    @_synchronized
    def create_case(self, intake: CaseIntake) -> CaseRecord:
        case = CaseRecord(
            case_id=new_id("CASE"),
            piece_type=intake.piece_type,
            state=CaseState.RECEIVED.value,
            intake=intake,
        )
        self._conn.execute(
            "INSERT INTO cases (case_id, state, json) VALUES (?, ?, ?)",
            (case.case_id, case.state, case.model_dump_json()),
        )
        self._conn.commit()
        self.audit(case.case_id, None, None, CaseState.RECEIVED.value,
                   actor="system", summary="Caso criado a partir do intake")
        return case

    @_synchronized
    def get_case(self, case_id: str) -> Optional[CaseRecord]:
        row = self._conn.execute(
            "SELECT json FROM cases WHERE case_id = ?", (case_id,)
        ).fetchone()
        return CaseRecord.model_validate_json(row["json"]) if row else None

    @_synchronized
    def _save_case(self, case: CaseRecord) -> None:
        self._conn.execute(
            "UPDATE cases SET state = ?, json = ?, "
            "updated_at = datetime('now') WHERE case_id = ?",
            (case.state, case.model_dump_json(), case.case_id),
        )
        self._conn.commit()

    @_synchronized
    def update_case(self, case: CaseRecord) -> None:
        self._save_case(case)

    @_synchronized
    def transition_case(
        self,
        case_id: str,
        target: CaseState,
        *,
        actor: str,
        summary: str,
        job_id: Optional[str] = None,
        files_produced: Optional[list[str]] = None,
        error: Optional[dict] = None,
    ) -> CaseRecord:
        """Transição validada + auditoria (§7). Resumo sempre redigido."""
        return perform_transition(
            self, case_id, target, actor=actor, summary=summary,
            job_id=job_id, files_produced=files_produced, error=error)

    # -- jobs retomáveis -------------------------------------------------------

    @_synchronized
    def create_job(self, case_id: str, kind: str,
                   idempotency_key: Optional[str] = None) -> str:
        if idempotency_key:
            row = self._conn.execute(
                "SELECT job_id FROM jobs WHERE idempotency_key = ?",
                (idempotency_key,),
            ).fetchone()
            if row:
                return row["job_id"]
        job_id = new_id("JOB")
        self._conn.execute(
            "INSERT INTO jobs (job_id, case_id, kind, idempotency_key) "
            "VALUES (?, ?, ?, ?)",
            (job_id, case_id, kind, idempotency_key),
        )
        self._conn.commit()
        return job_id

    @_synchronized
    def get_job(self, job_id: str) -> Optional[dict]:
        row = self._conn.execute(
            "SELECT * FROM jobs WHERE job_id = ?", (job_id,)
        ).fetchone()
        if not row:
            return None
        d = dict(row)
        d["checkpoint"] = json.loads(d["checkpoint"])
        d["error"] = json.loads(d["error"]) if d["error"] else None
        return d

    @_synchronized
    def set_job_status(self, job_id: str, status: str,
                       progress: Optional[str] = None,
                       error: Optional[dict] = None) -> None:
        self._conn.execute(
            "UPDATE jobs SET status = ?, progress = COALESCE(?, progress), "
            "error = ?, updated_at = datetime('now') WHERE job_id = ?",
            (status, progress, json.dumps(error) if error else None, job_id),
        )
        self._conn.commit()

    @_synchronized
    def step_done(self, job_id: str, step: str) -> bool:
        job = self.get_job(job_id)
        return bool(job and job["checkpoint"].get(step))

    @_synchronized
    def mark_step(self, job_id: str, step: str, result: object = True) -> None:
        job = self.get_job(job_id)
        if job is None:
            raise KeyError(f"Job inexistente: {job_id}")
        cp = job["checkpoint"]
        cp[step] = result
        self._conn.execute(
            "UPDATE jobs SET checkpoint = ?, updated_at = datetime('now') "
            "WHERE job_id = ?",
            (json.dumps(cp), job_id),
        )
        self._conn.commit()

    # -- registros genéricos ----------------------------------------------------

    @_synchronized
    def put_record(self, case_id: str, kind: str, record_id: str,
                   payload: dict | str) -> None:
        data = payload if isinstance(payload, str) else json.dumps(
            payload, ensure_ascii=False)
        self._conn.execute(
            "INSERT OR REPLACE INTO records (case_id, kind, record_id, json) "
            "VALUES (?, ?, ?, ?)",
            (case_id, kind, record_id, data),
        )
        self._conn.commit()

    @_synchronized
    def get_records(self, case_id: str, kind: str) -> list[dict]:
        rows = self._conn.execute(
            "SELECT json FROM records WHERE case_id = ? AND kind = ? "
            "ORDER BY record_id",
            (case_id, kind),
        ).fetchall()
        return [json.loads(r["json"]) for r in rows]

    @_synchronized
    def get_record(self, case_id: str, kind: str,
                   record_id: str) -> Optional[dict]:
        row = self._conn.execute(
            "SELECT json FROM records WHERE case_id = ? AND kind = ? "
            "AND record_id = ?",
            (case_id, kind, record_id),
        ).fetchone()
        return json.loads(row["json"]) if row else None

    # -- artefatos versionados ---------------------------------------------------

    @_synchronized
    def add_artifact(self, artifact: ArtifactRecord) -> None:
        # versões anteriores do mesmo tipo são preservadas como SUPERSEDED
        self._conn.execute(
            "UPDATE artifacts SET status = 'SUPERSEDED', "
            "json = json_set(json, '$.status', 'SUPERSEDED') "
            "WHERE case_id = ? AND kind = ? AND status != 'SUPERSEDED'",
            (artifact.case_id, artifact.kind.value),
        )
        self._conn.execute(
            "INSERT INTO artifacts (artifact_id, case_id, kind, version, "
            "status, json) VALUES (?, ?, ?, ?, ?, ?)",
            (artifact.artifact_id, artifact.case_id, artifact.kind.value,
             artifact.version, artifact.status.value,
             artifact.model_dump_json()),
        )
        self._conn.commit()

    @_synchronized
    def get_artifacts(self, case_id: str,
                      include_superseded: bool = True) -> list[ArtifactRecord]:
        q = "SELECT json FROM artifacts WHERE case_id = ?"
        if not include_superseded:
            q += " AND status != 'SUPERSEDED'"
        q += " ORDER BY version, kind"
        rows = self._conn.execute(q, (case_id,)).fetchall()
        return [ArtifactRecord.model_validate_json(r["json"]) for r in rows]

    # -- aprovações ----------------------------------------------------------------

    @_synchronized
    def record_approval(self, approval: HumanApproval) -> None:
        self._conn.execute(
            "INSERT INTO approvals (approval_id, case_id, json) "
            "VALUES (?, ?, ?)",
            (approval.approval_id, approval.case_id,
             approval.model_dump_json()),
        )
        self._conn.commit()

    @_synchronized
    def get_approvals(self, case_id: str) -> list[HumanApproval]:
        rows = self._conn.execute(
            "SELECT json FROM approvals WHERE case_id = ? ORDER BY created_at",
            (case_id,),
        ).fetchall()
        return [HumanApproval.model_validate_json(r["json"]) for r in rows]

    @_synchronized
    def record_correction(self, corr: CorrectionRecord) -> None:
        self.put_record(corr.case_id, "correction", corr.correction_id,
                        corr.model_dump(mode="json"))

    # -- estado do OAuth ------------------------------------------------------------

    @_synchronized
    def oauth_put(self, kind: str, key: str, record: dict) -> None:
        self._conn.execute(
            "INSERT OR REPLACE INTO oauth_records (kind, key, json) "
            "VALUES (?, ?, ?)",
            (kind, key, json.dumps(record, ensure_ascii=False)),
        )
        self._conn.commit()

    @_synchronized
    def oauth_get(self, kind: str, key: str) -> Optional[dict]:
        row = self._conn.execute(
            "SELECT json FROM oauth_records WHERE kind = ? AND key = ?",
            (kind, key),
        ).fetchone()
        return json.loads(row["json"]) if row else None

    @_synchronized
    def oauth_delete(self, kind: str, key: str) -> None:
        self._conn.execute(
            "DELETE FROM oauth_records WHERE kind = ? AND key = ?",
            (kind, key))
        self._conn.commit()

    # -- auditoria -----------------------------------------------------------------

    @_synchronized
    def audit(self, case_id: str, job_id: Optional[str],
              previous_state: Optional[str], next_state: str, *,
              actor: str, summary: str,
              files_produced: Optional[list[str]] = None,
              error: Optional[dict] = None) -> None:
        self._conn.execute(
            "INSERT INTO transitions (case_id, job_id, previous_state, "
            "next_state, actor, summary_redacted, files_produced, error) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (case_id, job_id, previous_state, next_state, actor,
             redact(summary), json.dumps(files_produced or []),
             json.dumps(error, ensure_ascii=False) if error else None),
        )
        self._conn.commit()

    @_synchronized
    def get_transitions(self, case_id: str) -> list[AuditEvent]:
        rows = self._conn.execute(
            "SELECT * FROM transitions WHERE case_id = ? ORDER BY id",
            (case_id,),
        ).fetchall()
        out: list[AuditEvent] = []
        for r in rows:
            out.append(AuditEvent(
                audit_id=str(r["id"]),
                case_id=r["case_id"],
                job_id=r["job_id"],
                previous_state=r["previous_state"],
                next_state=r["next_state"],
                occurred_at=r["occurred_at"],
                actor=r["actor"],
                summary_redacted=r["summary_redacted"],
                files_produced=json.loads(r["files_produced"]),
                error=json.loads(r["error"]) if r["error"] else None,
            ))
        return out
