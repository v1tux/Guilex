# Referências técnicas oficiais — arquitetura cloud

Conferência: 31/07/2026. Revalidar antes da implantação porque recursos, planos e limites podem mudar.

## Claude Code Web

- Documentação: https://support.claude.com/pt/articles/12618689-claude-code-na-web
- Capacidade confirmada: executa tarefas remotamente sobre repositórios GitHub, permite continuidade sem a página aberta e cria pull requests para revisão.
- Limite arquitetural adotado: a VM da tarefa não será tratada como runtime persistente de produção.

## Conectores personalizados com Remote MCP

- Documentação: https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp
- Capacidade confirmada: planos Free, Pro, Max, Team e Enterprise podem conectar servidores Remote MCP; no Pro/Max o usuário adiciona a URL do conector em `Customize > Connectors`.
- Requisito confirmado: o servidor deve ser acessível pela internet a partir da infraestrutura da Anthropic.
- Segurança: o servidor será autenticado e exporá apenas ferramentas com escopos mínimos.

## Conectores web versus locais

- Documentação: https://support.claude.com/en/articles/11725091-when-to-use-desktop-and-web-connectors
- Decisão: serviço cloud com URL pública usa conector remoto; extensões locais não atendem ao uso exclusivamente pelo navegador.

## GitHub privado

- Documentação: https://support.claude.com/en/articles/10167454-use-the-github-integration
- Capacidade confirmada: é possível conceder ao Claude acesso a repositórios privados específicos por meio do GitHub App.

## Regra de revalidação

Não escolha hospedagem, quota ou arquitetura definitiva apenas com base neste arquivo. O Claude Code deverá consultar os termos e limites vigentes do provedor candidato, registrar data e fonte em `docs/CLOUD_RUNTIME_FEASIBILITY.md` e não contratar nenhum serviço automaticamente.
