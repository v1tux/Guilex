# Template canônico do MANIS

Estado atual: **`BLOCKED_MISSING_OR_INVALID_LETTERHEAD`** — ver
`letterhead_status.json`.

A fonte visual autorizada do timbre são os cinco DOCX aprovados (Aukai, BEM
VivaSaúde, Donatta Pizzaria, Olhar Digital — Classe 35, SellerHouse), que
**não** estão neste repositório (apenas hashes de referência). Até que o
template canônico seja extraído e validado visualmente por Guilherme:

- o builder (`src/fable_eixo/documents/docx_builder.py`) usa uma geometria
  técnica provisória (A4, margens 2,5 cm) e um cabeçalho/rodapé textual de
  rascunho com o aviso `RASCUNHO TÉCNICO — TIMBRE NÃO VALIDADO`;
- todo artefato sai com status `RASCUNHO_TECNICO`;
- a montagem de versão final é bloqueada pelo validador.

Regras permanentes: não existe fallback sem papel timbrado aprovado; é
proibido transformar a narrativa em imagem para simular fidelidade.

Fluxo de desbloqueio: ver `docs/APPROVED_DOCUMENTS_AUDIT.md` e
`scripts/audit_approved_docx.py`.
