# Decisão de arquitetura — stack do piloto

Data: 31/07/2026 · Status: decidido para o piloto; implantação pendente de
aprovação (ver `docs/CLOUD_RUNTIME_FEASIBILITY.md`).

## Visão geral

```
Guilherme ── Claude Web (Projeto Fable) ── Remote MCP/HTTPS ── Runtime cloud
                                                        │            │
                                                   Supabase Free   Google Drive
                                                   (estado/RLS)    (binários)
```

- **Fable (Claude Pro)**: camada cognitiva. Interpreta, orquestra, redige e
  revisa. Nenhuma API de modelo paga no runtime.
- **Runtime cloud (Python)**: camada determinística. Ferramentas MCP, jobs
  retomáveis, evidências, documentos, validação mecânica.
- **Supabase (projeto novo, separado do Axis)**: fonte de verdade de estado —
  casos, jobs, transições, evidências (metadados), findings, aprovações,
  auditoria. RLS com `LEGAL_OWNER`/`SYSTEM_ADMIN`.
- **Drive dedicado**: binários (uploads do APOL, capturas, DOCX/PDF), em
  estrutura `FABLE_EIXO/` com links restritos.
- **Claude Code Web**: apenas desenvolvimento/testes/PRs. A VM é efêmera e
  não guarda estado de produção.

## Stack escolhida e justificativa

| Escolha | Alternativa considerada | Motivo |
|---|---|---|
| **Python 3.11** | Node.js | python-docx é a biblioteca open source mais madura para DOCX editável; pydantic dá validação estrita; o SDK MCP oficial em Python (v2) traz transporte streamable HTTP + verificação de token; uma única linguagem para worker e MCP reduz manutenção. |
| **SDK `mcp` (Python, MIT)** | implementação própria de JSON-RPC | conformidade com a especificação vigente do MCP sem código de protocolo próprio; suporta `token_verifier` e app ASGI (`streamable_http_app`) publicável em qualquer host gratuito com HTTPS. |
| **python-docx** | docxtpl, LibreOffice UNO | narrativa 100% editável, tabelas e imagens nativas; sem templating de strings que deixe placeholders. |
| **LibreOffice headless** | Google Docs export; renderizadores pagos | fidelidade DOCX→PDF razoável, gratuito, disponível em contêiner; ordem de preferência da seção 14 do Prompt Mestre. Fallback: exportação via Drive/Docs somente se fidelidade comprovada; senão `BLOCKED_PDF_RUNTIME`. |
| **pypdf** | poppler-utils | inspeção de integridade/páginas do PDF sem dependência de sistema. |
| **SQLite (dev/teste) + Supabase Postgres (produção)** com o mesmo contrato de store | só Supabase | testes ficam herméticos e gratuitos; o contrato `CaseStore` garante portabilidade; migrations SQL versionadas em `supabase/migrations/`. |
| **Bearer token temporário no MCP (piloto)** | OAuth 2.0 completo | OAuth é o alvo; o SDK suporta `token_verifier`, e o piloto usa token forte de curta duração com risco documentado (`docs/SECURITY_BOUNDARIES.md`) até o fluxo OAuth do conector ser configurado. |
| **Playwright (fase futura)** | Selenium | reservado para capturas reais de páginas públicas no runtime; no piloto as capturas de teste são mocks fictícios claramente rotulados. |

## Princípios aplicados

1. **Stateless**: nenhum job depende da VM; checkpoints/estados no store
   (Supabase em produção), binários no Drive.
2. **Menor privilégio**: `service_role` só no backend; Drive com escopo
   `drive.file` restrito à pasta dedicada; ferramentas MCP anotadas como
   leitura/escrita.
3. **Custo zero**: todas as dependências são open source; serviços nos planos
   já contratados ou Free (auditoria em `docs/DEPENDENCY_AUDIT.md` e limites
   em `docs/CLOUD_COST_AND_LIMITS.md`).
4. **Código ≠ implantação**: cada requisito rastreado em
   `docs/STATUS_MATRIX.md` com IMPLEMENTED/TESTED/DEPLOYED/BLOCKED.
