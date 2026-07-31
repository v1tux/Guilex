# Decisão arquitetural — Fable + MANIS Cloud

## Decisão

O sistema será construído no Claude Code Web a partir de repositório privado, mas não será executado permanentemente dentro da VM de uma tarefa do Claude Code. A operação ficará em um runtime cloud persistente, chamado pelo Fable por Remote MCP sobre HTTPS.

## Componentes

| Componente | Responsabilidade | Não deve fazer |
| --- | --- | --- |
| Claude Code Web | Inspecionar, programar, testar e abrir PR | Guardar sessão, cookie ou processo de produção |
| GitHub privado | Versionar código, schemas, prompts e templates saneados | Armazenar credenciais, casos reais ou evidências |
| Fable | Interpretar pedido, chamar ferramentas, redigir e revisar | Assinar, protocolar ou inventar fatos |
| Remote MCP | Expor ferramentas autenticadas ao Fable | Expor segredos ou links públicos permanentes |
| Worker cloud | Executar investigação, evidências e documentos | Fazer raciocínio jurídico por API externa |
| Supabase separado | Estado, jobs, RLS, auditoria e metadados | Compartilhar tabelas/chaves com o Axis |
| Drive dedicado | Guardar modelos, inputs, provas e artefatos | Conceder acesso público irrestrito |
| Guilherme | Aprovação jurídica, assinatura e protocolo | Compartilhar senha ou 2FA no chat |

## APOL

### Fase 1 — aceita

`APOL_ASSISTED_UPLOAD`: Guilherme acessa o APOL diretamente, exporta os materiais solicitados e os envia à pasta restrita do caso. A automação valida, rastreia e processa os arquivos.

### Fase futura — condicionada

`APOL_CLOUD_BROWSER`: somente após existir navegador cloud persistente, canal seguro para intervenção humana, isolamento de sessão, conformidade jurídica e custo aceito. CAPTCHA e 2FA não podem ser quebrados ou automatizados.

## Documentos

O DOCX deve ser editável e seguir o template aprovado. O PDF pode ser gerado por LibreOffice em contêiner ou por exportação Google, mas só será considerado válido após comparação visual. Falha de fidelidade gera bloqueio, nunca aprovação silenciosa.

## Custo

A meta é custo zero dentro das cotas existentes. O Claude deverá verificar os limites atuais antes de escolher qualquer hospedagem. Se o runtime necessário não couber numa opção gratuita segura, deverá marcar `BLOCKED_CLOUD_RUNTIME` e apresentar a menor alternativa real para decisão, sem contratar nada automaticamente.

## Critério de sucesso

Código criado não equivale a sistema implantado. Cada requisito deve registrar quatro estados independentes: `IMPLEMENTED`, `TESTED`, `DEPLOYED` e `VALIDATED_BY_GUILHERME`.
