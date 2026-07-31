# Assistente de configuração segura (itens da §24)

Regra absoluta: **nenhum segredo é colado no chat nem gravado em
documentação/Git.** Valores reais vivem apenas no gerenciador de segredos do
provedor cloud e nos secrets do Supabase.

## Checklist de configuração

| # | Item | Onde configurar | Status |
|---|---|---|---|
| 1 | Modo APOL fase 1 = `APOL_ASSISTED_UPLOAD` (sem credenciais armazenadas) | `APOL_MODE` no ambiente do runtime | padrão já aplicado no código |
| 2 | URL e chave anônima do novo Supabase (separado do Axis) | `SUPABASE_URL`, `SUPABASE_ANON_KEY` nos secrets do provedor | pendente (criar projeto) |
| 3 | `service_role` do Supabase | SOMENTE secrets do backend (`SUPABASE_SERVICE_ROLE_KEY`); nunca no navegador/Fable/Git | pendente |
| 4 | E-mail de Guilherme (LEGAL_OWNER) | `LEGAL_OWNER_EMAIL` + linha em `app_users` | pendente |
| 5 | Credencial OAuth/conta de serviço do Drive dedicado, escopo mínimo `drive.file` | gerenciador de segredos do provedor (`GOOGLE_DRIVE_CREDENTIALS_REF`) | pendente |
| 6 | ID da pasta raiz `FABLE_EIXO/` no Drive | `GOOGLE_DRIVE_ROOT_FOLDER_ID` | pendente |
| 7 | Provedor cloud gratuito + limites comprovados | decisão registrada em `docs/CLOUD_RUNTIME_FEASIBILITY.md` | pendente (recomendação feita) |
| 8 | URL HTTPS do Remote MCP + `FABLE_MCP_AUTH_TOKEN` (≥32 bytes) + `FABLE_MCP_ALLOWED_HOSTS` | secrets do provedor | pendente |
| 9 | Conector personalizado no Claude Web (Settings > Connectors, URL `https://<dominio>/mcp`) | Claude Web | pendente |
| 10 | Confirmação dos dados profissionais (`config/dados_oficiais_escritorio.json` → `CONFIRMED_BY_GUILHERME`) | PR revisado por Guilherme | pendente |
| 11 | Timbre canônico validado (5 DOCX no Drive → auditoria → aprovação) | `templates/manis/letterhead_status.json` | pendente |

## O que o assistente NUNCA pede

- usuário, senha, cookie, token ou código 2FA do APOL (em nenhum canal);
- segredos colados no chat do Fable ou em issues/PRs;
- upload de documentos reais para o GitHub.

Se o navegador cloud for aprovado no futuro e surgir CAPTCHA/2FA, o fluxo
pausa em `BLOCKED_APOL_INTERACTIVE_AUTH` e usa somente o canal seguro de
intervenção humana aprovado.
