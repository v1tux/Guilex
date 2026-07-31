"""Testes: tese sem requisito probatório; citação não verificada; fato sem
evidência; gate de fatos essenciais."""

from fable_eixo.domain.schemas import Fact, FactType
from fable_eixo.validation.argument_engine import ArgumentMatrixEngine
from fable_eixo.validation.legal_catalog import LegalCatalog


def test_tese_sem_requisito_probatorio():
    engine = ArgumentMatrixEngine()
    check = engine.check_thesis("concorrencia_desleal",
                                satisfied_requirements=set())
    assert check.ok is False
    assert "trecho_da_oposicao_com_a_acusacao" in check.missing_requirements
    # também exige aprovação de Guilherme
    assert check.missing_approval is True


def test_tese_com_requisitos_e_aprovacao_passa():
    engine = ArgumentMatrixEngine()
    check = engine.check_thesis(
        "concorrencia_desleal",
        satisfied_requirements={"trecho_da_oposicao_com_a_acusacao",
                                "resposta_fatica_cronologia_relacoes"},
        guilherme_approvals={"concorrencia_desleal"})
    assert check.ok is True


def test_limitacao_especificacao_nunca_automatica():
    engine = ArgumentMatrixEngine()
    check = engine.check_thesis(
        "limitacao_especificacao",
        satisfied_requirements={"analise_alcance_renuncia",
                                "redacao_exata_especificacao_resultante"})
    assert check.ok is False and check.missing_approval is True


def test_tese_desconhecida_rejeitada():
    engine = ArgumentMatrixEngine()
    check = engine.check_thesis("tese_inventada", set())
    assert check.ok is False


def test_citacao_verificada_e_quarentena():
    catalog = LegalCatalog()
    assert catalog.is_citable("LEG-001") is True
    assert catalog.is_citable("PEND-003") is False  # Barbosa bloqueada
    assert catalog.status_of("PEND-003") == "BLOQUEADA"
    assert catalog.is_citable("REF-INEXISTENTE") is False


def test_fato_sem_evidencia_detectado(service, fict_intake):
    case = service.create_case(fict_intake, actor="teste")
    service.dossier.add_fact(Fact(
        fact_id="FACT-001", case_id=case.case_id,
        statement="Fato fictício sem prova",
        fact_type=FactType.FATO_COMPROVADO, essential=True))
    problems = service.dossier.unproven_material_facts(case.case_id)
    assert [p["fact_id"] for p in problems] == ["FACT-001"]
    ready, pending = service.dossier.essential_facts_ready(case.case_id)
    assert ready is False and "FACT-001" in pending[0]


def test_pendencia_aprovada_por_guilherme_libera(service, fict_intake):
    case = service.create_case(fict_intake, actor="teste")
    service.dossier.add_fact(Fact(
        fact_id="FACT-002", case_id=case.case_id,
        statement="Pendência fictícia aprovada",
        fact_type=FactType.PENDENCIA, essential=True,
        pending_reason="documento em obtenção",
        approved_as_pending_by="legal.owner.teste@example.invalid"))
    ready, _ = service.dossier.essential_facts_ready(case.case_id)
    assert ready is True


def test_dossie_exporta_arquivos(service, fict_intake, tmp_path):
    case = service.create_case(fict_intake, actor="teste")
    paths = service.dossier.export(case.case_id, tmp_path / "dossie")
    for key in ("case_facts", "evidence_index", "comparison_matrix",
                "open_questions", "sources", "report"):
        assert key in paths
    report = open(paths["report"], encoding="utf-8").read()
    assert case.case_id in report
