# Fable + MANIS — Automação cloud de Manifestações à Oposição (INPI)

Piloto da automação jurídica assistiva da **Eixo Propriedade Intelectual**.
Escopo desta fase: **marcas — Manifestação à Oposição no INPI (módulo MANIS)**.

> Esta é uma automação **assistiva**. Toda peça é entregue com status
> `AGUARDANDO_VALIDACAO_HUMANA`. Somente Guilherme Stefanello valida, assina e
> protocola. O sistema **não** assina, **não** protocola e **não** pratica ato
> jurídico externo.

## Três ambientes — não confundir

| Ambiente | Papel | O que NÃO é |
|---|---|---|
| **Claude Code Web** | Desenvolvimento, testes e pull requests | Não é servidor de produção; a VM é efêmera |
| **Fable (Claude Web)** | Conversa, raciocínio jurídico e revisão | Não assina nem protocola |
| **Runtime cloud** | Serviço HTTPS persistente com Remote MCP e jobs determinísticos | Não faz raciocínio jurídico por API paga |

## Estado atual do piloto

- Módulo ativo: **MANIS**. OPUS, CUMP, NULLUS, Notfy e RÉX estão registrados
  como desativados e retornam `NOT_IMPLEMENTED`.
- APOL: modo **`APOL_ASSISTED_UPLOAD`** (Guilherme autentica-se diretamente no
  APOL e envia os materiais ao Drive dedicado). `APOL_CLOUD_BROWSER` está
  implementado apenas como interface **desativada** (`FEATURE_DISABLED`).
- Timbre: os cinco DOCX aprovados **não estão neste repositório** (somente
  hashes de referência). A extração do template canônico está
  `BLOCKED_MISSING_OR_INVALID_LETTERHEAD` — ver `docs/BLOCKERS_AND_GAPS.md`.
- Implantação: o código está pronto para desenvolvimento e testes com dados
  fictícios. Nada deve ser considerado implantado sem revisão do PR, merge e
  verificação do ambiente cloud — ver a matriz em
  `docs/STATUS_MATRIX.md`.

## Como desenvolver e testar (Claude Code Web ou local Linux)

```bash
pip install -r requirements.txt
python -m pytest tests/ -q                 # suíte completa (fixtures fictícias)
python scripts/run_e2e_demo.py             # demonstração ponta a ponta fictícia
```

A conversão DOCX→PDF usa LibreOffice headless (`soffice`), presente na VM do
Claude Code Web. Sem LibreOffice, os testes de PDF são pulados e o requisito
fica `BLOCKED_PDF_RUNTIME`.

Para subir o Remote MCP localmente (apenas teste):

```bash
FABLE_MCP_AUTH_TOKEN=$(python -c "import secrets;print(secrets.token_urlsafe(32))") \
  python apps/remote-mcp/server.py
```

## Estrutura

```
config/                  fonte canônica dos dados oficiais do escritório
docs/                    descoberta, arquitetura, segurança, bloqueios, status
FABLE_MANIS_CLOUD_V2/    pacote de entrada original (imutável, auditado)
inputs/                  materiais de entrada canônicos (cópia auditada do pacote)
modules/                 registry de módulos + especialista MANIS versionado
prompts/                 FABLE_SYSTEM_PROMPT.md e MANIS_SPECIALIST_PROMPT.md
templates/manis/         template canônico (bloqueado até os DOCX aprovados)
apps/remote-mcp/         entrypoint do servidor Remote MCP (HTTPS + auth)
apps/worker/             entrypoint do worker de jobs determinísticos
src/fable_eixo/          pacote Python (domínio, jobs, integrações, documentos…)
supabase/                migrations com RLS + seed fictício
scripts/                 utilitários (e2e demo, secret scan)
tests/                   unit, integration, e2e — somente dados fictícios
runtime/ outbox/         ignorados pelo Git (artefatos temporários)
```

## Segurança — regras inegociáveis

- Nenhuma credencial, cookie, token, CPF/CNPJ ou documento real de cliente no
  Git, em logs ou em artefatos de teste.
- `service_role` do Supabase só existe no backend cloud autenticado.
- CAPTCHA e 2FA nunca são contornados; intervenção humana obrigatória.
- Prazos exigem fonte, evento inicial, regra, data calculada e confirmação
  humana.
- Ver `docs/SECURITY_BOUNDARIES.md`.

## Documentação principal

| Documento | Conteúdo |
|---|---|
| `docs/IMPLEMENTATION_PLAN.md` | Plano por marcos e fatias verticais |
| `docs/ARCHITECTURE_DECISION.md` | Stack, justificativa e custo |
| `docs/CLOUD_RUNTIME_FEASIBILITY.md` | Opções de hospedagem gratuita e limites |
| `docs/SECURITY_BOUNDARIES.md` | Fronteiras de segurança e ameaças |
| `docs/BLOCKERS_AND_GAPS.md` | Bloqueios reais e o que depende de Guilherme |
| `docs/STATUS_MATRIX.md` | IMPLEMENTED / TESTED / DEPLOYED / BLOCKED |
| `docs/FINAL_REPORT.md` | Relatório final de execução e testes |
