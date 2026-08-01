# Auditoria de dependências

Data: 31/07/2026. Critérios: licença, gratuidade, cotas, política de dados e
necessidade real. Nenhuma dependência paga foi adicionada.

| Dependência | Versão | Licença | Gratuita | Necessidade real | Dados enviados a terceiros |
|---|---|---|---|---|---|
| pydantic | ≥2.5 | MIT | sim | validação estrita dos 14 schemas de domínio | nenhum |
| python-docx | ≥1.1 | MIT | sim | DOCX editável (requisito 14) | nenhum |
| PyYAML | ≥6.0 | MIT | sim | registry de módulos + matriz de teses legível por humanos | nenhum |
| jsonschema | ≥4.19 | MIT | sim | validação dos schemas exportados em `modules/manis/schemas/` | nenhum |
| Pillow | ≥10.0 | HPND/PIL | sim | verificação de deformação de imagem; geração de mocks fictícios de captura | nenhum |
| mcp (SDK Python) | ≥2.0 | MIT | sim | Remote MCP streamable HTTP + token verifier (requisito 18) | nenhum (o servidor é nosso) |
| pypdf | ≥4.0 | BSD-3 | sim | integridade e contagem de páginas do PDF (requisito 15.1) | nenhum |
| pytest | ≥8.0 | MIT | sim | suíte de testes obrigatória (requisito 20) | nenhum |
| httpx | ≥0.27 | BSD-3 | sim | cliente HTTP do Supabase e do Google Drive; testes | apenas aos serviços configurados pelo próprio usuário |
| PyJWT | ≥2.8 | MIT | sim | assina o JWT da conta de serviço Google (fluxo jwt-bearer) | nenhum (assinatura local) |
| cryptography | ≥42 | Apache-2.0/BSD | sim | backend RS256 do PyJWT | nenhum |
| LibreOffice headless | sistema | MPL-2.0 | sim | conversão DOCX→PDF (1ª opção da seção 14) | nenhum (processo local) |
| Playwright | fase futura | Apache-2.0 | sim | capturas reais de páginas públicas no runtime cloud | acessa apenas fontes públicas autorizadas |

## Explicitamente NÃO adicionados (exigiriam autorização)

Anthropic API · OpenAI API · OCR pago (o piloto usa OCR apenas se necessário;
candidato gratuito: tesseract-ocr, Apache-2.0 — **ainda não adicionado**
porque nenhum fluxo do piloto exigiu OCR real) · pesquisa paga · assinatura
digital paga · Resend/e-mail · renderização paga.

## Serviços

| Serviço | Plano | Cota relevante | Política |
|---|---|---|---|
| Supabase (novo projeto) | Free | ver `docs/CLOUD_COST_AND_LIMITS.md` | dados de estado; binários ficam fora (Drive) para preservar cota |
| Google Drive dedicado | conta existente | 15 GB típicos | escopo mínimo `drive.file`, pasta dedicada |
| GitHub privado | existente | Actions: apenas lint/testes fictícios | sem segredos de APOL/documentos reais |
| Hospedagem do runtime | **pendente de decisão** | ver CLOUD_RUNTIME_FEASIBILITY.md | nada contratado |
