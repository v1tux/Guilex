# Relatório de segurança — entrega do piloto

Data: 31/07/2026 · Branch: `claude/fable-manis-cloud-pilot-6ijx6a`

## Verificações executadas nesta entrega

| Verificação | Comando | Resultado |
|---|---|---|
| Varredura de segredos/dados reais em todos os arquivos versionáveis | `python scripts/secret_scan.py` | **PASS** (também roda como teste e no CI) |
| `.env` real inexistente; `.env.example` sem valores | teste `test_no_secrets_in_repo` | PASS |
| Histórico do Git sem documentos reais | inspeção (1 commit inicial, 17 arquivos texto, hashes conferidos) | PASS — ver `docs/REAL_FILES_MIGRATION_PLAN.md` |
| Requisição não autenticada ao MCP → 401 | teste `test_requisicao_nao_autenticada_rejeitada` | PASS |
| Token inválido → 401; comparação em tempo constante | testes + `hmac.compare_digest` | PASS |
| Rate limit | teste `test_rate_limiter` | PASS |
| SYSTEM_ADMIN não aprova juridicamente | teste `test_decisao_humana_negada_para_admin` | PASS |
| Assinatura automática rejeitada | teste `test_bloqueio_assinatura_automatica` (`SignatureProhibited`) | PASS |
| CAPTCHA/2FA nunca contornados | adaptador futuro bloqueia (`BLOCKED_CAPTCHA_OR_2FA` / `BLOCKED_APOL_INTERACTIVE_AUTH`) | PASS |
| Redação de logs (tokens, CPF/CNPJ, e-mails) | teste `test_redaction_de_segredos`; auditoria usa `redact()` | PASS |
| Evidência original imutável; derivados vinculados | testes de evidência | PASS |
| RLS no Supabase | migration `0001_init.sql` (RLS + FORCE em todas as tabelas; trigger LEGAL_OWNER) | escrito; **não aplicado** (projeto não existe — bloqueio 5) |

## Riscos aceitos/documentados

1. **Bearer token estático no piloto** (em vez de OAuth 2.0): mitigado por
   token forte, rotação, HTTPS, rate limit e auditoria; migração planejada —
   `docs/SECURITY_BOUNDARIES.md`.
2. **Uploads do modo assistido**: a automação não confirma a autenticidade
   interna do APOL; cada evidência carrega
   `authenticity_confirmed_by_automation: false`.
3. **Mock do Drive nos testes**: links `mockdrive://` claramente não reais;
   a experiência de link restrito real só será validada após a implantação
   (bloqueios 4–6).
4. **RLS não testado contra instância real** — as políticas estão em SQL
   versionado, mas o teste de isolamento em Postgres real depende da criação
   do projeto Supabase.

## Pendências de segurança antes de caso real

Ver `docs/BLOCKERS_AND_GAPS.md` (itens 3–8) e `docs/SETUP_CHECKLIST.md`.
