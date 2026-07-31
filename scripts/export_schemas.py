#!/usr/bin/env python3
"""Exporta os JSON Schemas dos modelos de domínio para
modules/manis/schemas/ (consumíveis pelo Fable e por validadores externos)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from fable_eixo.domain import schemas as s  # noqa: E402

EXPORTS = {
    "case_intake": s.CaseIntake,
    "case_record": s.CaseRecord,
    "party": s.Party,
    "mark_record": s.MarkRecord,
    "procedural_event": s.ProceduralEvent,
    "source_record": s.SourceRecord,
    "evidence_item": s.EvidenceItem,
    "fact": s.Fact,
    "comparison_record": s.ComparisonRecord,
    "draft_payload": s.DraftPayload,
    "validation_finding": s.ValidationFinding,
    "artifact_record": s.ArtifactRecord,
    "human_approval": s.HumanApproval,
    "audit_event": s.AuditEvent,
    "correction_record": s.CorrectionRecord,
}


def main() -> None:
    out_dir = REPO / "modules" / "manis" / "schemas"
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, model in EXPORTS.items():
        schema = model.model_json_schema()
        schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
        path = out_dir / f"{name}.schema.json"
        path.write_text(json.dumps(schema, ensure_ascii=False, indent=2),
                        "utf-8")
        print(f"exportado: {path.relative_to(REPO)}")


if __name__ == "__main__":
    main()
