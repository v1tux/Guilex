"""APOL_ASSISTED_UPLOAD — modo seguro obrigatório da fase 1 (§9.1).

Guilherme autentica-se diretamente no APOL pelo próprio navegador, fora do
Fable e do runtime. Nunca pedimos usuário, senha, cookie, token ou 2FA.
O runtime apenas valida, normaliza e vincula os materiais enviados ao Drive.
"""

from __future__ import annotations

import mimetypes
from pathlib import Path
from typing import Optional

from ...domain.schemas import EvidenceItem, EvidenceKind, MaterialClass
from ...evidence.extraction import extract_text
from ...evidence.hashing import sha256_bytes, sha256_file
from ..apol.base import (
    ApolAdapter,
    ChecklistItem,
    ChecklistItemStatus,
    CollectionRequest,
    CollectionStatus,
)
from ...jobs.store import CaseStore, new_id

ALLOWED_MIME = {
    "application/pdf",
    "image/png",
    "image/jpeg",
    "text/plain",
    "application/json",
    "text/csv",
}

MAX_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB por arquivo
MIN_SIZE_BYTES = 200               # abaixo disso, arquivo suspeito/ilegível


def default_checklist() -> list[ChecklistItem]:
    """Checklist em linguagem simples (regra da Seção 2 do MANIS)."""
    return [
        ChecklistItem(
            item_id="peticao_oposicao",
            title="Petição completa da oposição (PDF)",
            why_needed=(
                "É o documento da empresa que se opôs. Precisamos dele para "
                "responder exatamente ao que foi alegado — sem ele a peça "
                "não pode ser redigida."
            ),
            essential=True,
            accepted_formats=["pdf"],
        ),
        ChecklistItem(
            item_id="extrato_processo",
            title="Extrato/andamento do processo no APOL ou INPI (PDF ou print)",
            why_needed=(
                "Mostra os dados oficiais do pedido (marca, classe, "
                "titular, data). Usamos como fonte da tabela de cabeçalho."
            ),
            essential=True,
            accepted_formats=["pdf", "png", "jpg"],
        ),
        ChecklistItem(
            item_id="rpi_notificacao",
            title="Página da RPI com a notificação da oposição",
            why_needed=(
                "Comprova quando o prazo de 60 dias começou a contar. Sem "
                "isso não podemos afirmar que a manifestação é tempestiva."
            ),
            essential=True,
            accepted_formats=["pdf", "png", "jpg"],
        ),
        ChecklistItem(
            item_id="imagens_marcas",
            title="Imagens oficiais das duas marcas (se houver logotipo)",
            why_needed=(
                "Se alguma marca tem desenho/logotipo, comparamos os "
                "conjuntos visuais. Para marca só de texto, este item pode "
                "ficar vazio."
            ),
            essential=False,
            accepted_formats=["png", "jpg", "pdf"],
        ),
        ChecklistItem(
            item_id="provas_cliente",
            title="Provas fornecidas pelo cliente (uso da marca, site, redes)",
            why_needed=(
                "Ajudam a demonstrar o ramo de atuação e o público real do "
                "cliente. Enviar o que existir."
            ),
            essential=False,
            accepted_formats=["pdf", "png", "jpg"],
        ),
    ]


class ApolAssistedUploadAdapter(ApolAdapter):
    mode = "APOL_ASSISTED_UPLOAD"
    enabled = True

    def __init__(self, store: CaseStore, intake_root: str | Path,
                 drive=None) -> None:
        self.store = store
        self.intake_root = Path(intake_root)
        self.drive = drive

    # -- criação da solicitação -------------------------------------------------

    def create_collection_request(self, case_id: str,
                                  job_id: str) -> CollectionRequest:
        folder = self.intake_root / case_id / "01_apol"
        folder.mkdir(parents=True, exist_ok=True)
        checklist = default_checklist()
        # persiste a checklist para retomada do mesmo job sem duplicar
        for item in checklist:
            existing = self.store.get_record(case_id, "apol_checklist",
                                             item.item_id)
            if not existing:
                self.store.put_record(case_id, "apol_checklist", item.item_id,
                                      _item_to_dict(item))
        instructions = (
            "Para continuar, entre no APOL normalmente pelo seu navegador "
            "(o sistema nunca pede sua senha ou código) e envie para a pasta "
            f"restrita do caso ({folder.name}) os itens da checklist. "
            "Pode enviar aos poucos; o caso retoma de onde parou."
        )
        return CollectionRequest(
            case_id=case_id,
            job_id=job_id,
            intake_folder=str(folder),
            instructions=instructions,
            checklist=[_item_from_dict(d) for d in
                       self.store.get_records(case_id, "apol_checklist")],
        )

    # -- validação de materiais recebidos ----------------------------------------

    def validate_uploaded_file(
        self,
        case_id: str,
        item_id: str,
        file_path: str | Path,
        declared_origin: MaterialClass,
        description: str = "",
    ) -> tuple[Optional[EvidenceItem], Optional[str]]:
        """Valida um arquivo enviado. Retorna (evidência, None) ou
        (None, motivo_da_recusa). Idempotente por hash: reenvio do mesmo
        arquivo não duplica evidência."""
        path = Path(file_path)
        item = self.store.get_record(case_id, "apol_checklist", item_id)
        if item is None:
            return None, f"Item de checklist desconhecido: {item_id}"
        if not path.exists():
            return None, "Arquivo não encontrado no local informado"
        size = path.stat().st_size
        if size < MIN_SIZE_BYTES:
            self._mark_item(case_id, item_id, ChecklistItemStatus.INVALIDO,
                            note="Arquivo vazio ou ilegível (tamanho mínimo)")
            return None, "Arquivo vazio ou ilegível (abaixo do tamanho mínimo)"
        if size > MAX_SIZE_BYTES:
            self._mark_item(case_id, item_id, ChecklistItemStatus.INVALIDO,
                            note="Arquivo excede o tamanho máximo")
            return None, "Arquivo excede o tamanho máximo permitido (50 MB)"
        mime, _ = mimetypes.guess_type(str(path))
        if mime not in ALLOWED_MIME:
            self._mark_item(case_id, item_id, ChecklistItemStatus.INVALIDO,
                            note=f"Formato não aceito: {mime}")
            return None, f"Formato não aceito: {mime or 'desconhecido'}"
        if not _readable_magic(path, mime):
            self._mark_item(case_id, item_id, ChecklistItemStatus.INVALIDO,
                            note="Conteúdo não corresponde ao formato")
            return None, ("Arquivo ilegível: o conteúdo não corresponde ao "
                          "formato declarado")

        digest = sha256_file(path)
        # idempotência: mesmo hash já registrado -> devolve a evidência
        # existente (sem duplicar), mas marca o item como recebido
        for ev in self.store.get_records(case_id, "evidence"):
            if ev.get("sha256") == digest:
                existing = EvidenceItem.model_validate(ev)
                self._mark_item(case_id, item_id,
                                ChecklistItemStatus.RECEBIDO,
                                evidence_id=existing.evidence_id)
                return existing, None

        evidence = EvidenceItem(
            evidence_id=new_id("EVD"),
            case_id=case_id,
            kind=EvidenceKind.UPLOADED_DOCUMENT,
            description=description or item["title"],
            file_name=path.name,
            mime_type=mime,
            size_bytes=size,
            sha256=digest,
            storage_path=str(path),
            origin_class=declared_origin,
            immutable=True,
            # a automação NÃO acessou o APOL: autenticidade interna não
            # confirmada; origem declarada pelo usuário autorizado.
            authenticity_confirmed_by_automation=False,
        )
        self.store.put_record(case_id, "evidence", evidence.evidence_id,
                              evidence.model_dump(mode="json"))
        self._extrair_texto(case_id, evidence, path, mime)
        self._mark_item(case_id, item_id, ChecklistItemStatus.RECEBIDO,
                        evidence_id=evidence.evidence_id)
        return evidence, None

    def _extrair_texto(self, case_id: str, original: EvidenceItem,
                       path: Path, mime: str) -> None:
        """Extrai o texto do material e o guarda como derivado vinculado.

        O texto vai para o store (não para o disco), porque o provedor
        cloud apaga o disco ao hibernar — e sem o texto o Fable não teria
        como apurar fato nenhum.
        """
        try:
            resultado = extract_text(path, mime)
        except Exception as exc:  # noqa: BLE001 — arquivo fora do padrão
            # Um PDF malformado não pode derrubar a validação do caso: o
            # material segue registrado como evidência, e o Fable é avisado
            # de que precisa obter o conteúdo por outro caminho.
            self.store.put_record(
                case_id, "evidence_text", original.evidence_id,
                {"evidence_id": original.evidence_id,
                 "derived_evidence_id": None,
                 "source_file": original.file_name,
                 "text": "", "page_count": 0, "char_count": 0,
                 "truncated": False, "needs_ocr": True,
                 "note": ("Não foi possível extrair o texto (arquivo "
                          f"possivelmente corrompido ou fora do padrão): "
                          f"{type(exc).__name__}. O conteúdo precisa ser "
                          "fornecido de outra forma antes de sustentar "
                          "qualquer fato.")})
            return
        if resultado is None:
            return
        derivado = EvidenceItem(
            evidence_id=new_id("EVD"),
            case_id=case_id,
            kind=EvidenceKind.EXTRACTED_TEXT,
            description=f"Texto extraído de {original.file_name}",
            file_name=f"{Path(original.file_name).stem}.txt",
            mime_type="text/plain",
            size_bytes=len(resultado.text.encode("utf-8")),
            sha256=sha256_bytes(resultado.text.encode("utf-8")),
            storage_path=f"store://evidence_text/{original.evidence_id}",
            origin_class=original.origin_class,
            derived_from=original.evidence_id,
            transformation_note=resultado.note,
        )
        self.store.put_record(case_id, "evidence", derivado.evidence_id,
                              derivado.model_dump(mode="json"))
        self.store.put_record(
            case_id, "evidence_text", original.evidence_id,
            {"evidence_id": original.evidence_id,
             "derived_evidence_id": derivado.evidence_id,
             "source_file": original.file_name,
             **resultado.to_dict()})

    # -- materiais enviados ao Drive -------------------------------------------------

    def list_uploaded_files(self, case_id: str) -> list[dict]:
        """Lista o que Guilherme já enviou à pasta do caso no Drive.

        É assim que o modo assistido funciona de verdade: os arquivos não
        chegam por caminho local, chegam à pasta restrita do Drive.
        """
        if self.drive is None:
            return []
        arquivos = self.drive.list_files(case_id, "01_apol")
        return [
            {"drive_file_id": f.file_id, "name": f.name,
             "mime_type": f.mime_type, "size_bytes": f.size_bytes}
            for f in arquivos
        ]

    def validate_drive_file(
        self,
        case_id: str,
        item_id: str,
        drive_file_id: str,
        declared_origin: MaterialClass,
        description: str = "",
    ) -> tuple[Optional[EvidenceItem], Optional[str]]:
        """Baixa o arquivo da pasta do caso e aplica a mesma validação do
        upload local, registrando o vínculo com o Drive."""
        if self.drive is None:
            return None, ("Drive dedicado não configurado — não é possível "
                          "ler os materiais enviados.")
        arquivos = {f.file_id: f for f in
                    self.drive.list_files(case_id, "01_apol")}
        remoto = arquivos.get(drive_file_id)
        if remoto is None:
            return None, (f"Arquivo {drive_file_id} não está na pasta do "
                          "caso. Envie-o para a subpasta 01_apol.")
        destino = self.intake_root / case_id / "01_apol"
        destino.mkdir(parents=True, exist_ok=True)
        local = destino / remoto.name
        try:
            local.write_bytes(self.drive.download(drive_file_id))
        except Exception as exc:  # noqa: BLE001 — vira recusa explicada
            return None, f"Falha ao baixar do Drive: {exc}"
        evidence, refusal = self.validate_uploaded_file(
            case_id, item_id, local, declared_origin, description)
        if evidence is not None and not evidence.null_reasons.get("drive"):
            registro = evidence.model_dump(mode="json")
            registro["storage_path"] = str(local)
            registro.setdefault("null_reasons", {})
            self.store.put_record(case_id, "evidence",
                                  evidence.evidence_id, registro)
        return evidence, refusal

    # -- status --------------------------------------------------------------------

    def get_collection_status(self, case_id: str,
                              job_id: str) -> CollectionStatus:
        items = [_item_from_dict(d) for d in
                 self.store.get_records(case_id, "apol_checklist")]
        missing = [i.title for i in items
                   if i.essential and i.status != ChecklistItemStatus.RECEBIDO]
        received = [i.title for i in items
                    if i.status == ChecklistItemStatus.RECEBIDO]
        invalid = [i.title for i in items
                   if i.status == ChecklistItemStatus.INVALIDO]
        notes = ["Materiais recebidos por upload assistido: a automação não "
                 "confirmou diretamente a autenticidade interna do APOL."]
        return CollectionStatus(
            case_id=case_id, job_id=job_id,
            complete=not missing,
            missing_essential=missing, received=received, invalid=invalid,
            notes=notes,
        )

    def _mark_item(self, case_id: str, item_id: str,
                   status: ChecklistItemStatus, *,
                   evidence_id: Optional[str] = None,
                   note: Optional[str] = None) -> None:
        item = self.store.get_record(case_id, "apol_checklist", item_id)
        if item is None:
            return
        item["status"] = status.value
        if evidence_id:
            item["evidence_id"] = evidence_id
        if note:
            item["note"] = note
        self.store.put_record(case_id, "apol_checklist", item_id, item)


def _item_to_dict(item: ChecklistItem) -> dict:
    return {
        "item_id": item.item_id, "title": item.title,
        "why_needed": item.why_needed, "essential": item.essential,
        "accepted_formats": item.accepted_formats,
        "status": item.status.value, "evidence_id": item.evidence_id,
        "note": item.note,
    }


def _item_from_dict(d: dict) -> ChecklistItem:
    return ChecklistItem(
        item_id=d["item_id"], title=d["title"], why_needed=d["why_needed"],
        essential=d["essential"], accepted_formats=d["accepted_formats"],
        status=ChecklistItemStatus(d["status"]),
        evidence_id=d.get("evidence_id"), note=d.get("note"),
    )


_MAGIC = {
    "application/pdf": b"%PDF",
    "image/png": b"\x89PNG",
    "image/jpeg": b"\xff\xd8\xff",
}


def _readable_magic(path: Path, mime: str) -> bool:
    expected = _MAGIC.get(mime)
    if expected is None:
        return True  # formatos texto: aceito se decodificável
    with open(path, "rb") as fh:
        return fh.read(len(expected)) == expected
