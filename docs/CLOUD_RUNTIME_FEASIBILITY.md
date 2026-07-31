# Viabilidade do runtime cloud gratuito

Data da análise: 31/07/2026. **Nada foi contratado nem implantado.** Esta
análise lista candidatos e limites conhecidos até o corte de conhecimento do
executor (jan/2026), com instrução explícita de revalidação nas páginas de
preço/limites vigentes antes da decisão. Status geral:
`BLOCKED_CLOUD_RUNTIME` até decisão de Guilherme.

## Requisitos do runtime

1. HTTPS público com certificado (exigência do conector Remote MCP);
2. Processo Python ASGI persistente ou serverless com cold start aceitável;
3. Suporte a contêiner com **LibreOffice headless** (~400–700 MB) para
   DOCX→PDF;
4. Gerenciador de segredos;
5. Sem custo dentro das cotas; sem cartão obrigatório de preferência;
6. Saída de rede para INPI/fontes públicas e Google Drive/Supabase.

## Candidatos (revalidar limites vigentes antes de decidir)

| Provedor | Plano gratuito (conhecido até jan/2026) | Contêiner/LibreOffice | Riscos/observações |
|---|---|---|---|
| **Hugging Face Spaces (Docker)** | CPU básica gratuita, contêiner Docker arbitrário, HTTPS automático | ✔ Docker livre — LibreOffice instalável | espaço público por padrão — exigir Space privado + secrets; hibernação após inatividade (cold start); revalidar política de privacidade para dados jurídicos |
| **Render (Free Web Service)** | 750h/mês, HTTPS, Docker | ✔ | hiberna após 15 min (cold start ~1 min); disco efêmero (ok — estado no Supabase/Drive); revalidar limites atuais |
| **Fly.io** | allowance gratuito historicamente reduzido/alterado | ✔ | exige cartão; política de gratuidade instável — revalidar antes |
| **Railway** | crédito mensal limitado (trial) | ✔ | efetivamente pago após crédito; provável não-zero |
| **Oracle Cloud Always Free (VM ARM)** | 4 OCPU/24 GB ARM historicamente gratuitos | ✔ VM completa | exige cartão e gestão de SO/TLS própria (reverse proxy); maior superfície de manutenção |
| **Google Cloud Run** | 2 M requisições/mês, generoso free tier | ✔ contêiner | exige cartão e projeto GCP; cold start; boa opção se a conta Google já existir |
| **Supabase Edge Functions** | incluído no Free | ✘ Deno, sem LibreOffice | serviria só para ferramentas leves; PDF ficaria `BLOCKED_PDF_RUNTIME` |
| **GitHub Actions** | — | — | **descartado por política**: não é runtime de produção e não pode processar casos reais |

## Recomendação (menor alternativa real, decisão de Guilherme)

1ª opção: **Hugging Face Space privado (Docker)** ou **Render Free** —
ambos rodam o contêiner único `apps/remote-mcp` + LibreOffice sem cartão,
com HTTPS automático. O cold start é aceitável porque as ferramentas longas
retornam `job_id` imediatamente e o estado vive no Supabase.
2ª opção: **Google Cloud Run**, se Guilherme aceitar cadastrar cartão (free
tier folgado, melhor SLA).

Se nenhuma opção for aprovada, o requisito permanece `BLOCKED_CLOUD_RUNTIME`
com o piloto testável localmente/no Claude Code Web via fixtures — sem
degradação silenciosa de segurança.

## Checklist de revalidação antes da implantação

- [ ] Página de preços/limites vigente do provedor escolhido (data + URL
  registradas neste arquivo);
- [ ] Política de dados do provedor compatível com sigilo profissional;
- [ ] Secrets manager configurado (FABLE_MCP_AUTH_TOKEN, chaves Supabase,
  credencial Drive);
- [ ] HTTPS válido; teste de conector no Claude Web (Settings > Connectors);
- [ ] Teste de cold start + retomada de job pelo Supabase;
- [ ] Aceite formal de custo/cotas por Guilherme.
