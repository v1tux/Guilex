# Auditoria dos documentos aprovados — BLOQUEADA

Status: `BLOCKED_MISSING_APPROVED_DOCX`
Data: 31/07/2026

## Situação

Os cinco DOCX aprovados (Aukai, BEM VivaSaúde, Donatta Pizzaria, Olhar
Digital — Classe 35, SellerHouse) **não estão presentes** neste repositório
nem no histórico do Git. O pacote cloud, por decisão de segurança correta,
não os duplicou; existem apenas os hashes SHA-256 de referência em
`inputs/approved_documents/README_MODELOS_REAIS.md`.

## O que fica bloqueado por consequência

| Item | Status |
|---|---|
| Auditoria de estrutura e padrões recorrentes dos 5 modelos | BLOQUEADO |
| Extração do timbre/cabeçalho/rodapé canônicos | `BLOCKED_MISSING_OR_INVALID_LETTERHEAD` |
| Perfil tipográfico medido (fontes, margens, espaçamentos reais) | BLOQUEADO — `docs/STYLE_PROFILE_GUILHERME.md` contém apenas o perfil textual derivado do prompt MANIS |
| Comparação visual template × modelos | BLOQUEADO |
| Entrega de peça como versão final | BLOQUEADO (rascunho técnico permitido) |

## O que já está preparado para quando os modelos chegarem

1. `scripts/audit_approved_docx.py` — dado um diretório com os 5 DOCX
   (localmente ou na pasta restrita do Drive, **nunca commitados**), confere
   os hashes contra os de referência, extrai estilos, seções, margens,
   cabeçalho/rodapé e gera um relatório redigido (sem fatos de clientes).
2. `templates/manis/letterhead_status.json` — registro do estado do timbre;
   o builder de documentos lê esse arquivo e bloqueia versão final enquanto
   `status != VALIDATED`.

## Como desbloquear (ação de Guilherme)

1. Colocar os cinco DOCX na pasta restrita do Drive
   (`FABLE_EIXO/00_REFERENCIAS_E_MODELOS/`), nunca no Git;
2. Executar a auditoria com o script acima em ambiente autorizado;
3. Validar visualmente o template canônico gerado;
4. Registrar a aprovação em `templates/manis/letterhead_status.json`.
