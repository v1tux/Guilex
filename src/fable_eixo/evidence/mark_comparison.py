"""Matriz comparativa entre o sinal da cliente e o da oponente.

O que este módulo faz: põe lado a lado o que foi **coletado** sobre os dois
sinais — texto, apresentação, classe, especificação, titular, datas — e
calcula o que é aritmética ou comparação de texto: prefixo e sufixo comuns,
igualdade de classe, qual depósito é anterior.

O que este módulo **não** faz, e não pode passar a fazer: dizer se há
colidência, risco de confusão, associação indevida ou afinidade
mercadológica. Isso é juízo jurídico do Fable e de Guilherme, sustentado
pelo Manual de Marcas. Um número de "similaridade" calculado aqui viraria,
na peça, uma conclusão com aparência de prova — e é exatamente esse tipo de
falsa objetividade que o MANIS proíbe. Por isso toda saída carrega
``requires_legal_assessment: true``.

Regra de ouro do preenchimento: dado ausente em qualquer um dos lados
produz ``match: None`` com motivo. Nunca ``False`` — "não sei" e "são
diferentes" são coisas distintas, e confundi-las inverte o argumento.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field
from datetime import date
from typing import Optional

# Campos comparados, na ordem em que aparecem na matriz.
CAMPOS_COMPARADOS = (
    ("sinal", "Sinal"),
    ("apresentacao", "Forma de apresentação"),
    ("classe_nice", "Classe NCL"),
    ("especificacao", "Especificação"),
    ("titular", "Titular"),
    ("data_deposito", "Data de depósito"),
    ("situacao", "Situação do processo"),
)

MOTIVO_AUSENTE = ("dado não coletado em pelo menos um dos lados; comparar "
                  "exigiria supor")


def normalize_sign(texto: Optional[str]) -> Optional[str]:
    """Maiúsculas, sem acento e sem espaço sobrando.

    Serve só para comparar texto com texto. Não é 'a marca normalizada':
    a peça sempre cita o sinal como ele foi depositado.
    """
    if texto is None:
        return None
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn")
    return " ".join(sem_acento.upper().split())


def common_prefix(a: Optional[str], b: Optional[str]) -> str:
    na, nb = normalize_sign(a) or "", normalize_sign(b) or ""
    limite = min(len(na), len(nb))
    i = 0
    while i < limite and na[i] == nb[i]:
        i += 1
    return na[:i]


def common_suffix(a: Optional[str], b: Optional[str]) -> str:
    na, nb = normalize_sign(a) or "", normalize_sign(b) or ""
    limite = min(len(na), len(nb))
    i = 0
    while i < limite and na[len(na) - 1 - i] == nb[len(nb) - 1 - i]:
        i += 1
    return na[len(na) - i:] if i else ""


def _parse_data(valor) -> Optional[date]:
    if isinstance(valor, date):
        return valor
    if not isinstance(valor, str) or not valor.strip():
        return None
    texto = valor.strip()
    for formato in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return date.fromisoformat(texto) if formato == "%Y-%m-%d" \
                else date(*reversed([int(p) for p in texto.split("/")]))
        except (ValueError, TypeError):
            continue
    return None


@dataclass
class ComparisonRow:
    """Uma linha da matriz: o mesmo campo nos dois sinais."""

    field_id: str
    label: str
    client_value: Optional[str]
    opponent_value: Optional[str]
    match: Optional[bool]
    note: Optional[str] = None
    evidence_refs: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "field_id": self.field_id,
            "label": self.label,
            "client_value": self.client_value,
            "opponent_value": self.opponent_value,
            "match": self.match,
            "note": self.note,
            "evidence_refs": list(self.evidence_refs),
        }


def _linha(field_id: str, label: str, cliente, oponente,
           evidence_refs: list[str]) -> ComparisonRow:
    if cliente in (None, "") or oponente in (None, ""):
        return ComparisonRow(field_id, label, cliente or None,
                             oponente or None, None, MOTIVO_AUSENTE,
                             evidence_refs)
    igual = normalize_sign(str(cliente)) == normalize_sign(str(oponente))
    return ComparisonRow(field_id, label, str(cliente), str(oponente),
                         igual, None, evidence_refs)


def _anterioridade(cliente, oponente,
                   evidence_refs: list[str]) -> Optional[dict]:
    """Quem depositou primeiro. É data comparada com data, não tese."""
    d_cliente, d_oponente = _parse_data(cliente), _parse_data(oponente)
    if d_cliente is None or d_oponente is None:
        return {"earlier": None, "reason": MOTIVO_AUSENTE,
                "evidence_refs": evidence_refs}
    if d_cliente == d_oponente:
        return {"earlier": "MESMA_DATA", "days_apart": 0,
                "evidence_refs": evidence_refs}
    anterior = "CLIENTE" if d_cliente < d_oponente else "OPONENTE"
    return {"earlier": anterior,
            "days_apart": abs((d_cliente - d_oponente).days),
            "evidence_refs": evidence_refs}


def build_comparison(client_mark: dict, opponent_mark: dict,
                     evidence_refs: Optional[list[str]] = None) -> dict:
    """Monta a matriz comparativa a partir do que foi coletado.

    ``client_mark`` e ``opponent_mark`` usam as chaves de
    ``CAMPOS_COMPARADOS``. Chave ausente é tratada como dado não coletado.
    """
    refs = list(evidence_refs or [])
    linhas = [_linha(fid, label, client_mark.get(fid),
                     opponent_mark.get(fid), refs)
              for fid, label in CAMPOS_COMPARADOS]

    prefixo = common_prefix(client_mark.get("sinal"),
                            opponent_mark.get("sinal"))
    sufixo = common_suffix(client_mark.get("sinal"),
                           opponent_mark.get("sinal"))
    tem_sinais = bool(client_mark.get("sinal")
                      and opponent_mark.get("sinal"))

    return {
        "schema_version": "1.0.0",
        "rows": [linha.to_dict() for linha in linhas],
        "textual_overlap": {
            "common_prefix": prefixo if tem_sinais else None,
            "common_suffix": sufixo if tem_sinais else None,
            "note": (None if tem_sinais else MOTIVO_AUSENTE),
        },
        "anteriority": _anterioridade(client_mark.get("data_deposito"),
                                      opponent_mark.get("data_deposito"),
                                      refs),
        "missing_fields": [linha.field_id for linha in linhas
                           if linha.match is None],
        # A matriz é insumo. Colidência, risco de confusão e afinidade
        # mercadológica são juízo jurídico e não saem daqui.
        "requires_legal_assessment": True,
        "not_assessed_here": ["colidencia", "risco_de_confusao",
                              "afinidade_mercadologica",
                              "distintividade"],
    }
