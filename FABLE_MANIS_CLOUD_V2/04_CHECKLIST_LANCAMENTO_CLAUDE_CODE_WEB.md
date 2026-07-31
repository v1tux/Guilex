# Checklist de lançamento no Claude Code Web

## Antes de enviar o Prompt Mestre

- [ ] Selecionar o repositório privado correto.
- [ ] Confirmar que somente pessoas autorizadas têm acesso.
- [ ] Criar branch exclusiva para a versão cloud.
- [ ] Confirmar que nenhum segredo aparece em arquivos, commits ou logs.
- [ ] Confirmar que o Prompt Mestre utilizado é `01_PROMPT_MESTRE_FABLE_MANIS_CLOUD.md`.
- [ ] Manter `APOL_ASSISTED_UPLOAD=true`.
- [ ] Manter `APOL_CLOUD_BROWSER=false`.
- [ ] Não habilitar deploy automático com dados reais.

## Durante o trabalho do Claude Code

- [ ] Exigir inventário e plano de implementação antes das alterações extensas.
- [ ] Exigir `docs/CLOUD_RUNTIME_FEASIBILITY.md` com opções gratuitas e limites verificados.
- [ ] Exigir `docs/SECURITY_BOUNDARIES.md`.
- [ ] Usar somente fixtures fictícias em testes e GitHub Actions.
- [ ] Não fornecer senha, cookie, token ou 2FA no chat.
- [ ] Revisar qualquer solicitação de segredo ou permissão externa.
- [ ] Exigir PR; não permitir push direto na branch protegida.

## Antes do merge

- [ ] Secret scanning aprovado.
- [ ] Nenhum dado real novo no diff.
- [ ] Schemas, lint e testes aprovados.
- [ ] Remote MCP exige autenticação.
- [ ] RLS impede acesso cruzado.
- [ ] Logs redigem dados sensíveis.
- [ ] Links do Drive são restritos.
- [ ] Assinatura e protocolo permanecem bloqueados.

## Antes da primeira peça real

- [ ] Supabase separado criado e migrations aplicadas.
- [ ] Drive dedicado criado e permissões validadas.
- [ ] Runtime cloud implantado por HTTPS.
- [ ] Conector Remote MCP adicionado ao Claude Web.
- [ ] Dados oficiais e timbre confirmados por Guilherme.
- [ ] Template vazio validado contra os modelos aprovados.
- [ ] Fluxo fictício completo aprovado.
- [ ] Guilherme autorizou o piloto real supervisionado.

## Comando inicial para o Claude Code Web

> Leia integralmente `00_LEIA-ME_PRIMEIRO.md`, `03_DECISAO_ARQUITETURAL_CLOUD.md`, `04_CHECKLIST_LANCAMENTO_CLAUDE_CODE_WEB.md`, `REFERENCIAS_TECNICAS_CLOUD.md` e depois execute integralmente `01_PROMPT_MESTRE_FABLE_MANIS_CLOUD.md`. Trabalhe em branch própria, não use dados reais em testes, mantenha o APOL em modo assistido e abra um pull request com tudo que for implementado e validado.
