"""Consulta pública do INPI e captura da imagem do sinal marcário.

A imagem da oponente é prova, não ilustração. Estes testes guardam o que
distingue prova de enfeite: procedência registrada, conteúdo conferido e
recusa explícita quando o que chegou não é imagem.
"""

from pathlib import Path

import httpx
import pytest

from fable_eixo.integrations.public_web.inpi_public import (
    MAX_IMAGE_BYTES,
    InpiPublicClient,
    InpiPublicError,
    load_map,
    sniff_image_type,
)

PNG = b"\x89PNG\r\n\x1a\n" + b"conteudo ficticio do sinal"
JPEG = b"\xff\xd8\xff\xe0" + b"outro sinal ficticio"
URL_IMAGEM = "https://inpi.exemplo.ficticio/marcas/999000002.png"


def _cliente(handler, mapa=None):
    return InpiPublicClient(transport=httpx.MockTransport(handler),
                            mapa=mapa)


# -- reconhecimento de imagem --------------------------------------------------

@pytest.mark.parametrize("conteudo,esperado", [
    (PNG, "image/png"),
    (JPEG, "image/jpeg"),
    (b"GIF89a...", "image/gif"),
    (b"<html><body>Erro</body></html>", None),
    (b"", None),
])
def test_reconhece_o_tipo_pelo_conteudo(conteudo, esperado):
    assert sniff_image_type(conteudo) == esperado


# -- download da imagem --------------------------------------------------------

def test_baixa_a_imagem_com_procedencia_registrada():
    cliente = _cliente(lambda r: httpx.Response(
        200, content=PNG, headers={"content-type": "image/png"}))
    imagem = cliente.download_mark_image(URL_IMAGEM)
    assert imagem.mime_type == "image/png"
    assert imagem.size_bytes == len(PNG)
    assert len(imagem.sha256) == 64
    assert imagem.source_url == URL_IMAGEM
    assert imagem.retrieved_at.endswith("+00:00")


def test_evidencia_sai_pronta_como_imagem_oficial():
    cliente = _cliente(lambda r: httpx.Response(200, content=PNG))
    payload = cliente.download_mark_image(URL_IMAGEM).to_evidence()
    assert payload["kind"] == "OFFICIAL_IMAGE"
    assert payload["source_url"] == URL_IMAGEM
    assert "content" not in payload  # bytes não vão para o registro


def test_pagina_de_erro_com_status_200_nao_vira_prova():
    """Falha clássica: o INPI responde 200 com HTML de erro. Guardar isso
    como imagem da marca seria falsificar a evidência."""
    cliente = _cliente(lambda r: httpx.Response(
        200, content=b"<html><body>Servico indisponivel</body></html>",
        headers={"content-type": "image/png"}))
    with pytest.raises(InpiPublicError) as erro:
        cliente.download_mark_image(URL_IMAGEM)
    assert "não é uma imagem" in str(erro.value)


def test_tipo_declarado_pelo_servidor_nao_e_suficiente():
    """O content-type mente; o conteúdo, não."""
    cliente = _cliente(lambda r: httpx.Response(
        200, content=b"%PDF-1.4 nao e imagem",
        headers={"content-type": "image/jpeg"}))
    with pytest.raises(InpiPublicError):
        cliente.download_mark_image(URL_IMAGEM)


def test_imagem_vazia_e_recusada():
    cliente = _cliente(lambda r: httpx.Response(200, content=b""))
    with pytest.raises(InpiPublicError) as erro:
        cliente.download_mark_image(URL_IMAGEM)
    assert "zero byte" in str(erro.value)


def test_imagem_grande_demais_e_recusada():
    grande = PNG + b"x" * MAX_IMAGE_BYTES
    cliente = _cliente(lambda r: httpx.Response(200, content=grande))
    with pytest.raises(InpiPublicError) as erro:
        cliente.download_mark_image(URL_IMAGEM)
    assert "limite" in str(erro.value)


def test_erro_http_do_inpi_e_reportado():
    cliente = _cliente(lambda r: httpx.Response(404, content=b"nao achou"))
    with pytest.raises(InpiPublicError) as erro:
        cliente.download_mark_image(URL_IMAGEM)
    assert "404" in str(erro.value)


def test_marca_nominativa_nao_tem_imagem_e_isso_e_dito():
    """Ausência de imagem é informação, não falha a ser escondida."""
    cliente = _cliente(lambda r: httpx.Response(200, content=PNG))
    with pytest.raises(InpiPublicError) as erro:
        cliente.download_mark_image("")
    assert "nominativa" in str(erro.value)


def test_queda_de_rede_nao_vira_imagem_ausente():
    def handler(request):
        raise httpx.ConnectError("sem rota")

    with pytest.raises(InpiPublicError) as erro:
        _cliente(handler).download_mark_image(URL_IMAGEM)
    assert "baixar a imagem" in str(erro.value)


# -- campos do processo --------------------------------------------------------

def test_campos_do_processo_com_ausencias_marcadas():
    cliente = _cliente(lambda r: httpx.Response(200, content=PNG))
    registro = cliente.parse_process_fields(
        {"numero_processo": "999000002", "marca": "BETAMARK TESTE",
         "titular": "  Beta Fictícia Ltda  ", "classe_nice": "35",
         "situacao": "", "especificacao": None},
        source_url="https://inpi.exemplo.ficticio/processo/999000002",
        bruto="<html>pagina ficticia</html>")
    assert registro.fields["marca"] == "BETAMARK TESTE"
    assert registro.fields["titular"] == "Beta Fictícia Ltda"
    assert registro.fields["situacao"] is None
    assert registro.fields["especificacao"] is None
    assert "situacao" in registro.missing_fields
    assert "apresentacao" in registro.missing_fields
    assert len(registro.raw_sha256) == 64


def test_registro_serializa_sem_os_bytes_da_imagem():
    cliente = _cliente(lambda r: httpx.Response(200, content=JPEG))
    registro = cliente.parse_process_fields(
        {"marca": "BETAMARK TESTE"}, "https://inpi.exemplo.ficticio/p/1",
        "<html/>")
    registro.image = cliente.download_mark_image(URL_IMAGEM)
    dados = registro.to_dict()
    assert dados["image"]["mime_type"] == "image/jpeg"
    assert "content" not in dados["image"]


# -- mapa versionado -----------------------------------------------------------

def test_mapa_comeca_vazio_e_sem_endereco_presumido():
    raiz = Path(__file__).resolve().parents[2]
    mapa = load_map(raiz)
    assert mapa["status"] == "NAO_MAPEADO"
    assert all(v is None for v in mapa["urls"].values())
    assert mapa["confirmation"]["checked_against_real_page"] is False


def test_url_de_processo_nao_mapeada_falha_explicito():
    cliente = _cliente(lambda r: httpx.Response(200, content=PNG))
    with pytest.raises(InpiPublicError) as erro:
        cliente.process_url("999000002")
    assert "process_detail" in str(erro.value)


def test_url_de_processo_usa_o_modelo_mapeado():
    mapa = {"urls": {"process_detail":
                     "https://inpi.exemplo.ficticio/processo/{numero}"}}
    cliente = _cliente(lambda r: httpx.Response(200, content=PNG), mapa=mapa)
    assert cliente.process_url("999000002").endswith("/999000002")
