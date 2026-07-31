# Decisões de licença e uso de terceiros

Este repositório é **privado** e de uso interno da Eixo Propriedade
Intelectual. Não há licença de código aberto concedida a terceiros.

## Dependências de terceiros (todas gratuitas e open source)

| Dependência | Licença | Uso | Custo |
|---|---|---|---|
| Python 3.11 | PSF | linguagem do runtime | zero |
| pydantic | MIT | validação estrita de schemas | zero |
| python-docx | MIT | geração de DOCX editável | zero |
| PyYAML | MIT | registry de módulos e matriz de teses | zero |
| jsonschema | MIT | validação dos schemas exportados | zero |
| Pillow | HPND/PIL | inspeção de imagens; mocks fictícios | zero |
| mcp (SDK Python) | MIT | Remote MCP Server streamable HTTP | zero |
| pypdf | BSD-3 | inspeção de integridade/páginas de PDF | zero |
| pytest | MIT | testes | zero |
| httpx | BSD-3 | testes do servidor MCP | zero |
| LibreOffice (headless) | MPL-2.0 | conversão DOCX→PDF no runtime/contêiner | zero |
| Playwright (fase futura) | Apache-2.0 | captura de páginas públicas no runtime cloud | zero |

Auditoria detalhada (cotas, política de dados, necessidade real):
`docs/DEPENDENCY_AUDIT.md`.

## Serviços

| Serviço | Plano | Observação |
|---|---|---|
| GitHub privado | existente | código, schemas, prompts saneados |
| Supabase (projeto novo, separado do Axis) | Free | estado, jobs, RLS, auditoria |
| Google Drive dedicado | existente | binários, evidências e artefatos |
| Claude Pro / Claude Code Web | existente | Fable + desenvolvimento |

Nenhum serviço pago novo foi contratado. Qualquer necessidade que não caiba
em plano gratuito é marcada `BLOCKED_CLOUD_RUNTIME` em
`docs/CLOUD_RUNTIME_FEASIBILITY.md` e levada a Guilherme para decisão.
