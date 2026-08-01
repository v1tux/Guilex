# Guia de implantação e primeira peça piloto

Instrução exata para tirar o piloto do repositório e chegar à primeira peça
real pelo Fable. Pré-requisito: PR revisado e mergeado.

## Etapa A — Supabase (≈15 min)

1. Criar projeto novo no Supabase (plano Free), **separado do Axis**;
2. SQL Editor → executar `supabase/migrations/0001_init.sql`;
3. SQL Editor → executar `supabase/migrations/0002_generic_records.sql`
   (tabela dos registros auxiliares: checklist do APOL, draft payload e
   conflitos de fonte). Sem ela o runtime avisa no log quais tabelas
   faltam;
4. (Opcional para teste) executar `supabase/seed_fictional.sql`;
5. Inserir o usuário real: `insert into app_users (email, role) values
   ('<e-mail de Guilherme>', 'LEGAL_OWNER');` — precisa ser exatamente o
   mesmo valor de `LEGAL_OWNER_EMAIL` no runtime;
6. Guardar `SUPABASE_URL` (formato `https://<ref>.supabase.co`, não a URL
   do painel) e `SUPABASE_SERVICE_ROLE_KEY` direto no gerenciador de
   segredos do provedor do runtime (etapa C) — nunca em arquivo;
7. Após o deploy, confirmar no log do provedor a linha
   `[fable] Supabase conectado e schema conferido`. Se aparecer aviso de
   tabelas ausentes ou erro de conexão, revise os passos 2, 3 e 6.

## Etapa B — Google Drive dedicado (≈20 min)

O runtime cria sozinho a árvore de subpastas de cada caso; basta a pasta
raiz existir.

### Modo 1 — conta de serviço (preferido)

A conta de serviço enxerga **apenas o que for compartilhado com ela**, então
compartilhar somente `FABLE_EIXO/` já limita o acesso àquela pasta.

1. No Drive dedicado, criar a pasta `FABLE_EIXO` e copiar o ID da URL
   (trecho após `/folders/`);
2. No Google Cloud Console: criar projeto → ativar **Google Drive API** →
   **Credenciais → Conta de serviço** → **Chaves → Adicionar chave → JSON**;
3. Compartilhar a pasta `FABLE_EIXO` com o e-mail da conta de serviço
   (`...iam.gserviceaccount.com`), permissão **Editor**;
4. No provedor cloud: subir o JSON como **Secret File** e apontar
   `GOOGLE_DRIVE_CREDENTIALS_REF` para o caminho montado
   (no Render: `/etc/secrets/<nome-do-arquivo>.json`);
   preencher `GOOGLE_DRIVE_ROOT_FOLDER_ID` com o ID do passo 1.

### Modo 2 — OAuth de usuário (alternativa)

Contas pessoais podem recusar a gravação da conta de serviço com
`storageQuotaExceeded`. O runtime detecta isso e orienta a troca. Nesse caso:

1. Criar credencial **OAuth 2.0 (aplicativo para computador)** no Google
   Cloud Console;
2. Obter um refresh token com escopo do Drive (pelo OAuth Playground, no
   navegador, usando as próprias credenciais);
3. Preencher `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET` e
   `GOOGLE_OAUTH_REFRESH_TOKEN`, deixando `GOOGLE_DRIVE_CREDENTIALS_REF`
   vazio.

### Verificação

Após o deploy, o log deve trazer
`[fable] Google Drive dedicado conectado (<modo>); pasta raiz <id>`.
Sem credencial válida, o runtime avisa que os links de artefato **não são
reais** e segue com armazenamento simulado — nunca falha em silêncio.

## Etapa C — Runtime cloud

1. Escolher o provedor (recomendação e limites:
   `docs/CLOUD_RUNTIME_FEASIBILITY.md`); aceitar custo/cotas formalmente;
2. Build/deploy do contêiner `apps/remote-mcp/Dockerfile`
   (inclui LibreOffice **Writer**);
3. Configurar secrets: `FABLE_MCP_AUTH_TOKEN` (≥32 bytes aleatórios),
   `LEGAL_OWNER_EMAIL`, `FABLE_MCP_ALLOWED_HOSTS=<domínio público>`,
   chaves Supabase, credencial Drive.
   **Na primeira implantação** (etapas B e C ainda não feitas), o formulário
   de blueprint do Render exige valor em todos os campos: use `PENDENTE` em
   `SUPABASE_*` e `GOOGLE_DRIVE_*` (o runtime não lê essas variáveis nesta
   fase) e o domínio previsto em `FABLE_MCP_ALLOWED_HOSTS`, corrigindo-o
   depois com o valor real do painel;
4. Conferir que o **health check** do serviço aponta para `/health` (não
   para `/mcp`, que responde 401 por design e faria o provedor considerar o
   serviço não saudável);
5. Verificar pelo navegador: `https://<dominio>/health` responde
   `{"status":"ok",...}` e `https://<dominio>/mcp` responde 401 sem token
   (ambos são o comportamento correto).

## Etapa D — Conector no Claude Web (≈5 min)

O conector **exige OAuth** — ele se registra sozinho no servidor. Para isso,
`FABLE_MCP_PUBLIC_URL` precisa estar definida com a URL HTTPS do serviço, e
a migration `0003_oauth.sql` precisa ter sido aplicada.

1. Claude Web → Settings > Connectors > Add custom connector;
2. URL: `https://<dominio>/mcp`. Ao conectar, o Claude abre a tela de
   consentimento do próprio serviço, onde Guilherme cola o token de acesso
   (`FABLE_MCP_AUTH_TOKEN`) uma única vez;
3. No Projeto Fable, carregar `prompts/FABLE_SYSTEM_PROMPT.md` e
   `prompts/MANIS_SPECIALIST_PROMPT.md` como conhecimento;
4. Teste de fumaça: pedir ao Fable "valide este intake fictício" e conferir
   que `fable_validate_intake` responde.

## Etapa E — Desbloqueios jurídicos (Guilherme)

1. Confirmar `config/dados_oficiais_escritorio.json`
   (→ `CONFIRMED_BY_GUILHERME`, via PR);
2. Subir os 5 DOCX aprovados para `FABLE_EIXO/00_REFERENCIAS_E_MODELOS/`;
3. Rodar `python scripts/audit_approved_docx.py <pasta local com os DOCX>`
   em ambiente autorizado; revisar o template canônico gerado;
4. Aprovar visualmente e atualizar `templates/manis/letterhead_status.json`
   para `VALIDATED` (via PR);
5. Revalidar as 4 fontes oficiais (LEG-001…LEG-004) e registrar data.

## Etapa F — Ensaios antes da primeira peça real

1. Caso fictício completo pelo Fable no Claude Web (fluxo da §25);
2. Conferir links restritos do Drive no chat;
3. Simular queda do runtime no meio de `document_build` e confirmar retomada
   pelo Supabase;
4. Teste real do fluxo `APOL_ASSISTED_UPLOAD` com material de teste
   autorizado (não versionado).

## Etapa G — Primeira peça real (supervisionada)

Com A–F concluídos: Guilherme abre o caso real no Fable, exporta os
materiais do APOL para a pasta de intake, acompanha o fluxo e recebe DOCX +
PDF + relatório com `AGUARDANDO_VALIDACAO_HUMANA`. Revisão, assinatura e
protocolo continuam 100% humanos.
