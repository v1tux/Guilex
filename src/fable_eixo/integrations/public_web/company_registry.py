"""Dados cadastrais de empresa por fonte aberta.

Serve para saber quem é a parte oponente: razão social, situação
cadastral, atividade econômica e quadro societário. É a única parte da
pesquisa que não depende de login, CAPTCHA ou do APOL.

Fonte: BrasilAPI (`/api/cnpj/v1/{cnpj}`), que republica a base pública da
Receita Federal. Gratuita e sem chave.

Três disciplinas que valem aqui como valem no resto do MANIS:

* **CNPJ é conferido antes de consultar.** Dígito verificador errado vira
  recusa, não uma consulta que devolve "não encontrado" e parece ausência
  de empresa.
* **Campo ausente vira ``None`` com motivo**, nunca string vazia nem valor
  provável. A resposta guarda quais campos faltaram.
* **A resposta bruta é preservada com hash e data**, para a afirmação na
  peça poder ser reconferida na fonte depois.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

import httpx

BRASILAPI_CNPJ = "https://brasilapi.com.br/api/cnpj/v1"
TIMEOUT_SECONDS = 30

# Campos que a peça pode citar. O que não estiver aqui não é lido.
CAMPOS_DE_INTERESSE = (
    "razao_social", "nome_fantasia", "descricao_situacao_cadastral",
    "data_inicio_atividade", "cnae_fiscal", "cnae_fiscal_descricao",
    "municipio", "uf", "natureza_juridica",
)


class CompanyLookupError(Exception):
    """Falha de consulta ou CNPJ inválido."""


def normalize_cnpj(bruto: str) -> str:
    """Deixa só os dígitos e confere os verificadores.

    Consultar CNPJ inválido devolveria "não encontrado", que na peça se
    leria como "empresa não existe" — conclusão diferente e errada.
    """
    digitos = re.sub(r"\D", "", bruto or "")
    if len(digitos) != 14:
        raise CompanyLookupError(
            f"CNPJ precisa ter 14 dígitos; recebido {len(digitos)}.")
    if digitos == digitos[0] * 14:
        raise CompanyLookupError("CNPJ com todos os dígitos iguais.")
    for tamanho in (12, 13):
        pesos = list(range(tamanho - 7, 1, -1)) + list(range(9, 1, -1))
        soma = sum(int(d) * p for d, p in zip(digitos[:tamanho], pesos))
        resto = soma % 11
        esperado = 0 if resto < 2 else 11 - resto
        if int(digitos[tamanho]) != esperado:
            raise CompanyLookupError(
                "Dígito verificador do CNPJ não confere — confirme o número "
                "antes de atribuí-lo a uma parte.")
    return digitos


def format_cnpj(digitos: str) -> str:
    return (f"{digitos[:2]}.{digitos[2:5]}.{digitos[5:8]}/"
            f"{digitos[8:12]}-{digitos[12:]}")


@dataclass
class Partner:
    """Sócio ou administrador, como consta na base pública."""

    nome: Optional[str]
    qualificacao: Optional[str]


@dataclass
class CompanyRecord:
    cnpj: str
    cnpj_formatado: str
    source_url: str
    retrieved_at: str
    raw_sha256: str
    fields: dict = field(default_factory=dict)
    partners: list[Partner] = field(default_factory=list)
    missing_fields: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "cnpj": self.cnpj,
            "cnpj_formatado": self.cnpj_formatado,
            "source_url": self.source_url,
            "retrieved_at": self.retrieved_at,
            "raw_sha256": self.raw_sha256,
            "fields": self.fields,
            "partners": [{"nome": p.nome, "qualificacao": p.qualificacao}
                         for p in self.partners],
            "missing_fields": self.missing_fields,
        }


class CompanyRegistryClient:
    def __init__(self, transport: Optional[httpx.BaseTransport] = None,
                 base_url: str = BRASILAPI_CNPJ) -> None:
        self.base_url = base_url.rstrip("/")
        self._client = httpx.Client(timeout=TIMEOUT_SECONDS,
                                    transport=transport)

    def close(self) -> None:
        self._client.close()

    def lookup(self, cnpj: str) -> CompanyRecord:
        digitos = normalize_cnpj(cnpj)
        url = f"{self.base_url}/{digitos}"
        try:
            resposta = self._client.get(url)
        except httpx.HTTPError as exc:
            raise CompanyLookupError(
                f"Não foi possível consultar a base pública: {exc}") from exc

        if resposta.status_code == 404:
            raise CompanyLookupError(
                f"CNPJ {format_cnpj(digitos)} não encontrado na base "
                "pública. Confirme o número antes de usá-lo na peça.")
        if resposta.status_code >= 400:
            raise CompanyLookupError(
                f"Base pública respondeu {resposta.status_code} para "
                f"{format_cnpj(digitos)}: {resposta.text[:200]}")

        bruto = resposta.text
        dados = json.loads(bruto)
        campos, ausentes = {}, []
        for nome in CAMPOS_DE_INTERESSE:
            valor = dados.get(nome)
            if valor in (None, "", []):
                campos[nome] = None
                ausentes.append(nome)
            else:
                campos[nome] = valor

        socios = [Partner(nome=s.get("nome_socio") or s.get("nome"),
                          qualificacao=s.get("qualificacao_socio"))
                  for s in (dados.get("qsa") or [])]

        return CompanyRecord(
            cnpj=digitos,
            cnpj_formatado=format_cnpj(digitos),
            source_url=url,
            retrieved_at=datetime.now(timezone.utc).isoformat(),
            raw_sha256=hashlib.sha256(bruto.encode("utf-8")).hexdigest(),
            fields=campos,
            partners=socios,
            missing_fields=ausentes,
        )
