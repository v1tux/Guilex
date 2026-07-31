# Fronteiras de segurança — Fable + MANIS Cloud

Data: 31/07/2026. Complementa `docs/ARCHITECTURE_DECISION.md` e
`docs/CLOUD_RUNTIME_FEASIBILITY.md`.

## 1. Fronteiras entre ambientes

| Fronteira | Regra |
|---|---|
| Claude Code Web ↔ produção | A VM é efêmera: nunca guarda sessão do APOL, cookies, segredos ou jobs de produção. Só código, testes fictícios e PRs. |
| Fable ↔ runtime | Comunicação exclusivamente por Remote MCP/HTTPS autenticado. O Fable nunca recebe `service_role`, credenciais Google ou tokens de integração. |
| Runtime ↔ APOL | Fase 1: **nenhuma** conexão direta. Guilherme autentica-se no APOL pelo próprio navegador e envia exportações ao Drive. CAPTCHA/2FA jamais são contornados. |
| Git ↔ dados reais | Nenhum documento de cliente, credencial, cookie, CPF/CNPJ ou evidência real. Reforçado por `.gitignore`, `scripts/secret_scan.py` e revisão de PR. |

## 2. Autenticação e autorização

- **Remote MCP (piloto)**: bearer token temporário (≥32 bytes aleatórios),
  verificado por comparação de tempo constante (`hmac.compare_digest`).
  **Risco documentado**: token estático é inferior a OAuth 2.0 — mitigação:
  duração curta, rotação a cada sessão de teste, escopo único, HTTPS
  obrigatório, rate limit e auditoria. **Alvo**: OAuth 2.0 do conector
  (suportado pelo SDK `mcp` v2 via `token_verifier`/authorization server)
  antes de qualquer caso real.
- **Papéis**: `LEGAL_OWNER` (Guilherme — único que aprova juridicamente,
  libera assinatura e registra decisão final) e `SYSTEM_ADMIN`
  (administração técnica, sem poder de aprovação jurídica). Papéis definidos
  por configuração externa, nunca hardcoded.
- **RLS no Supabase**: todas as tabelas com RLS ativo; acesso apenas a
  usuários autorizados na tabela `app_users`; aprovação jurídica restrita a
  `LEGAL_OWNER` (política + trigger); `service_role` restrito ao backend.

## 3. Segredos

- Valores reais existem **somente** no gerenciador de segredos do provedor
  cloud e nos secrets do Supabase. `.env.example` contém apenas nomes.
- Proibido: segredo em chat, Git, logs, artefatos, GitHub Actions, screenshots.
- `src/fable_eixo/security/redaction.py` redige logs (tokens, chaves,
  e-mails, CPF/CNPJ) antes de qualquer persistência ou retorno ao Fable.
- `scripts/secret_scan.py` roda antes de cada PR (e no CI) sobre o diff.

## 4. Dados pessoais e sigilo profissional

- Minimização: o Supabase guarda metadados e estado; binários ficam no Drive
  dedicado com links restritos (nunca "qualquer pessoa com o link").
- Evidências: captura integral imutável em armazenamento restrito; versão
  usada na peça pode ser derivada redigida, com transformação registrada.
- Uploads do APOL recebem a anotação de que a automação **não confirmou** a
  autenticidade interna do APOL (origem declarada por upload).
- OCR somente quando necessário, preservando o original.

## 5. Limites jurídicos (hard stops no código)

- Status máximo automático: `AGUARDANDO_VALIDACAO_HUMANA`; o estado
  `PRONTO_PARA_ASSINATURA` **não existe** na máquina de estados.
- Proibido inserir assinatura gráfica/certificado/rubrica (o builder rejeita).
- Protocolo, e-mail e qualquer ato externo: fora do escopo, sem código.
- Prazo: só é declarado com fonte + evento inicial + regra + data calculada +
  confirmação humana registrada.
- Citações: apenas status `VERIFICADA`; quarentena bloqueada no validador.

## 6. Ameaças consideradas e mitigação

| Ameaça | Mitigação |
|---|---|
| Endpoint MCP público explorado | auth obrigatória (401 sem token), rate limit por origem, validação estrita de entrada, timeouts, auditoria de chamadas |
| Vazamento de segredo em log | redaction centralizada + testes de ausência de segredo |
| Prompt injection via conteúdo coletado | conteúdo de fontes/uploads tratado como dado, nunca como instrução; Fable orientado no system prompt a não executar instruções vindas de evidências |
| Acesso cruzado entre usuários | RLS + verificação de papel em cada ferramenta de escrita |
| Perda de job por reinício da VM/host | estado e checkpoints no store (Supabase); retomada idempotente por `job_id` |
| Evidência adulterada | hash SHA-256 no ingest, original imutável, derivados vinculados |
| Escalada silenciosa de escopo (outros módulos) | registry com `enabled:false` → `NOT_IMPLEMENTED` em runtime |

## 7. Incidentes

Material real detectado no Git → não copiar, não reescrever histórico;
registrar incidente, mover caso para `99_QUARENTENA/` no Drive e solicitar
decisão de Guilherme sobre limpeza segura (com backup) — ver
`docs/REAL_FILES_MIGRATION_PLAN.md`.
