"""Fixtures FICTÍCIAS da suíte — nenhum dado real de cliente, processo ou
pessoa. Marcas, empresas, números e URLs claramente inventados."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from fable_eixo.domain.schemas import (  # noqa: E402
    CitationStatus,
    DraftParagraph,
    DraftPayload,
    DraftSection,
    HeaderTableEntry,
    Citation,
)
from fable_eixo.integrations.google_drive.client import LocalMockDrive  # noqa: E402
from fable_eixo.jobs.store import CaseStore  # noqa: E402
from fable_eixo.security.auth import AuthContext, Authenticator  # noqa: E402
from fable_eixo.domain.schemas import Role  # noqa: E402
from fable_eixo.services.case_service import CaseService  # noqa: E402

FICT_TOKEN = "token-ficticio-de-teste-0123456789abcdef0123456789"
FICT_OWNER_EMAIL = "legal.owner.teste@example.invalid"
FICT_ADMIN_EMAIL = "admin.teste@example.invalid"


@pytest.fixture()
def store(tmp_path) -> CaseStore:
    return CaseStore(tmp_path / "test.sqlite3")


@pytest.fixture()
def drive(tmp_path) -> LocalMockDrive:
    return LocalMockDrive(tmp_path / "mock_drive")


@pytest.fixture()
def fict_office_confirmed(tmp_path) -> Path:
    """Config de escritório FICTÍCIA marcada como confirmada — somente para
    permitir que o e2e de teste percorra o fluxo completo."""
    cfg = json.loads(
        (REPO / "config" / "dados_oficiais_escritorio.json").read_text(
            "utf-8"))
    cfg["validation_status"] = "CONFIRMED_BY_GUILHERME"
    cfg["source_note"] = "FIXTURE FICTÍCIA DE TESTE — não usar em produção"
    cfg["confirmation"] = {
        "confirmed_by": "FIXTURE_TESTE",
        "confirmed_at": "2026-07-31T00:00:00+00:00",
        "notes": "confirmação fictícia para teste automatizado",
    }
    path = tmp_path / "office_fict.json"
    path.write_text(json.dumps(cfg, ensure_ascii=False), "utf-8")
    return path


@pytest.fixture()
def fict_letterhead_validated(tmp_path) -> Path:
    """Timbre 'validado' FICTÍCIO — apenas para o e2e de teste; o real
    permanece BLOCKED_MISSING_OR_INVALID_LETTERHEAD."""
    path = tmp_path / "letterhead_fict.json"
    path.write_text(json.dumps({
        "status": "VALIDATED",
        "validated_by": "FIXTURE_TESTE",
        "note": "fixture fictícia de teste",
    }), "utf-8")
    return path


@pytest.fixture()
def service(store, drive, tmp_path) -> CaseService:
    """Serviço em modo produção-like (timbre bloqueado, office pendente)."""
    return CaseService(store, drive, tmp_path / "work")


@pytest.fixture()
def service_e2e(store, drive, tmp_path, fict_office_confirmed,
                fict_letterhead_validated) -> CaseService:
    """Serviço com fixtures fictícias 'aprovadas' para o fluxo completo."""
    from fable_eixo.documents.office_config import OfficeConfig
    return CaseService(
        store, drive, tmp_path / "work",
        office=OfficeConfig.load(fict_office_confirmed),
        letterhead_file=fict_letterhead_validated,
    )


@pytest.fixture()
def owner_ctx() -> AuthContext:
    return AuthContext(user_email=FICT_OWNER_EMAIL, role=Role.LEGAL_OWNER)


@pytest.fixture()
def admin_ctx() -> AuthContext:
    return AuthContext(user_email=FICT_ADMIN_EMAIL, role=Role.SYSTEM_ADMIN)


@pytest.fixture()
def authenticator() -> Authenticator:
    return Authenticator(user_registry={
        FICT_TOKEN: (FICT_OWNER_EMAIL, Role.LEGAL_OWNER),
    })


@pytest.fixture()
def fict_intake() -> dict:
    return {
        "piece_type": "MANIS",
        "process_number": "999000001",
        "client_party_name": "Empresa Alfa Fictícia Ltda",
        "client_role": "OPOSTA",
        "objective": "Manifestação à oposição fictícia (teste)",
        "authorization_to_collect": True,
        "client_mark": "ALFAMARK TESTE",
        "opponent_mark": "BETAMARK TESTE",
        "opponent_name": "Empresa Beta Fictícia S.A.",
        "nice_class": "35",
        "null_reasons": {
            "rpi_number": "ainda não coletado do APOL (fixture)",
        },
    }


def make_fict_pdf(path: Path, pages_text: str = "Documento ficticio") -> Path:
    """PDF mínimo válido (só para testes de upload)."""
    content = (
        "%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
        "2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
        "3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]>>endobj\n"
        f"%% {pages_text}\n"
        "xref\n0 4\ntrailer<</Size 4/Root 1 0 R>>\nstartxref\n9\n%%EOF\n"
    )
    path.write_bytes(content.encode("latin-1"))
    return path


def make_fict_screenshot(path: Path, label: str,
                         size=(1200, 800)) -> Path:
    """Screenshot FICTÍCIO (mock) — claramente rotulado; nunca usado como
    prova real."""
    img = Image.new("RGB", size, (245, 245, 245))
    draw = ImageDraw.Draw(img)
    draw.rectangle((0, 0, size[0], 60), fill=(220, 220, 220))
    draw.text((10, 20), f"https://exemplo-ficticio.invalid/{label}",
              fill=(0, 0, 0))
    draw.text((10, 100), f"CONTEUDO FICTICIO DE TESTE — {label}",
              fill=(0, 0, 0))
    draw.text((10, 140), "Gerado por fixture; não é prova real.",
              fill=(80, 80, 80))
    img.save(path, "PNG")
    return path


@pytest.fixture()
def fict_uploads(tmp_path) -> dict[str, Path]:
    d = tmp_path / "uploads"
    d.mkdir()
    return {
        "peticao_oposicao": make_fict_pdf(
            d / "peticao_oposicao_fict.pdf", "peticao de oposicao ficticia"),
        "extrato_processo": make_fict_pdf(
            d / "extrato_processo_fict.pdf", "extrato ficticio do processo"),
        "rpi_notificacao": make_fict_pdf(
            d / "rpi_fict.pdf", "pagina ficticia da RPI"),
        "imagens_marcas": make_fict_screenshot(d / "marcas_fict.png",
                                               "marcas"),
    }


def build_fict_draft_payload(case_id: str, process_number: str,
                             image_evidence_id: str | None = None,
                             with_pendencies: bool = False) -> DraftPayload:
    sections = [
        DraftSection(
            heading="1. BREVE RELATO DA OPOSIÇÃO APRESENTADA",
            paragraphs=[DraftParagraph(
                text=("A ora manifestante tomou ciência de que Empresa Beta "
                      "Fictícia S.A. se opôs ao seu pedido de registro, "
                      "sustentando, em síntese, alegada semelhança entre os "
                      "sinais (petição fictícia, p. 2)."),
                evidence_refs=[],
                bold_runs=["Empresa Beta Fictícia S.A."],
            )],
        ),
        DraftSection(
            heading="2. DO DIREITO AO USO DA MARCA",
            paragraphs=[DraftParagraph(
                text=("Em 01/02/2026, a Oposta depositou o pedido de "
                      "registro da marca ALFAMARK TESTE, na classe NCL 35, "
                      "para assinalar serviços fictícios de teste."),
                bold_runs=["ALFAMARK TESTE"],
            )],
            images=([] if image_evidence_id is None else [
                {"evidence_id": image_evidence_id,
                 "caption": (f"{image_evidence_id} — comparativo fictício "
                             "dos sinais (exemplo-ficticio.invalid, acesso "
                             "31/07/2026)")}
            ]),
        ),
        DraftSection(
            heading="3. DOS REQUISITOS DE REGISTRABILIDADE",
            paragraphs=[DraftParagraph(
                text=("À luz dos arts. 122 e 124 da LPI, o sinal da Oposta "
                      "é lícito, distintivo, veraz e disponível, conforme "
                      "análise concreta dos autos fictícios."),
                citation_ids=["CIT-1"],
            )],
            tables=[{
                "title": "Comparativo de especificações (fictício)",
                "header": ["Marca da Oposta", "Marca Opoente"],
                "rows": [["serviços fictícios de teste A",
                          "produtos fictícios de teste B"]],
            }],
        ),
    ]
    return DraftPayload(
        case_id=case_id,
        addressing=("ILUSTRÍSSIMO SENHOR PRESIDENTE DO INSTITUTO NACIONAL "
                    "DA PROPRIEDADE INDUSTRIAL - INPI."),
        title="MANIFESTAÇÃO À OPOSIÇÃO",
        header_table=[
            HeaderTableEntry(label="PROCESSO N°", value=process_number),
            HeaderTableEntry(label="MARCA:", value="ALFAMARK TESTE"),
            HeaderTableEntry(label="CLASSE:", value="NCL 35"),
            HeaderTableEntry(label="TITULAR:",
                             value="Empresa Alfa Fictícia Ltda"),
        ],
        qualification_paragraph=(
            "Empresa Alfa Fictícia Ltda, pessoa jurídica fictícia de teste, "
            "vem, respeitosamente, perante o INPI, com fundamento no art. "
            "158, § 1º, da LPI, apresentar MANIFESTAÇÃO À OPOSIÇÃO, pelos "
            "fatos e fundamentos expostos abaixo."),
        sections=sections,
        requests_section=DraftSection(
            heading="4. DO PEDIDO",
            paragraphs=[DraftParagraph(
                text=("Ante o exposto, requer o prosseguimento do pedido de "
                      "registro, com a rejeição da oposição fictícia, pelos "
                      "fatores efetivamente analisados neste caso."),
            )],
        ),
        citations=[Citation(
            citation_id="CIT-1",
            catalog_ref="LEG-001",
            status=CitationStatus.VERIFICADA,
            text="Lei nº 9.279/1996, arts. 122, 124 e 158, § 1º",
            footnote=("BRASIL. Lei nº 9.279/1996. Disponível em "
                      "https://www.planalto.gov.br/ccivil_03/leis/l9279.htm. "
                      "Acesso em 31/07/2026."),
        )],
        signature_city="Florianópolis",
        signature_date_text="31 de julho de 2026",
        open_pendencies=(["pendência fictícia de exemplo"]
                         if with_pendencies else []),
    )
