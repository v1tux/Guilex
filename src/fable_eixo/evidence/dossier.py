"""Dossiê estruturado de fatos e evidências (§11).

Gera: case_facts.json, sources.jsonl, evidence_index.json,
comparison_matrix.json, open_questions.json e EVIDENCE_REPORT.md.

Regras:
- todo fato material aponta para ≥1 evidência; toda evidência lista os fatos
  que sustenta (vínculo bidirecional verificado);
- tipos de fato claramente separados (comprovado, alegações, inferência,
  entendimento, controvérsia, pendência);
- a redação final só é liberada quando todos os fatos essenciais estiverem
  comprovados ou aprovados como pendência por Guilherme.
"""

from __future__ import annotations

import json
from pathlib import Path

from ..domain.schemas import Fact, FactType
from ..jobs.store import CaseStore


class DossierBuilder:
    def __init__(self, store: CaseStore) -> None:
        self.store = store

    def add_fact(self, fact: Fact) -> None:
        self.store.put_record(fact.case_id, "fact", fact.fact_id,
                              fact.model_dump(mode="json"))
        # vínculo bidirecional: evidência lista os fatos que sustenta
        for evd_id in fact.evidence_refs:
            ev = self.store.get_record(fact.case_id, "evidence", evd_id)
            if ev and fact.fact_id not in ev.get("supports_facts", []):
                ev.setdefault("supports_facts", []).append(fact.fact_id)
                self.store.put_record(fact.case_id, "evidence", evd_id, ev)

    # -- verificações ------------------------------------------------------------

    def unproven_material_facts(self, case_id: str) -> list[dict]:
        """Fatos materiais (comprovado/alegações usadas como base) sem
        evidência vinculada."""
        problems = []
        for f in self.store.get_records(case_id, "fact"):
            needs_evidence = f["fact_type"] in (
                FactType.FATO_COMPROVADO.value,
                FactType.ALEGACAO_CLIENTE.value,
                FactType.ALEGACAO_OPOENTE.value,
            )
            if needs_evidence and not f.get("evidence_refs"):
                problems.append(f)
        return problems

    def essential_facts_ready(self, case_id: str) -> tuple[bool, list[str]]:
        """True quando todo fato essencial está comprovado (com evidência)
        ou explicitamente aprovado como pendência por Guilherme."""
        pending: list[str] = []
        for f in self.store.get_records(case_id, "fact"):
            if not f.get("essential"):
                continue
            proven = (f["fact_type"] == FactType.FATO_COMPROVADO.value
                      and f.get("evidence_refs"))
            approved_pending = (f["fact_type"] == FactType.PENDENCIA.value
                                and f.get("approved_as_pending_by"))
            if not (proven or approved_pending):
                pending.append(f"{f['fact_id']}: {f['statement']}")
        return (not pending, pending)

    # -- exportação ----------------------------------------------------------------

    def export(self, case_id: str, out_dir: str | Path) -> dict[str, str]:
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        facts = self.store.get_records(case_id, "fact")
        sources = self.store.get_records(case_id, "source")
        evidence = self.store.get_records(case_id, "evidence")
        comparisons = self.store.get_records(case_id, "comparison")
        conflicts = self.store.get_records(case_id, "source_conflict")

        ready, pending = self.essential_facts_ready(case_id)
        open_questions = {
            "essential_facts_ready": ready,
            "pending_essential_facts": pending,
            "source_conflicts": conflicts,
            "facts_without_evidence": [
                f["fact_id"] for f in self.unproven_material_facts(case_id)
            ],
        }

        # Cadastro da oponente coletado em fonte aberta. Fica em arquivo
        # próprio para o Fable citar razão social, situação e CNAE sem ter
        # de garimpar no índice de fontes.
        company = self.store.get_records(case_id, "company_registry")

        paths = {
            "case_facts": out / "case_facts.json",
            "evidence_index": out / "evidence_index.json",
            "comparison_matrix": out / "comparison_matrix.json",
            "opponent_registry": out / "opponent_registry.json",
            "open_questions": out / "open_questions.json",
        }
        paths["opponent_registry"].write_text(
            json.dumps(company, ensure_ascii=False, indent=2), "utf-8")
        paths["case_facts"].write_text(
            json.dumps(facts, ensure_ascii=False, indent=2), "utf-8")
        paths["evidence_index"].write_text(
            json.dumps(evidence, ensure_ascii=False, indent=2), "utf-8")
        paths["comparison_matrix"].write_text(
            json.dumps(comparisons, ensure_ascii=False, indent=2), "utf-8")
        paths["open_questions"].write_text(
            json.dumps(open_questions, ensure_ascii=False, indent=2), "utf-8")

        sources_path = out / "sources.jsonl"
        with open(sources_path, "w", encoding="utf-8") as fh:
            for s in sources:
                fh.write(json.dumps(s, ensure_ascii=False) + "\n")

        report_path = out / "EVIDENCE_REPORT.md"
        report_path.write_text(
            self._render_report(case_id, facts, sources, evidence,
                                comparisons, open_questions), "utf-8")

        result = {k: str(v) for k, v in paths.items()}
        result["sources"] = str(sources_path)
        result["report"] = str(report_path)
        return result

    @staticmethod
    def _render_report(case_id: str, facts: list[dict], sources: list[dict],
                       evidence: list[dict], comparisons: list[dict],
                       open_questions: dict) -> str:
        lines = [
            f"# Relatório de evidências — {case_id}",
            "",
            f"Fatos: {len(facts)} · Fontes: {len(sources)} · "
            f"Evidências: {len(evidence)} · Comparações: {len(comparisons)}",
            "",
            "## Fatos por tipo",
            "",
        ]
        by_type: dict[str, list[dict]] = {}
        for f in facts:
            by_type.setdefault(f["fact_type"], []).append(f)
        for ftype, items in sorted(by_type.items()):
            lines.append(f"### {ftype}")
            for f in items:
                refs = ", ".join(f.get("evidence_refs") or ["SEM EVIDÊNCIA"])
                essential = " **[ESSENCIAL]**" if f.get("essential") else ""
                lines.append(f"- `{f['fact_id']}`{essential} "
                             f"{f['statement']} — provas: {refs}")
            lines.append("")
        lines += ["## Fontes", ""]
        for s in sources:
            lines.append(
                f"- `{s['source_id']}` [{s['source_type']}] "
                f"{s['final_url']} (acesso {s['accessed_at'][:10]}, "
                f"confiança {s['confidence']})")
        lines += ["", "## Evidências", ""]
        for e in evidence:
            derived = (f" ← derivada de {e['derived_from']}"
                       if e.get("derived_from") else "")
            lines.append(
                f"- `{e['evidence_id']}` [{e['kind']}] {e['description']} "
                f"(sha256 {e['sha256'][:12]}…{derived})")
        lines += ["", "## Matriz comparativa", ""]
        if not comparisons:
            lines.append("Nenhuma comparação registrada — rode "
                         "`research_start` com os dados dos dois sinais.")
        for matriz in comparisons:
            lines += DossierBuilder._render_comparison(matriz)
        lines += ["", "## Pendências e conflitos", "",
                  "```json",
                  json.dumps(open_questions, ensure_ascii=False, indent=2),
                  "```", ""]
        return "\n".join(lines)

    @staticmethod
    def _render_comparison(matriz: dict) -> list[str]:
        """A matriz em texto, com a fronteira dita em toda leitura.

        O aviso não é decoração: sem ele, uma tabela de coincidências é
        lida como se tivesse concluído colidência — e ninguém concluiu.
        """
        linhas = ["| Campo | Cliente | Oponente | Coincide |",
                  "|---|---|---|---|"]
        for linha in matriz.get("rows", []):
            coincide = {True: "sim", False: "não",
                        None: "**não coletado**"}[linha.get("match")]
            linhas.append(
                f"| {linha['label']} | {linha.get('client_value') or '—'} "
                f"| {linha.get('opponent_value') or '—'} | {coincide} |")

        sobreposicao = matriz.get("textual_overlap") or {}
        anterioridade = matriz.get("anteriority") or {}
        anterior = anterioridade.get("earlier") or "não apurado"
        dias = anterioridade.get("days_apart")
        linhas += [
            "",
            f"Trecho de texto em comum — prefixo: "
            f"`{sobreposicao.get('common_prefix') or '—'}` · sufixo: "
            f"`{sobreposicao.get('common_suffix') or '—'}`",
            f"Depósito anterior: **{anterior}**"
            + (f" (diferença de {dias} dias)" if dias is not None else ""),
            "",
            "> Esta matriz é **insumo**, não parecer. Colidência, risco de "
            "confusão, afinidade mercadológica e distintividade são juízo "
            "jurídico e não foram avaliados aqui. `não coletado` significa "
            "dado ausente, nunca divergência.",
        ]
        return linhas


COMPARISON_FACTORS = [
    "conjunto visual",
    "elementos nominativos",
    "fonética",
    "significado/ideologia",
    "cores e tipografia",
    "apresentação das marcas",
    "produtos e serviços",
    "classe e especificações",
    "natureza da atividade",
    "público-alvo",
    "canais de venda e distribuição",
    "localização e âmbito de atuação",
    "histórico de uso",
    "afinidade mercadológica",
    "risco concreto de confusão ou associação",
    "coexistências ou precedentes relevantes",
]
