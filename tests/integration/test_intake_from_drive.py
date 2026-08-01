"""Modo assistido real: os materiais chegam à pasta do Drive, não por
caminho local, e o Fable registra os fatos ligados a essas provas.

Estes dois pontos eram o que faltava para o fluxo funcionar ponta a ponta
pelo chat: o Fable não tem acesso ao sistema de arquivos do runtime, e não
havia como gravar fatos com rastreabilidade.
"""

from __future__ import annotations

import pytest

from fable_eixo.domain.schemas import FactType, MaterialClass
from fable_eixo.remote_mcp.tools import FableTools
from tests.conftest import make_fict_pdf, make_fict_screenshot


@pytest.fixture()
def caso_com_arquivos_no_drive(service, drive, fict_intake, tmp_path):
    """Simula Guilherme enviando materiais para a subpasta 01_apol."""
    case = service.create_case(fict_intake, actor="teste")
    service.start_apol_collection(case.case_id, actor="teste")
    origem = tmp_path / "enviados"
    origem.mkdir()
    for nome, texto in [("peticao_oposicao.pdf", "peticao ficticia"),
                        ("extrato_processo.pdf", "extrato ficticio"),
                        ("rpi.pdf", "rpi ficticia")]:
        drive.store_file(case.case_id, "01_apol",
                         make_fict_pdf(origem / nome, texto))
    return case


def test_lista_o_que_foi_enviado_para_a_pasta_do_caso(
        service, caso_com_arquivos_no_drive):
    arquivos = service.apol.list_uploaded_files(
        caso_com_arquivos_no_drive.case_id)
    nomes = {a["name"] for a in arquivos}
    assert nomes == {"peticao_oposicao.pdf", "extrato_processo.pdf",
                     "rpi.pdf"}
    assert all(a["drive_file_id"] and a["size_bytes"] > 0 for a in arquivos)


def test_valida_material_baixando_do_drive(service,
                                           caso_com_arquivos_no_drive):
    case_id = caso_com_arquivos_no_drive.case_id
    arquivo = next(a for a in service.apol.list_uploaded_files(case_id)
                   if a["name"] == "peticao_oposicao.pdf")
    evidencia, recusa = service.apol.validate_drive_file(
        case_id, "peticao_oposicao", arquivo["drive_file_id"],
        MaterialClass.APOL_USER_EXPORT)
    assert recusa is None
    assert evidencia.sha256 and evidencia.immutable
    # continua registrado que a automação não conferiu o APOL por dentro
    assert evidencia.authenticity_confirmed_by_automation is False


def test_arquivo_fora_da_pasta_do_caso_e_recusado(
        service, caso_com_arquivos_no_drive):
    evidencia, recusa = service.apol.validate_drive_file(
        caso_com_arquivos_no_drive.case_id, "peticao_oposicao",
        "id-que-nao-existe", MaterialClass.APOL_USER_EXPORT)
    assert evidencia is None
    assert "não está na pasta do caso" in recusa


def test_coleta_fica_completa_apos_os_tres_essenciais(
        service, caso_com_arquivos_no_drive):
    case_id = caso_com_arquivos_no_drive.case_id
    mapeamento = {"peticao_oposicao.pdf": "peticao_oposicao",
                  "extrato_processo.pdf": "extrato_processo",
                  "rpi.pdf": "rpi_notificacao"}
    for arquivo in service.apol.list_uploaded_files(case_id):
        _, recusa = service.apol.validate_drive_file(
            case_id, mapeamento[arquivo["name"]], arquivo["drive_file_id"],
            MaterialClass.APOL_USER_EXPORT)
        assert recusa is None, recusa
    status = service.apol.get_collection_status(case_id, "")
    assert status.complete is True


# -- registro de fatos pelo Fable ---------------------------------------------------

def test_fato_com_prova_valida_e_registrado(service,
                                            caso_com_arquivos_no_drive):
    case_id = caso_com_arquivos_no_drive.case_id
    arquivo = service.apol.list_uploaded_files(case_id)[0]
    evidencia, _ = service.apol.validate_drive_file(
        case_id, "peticao_oposicao", arquivo["drive_file_id"],
        MaterialClass.APOL_USER_EXPORT)

    resultado = service.register_facts(case_id, [{
        "fact_id": "FACT-001",
        "statement": "A petição de oposição foi recebida e é legível.",
        "fact_type": FactType.FATO_COMPROVADO.value,
        "essential": True,
        "evidence_refs": [evidencia.evidence_id],
    }])
    assert resultado["registrados"] == ["FACT-001"]
    assert resultado["fatos_essenciais_prontos"] is True
    # vínculo bidirecional: a evidência passa a listar o fato
    gravada = service.store.get_record(case_id, "evidence",
                                       evidencia.evidence_id)
    assert "FACT-001" in gravada["supports_facts"]


def test_fato_que_cita_prova_inexistente_e_recusado(
        service, caso_com_arquivos_no_drive):
    """Trava central do §11: nada de fato material sem prova real."""
    resultado = service.register_facts(caso_com_arquivos_no_drive.case_id, [{
        "fact_id": "FACT-002",
        "statement": "Alegação sem lastro probatório.",
        "fact_type": FactType.FATO_COMPROVADO.value,
        "essential": True,
        "evidence_refs": ["EVD-inexistente"],
    }])
    assert resultado["registrados"] == []
    assert "evidência inexistente" in resultado["recusados"][0]["motivo"]


def test_fato_malformado_nao_derruba_o_lote(service,
                                            caso_com_arquivos_no_drive):
    case_id = caso_com_arquivos_no_drive.case_id
    resultado = service.register_facts(case_id, [
        {"fact_id": "FACT-003", "statement": "Fato bem formado.",
         "fact_type": FactType.INFERENCIA_TECNICA.value},
        {"fact_id": "FACT-004", "statement": "Sem tipo válido.",
         "fact_type": "TIPO_INVENTADO"},
    ])
    assert resultado["registrados"] == ["FACT-003"]
    assert resultado["recusados"][0]["fact"] == "FACT-004"


def test_fato_essencial_sem_prova_bloqueia_a_redacao(
        service, caso_com_arquivos_no_drive):
    case_id = caso_com_arquivos_no_drive.case_id
    service.register_facts(case_id, [{
        "fact_id": "FACT-005",
        "statement": "Pendência essencial ainda não comprovada.",
        "fact_type": FactType.PENDENCIA.value,
        "essential": True,
        "pending_reason": "documento em obtenção",
    }])
    pronto, pendentes = service.dossier.essential_facts_ready(case_id)
    assert pronto is False and "FACT-005" in pendentes[0]


# -- ferramentas expostas ao Fable ------------------------------------------------

def test_ferramentas_novas_disponiveis(service, owner_ctx,
                                       caso_com_arquivos_no_drive):
    tools = FableTools(service)
    case_id = caso_com_arquivos_no_drive.case_id

    listagem = tools.apol_list_uploaded_files(owner_ctx, case_id)
    assert listagem["ok"] and listagem["count"] == 3

    validacao = tools.apol_validate_uploaded_materials(owner_ctx, case_id, [{
        "item_id": "peticao_oposicao",
        "drive_file_id": listagem["files"][0]["drive_file_id"],
        "declared_origin": "APOL_USER_EXPORT",
    }])
    assert validacao["ok"] and validacao["results"][0]["accepted"]

    fatos = tools.case_register_facts(owner_ctx, case_id, [{
        "fact_id": "FACT-100", "statement": "Fato de teste.",
        "fact_type": "FATO_COMPROVADO", "essential": True,
        "evidence_refs": [validacao["results"][0]["evidence_id"]],
    }])
    assert fatos["ok"] and fatos["registrados"] == ["FACT-100"]
