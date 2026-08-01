"""Testes do cliente real do Google Drive contra a API emulada.

Cobre autenticação (JWT de conta de serviço e refresh token de usuário),
criação idempotente da árvore de pastas, upload, deduplicação por hash e a
garantia de segurança mais importante: **o cliente nunca altera permissões
de arquivo**, isto é, nunca cria link público.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from fable_eixo.integrations.google_drive.client import (
    WRITE_PROBE_NAME,
    DriveError,
    GoogleDriveClient,
)
from fable_eixo.integrations.google_drive.credentials import (
    CredentialError,
    OAuthUserCredentials,
    ServiceAccountCredentials,
)

ROOT_ID = "root-folder-ficticio"

# Corpo real da recusa por cota. A mensagem longa aparece duas vezes antes
# do campo `reason`, empurrando-o para além dos 300 primeiros caracteres —
# era exatamente esse trecho que o cliente inspecionava, e por isso o
# ensaio recebeu um 403 cru em vez da orientação de correção.
QUOTA_403 = {"error": {
    "code": 403,
    "message": (
        "Service Accounts do not have storage quota. Leverage shared "
        "drives (https://developers.google.com/workspace/drive/api/guides/"
        "about-shareddrives), or use OAuth delegation (https://developers."
        "google.com/identity/protocols/oauth2/service-account"
        "#delegatingauthority) instead."),
    "errors": [{
        "message": (
            "Service Accounts do not have storage quota. Leverage shared "
            "drives (https://developers.google.com/workspace/drive/api/"
            "guides/about-shareddrives), or use OAuth delegation "
            "(https://developers.google.com/identity/protocols/oauth2/"
            "service-account#delegatingauthority) instead."),
        "domain": "usageLimits",
        "reason": "storageQuotaExceeded"}]}}


@pytest.fixture(scope="module")
def rsa_keypair():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode()
    public_pem = key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()
    return private_pem, public_pem


class FakeDrive:
    """Emulador do subconjunto da API do Drive usado pelo cliente."""

    def __init__(self) -> None:
        self.files: dict[str, dict] = {}
        self.contents: dict[str, bytes] = {}
        self.calls: list[str] = []
        self.token_requests: list[dict] = []
        self._serial = 0
        self.upload_error: str | None = None

    def handler(self, request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        self.calls.append(f"{request.method} {request.url.path}")

        if "oauth2.googleapis.com/token" in url:
            self.token_requests.append(
                dict(httpx.QueryParams(request.content.decode())))
            return httpx.Response(200, json={"access_token": "token-ficticio",
                                             "expires_in": 3600})

        # nenhuma chamada de permissão pode existir
        if "/permissions" in request.url.path:
            raise AssertionError(
                "cliente tentou alterar permissões — proibido")

        if request.method == "GET" and "/files/" in request.url.path:
            file_id = request.url.path.rsplit("/", 1)[-1]
            if file_id not in self.files:
                return httpx.Response(404, json={"message": "File not found"})
            return httpx.Response(200, json=self.files[file_id])

        if request.method == "DELETE" and "/files/" in request.url.path:
            file_id = request.url.path.rsplit("/", 1)[-1]
            if file_id not in self.files:
                return httpx.Response(404, json={"message": "File not found"})
            del self.files[file_id]
            self.contents.pop(file_id, None)
            return httpx.Response(204)

        if request.method == "GET" and request.url.path.endswith("/files"):
            return httpx.Response(200, json={
                "files": self._search(request.url.params.get("q", ""))})

        if request.method == "POST" and request.url.path.endswith("/files"):
            body = json.loads(request.content)
            self._serial += 1
            file_id = f"file-{self._serial}"
            self.files[file_id] = {
                "id": file_id,
                "name": body["name"],
                "mimeType": body.get("mimeType", ""),
                "parents": body.get("parents", []),
                "appProperties": body.get("appProperties", {}),
                "webViewLink": f"https://drive.google.com/file/d/{file_id}/view",
                "size": "0",
            }
            return httpx.Response(200, json={"id": file_id})

        if request.method == "PATCH" and "/upload/" in request.url.path:
            if self.upload_error == "storageQuotaExceeded":
                return httpx.Response(403, json=QUOTA_403)
            if self.upload_error:
                return httpx.Response(403, json={"error": {
                    "errors": [{"reason": self.upload_error}],
                    "message": self.upload_error}})
            file_id = request.url.path.rsplit("/", 1)[-1]
            self.contents[file_id] = request.content
            self.files[file_id]["size"] = str(len(request.content))
            return httpx.Response(200, json=self.files[file_id])

        return httpx.Response(404, json={"message": f"sem rota para {url}"})

    def _search(self, query: str) -> list[dict]:
        parent = re.search(r"'([^']+)' in parents", query)
        name = re.search(r"name = '([^']+)'", query)
        only_folders = "mimeType = 'application/vnd.google-apps.folder'" \
            in query
        result = []
        for f in self.files.values():
            if parent and parent.group(1) not in f["parents"]:
                continue
            if name and f["name"] != name.group(1):
                continue
            if only_folders and f["mimeType"] != \
                    "application/vnd.google-apps.folder":
                continue
            result.append(f)
        return result


@pytest.fixture()
def fake_drive() -> FakeDrive:
    return FakeDrive()


@pytest.fixture()
def sa_credentials(rsa_keypair, fake_drive) -> ServiceAccountCredentials:
    private_pem, _ = rsa_keypair
    return ServiceAccountCredentials(
        {"client_email": "fable@projeto-ficticio.iam.gserviceaccount.com",
         "private_key": private_pem},
        transport=httpx.MockTransport(fake_drive.handler))


@pytest.fixture()
def drive(fake_drive, sa_credentials) -> GoogleDriveClient:
    client = GoogleDriveClient(
        sa_credentials, ROOT_ID,
        transport=httpx.MockTransport(fake_drive.handler))
    yield client
    client.close()
    sa_credentials.close()


# -- credenciais ---------------------------------------------------------------

def test_jwt_da_conta_de_servico_e_assinado_corretamente(
        sa_credentials, fake_drive, rsa_keypair):
    _, public_pem = rsa_keypair
    assert sa_credentials.access_token() == "token-ficticio"
    enviado = fake_drive.token_requests[0]
    assert enviado["grant_type"] == \
        "urn:ietf:params:oauth:grant-type:jwt-bearer"
    claims = jwt.decode(enviado["assertion"], public_pem,
                        algorithms=["RS256"],
                        audience="https://oauth2.googleapis.com/token")
    assert claims["iss"].endswith(".iam.gserviceaccount.com")
    assert claims["scope"] == "https://www.googleapis.com/auth/drive"


def test_token_e_reaproveitado_ate_expirar(sa_credentials, fake_drive):
    sa_credentials.access_token()
    sa_credentials.access_token()
    assert len(fake_drive.token_requests) == 1


def test_credencial_incompleta_falha_claramente():
    with pytest.raises(CredentialError, match="private_key"):
        ServiceAccountCredentials({"client_email": "x@y.iam"})


def test_arquivo_de_credencial_ausente_explica_secret_file(tmp_path):
    with pytest.raises(CredentialError, match="Secret File"):
        ServiceAccountCredentials.from_file(tmp_path / "nao-existe.json")


def test_nome_errado_de_secret_file_lista_os_nomes_disponiveis(tmp_path):
    """O erro mais provável em produção é o nome do arquivo não bater. A
    mensagem precisa mostrar os nomes presentes — nunca o conteúdo."""
    (tmp_path / "fable-eixo-9f2a1b.json").write_text("{}")
    with pytest.raises(CredentialError) as exc:
        ServiceAccountCredentials.from_file(
            tmp_path / "google_drive_credentials.json")
    assert "fable-eixo-9f2a1b.json" in str(exc.value)
    assert "Use um destes nomes" in str(exc.value)


def test_diretorio_vazio_indica_secret_file_ausente(tmp_path):
    with pytest.raises(CredentialError, match="está vazio"):
        ServiceAccountCredentials.from_file(tmp_path / "credencial.json")


def test_diretorio_inexistente_indica_falta_de_deploy(tmp_path):
    with pytest.raises(CredentialError, match="não existe"):
        ServiceAccountCredentials.from_file(
            tmp_path / "sem-pasta" / "credencial.json")


def test_json_invalido_orienta_colar_arquivo_completo(tmp_path):
    ruim = tmp_path / "credencial.json"
    ruim.write_text("{ isso nao e json valido")
    with pytest.raises(CredentialError, match="JSON válido"):
        ServiceAccountCredentials.from_file(ruim)


def test_oauth_de_usuario_usa_refresh_token(fake_drive):
    creds = OAuthUserCredentials(
        "id-ficticio", "segredo-ficticio", "refresh-ficticio",
        transport=httpx.MockTransport(fake_drive.handler))
    assert creds.access_token() == "token-ficticio"
    assert fake_drive.token_requests[0]["grant_type"] == "refresh_token"
    creds.close()


# -- pastas e upload -------------------------------------------------------------

def test_cria_arvore_do_caso_e_e_idempotente(drive, fake_drive):
    primeira = drive.ensure_case_folders("CASE-ficticio")
    criadas = len(fake_drive.files)
    segunda = drive.ensure_case_folders("CASE-ficticio")
    assert primeira == segunda
    assert len(fake_drive.files) == criadas  # nada recriado
    nomes = {f["name"] for f in fake_drive.files.values()}
    assert {"01_EM_PROCESSAMENTO", "00_intake", "01_apol", "03_evidencias",
            "04_rascunhos", "05_validacao"} <= nomes


def test_upload_grava_conteudo_e_devolve_link_real(drive, fake_drive,
                                                   tmp_path):
    origem = tmp_path / "manifestacao_ficticia.docx"
    origem.write_bytes(b"conteudo ficticio de teste" * 10)
    stored = drive.store_file("CASE-ficticio", "04_rascunhos", origem)
    assert stored.link_is_real is True
    assert stored.restricted_link.startswith("https://drive.google.com/")
    assert fake_drive.contents[stored.file_id] == origem.read_bytes()
    # hash registrado para rastreabilidade e deduplicação
    assert fake_drive.files[stored.file_id]["appProperties"]["sha256"] == \
        stored.sha256


def test_mesmo_conteudo_nao_e_duplicado(drive, fake_drive, tmp_path):
    origem = tmp_path / "peca.docx"
    origem.write_bytes(b"identico")
    primeiro = drive.store_file("CASE-ficticio", "04_rascunhos", origem)
    antes = len(fake_drive.files)
    segundo = drive.store_file("CASE-ficticio", "04_rascunhos", origem)
    assert primeiro.file_id == segundo.file_id
    assert len(fake_drive.files) == antes


def test_conteudo_alterado_gera_nova_versao(drive, fake_drive, tmp_path):
    origem = tmp_path / "peca.docx"
    origem.write_bytes(b"versao 1")
    primeiro = drive.store_file("CASE-ficticio", "04_rascunhos", origem)
    origem.write_bytes(b"versao 2 corrigida")
    segundo = drive.store_file("CASE-ficticio", "04_rascunhos", origem)
    assert primeiro.sha256 != segundo.sha256


def test_nunca_altera_permissoes(drive, fake_drive, tmp_path):
    """Garantia central: nenhum link público é criado em nenhum fluxo."""
    origem = tmp_path / "peca.pdf"
    origem.write_bytes(b"%PDF-1.4 ficticio")
    drive.store_file("CASE-ficticio", "05_validacao", origem)
    drive.get_restricted_link("qualquer-id")
    assert not any("permission" in c for c in fake_drive.calls)


# -- erros ------------------------------------------------------------------------

def test_check_access_confirma_pasta_raiz(drive, fake_drive):
    fake_drive.files[ROOT_ID] = {
        "id": ROOT_ID, "name": "FABLE_EIXO", "parents": [],
        "mimeType": "application/vnd.google-apps.folder"}
    assert drive.check_access()["name"] == "FABLE_EIXO"


def test_pasta_nao_compartilhada_orienta_compartilhamento(drive):
    """404 na pasta raiz quase sempre significa que ela não foi
    compartilhada com a conta de serviço."""
    with pytest.raises(DriveError, match="compartilhe a pasta"):
        drive.check_access()


def test_id_de_arquivo_em_vez_de_pasta_e_detectado(drive, fake_drive):
    fake_drive.files[ROOT_ID] = {
        "id": ROOT_ID, "name": "planilha.xlsx", "parents": [],
        "mimeType": "application/vnd.google-apps.spreadsheet"}
    with pytest.raises(DriveError, match="não é uma pasta"):
        drive.check_access()


def test_pasta_raiz_ausente_falha_na_construcao(sa_credentials):
    with pytest.raises(DriveError, match="ROOT_FOLDER_ID"):
        GoogleDriveClient(sa_credentials, "")


def test_erro_de_cota_orienta_troca_de_credencial(drive, fake_drive,
                                                  tmp_path):
    """Contas pessoais podem recusar upload de conta de serviço; a
    mensagem precisa dizer o que fazer, não apenas falhar."""
    fake_drive.upload_error = "storageQuotaExceeded"
    origem = tmp_path / "peca.docx"
    origem.write_bytes(b"conteudo")
    with pytest.raises(DriveError, match="OAuth"):
        drive.store_file("CASE-ficticio", "04_rascunhos", origem)


def test_sonda_de_escrita_detecta_a_recusa_no_arranque(drive, fake_drive):
    """Ler a pasta não prova que dá para gravar nela: no ensaio o arranque
    disse "Drive conectado" e a recusa por cota só apareceu ao guardar o
    DOCX, com o caso inteiro já redigido."""
    fake_drive.upload_error = "storageQuotaExceeded"
    recusa = drive.check_write_access()
    assert recusa is not None
    assert "OAuth" in recusa


def test_sonda_de_escrita_nao_deixa_lixo_na_pasta(drive, fake_drive):
    assert drive.check_write_access() is None
    restantes = [f["name"] for f in fake_drive.files.values()]
    assert WRITE_PROBE_NAME not in restantes


def test_sonda_apaga_o_arquivo_mesmo_quando_o_upload_falha(drive,
                                                           fake_drive):
    fake_drive.upload_error = "storageQuotaExceeded"
    drive.check_write_access()
    restantes = [f["name"] for f in fake_drive.files.values()]
    assert WRITE_PROBE_NAME not in restantes


def test_arquivo_local_inexistente(drive, tmp_path):
    with pytest.raises(DriveError, match="inexistente"):
        drive.store_file("CASE-ficticio", "04_rascunhos",
                         tmp_path / "nao-existe.docx")
