"""Testes do adaptador Supabase contra um PostgREST emulado em memória.

O emulador reproduz o subconjunto usado pelo adaptador (insert, upsert por
chave primária, filtros eq/neq, ordenação e patch), permitindo validar a
construção das requisições e a leitura das respostas sem depender de uma
instância real. A verificação contra o Supabase real é feita no ensaio
assistido descrito em docs/DEPLOYMENT_GUIDE.md.
"""

from __future__ import annotations

import json
from collections import defaultdict

import httpx
import pytest

from fable_eixo.domain.schemas import (
    ApprovalDecision,
    ArtifactKind,
    ArtifactRecord,
    ArtifactStatus,
    CaseIntake,
    CorrectionRecord,
    HumanApproval,
    Role,
    Severity,
    ValidationFinding,
)
from fable_eixo.domain.states import CaseState, InvalidTransition
from fable_eixo.integrations.supabase.store import (
    SupabaseCaseStore,
    SupabaseError,
)

PRIMARY_KEYS = {
    "cases": ("case_id",),
    "jobs": ("job_id",),
    "transitions": ("id",),
    "records": ("case_id", "kind", "record_id"),
    "sources": ("source_id",),
    "evidence_items": ("evidence_id",),
    "facts": ("fact_id",),
    "comparisons": ("comparison_id",),
    "validation_findings": ("finding_id",),
    "corrections": ("correction_id",),
    "artifacts": ("artifact_id",),
    "human_approvals": ("approval_id",),
}

RESERVED_PARAMS = {"select", "order", "limit", "offset"}


class FakePostgrest:
    """Emulador mínimo do PostgREST usado pelo adaptador."""

    def __init__(self) -> None:
        self.tables: dict[str, list[dict]] = defaultdict(list)
        self._serial = 0
        self.requests: list[tuple[str, str]] = []

    # -- infraestrutura ------------------------------------------------------

    def handler(self, request: httpx.Request) -> httpx.Response:
        table = request.url.path.rsplit("/", 1)[-1]
        if table not in PRIMARY_KEYS:
            return httpx.Response(404, json={"message": f"no table {table}"})
        self.requests.append((request.method, table))
        if request.method == "GET":
            rows = self._filter(table, request)
            return httpx.Response(200, json=self._order(rows, request))
        if request.method == "POST":
            return self._insert(table, request)
        if request.method == "PATCH":
            body = json.loads(request.content)
            rows = self._filter(table, request)
            for row in rows:
                row.update(body)
            return httpx.Response(200, json=rows)
        return httpx.Response(405, json={"message": "method not allowed"})

    def _defaults(self, table: str, row: dict) -> dict:
        row = dict(row)
        if table == "transitions":
            self._serial += 1
            row.setdefault("id", self._serial)
            row.setdefault("occurred_at", "2026-07-31T00:00:00+00:00")
        if table == "human_approvals":
            row.setdefault("decided_at", "2026-07-31T00:00:00+00:00")
        return row

    def _matches(self, row: dict, request: httpx.Request) -> bool:
        for key, raw in request.url.params.multi_items():
            if key in RESERVED_PARAMS:
                continue
            operator, _, value = raw.partition(".")
            actual = str(row.get(key))
            if operator == "eq" and actual != value:
                return False
            if operator == "neq" and actual == value:
                return False
        return True

    def _filter(self, table: str, request: httpx.Request) -> list[dict]:
        return [r for r in self.tables[table] if self._matches(r, request)]

    @staticmethod
    def _order(rows: list[dict], request: httpx.Request) -> list[dict]:
        order = request.url.params.get("order")
        if not order:
            return rows
        column, _, direction = order.partition(".")
        return sorted(rows, key=lambda r: (r.get(column) is None,
                                           r.get(column)),
                      reverse=direction == "desc")

    def _insert(self, table: str, request: httpx.Request) -> httpx.Response:
        row = self._defaults(table, json.loads(request.content))
        pk = PRIMARY_KEYS[table]
        upsert = "merge-duplicates" in request.headers.get("Prefer", "")
        for index, existing in enumerate(self.tables[table]):
            if all(existing.get(k) == row.get(k) for k in pk):
                if upsert:
                    self.tables[table][index] = {**existing, **row}
                    return httpx.Response(200,
                                          json=[self.tables[table][index]])
                return httpx.Response(409, json={"message": "duplicate key"})
        self.tables[table].append(row)
        return httpx.Response(201, json=[row])


@pytest.fixture()
def fake_db() -> FakePostgrest:
    return FakePostgrest()


@pytest.fixture()
def sb_store(fake_db) -> SupabaseCaseStore:
    store = SupabaseCaseStore(
        "https://projeto-ficticio.supabase.co",
        "chave-service-role-ficticia-de-teste",
        transport=httpx.MockTransport(fake_db.handler),
    )
    yield store
    store.close()


def _intake() -> CaseIntake:
    return CaseIntake(
        piece_type="MANIS", process_number="999000001",
        client_party_name="Empresa Alfa Fictícia Ltda",
        objective="teste do adaptador Supabase",
        authorization_to_collect=True)


# -- casos e auditoria -------------------------------------------------------

def test_cria_e_le_caso(sb_store, fake_db):
    case = sb_store.create_case(_intake())
    assert case.state == CaseState.RECEIVED.value
    assert len(fake_db.tables["cases"]) == 1
    recuperado = sb_store.get_case(case.case_id)
    assert recuperado is not None
    assert recuperado.intake.process_number == "999000001"


def test_caso_inexistente_retorna_none(sb_store):
    assert sb_store.get_case("CASE-nao-existe") is None


def test_transicao_persiste_estado_e_auditoria(sb_store, fake_db):
    case = sb_store.create_case(_intake())
    sb_store.transition_case(case.case_id, CaseState.INTAKE_VALIDATION,
                             actor="teste", summary="intake validado")
    assert sb_store.get_case(case.case_id).state == "INTAKE_VALIDATION"
    trilha = sb_store.get_transitions(case.case_id)
    assert [t.next_state for t in trilha] == ["RECEIVED", "INTAKE_VALIDATION"]
    assert trilha[-1].actor == "teste"


def test_transicao_invalida_rejeitada_tambem_no_supabase(sb_store):
    case = sb_store.create_case(_intake())
    with pytest.raises(InvalidTransition):
        sb_store.transition_case(case.case_id,
                                 CaseState.AWAITING_HUMAN_VALIDATION,
                                 actor="teste", summary="pulo indevido")


def test_auditoria_redige_segredo(sb_store, fake_db):
    case = sb_store.create_case(_intake())
    sb_store.transition_case(
        case.case_id, CaseState.INTAKE_VALIDATION, actor="teste",
        summary="conectado com api_key=abcdef0123456789abcdef0123456789")
    gravado = fake_db.tables["transitions"][-1]["summary_redacted"]
    assert "abcdef0123456789" not in gravado


# -- jobs --------------------------------------------------------------------

def test_job_idempotente_e_checkpoint(sb_store):
    case = sb_store.create_case(_intake())
    j1 = sb_store.create_job(case.case_id, "document_build",
                             idempotency_key="k1")
    j2 = sb_store.create_job(case.case_id, "document_build",
                             idempotency_key="k1")
    assert j1 == j2
    assert sb_store.step_done(j1, "docx_v1") is False
    sb_store.mark_step(j1, "docx_v1", "/caminho/ficticio.docx")
    assert sb_store.step_done(j1, "docx_v1") is True
    assert sb_store.get_job(j1)["checkpoint"]["docx_v1"] == \
        "/caminho/ficticio.docx"


def test_status_de_job_preserva_progresso(sb_store):
    case = sb_store.create_case(_intake())
    job = sb_store.create_job(case.case_id, "research")
    sb_store.set_job_status(job, "RUNNING", progress="coletando fontes")
    sb_store.set_job_status(job, "DONE")
    assert sb_store.get_job(job)["progress"] == "coletando fontes"


# -- registros ----------------------------------------------------------------

def test_registro_tipado_vai_para_tabela_propria(sb_store, fake_db):
    case = sb_store.create_case(_intake())
    sb_store.put_record(case.case_id, "evidence", "EVD-001", {
        "evidence_id": "EVD-001", "sha256": "a" * 64,
        "description": "captura fictícia"})
    assert len(fake_db.tables["evidence_items"]) == 1
    # coluna obrigatória extraída do payload
    assert fake_db.tables["evidence_items"][0]["sha256"] == "a" * 64
    assert sb_store.get_record(case.case_id, "evidence",
                               "EVD-001")["description"] == "captura fictícia"


def test_registro_auxiliar_vai_para_tabela_generica(sb_store, fake_db):
    case = sb_store.create_case(_intake())
    sb_store.put_record(case.case_id, "apol_checklist", "peticao_oposicao",
                        {"item_id": "peticao_oposicao", "status": "PENDENTE"})
    assert len(fake_db.tables["records"]) == 1
    assert not fake_db.tables["evidence_items"]


def test_put_record_atualiza_sem_duplicar(sb_store, fake_db):
    case = sb_store.create_case(_intake())
    for status in ("PENDENTE", "RECEBIDO"):
        sb_store.put_record(case.case_id, "apol_checklist", "peticao",
                            {"item_id": "peticao", "status": status})
    assert len(fake_db.tables["records"]) == 1
    assert sb_store.get_record(case.case_id, "apol_checklist",
                               "peticao")["status"] == "RECEBIDO"


def test_get_records_lista_por_tipo(sb_store):
    case = sb_store.create_case(_intake())
    sb_store.put_record(case.case_id, "fact", "FACT-001",
                        {"fact_id": "FACT-001", "statement": "fato A"})
    sb_store.put_record(case.case_id, "fact", "FACT-002",
                        {"fact_id": "FACT-002", "statement": "fato B"})
    fatos = sb_store.get_records(case.case_id, "fact")
    assert [f["fact_id"] for f in fatos] == ["FACT-001", "FACT-002"]


def test_finding_extrai_severidade(sb_store, fake_db):
    case = sb_store.create_case(_intake())
    finding = ValidationFinding(
        finding_id="FND-001", case_id=case.case_id,
        severity=Severity.BLOCKER, category="teste",
        message="bloqueio fictício", check_name="t")
    sb_store.put_record(case.case_id, "finding", finding.finding_id,
                        finding.model_dump(mode="json"))
    assert fake_db.tables["validation_findings"][0]["severity"] == "BLOCKER"


# -- artefatos, aprovações e correções -------------------------------------------

def _artifact(case_id: str, version: int) -> ArtifactRecord:
    return ArtifactRecord(
        artifact_id=f"ART-{version:03d}", case_id=case_id,
        kind=ArtifactKind.DOCX_REVISAO, version=version,
        file_name=f"peca_v{version}.docx",
        mime_type="application/vnd.openxmlformats-officedocument."
                  "wordprocessingml.document",
        size_bytes=1000, sha256="b" * 64,
        storage_path=f"/tmp/peca_v{version}.docx",
        status=ArtifactStatus.RASCUNHO_TECNICO)


def test_nova_versao_marca_anterior_como_superseded(sb_store):
    case = sb_store.create_case(_intake())
    sb_store.add_artifact(_artifact(case.case_id, 1))
    sb_store.add_artifact(_artifact(case.case_id, 2))
    todos = sb_store.get_artifacts(case.case_id)
    assert [(a.version, a.status.value) for a in todos] == [
        (1, "SUPERSEDED"), (2, "RASCUNHO_TECNICO")]
    vigentes = sb_store.get_artifacts(case.case_id,
                                      include_superseded=False)
    assert [a.version for a in vigentes] == [2]


def test_aprovacao_humana_persiste(sb_store, fake_db):
    case = sb_store.create_case(_intake())
    approval = HumanApproval(
        approval_id="APR-001", case_id=case.case_id,
        user_email="legal.owner.teste@example.invalid",
        user_role=Role.LEGAL_OWNER,
        decision=ApprovalDecision.APROVADO, artifact_version=1,
        notes="aprovação fictícia")
    sb_store.record_approval(approval)
    assert fake_db.tables["human_approvals"][0]["user_role"] == "LEGAL_OWNER"
    lidas = sb_store.get_approvals(case.case_id)
    assert lidas[0].decision == ApprovalDecision.APROVADO


def test_correcao_persiste_na_tabela_tipada(sb_store, fake_db):
    case = sb_store.create_case(_intake())
    sb_store.record_correction(CorrectionRecord(
        correction_id="COR-001", case_id=case.case_id,
        version_from=1, version_to=2,
        requested_by="legal.owner.teste@example.invalid",
        description="corrigir seção 2"))
    assert len(fake_db.tables["corrections"]) == 1


# -- erros ----------------------------------------------------------------------

def test_erro_http_vira_excecao_clara(sb_store):
    with pytest.raises(SupabaseError, match="404"):
        sb_store._select("tabela_inexistente", {})


# -- verificação de conectividade -------------------------------------------------

def test_check_connectivity_detecta_schema_completo(sb_store):
    assert sb_store.check_connectivity() == {"ok": True, "missing_tables": []}


def test_check_connectivity_aponta_migration_faltante(fake_db):
    """Se a migration 0002 não foi aplicada, o arranque avisa qual tabela
    está faltando em vez de falhar silenciosamente depois."""
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/records"):
            return httpx.Response(404, json={"message": "relation not found"})
        return fake_db.handler(request)

    store = SupabaseCaseStore(
        "https://projeto-ficticio.supabase.co", "chave-ficticia",
        transport=httpx.MockTransport(handler))
    resultado = store.check_connectivity()
    store.close()
    assert resultado["ok"] is False
    assert resultado["missing_tables"] == ["records"]
