"""Engine da matriz de teses: verifica se cada tese selecionada tem os
requisitos probatórios mínimos e a aprovação necessária."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

DEFAULT_MATRIX = Path(__file__).resolve().parents[3] / \
    "modules" / "manis" / "rules" / "argument_matrix.yaml"


@dataclass
class ThesisCheck:
    thesis_id: str
    ok: bool
    missing_requirements: list[str] = field(default_factory=list)
    missing_approval: bool = False
    risks: list[str] = field(default_factory=list)


class ArgumentMatrixEngine:
    def __init__(self, matrix_path: str | Path = DEFAULT_MATRIX) -> None:
        data = yaml.safe_load(Path(matrix_path).read_text("utf-8"))
        self.core = {t["id"]: t for t in data.get("core_always", [])}
        self.conditional = {t["id"]: t for t in data.get("conditional", [])}

    def known_theses(self) -> set[str]:
        return set(self.core) | set(self.conditional)

    def check_thesis(
        self,
        thesis_id: str,
        satisfied_requirements: set[str],
        guilherme_approvals: set[str] | None = None,
    ) -> ThesisCheck:
        approvals = guilherme_approvals or set()
        thesis = self.core.get(thesis_id) or self.conditional.get(thesis_id)
        if thesis is None:
            return ThesisCheck(thesis_id=thesis_id, ok=False,
                               missing_requirements=["TESE_DESCONHECIDA"])
        required = thesis.get("evidence_requirements") or []
        missing = [r for r in required if r not in satisfied_requirements]
        needs_approval = bool(thesis.get("requires_guilherme_approval"))
        missing_approval = needs_approval and thesis_id not in approvals
        return ThesisCheck(
            thesis_id=thesis_id,
            ok=not missing and not missing_approval,
            missing_requirements=missing,
            missing_approval=missing_approval,
            risks=list(thesis.get("risks") or []),
        )

    def check_selection(
        self,
        selected: list[str],
        satisfied_requirements: set[str],
        guilherme_approvals: set[str] | None = None,
    ) -> list[ThesisCheck]:
        return [self.check_thesis(t, satisfied_requirements,
                                  guilherme_approvals) for t in selected]
