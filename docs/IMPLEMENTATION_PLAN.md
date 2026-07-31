# Plano de implementação — Fable + MANIS Cloud (piloto)

Data: 31/07/2026 · Branch: `claude/fable-manis-cloud-pilot-6ijx6a`
Estratégia: fatias verticais (Marcos 0–6), executando tudo que não estiver
bloqueado e registrando bloqueios reais em `docs/BLOCKERS_AND_GAPS.md`.

## Marco 0 — Descoberta e segurança ✔ nesta entrega

Inventário com hashes conferidos; mapa de conhecimento do MANIS; auditoria de
modelos (bloqueada — DOCX ausentes, registrado); perfil de estilo parcial;
catálogo jurídico; `.gitignore` reforçado; `.env.example` sem valores;
decisão de arquitetura; viabilidade cloud; fronteiras de segurança.

## Marco 1 — Núcleo cloud ✔ nesta entrega

- Schemas versionados (pydantic v2, `extra="forbid"`): case_intake,
  case_record, party, mark_record, procedural_event, source_record,
  evidence_item, comparison_record, draft_payload, validation_finding,
  artifact_record, human_approval, audit_event, correction_record.
- Máquina de estados da seção 7 com transições auditadas e retomada.
- Store retomável: contrato único, implementação SQLite (dev/teste) e
  migrations Postgres/Supabase equivalentes.
- Fixtures fictícias claramente rotuladas.

## Marco 2 — APOL assistido por upload ✔ nesta entrega (lógica)

- `ApolAssistedUploadAdapter`: checklist por caso, validação de integridade/
  MIME/tamanho/legibilidade, classificação de origem (APOL_USER_EXPORT,
  APOL_SCREENSHOT, INPI_PUBLIC_SOURCE, USER_DECLARATION), retomada sem
  duplicar arquivos (hash-based), registro de não confirmação de
  autenticidade interna do APOL.
- `ApolCloudBrowserAdapter`: contrato + Page Objects + mocks, `enabled:
  false`, retorna `FEATURE_DISABLED`; CAPTCHA/2FA → `BLOCKED_CAPTCHA_OR_2FA`.
- Criação de pasta de intake: interface Drive com mock local (credencial
  real pendente — item 6 dos bloqueios).

## Marco 3 — Investigação e evidências ✔ nesta entrega (lógica)

- Registro de fontes com todos os campos da seção 10; conflito entre fontes
  → `BLOCKED_SOURCE_CONFLICT` preservando as duas origens.
- Evidência integral imutável + recorte derivado com `derived_from`,
  hashes próprios e proibição de sobrescrita.
- Dossiê: case_facts.json, sources.jsonl, evidence_index.json,
  comparison_matrix.json, open_questions.json, EVIDENCE_REPORT.md.
- Matriz de comparação com os fatores da seção 10.

## Marco 4 — Fable e MANIS ✔ nesta entrega

- `prompts/FABLE_SYSTEM_PROMPT.md` e `prompts/MANIS_SPECIALIST_PROMPT.md`
  (base: PROMPT_MANIS_REVISADO.md, travas preservadas).
- `modules/registry.yaml` (MANIS ativo; demais NOT_IMPLEMENTED).
- `modules/manis/rules/argument_matrix.yaml` + engine de verificação
  tese→requisitos→evidências.
- Draft payload estruturado (JSON) do Fable para o montador.

## Marco 5 — Documentos ✔ nesta entrega (como rascunho técnico)

- Builder DOCX editável (python-docx) a partir do draft payload; bloco
  profissional exclusivamente de `config/dados_oficiais_escritorio.json`;
  espaço de assinatura humana; zero placeholders na entrega.
- Timbre: `letterhead_status.json` = BLOCKED → toda saída é rascunho técnico
  com aviso; versão final bloqueada até validação do timbre canônico.
- PDF via LibreOffice headless + inspeção (integridade, páginas, vazias).
- Validação determinística (seção 15.1) + relatório de validação.

## Marco 6 — Persistência, implantação e entrega ◐ código pronto; implantação bloqueada

- `supabase/migrations/0001_init.sql` (tabelas + RLS LEGAL_OWNER/
  SYSTEM_ADMIN) + `seed_fictional.sql`.
- Adapter Drive (interface + mock local); estrutura FABLE_EIXO/.
- Servidor Remote MCP: 15 ferramentas, bearer auth, rate limit, auditoria,
  redaction, anotações read/write. Implantação HTTPS: `BLOCKED_CLOUD_RUNTIME`
  até decisão de provedor (ver CLOUD_RUNTIME_FEASIBILITY.md).
- E2E fictício `mock_apol` percorrendo RECEIVED→…→CLOSED.

## Fora desta entrega (dependem de Guilherme)

Implantação do runtime; criação do Supabase e do Drive reais; conector no
Claude Web; confirmação de dados oficiais; DOCX aprovados/timbre; primeira
peça real supervisionada.
