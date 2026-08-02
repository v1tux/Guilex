"""Artefatos do caso no Supabase Storage.

Substitui o Drive para o que o sistema produz. O que estes testes guardam:
o balde nunca é público e o link entregue é assinado e temporário — um
artefato de caso não pode ficar acessível por URL adivinhável.
"""

import json

import httpx
import pytest

from fable_eixo.integrations.google_drive.client import DriveError
from fable_eixo.integrations.supabase.storage import (
    SIGNED_URL_TTL_SECONDS,
    SupabaseStorage,
)

URL = "https://projeto-ficticio.supabase.co"
CHAVE = "chave-de-servico-ficticia"


class FakeStorage:
    """Emulador do subconjunto da API de Storage usado pelo cliente."""

    def __init__(self, bucket_existe=False, bucket_publico=False) -> None:
        self.objetos: dict[str, bytes] = {}
        self.chamadas: list[str] = []
        self.bucket_existe = bucket_existe
        self.bucket_publico = bucket_publico
        self.upsert_headers: list[str] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        caminho = request.url.path
        self.chamadas.append(f"{request.method} {caminho}")

        if request.method == "GET" and "/bucket/" in caminho:
            if not self.bucket_existe:
                return httpx.Response(404, json={"message": "not found"})
            return httpx.Response(200, json={"name": "fable-artifacts",
                                             "public": self.bucket_publico})

        if request.method == "POST" and caminho.endswith("/bucket"):
            corpo = json.loads(request.content)
            assert corpo["public"] is False, "balde não pode nascer público"
            self.bucket_existe = True
            return httpx.Response(200, json={"name": corpo["id"]})

        if request.method == "POST" and "/object/sign/" in caminho:
            alvo = caminho.split("/object/sign/", 1)[1]
            corpo = json.loads(request.content)
            return httpx.Response(200, json={
                "signedURL": f"/object/sign/{alvo}"
                             f"?token=fic&exp={corpo['expiresIn']}"})

        if request.method == "POST" and "/object/list/" in caminho:
            prefixo = json.loads(request.content)["prefix"]
            itens = [
                {"id": "obj-1", "name": nome.rsplit("/", 1)[-1],
                 "metadata": {"mimetype": "application/pdf",
                              "size": len(dados)}}
                for nome, dados in self.objetos.items()
                if nome.startswith(prefixo)
            ]
            itens.append({"id": None, "name": "subpasta"})  # pasta virtual
            return httpx.Response(200, json=itens)

        if request.method == "POST" and "/object/" in caminho:
            alvo = caminho.split(f"/object/fable-artifacts/", 1)[1]
            self.upsert_headers.append(request.headers.get("x-upsert", ""))
            self.objetos[alvo] = request.content
            return httpx.Response(200, json={"Key": alvo})

        if request.method == "GET" and "/object/" in caminho:
            alvo = caminho.split(f"/object/fable-artifacts/", 1)[1]
            if alvo not in self.objetos:
                return httpx.Response(404, json={"message": "not found"})
            return httpx.Response(200, content=self.objetos[alvo])

        return httpx.Response(404, json={"message": f"sem rota {caminho}"})


@pytest.fixture()
def fake():
    return FakeStorage()


@pytest.fixture()
def storage(fake):
    cliente = SupabaseStorage(URL, CHAVE,
                              transport=httpx.MockTransport(fake.handler))
    yield cliente
    cliente.close()


@pytest.fixture()
def peca(tmp_path):
    caminho = tmp_path / "manifestacao_v1.docx"
    caminho.write_bytes(b"conteudo ficticio da peca")
    return caminho


# -- balde ---------------------------------------------------------------------

def test_cria_o_balde_privado_no_arranque(storage, fake):
    assert storage.ensure_bucket() == {"created": True,
                                       "bucket": "fable-artifacts"}
    assert fake.bucket_existe is True


def test_balde_existente_nao_e_recriado(fake):
    fake.bucket_existe = True
    cliente = SupabaseStorage(URL, CHAVE,
                              transport=httpx.MockTransport(fake.handler))
    assert cliente.ensure_bucket()["created"] is False


def test_balde_publico_e_recusado(fake):
    """Artefato de caso acessível por URL adivinhável é vazamento."""
    fake.bucket_existe, fake.bucket_publico = True, True
    cliente = SupabaseStorage(URL, CHAVE,
                              transport=httpx.MockTransport(fake.handler))
    with pytest.raises(DriveError) as erro:
        cliente.ensure_bucket()
    assert "está público" in str(erro.value)


# -- gravação ------------------------------------------------------------------

def test_guarda_a_peca_e_devolve_link_assinado(storage, peca):
    guardado = storage.store_file("CASE-ficticio", "04_rascunhos", peca)
    assert guardado.logical_path == (
        "casos/CASE-ficticio/04_rascunhos/manifestacao_v1.docx")
    assert guardado.link_is_real is True
    assert "token=" in guardado.restricted_link
    assert f"exp={SIGNED_URL_TTL_SECONDS}" in guardado.restricted_link
    assert len(guardado.sha256) == 64


def test_link_nunca_e_publico(storage, peca):
    guardado = storage.store_file("CASE-ficticio", "04_rascunhos", peca)
    assert "/object/public/" not in guardado.restricted_link
    assert "/object/sign/" in guardado.restricted_link


def test_reenvio_sobrescreve_em_vez_de_duplicar(storage, fake, peca):
    storage.store_file("CASE-ficticio", "04_rascunhos", peca)
    storage.store_file("CASE-ficticio", "04_rascunhos", peca)
    assert fake.upsert_headers == ["true", "true"]
    assert len(fake.objetos) == 1


def test_subpasta_desconhecida_e_recusada(storage, peca):
    with pytest.raises(DriveError) as erro:
        storage.store_file("CASE-ficticio", "99_inventada", peca)
    assert "Subpasta desconhecida" in str(erro.value)


def test_arquivo_local_inexistente(storage, tmp_path):
    with pytest.raises(DriveError) as erro:
        storage.store_file("CASE-ficticio", "04_rascunhos",
                           tmp_path / "nao-existe.docx")
    assert "inexistente" in str(erro.value)


def test_recusa_de_gravacao_e_reportada(peca):
    fake = FakeStorage(bucket_existe=True)
    fake.handler = lambda r: httpx.Response(413, text="payload too large")
    cliente = SupabaseStorage(URL, CHAVE,
                              transport=httpx.MockTransport(fake.handler))
    with pytest.raises(DriveError) as erro:
        cliente.store_file("CASE-ficticio", "04_rascunhos", peca)
    assert "413" in str(erro.value)


# -- leitura -------------------------------------------------------------------

def test_baixa_o_que_foi_guardado(storage, peca):
    guardado = storage.store_file("CASE-ficticio", "04_rascunhos", peca)
    assert storage.download(guardado.file_id) == peca.read_bytes()


def test_lista_os_artefatos_do_caso(storage, peca):
    storage.store_file("CASE-ficticio", "04_rascunhos", peca)
    arquivos = storage.list_files("CASE-ficticio", "04_rascunhos")
    assert [a.name for a in arquivos] == ["manifestacao_v1.docx"]
    assert arquivos[0].size_bytes == len(peca.read_bytes())


def test_pasta_virtual_nao_vira_arquivo(storage, peca):
    """A API devolve entradas de prefixo junto com os objetos; contá-las
    como arquivo faria o sistema afirmar que há artefato onde não há."""
    storage.store_file("CASE-ficticio", "04_rascunhos", peca)
    arquivos = storage.list_files("CASE-ficticio", "04_rascunhos")
    assert all(a.name != "subpasta" for a in arquivos)


def test_download_de_inexistente_falha_explicito(storage):
    with pytest.raises(DriveError) as erro:
        storage.download("casos/CASE-ficticio/04_rascunhos/fantasma.pdf")
    assert "404" in str(erro.value)


# -- separação entre o que entra e o que sai -----------------------------------

def test_artefato_vai_para_o_storage_e_nao_para_o_drive(
        store, tmp_path, fict_intake, fake):
    """O que Guilherme envia continua no Drive; o que o sistema produz vai
    para o Storage. Misturar os dois foi o que travou o ensaio anterior."""
    from fable_eixo.integrations.google_drive.client import LocalMockDrive
    from fable_eixo.services.case_service import CaseService

    drive = LocalMockDrive(tmp_path / "drive")
    storage = SupabaseStorage(URL, CHAVE,
                              transport=httpx.MockTransport(fake.handler))
    service = CaseService(store, drive, tmp_path / "work",
                          artifact_storage=storage)
    assert service.artifact_storage is storage
    assert service.drive is drive
    storage.close()


def test_sem_storage_configurado_o_drive_segue_no_papel(
        store, tmp_path, fict_intake):
    """Ausência de Supabase não pode derrubar o serviço: o Drive volta a
    guardar os artefatos, com a limitação de cota conhecida."""
    from fable_eixo.integrations.google_drive.client import LocalMockDrive
    from fable_eixo.services.case_service import CaseService

    drive = LocalMockDrive(tmp_path / "drive")
    service = CaseService(store, drive, tmp_path / "work")
    assert service.artifact_storage is drive
