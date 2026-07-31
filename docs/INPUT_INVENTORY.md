# Inventário de materiais de entrada

Data: 31/07/2026 · Executor: Claude Code Web (branch `claude/fable-manis-cloud-pilot-6ijx6a`)
Método: `sha256sum` sobre todos os arquivos de `FABLE_MANIS_CLOUD_V2/`, conferidos
contra `FABLE_MANIS_CLOUD_V2/SHA256SUMS.txt`.

## Resultado da conferência de integridade

**Todos os 17 arquivos presentes têm hash SHA-256 idêntico ao declarado em
`SHA256SUMS.txt`.** Nenhuma duplicidade entre arquivos (todos os hashes são
distintos).

### Divergência encontrada

| Item | Situação |
|---|---|
| `.gitignore` do pacote | Listado no `manifest.json` (18 arquivos) e no `SHA256SUMS.txt` (hash `1c6198…`), porém **ausente** no repositório — provavelmente perdido no upload via interface web do GitHub (dotfiles não são enviados). **Ação tomada:** criado um `.gitignore` novo e mais completo na raiz do repositório. Registrado aqui; nenhuma decisão silenciosa. |

## Inventário

| Arquivo | Tipo | Bytes | SHA-256 (8 primeiros) | Finalidade |
|---|---|---|---|---|
| `FABLE_MANIS_CLOUD_V2/00_LEIA-ME_PRIMEIRO.md` | doc operacional | 3.103 | `d344613d` | instruções de lançamento do pacote |
| `FABLE_MANIS_CLOUD_V2/01_PROMPT_MESTRE_FABLE_MANIS_CLOUD.md` | prompt mestre | 48.150 | `d77041fd` | especificação integral do piloto |
| `FABLE_MANIS_CLOUD_V2/02_RELATORIO_DE_VALIDACAO_DO_PACOTE.md` | relatório | 2.285 | `86236c82` | validação do pacote de origem |
| `FABLE_MANIS_CLOUD_V2/03_DECISAO_ARQUITETURAL_CLOUD.md` | decisão | 2.606 | `a70db520` | arquitetura cloud obrigatória |
| `FABLE_MANIS_CLOUD_V2/04_CHECKLIST_LANCAMENTO_CLAUDE_CODE_WEB.md` | checklist | 2.282 | `92449c9d` | gates de lançamento e merge |
| `FABLE_MANIS_CLOUD_V2/PACOTE_STATUS.json` | status | 821 | `01791e23` | estado e bloqueadores do pacote |
| `FABLE_MANIS_CLOUD_V2/REFERENCIAS_TECNICAS_CLOUD.md` | referências | 1.907 | `b4c7c523` | capacidades Claude Web/Remote MCP conferidas em 31/07/2026 |
| `FABLE_MANIS_CLOUD_V2/SHA256SUMS.txt` | integridade | 1.805 | `4ee89294` | hashes de referência do pacote |
| `FABLE_MANIS_CLOUD_V2/manifest.json` | manifesto | 1.601 | `a5eb5873` | lista de arquivos do pacote |
| `inputs/manis_project/PROMPT_MANIS_REVISADO.md` | conhecimento MANIS | 25.696 | `04ee66ec` | prompt operacional do especialista (v2.0, com travas) |
| `inputs/manis_project/CONTEXTO_E_CORRECOES_MANIS.md` | conhecimento MANIS | 3.326 | `01e278f2` | 9 correções que prevalecem sobre material histórico |
| `inputs/manis_project/MEMORIA_OPERACIONAL_MANIS.md` | conhecimento MANIS | 2.427 | `85d71eb0` | identidade, escopo, gatilhos de bloqueio |
| `inputs/approved_documents/README_MODELOS_REAIS.md` | aviso + hashes | 1.079 | `1ff110fd` | hashes de referência dos 5 DOCX reais (não presentes) |
| `inputs/legal_references/FONTES_OFICIAIS_VALIDADAS.md` | catálogo jurídico | 2.380 | `27f4105f` | 4 fontes oficiais conferidas em 31/07/2026 |
| `inputs/legal_references/CITACOES_PENDENTES_DE_VALIDACAO.md` | quarentena jurídica | 1.645 | `3d1fc0c6` | doutrina/jurisprudência bloqueadas |
| `inputs/visual_assets/dados_oficiais_escritorio.json` | config candidata | 1.070 | `14fc6eb7` | dados profissionais **pendentes de confirmação** |
| `inputs/visual_assets/README_TIMBRE.md` | aviso | 683 | `2f655638` | fonte visual do timbre = 5 DOCX (ausentes) |

`inputs/` na raiz é cópia auditada byte a byte de `FABLE_MANIS_CLOUD_V2/inputs/`
(mesmos hashes). `config/dados_oficiais_escritorio.json` foi criada a partir do
arquivo homônimo de entrada, preservando `validation_status:
PENDING_CONFIRMATION_BY_GUILHERME`.

## Documentos reais de clientes

**Nenhum DOCX/PDF real de cliente está presente no repositório nem no
histórico do Git** (histórico contém um único commit `03dc6af "Add files via
upload"`, verificado). Os cinco modelos aprovados (Aukai, BEM VivaSaúde,
Donatta Pizzaria, Olhar Digital — Classe 35, SellerHouse) existem apenas como
hashes de referência em `inputs/approved_documents/README_MODELOS_REAIS.md`.

Consequências:

1. `docs/APPROVED_DOCUMENTS_AUDIT.md` fica **bloqueado** (sem objeto a auditar);
2. o template canônico do timbre fica `BLOCKED_MISSING_OR_INVALID_LETTERHEAD`;
3. não há necessidade de limpeza de histórico do Git — ver
   `docs/REAL_FILES_MIGRATION_PLAN.md`.

## Varredura nominal

Varredura por nomes de operadores legados nos materiais de entrada: o único
responsável humano citado nos materiais operacionais é **Guilherme
Stefanello**, conforme exigido. Nenhum nome legado encontrado.
