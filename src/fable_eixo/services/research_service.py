"""Execução da pesquisa pública de um caso.

Junta as três coletas que não dependem do APOL — dados cadastrais da
oponente, imagem oficial do sinal e matriz comparativa — e grava tudo no
caso como fonte, evidência e comparação, para o Fable ler do dossiê em vez
de deduzir de nome de arquivo.

Duas decisões que valem explicar:

**Cada coleta é independente.** Se a base da Receita estiver fora do ar, a
imagem e a matriz ainda são produzidas; a falha vira uma nota com motivo,
não um caso perdido. Coleta parcial declarada é útil; coleta parcial
disfarçada de completa é o que faz peça sair errada.

**Nada aqui conclui nada.** A matriz sai marcada como insumo
(``requires_legal_assessment``), e a imagem entra como prova com origem e
hash. Ler, comparar e argumentar é trabalho do Fable e de Guilherme.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

from ..domain.schemas import (
    ConfidenceLevel,
    EvidenceItem,
    EvidenceKind,
    SourceRecord,
    SourceType,
)
from ..evidence.mark_comparison import build_comparison
from ..integrations.public_web.company_registry import (
    CompanyLookupError,
    CompanyRegistryClient,
)
from ..integrations.public_web.inpi_public import (
    InpiPublicClient,
    InpiPublicError,
)
from ..jobs.store import new_id


def _agora_iso() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()


class PublicResearchRunner:
    """Executa a pesquisa pública e registra o resultado no caso."""

    def __init__(self, store, drive, work_root: str | Path, *,
                 company_client: Optional[CompanyRegistryClient] = None,
                 inpi_client: Optional[InpiPublicClient] = None) -> None:
        self.store = store
        self.drive = drive
        self.work_root = Path(work_root)
        self._company = company_client
        self._inpi = inpi_client

    # -- coletas ---------------------------------------------------------------

    def _coletar_empresa(self, case_id: str, cnpj: str,
                         notas: list[str]) -> Optional[str]:
        cliente = self._company or CompanyRegistryClient()
        try:
            registro = cliente.lookup(cnpj)
        except CompanyLookupError as exc:
            notas.append(f"Dados cadastrais da oponente não coletados: {exc}")
            return None

        fonte = SourceRecord(
            source_id=new_id("SRC"),
            case_id=case_id,
            final_url=registro.source_url,
            domain=urlparse(registro.source_url).netloc,
            page_title=f"Cadastro público — {registro.cnpj_formatado}",
            source_type=SourceType.REGISTRO_EMPRESARIAL,
            apparent_owner=registro.fields.get("razao_social"),
            accessed_at=registro.retrieved_at,
            relevant_excerpt_paraphrase=(
                "Dados cadastrais públicos da parte oponente."),
            confidence=ConfidenceLevel.ALTA,
            null_reasons={campo: "não consta na base pública consultada"
                          for campo in registro.missing_fields},
        )
        self.store.put_record(case_id, "source", fonte.source_id,
                              fonte.model_dump(mode="json"))
        self.store.put_record(case_id, "company_registry", fonte.source_id,
                              registro.to_dict())
        if registro.missing_fields:
            notas.append(
                "Cadastro da oponente veio sem: "
                f"{', '.join(registro.missing_fields)}.")
        return fonte.source_id

    def _coletar_imagem(self, case_id: str, url: str,
                        notas: list[str]) -> Optional[str]:
        cliente = self._inpi or InpiPublicClient()
        try:
            imagem = cliente.download_mark_image(url)
        except InpiPublicError as exc:
            notas.append(f"Imagem do sinal da oponente não coletada: {exc}")
            return None

        extensao = imagem.mime_type.split("/")[-1].replace("jpeg", "jpg")
        nome = f"sinal_oponente_{imagem.sha256[:12]}.{extensao}"
        destino = self.work_root / "research" / case_id
        destino.mkdir(parents=True, exist_ok=True)
        caminho = destino / nome
        caminho.write_bytes(imagem.content)

        guardado = self.drive.store_file(case_id, "02_fontes_publicas",
                                         caminho)
        evidencia = EvidenceItem(
            evidence_id=new_id("EVD"),
            case_id=case_id,
            kind=EvidenceKind.OFFICIAL_IMAGE,
            description="Imagem oficial do sinal da oponente, da base "
                        "pública do INPI",
            file_name=nome,
            mime_type=imagem.mime_type,
            size_bytes=imagem.size_bytes,
            sha256=imagem.sha256,
            storage_path=guardado.logical_path,
            captured_at=imagem.retrieved_at,
            url=imagem.source_url,
            # Captura integral da fonte oficial: não se altera nem se
            # recorta o que vai sustentar a comparação.
            immutable=True,
            authenticity_confirmed_by_automation=False,
        )
        self.store.put_record(case_id, "evidence", evidencia.evidence_id,
                              evidencia.model_dump(mode="json"))
        return evidencia.evidence_id

    # -- execução --------------------------------------------------------------

    def run(self, case_id: str, job_id: str, *,
            opponent_cnpj: Optional[str] = None,
            mark_image_url: Optional[str] = None,
            client_mark: Optional[dict] = None,
            opponent_mark: Optional[dict] = None) -> dict:
        notas: list[str] = []
        self.store.set_job_status(job_id, "RUNNING",
                                  progress="Coletando fontes públicas")

        source_id = (self._coletar_empresa(case_id, opponent_cnpj, notas)
                     if opponent_cnpj else None)
        if not opponent_cnpj:
            notas.append("CNPJ da oponente não informado: dados cadastrais "
                         "não foram consultados.")

        evidence_id = (self._coletar_imagem(case_id, mark_image_url, notas)
                       if mark_image_url else None)
        if not mark_image_url:
            # A redação anterior citava "marca nominativa" ao explicar a
            # ausência, e foi lida como se o runtime tivesse apurado que a
            # marca é nominativa — coisa que ele não tem como saber. Não
            # informar URL não diz nada sobre a forma de apresentação.
            notas.append(
                "URL da imagem do sinal não informada: nada foi baixado. "
                "Não informar a URL não diz qual é a forma de apresentação "
                "do sinal — se for figurativa ou mista, há imagem oficial a "
                "coletar. Confirme a apresentação no material do caso.")

        comparison_id = None
        if client_mark and opponent_mark:
            refs = [e for e in (evidence_id,) if e]
            matriz = build_comparison(client_mark, opponent_mark, refs)
            comparison_id = new_id("CMP")
            matriz["comparison_id"] = comparison_id
            self.store.put_record(case_id, "comparison", comparison_id,
                                  matriz)
            if matriz["missing_fields"]:
                notas.append(
                    "Matriz comparativa incompleta — sem dado para: "
                    f"{', '.join(matriz['missing_fields'])}.")
        else:
            notas.append("Matriz comparativa não montada: faltam os dados "
                         "de um dos sinais.")

        resultado = {
            "case_id": case_id,
            "job_id": job_id,
            "source_id": source_id,
            "image_evidence_id": evidence_id,
            "comparison_id": comparison_id,
            "notes": notas,
            "collected_at": _agora_iso(),
        }
        self.store.mark_step(job_id, "public_research", str(resultado))
        self.store.set_job_status(
            job_id, "DONE",
            progress=f"Pesquisa concluída com {len(notas)} observação(ões)")
        return resultado
