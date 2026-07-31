# Fable + MANIS Cloud — pacote de lançamento

Versão: 2.0-cloud  
Ambiente: Claude Code Web + GitHub privado + Remote MCP por HTTPS

Este pacote substitui a versão que dependia de Windows, Claude Desktop, MCP local e navegador residente. O Claude Code Web será usado para desenvolver, testar e criar pull requests. A automação em produção será um serviço cloud separado e persistente.

## Como iniciar no Claude Code Web

1. Abra o Claude Code no navegador e selecione o repositório privado correto.
2. Crie uma tarefa sobre uma branch nova; não trabalhe diretamente na branch protegida.
3. Confirme que credenciais, cookies, tokens e códigos do APOL não estão no Git.
4. Adicione ou atualize os arquivos deste pacote no repositório.
5. Cole integralmente `01_PROMPT_MESTRE_FABLE_MANIS_CLOUD.md` na tarefa do Claude Code Web.
6. Autorize inspeção, criação de código, testes com fixtures fictícias e abertura de pull request.
7. Não autorize implantação com dados reais antes da revisão do PR, da configuração segura de segredos e dos testes de isolamento.

## Regra do APOL na fase 1

O modo ativo é `APOL_ASSISTED_UPLOAD`:

- Guilherme entra diretamente no APOL pelo navegador;
- o Fable cria a pasta restrita do caso no Drive;
- Guilherme envia os documentos/exportações solicitados;
- o runtime valida, normaliza e utiliza esses materiais.

O modo `APOL_CLOUD_BROWSER` deve permanecer desativado. Claude Code Web não deve ser tratado como navegador persistente de produção. CAPTCHA e 2FA nunca podem ser contornados.

## Arquitetura esperada

- Claude Code Web: desenvolvimento e PRs;
- Projeto Fable no Claude Web: conversa, raciocínio e revisão;
- Remote MCP em HTTPS: ferramentas cloud chamadas pelo Fable;
- Supabase separado do Axis: estado, jobs, RLS e auditoria;
- Drive dedicado: documentos, evidências e versões;
- MANIS: módulo especialista de manifestações à oposição;
- Guilherme: único aprovador jurídico, assinante e responsável pelo protocolo.

## Segurança dos modelos reais

Este pacote cloud não inclui novamente os cinco DOCX de clientes. Se eles já estiverem no GitHub privado, o Claude deverá usá-los somente para extrair um template vazio e preparar sua migração para o Drive. Não deverá criar novas cópias, fixtures ou logs com dados dos casos.

Não apague ou reescreva o histórico do Git automaticamente. Primeiro gere um plano de migração, confirme o backup e solicite autorização específica.

## Estado do lançamento

- pronto para enviar ao Claude Code Web: **sim**;
- pronto para construir e testar com dados fictícios: **sim**;
- pronto para conectar ao Fable: **após implantação autenticada do Remote MCP**;
- pronto para uma peça real: **somente após timbre, dados oficiais, Drive, Supabase, segurança e QA serem validados**;
- APOL totalmente automatizado: **não, desativado na fase 1**;
- assinatura e protocolo automáticos: **proibidos**.

Leia também `03_DECISAO_ARQUITETURAL_CLOUD.md`, `04_CHECKLIST_LANCAMENTO_CLAUDE_CODE_WEB.md` e `REFERENCIAS_TECNICAS_CLOUD.md` antes do lançamento.
