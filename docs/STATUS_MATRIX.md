# Matriz de status — IMPLEMENTED / TESTED / DEPLOYED / BLOCKED

Atualizada em 31/07/2026. **Código criado ≠ serviço em produção.**
Legenda: ✔ concluído · ✘ não · — não se aplica ainda. A coluna
VALIDATED_BY_GUILHERME registra o aceite humano exigido pela decisão
arquitetural.

| Requisito | IMPLEMENTED | TESTED | DEPLOYED | BLOCKED | VALIDATED_BY_GUILHERME |
|---|---|---|---|---|---|
| Inventário/descoberta (docs Marco 0) | ✔ | — | — | | ✘ |
| Schemas de domínio (14, estritos, exportados) | ✔ | ✔ | ✘ | | ✘ |
| Máquina de estados (§7) com auditoria | ✔ | ✔ | ✘ | | ✘ |
| Jobs retomáveis (checkpoint, idempotência, restart) | ✔ | ✔ | ✘ | | ✘ |
| Intake mínimo + NOT_IMPLEMENTED para outros módulos | ✔ | ✔ | ✘ | | ✘ |
| APOL_ASSISTED_UPLOAD (checklist, validação, classificação, retomada) | ✔ | ✔ | ✘ | | ✘ |
| APOL_CLOUD_BROWSER (interface desativada, FEATURE_DISABLED, bloqueio CAPTCHA/2FA) | ✔ | ✔ | — | BLOCKED_APOL_INTERACTIVE_AUTH (por design da fase 1) | ✘ |
| Fontes públicas (registro §10, conflito → BLOCKED_SOURCE_CONFLICT) | ✔ | ✔ | ✘ | | ✘ |
| Captura integral + recorte derivado + hashes | ✔ | ✔ | ✘ | | ✘ |
| Captura real de páginas (Playwright no runtime) | ✘ (interface + mock) | ✘ | ✘ | depende da implantação do runtime | ✘ |
| Dossiê (6 arquivos, vínculo FACT↔EVD, gate de essenciais) | ✔ | ✔ | ✘ | | ✘ |
| Matriz de teses + engine de requisitos probatórios | ✔ | ✔ | ✘ | | ✘ |
| Catálogo jurídico (4 VERIFICADAS, 11 em quarentena) | ✔ | ✔ | ✘ | revalidação temporal antes de peça real | ✘ |
| Prompts FABLE e MANIS | ✔ | — | ✘ (carregar no Projeto) | | ✘ |
| Draft payload estruturado (Fable → montador) | ✔ | ✔ | ✘ | | ✘ |
| DOCX editável (narrativa, tabelas, imagens, bloco profissional, espaço de assinatura) | ✔ | ✔ | ✘ | | ✘ |
| Timbre canônico da Eixo | ✘ | ✘ | ✘ | **BLOCKED_MISSING_OR_INVALID_LETTERHEAD** (5 DOCX ausentes) | ✘ |
| Dados oficiais do escritório | ✔ (config canônica) | ✔ (bloqueio testado) | — | PENDING_CONFIRMATION_BY_GUILHERME | ✘ |
| PDF via LibreOffice headless + inspeção | ✔ | ✔ (na VM, com libreoffice-writer) | ✘ | | ✘ |
| Validação determinística (§15.1) + gate BLOCKER/HIGH | ✔ | ✔ | ✘ | | ✘ |
| Validação cognitiva (§15.2) | ✔ (prompts/checklist do Fable) | ✘ (exige conector) | ✘ | | ✘ |
| Política de assinatura/aprovação (§16, versões preservadas) | ✔ | ✔ | ✘ | | ✘ |
| Supabase separado (migrations + RLS + seed fictício) | ✔ (SQL) | ✘ (sem instância) | ✔ aplicado pelo usuário em 31/07/2026 | | ✘ |
| Adaptador de persistência Supabase (`SupabaseCaseStore`) | ✔ | ✔ contra PostgREST emulado; **não** contra instância real | ◐ implantado, verificação pelo log de arranque | | ✘ |
| Drive dedicado — cliente real (conta de serviço ou OAuth de usuário) | ✔ | ✔ contra API do Drive emulada; **não** contra o Drive real | ✘ | aguarda credencial de Guilherme | ✘ |
| Remote MCP (15 ferramentas, anotações leitura/escrita) | ✔ | ✔ | ✘ | | ✘ |
| Autenticação do MCP (401, rate limit, redaction, anti-rebinding) | ✔ | ✔ | ✘ | OAuth 2.0 pendente (risco documentado) | ✘ |
| Implantação HTTPS + conector no Claude Web | ✘ | ✘ | ✘ | **BLOCKED_CLOUD_RUNTIME** (decisão de provedor) | ✘ |
| Links restritos reais no chat do Fable | ✘ (mock testado) | ✘ | ✘ | depende de 4–6 | ✘ |
| E2E fictício (mock_apol) RECEIVED→CLOSED | ✔ | ✔ (teste + demo executável) | — | | ✘ |
| Teste real do APOL_ASSISTED_UPLOAD com material autorizado | ✘ | ✘ | — | aguarda implantação + material de teste de Guilherme | ✘ |
| CI (lint/schemas/testes fictícios) | ✔ | ✘ (roda no primeiro PR) | — | | ✘ |
| Sem segredos/dados reais no Git | ✔ | ✔ (scan + testes) | — | | ✘ |
| Sem assinatura/protocolo automático | ✔ (hard stop) | ✔ | — | | ✘ |

## Resumo

- **Implementado e testado nesta entrega**: núcleo completo do fluxo com 70
  testes aprovados e demo e2e executável.
- **Nada está DEPLOYED**: a implantação exige as decisões/aprovações de
  Guilherme listadas em `docs/BLOCKERS_AND_GAPS.md` e o roteiro de
  `docs/DEPLOYMENT_GUIDE.md`.
- **Bloqueios estruturais honestos**: timbre (DOCX ausentes), dados oficiais
  não confirmados, Supabase/Drive/host não criados, OAuth pendente.
