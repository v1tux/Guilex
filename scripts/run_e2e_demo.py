#!/usr/bin/env python3
"""Demonstração ponta a ponta com DADOS FICTÍCIOS (mock_apol).

Percorre RECEIVED → … → CLOSED e grava os artefatos em runtime/demo/.
Uso: python scripts/run_e2e_demo.py
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO))

from tests.conftest import (  # noqa: E402
    build_fict_draft_payload,
    make_fict_pdf,
    make_fict_screenshot,
)
from fable_eixo.documents.office_config import OfficeConfig  # noqa: E402
from fable_eixo.domain.schemas import (  # noqa: E402
    ApprovalDecision,
    Fact,
    FactType,
    MaterialClass,
    Role,
    SourceType,
)
from fable_eixo.evidence.records import EvidenceRegistry  # noqa: E402
from fable_eixo.integrations.google_drive.client import LocalMockDrive  # noqa: E402
from fable_eixo.integrations.public_web.research import (  # noqa: E402
    FetchResult,
    ResearchService,
)
from fable_eixo.jobs.store import CaseStore  # noqa: E402
from fable_eixo.security.auth import AuthContext  # noqa: E402
from fable_eixo.services.case_service import CaseService  # noqa: E402


def main() -> None:
    demo = REPO / "runtime" / "demo"
    if demo.exists():
        shutil.rmtree(demo)
    demo.mkdir(parents=True)

    print("=== Demonstração e2e FICTÍCIA (mock_apol) ===\n")

    # fixtures fictícias "aprovadas" só para a demo (produção segue bloqueada)
    office_cfg = json.loads(
        (REPO / "config" / "dados_oficiais_escritorio.json").read_text(
            "utf-8"))
    office_cfg["validation_status"] = "CONFIRMED_BY_GUILHERME"
    office_cfg["source_note"] = "FIXTURE FICTÍCIA DA DEMO"
    office_path = demo / "office_fict.json"
    office_path.write_text(json.dumps(office_cfg, ensure_ascii=False))
    letterhead_path = demo / "letterhead_fict.json"
    letterhead_path.write_text(json.dumps(
        {"status": "VALIDATED", "validated_by": "FIXTURE_DEMO"}))

    store = CaseStore(demo / "demo.sqlite3")
    drive = LocalMockDrive(demo / "drive")
    service = CaseService(store, drive, demo / "work",
                          office=OfficeConfig.load(office_path),
                          letterhead_file=letterhead_path)
    owner = AuthContext(user_email="legal.owner.teste@example.invalid",
                        role=Role.LEGAL_OWNER)

    intake = {
        "piece_type": "MANIS",
        "process_number": "999000001",
        "client_party_name": "Empresa Alfa Fictícia Ltda",
        "client_role": "OPOSTA",
        "objective": "Manifestação à oposição fictícia (demo)",
        "authorization_to_collect": True,
    }
    case = service.create_case(intake, actor=owner.user_email)
    print(f"[1] Caso criado: {case.case_id} (estado {case.state})")

    req = service.start_apol_collection(case.case_id, actor=owner.user_email)
    print(f"[2] Checklist APOL assistido ({len(req.checklist)} itens) — "
          f"pasta {req.intake_folder}")

    uploads = demo / "uploads"
    uploads.mkdir()
    files = {
        "peticao_oposicao": make_fict_pdf(uploads / "peticao.pdf",
                                          "peticao ficticia"),
        "extrato_processo": make_fict_pdf(uploads / "extrato.pdf",
                                          "extrato ficticio"),
        "rpi_notificacao": make_fict_pdf(uploads / "rpi.pdf",
                                         "rpi ficticia"),
    }
    for item_id, path in files.items():
        ev, refusal = service.apol.validate_uploaded_file(
            case.case_id, item_id, path, MaterialClass.APOL_USER_EXPORT)
        assert refusal is None, refusal
    status = service.apol.get_collection_status(case.case_id, req.job_id)
    print(f"[3] Uploads validados; coleta completa: {status.complete}")

    research = ResearchService(store, fetcher=lambda u: FetchResult(
        final_url=u, status=200, content=b"ficticio", content_type="text/html"))
    src = research.register_source(
        case.case_id, "https://exemplo-ficticio.invalid/site-oposta",
        SourceType.SITE_OFICIAL_PARTE, page_title="Site fictício")
    registry = EvidenceRegistry(store, demo / "evidencias")
    shot = make_fict_screenshot(demo / "site.png", "site-oposta")
    integral = registry.register_integral_capture(
        case.case_id, shot, url=src.final_url, page_title="Site fictício",
        source_id=src.source_id)
    crop = registry.create_crop(integral, (0, 0, 800, 400),
                                description="Recorte fictício")
    print(f"[4] Fonte {src.source_id}; captura {integral.evidence_id} + "
          f"recorte {crop.evidence_id}")

    from fable_eixo.domain.states import CaseState
    for st, summary in [
        (CaseState.PUBLIC_RESEARCH, "pesquisa pública fictícia"),
        (CaseState.EVIDENCE_NORMALIZATION, "normalização"),
    ]:
        store.transition_case(case.case_id, st, actor="runtime",
                              summary=summary)
    evd0 = store.get_records(case.case_id, "evidence")[0]["evidence_id"]
    service.dossier.add_fact(Fact(
        fact_id="FACT-001", case_id=case.case_id,
        statement="Petição de oposição fictícia recebida e legível.",
        fact_type=FactType.FATO_COMPROVADO, essential=True,
        evidence_refs=[evd0]))
    store.transition_case(case.case_id, CaseState.EVIDENCE_REVIEW,
                          actor="runtime", summary="dossiê pronto")
    dossier = service.get_evidence_dossier(case.case_id)
    print(f"[5] Dossiê exportado: {dossier['paths']['report']}")

    payload = build_fict_draft_payload(case.case_id, "999000001",
                                       image_evidence_id=crop.evidence_id)
    service.submit_draft_payload(case.case_id,
                                 payload.model_dump(mode="json"),
                                 actor="fable")
    result = service.build_documents(case.case_id, actor="runtime")
    print(f"[6] DOCX: {result['docx']}")
    print(f"    PDF:  {result['pdf'] or 'BLOQUEADO: ' + str(result['pdf_blocked'])}")

    validation = service.validate_documents(case.case_id, actor="runtime")
    print(f"[7] Validação: ok={validation['ok']} — status "
          f"{validation['status']} — relatório {validation['report']}")

    artifacts = service.get_artifacts(case.case_id)
    print("[8] Artefatos (links restritos MOCK — não são links reais):")
    for a in artifacts:
        if a["status"] != "SUPERSEDED":
            print(f"    - {a['kind']} v{a['version']}: "
                  f"{a.get('restricted_link')}")

    service.record_human_decision(case.case_id, owner,
                                  ApprovalDecision.APROVADO.value,
                                  notes="aprovação fictícia da demo")
    final = store.get_case(case.case_id)
    print(f"[9] Decisão humana registrada; estado final: {final.state}")

    print("\nTrilha de auditoria:")
    for t in store.get_transitions(case.case_id):
        print(f"    {t.previous_state or '—':>28} -> {t.next_state:<28} "
              f"[{t.actor}] {t.summary_redacted}")
    print("\nDemo concluída. Artefatos em runtime/demo/ (gitignored).")


if __name__ == "__main__":
    main()
