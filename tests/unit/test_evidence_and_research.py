"""Testes: captura integral + recorte vinculado; fonte indisponível;
fontes contraditórias; imutabilidade do original."""

import pytest

from fable_eixo.domain.errors import BlockedSourceConflict
from fable_eixo.domain.schemas import SourceType
from fable_eixo.evidence.hashing import sha256_file
from fable_eixo.evidence.records import EvidenceRegistry
from fable_eixo.integrations.public_web.research import (
    FetchResult,
    ResearchService,
    SourceUnavailable,
)
from tests.conftest import make_fict_screenshot


@pytest.fixture()
def case_id(service, fict_intake):
    return service.create_case(fict_intake, actor="teste").case_id


@pytest.fixture()
def registry(store, tmp_path):
    return EvidenceRegistry(store, tmp_path / "evidence")


def test_screenshot_integral_e_recorte_vinculados(registry, case_id,
                                                  tmp_path):
    shot = make_fict_screenshot(tmp_path / "shot.png", "pagina-teste")
    integral = registry.register_integral_capture(
        case_id, shot,
        url="https://exemplo-ficticio.invalid/pagina-teste",
        page_title="Página fictícia de teste")
    assert integral.immutable is True
    assert integral.sha256 == sha256_file(shot)
    assert integral.url and integral.captured_at

    crop = registry.create_crop(integral, (0, 0, 600, 300),
                                description="Recorte fictício legível")
    assert crop.derived_from == integral.evidence_id
    assert crop.sha256 != integral.sha256
    assert crop.immutable is False
    # o original permanece intacto
    assert sha256_file(shot) == integral.sha256


def test_recorte_ilegivel_rejeitado(registry, case_id, tmp_path):
    shot = make_fict_screenshot(tmp_path / "shot2.png", "p2")
    integral = registry.register_integral_capture(
        case_id, shot, url="https://exemplo-ficticio.invalid/p2",
        page_title="p2")
    with pytest.raises(Exception, match="legível"):
        registry.create_crop(integral, (0, 0, 30, 10),
                             description="recorte minúsculo")


def test_copia_redigida_preserva_original(registry, case_id, tmp_path):
    shot = make_fict_screenshot(tmp_path / "shot3.png", "p3")
    integral = registry.register_integral_capture(
        case_id, shot, url="https://exemplo-ficticio.invalid/p3",
        page_title="p3")
    red = registry.create_redacted_copy(
        integral, [(100, 100, 300, 140)],
        description="cópia redigida", reason="dado pessoal irrelevante")
    assert red.derived_from == integral.evidence_id
    assert "Redação" in red.transformation_note
    assert sha256_file(shot) == integral.sha256


def test_fonte_publica_indisponivel(store, case_id):
    def fetcher_falho(url):
        raise SourceUnavailable("Fonte pública indisponível", url=url)

    research = ResearchService(store, fetcher=fetcher_falho)
    with pytest.raises(SourceUnavailable) as exc:
        research.register_source(
            case_id, "https://exemplo-ficticio.invalid/fora-do-ar",
            SourceType.SITE_OFICIAL_PARTE)
    assert exc.value.code == "FAILED_PUBLIC_RESEARCH"


def test_fonte_http_erro_indisponivel(store, case_id):
    def fetcher_404(url):
        return FetchResult(final_url=url, status=404, content=b"",
                           content_type="text/html")

    research = ResearchService(store, fetcher=fetcher_404)
    with pytest.raises(SourceUnavailable):
        research.register_source(
            case_id, "https://exemplo-ficticio.invalid/404",
            SourceType.SITE_OFICIAL_PARTE)


def test_duas_fontes_contraditorias_bloqueiam(store, case_id):
    def fetcher_ok(url):
        return FetchResult(final_url=url, status=200, content=b"ok",
                           content_type="text/html")

    research = ResearchService(store, fetcher=fetcher_ok)
    s1 = research.register_source(
        case_id, "https://exemplo-ficticio.invalid/fonte-a",
        SourceType.INPI_OFICIAL)
    s2 = research.register_source(
        case_id, "https://exemplo-ficticio.invalid/fonte-b",
        SourceType.SITE_OFICIAL_PARTE)
    with pytest.raises(BlockedSourceConflict) as exc:
        research.assert_field_consistency(
            case_id, "nice_class",
            [(s1.source_id, "35"), (s2.source_id, "41")])
    assert exc.value.code == "BLOCKED_SOURCE_CONFLICT"
    # as duas origens foram preservadas
    conflicts = store.get_records(case_id, "source_conflict")
    assert len(conflicts) == 1
    assert {c["value"] for c in conflicts[0]["claims"]} == {"35", "41"}


def test_fontes_concordantes_passam(store, case_id):
    research = ResearchService(store, fetcher=lambda u: FetchResult(
        final_url=u, status=200, content=b"", content_type=""))
    value = research.assert_field_consistency(
        case_id, "titular", [("SRC-x", "Empresa Alfa Fictícia Ltda"),
                             ("SRC-y", "Empresa Alfa Fictícia Ltda")])
    assert value == "Empresa Alfa Fictícia Ltda"
