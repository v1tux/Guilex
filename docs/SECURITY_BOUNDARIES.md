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

- **Remote MCP — OAuth 2.1 (implementado)**: o conector do Claude Web exige
  descoberta de metadados, registro dinâmico de cliente (RFC 7591) e
  authorization code com PKCE. O provedor está em
  `src/fable_eixo/security/oauth.py`; o SDK do MCP expõe os endpoints e
  valida o PKCE.
  - **Consentimento humano**: a tela `/consent` exige o token do serviço
    (que só Guilherme possui) antes de emitir qualquer código. O token não
    é gravado no navegador nem enviado ao Claude.
  - **Códigos de uso único** com validade de 5 min; access token de 1 h;
    refresh token rotacionado a cada uso (o antigo é invalidado).
  - **Estado persistido** no Supabase: a hibernação do provedor cloud não
    quebra o conector já autorizado.
- **Token estático**: continua válido para scripts e testes do próprio
  operador, com comparação em tempo constante (`hmac.compare_digest`).
  Risco residual aceito no piloto: quem obtiver esse token consegue tanto
  chamar as ferramentas quanto aprovar o consentimento OAuth — por isso ele
  deve ser tratado como senha e rotacionado ao fim do piloto.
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
