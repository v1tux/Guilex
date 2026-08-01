# Remote MCP Server

Serviço HTTPS que expõe as 15 ferramentas determinísticas ao Fable
(conector personalizado do Claude Web).

## Rodar localmente (teste)

```bash
export FABLE_MCP_AUTH_TOKEN=$(python -c "import secrets;print(secrets.token_urlsafe(32))")
export LEGAL_OWNER_EMAIL=seu-email-de-teste@example.invalid
export FABLE_MCP_ALLOWED_HOSTS=localhost:8080
pip install -r requirements.txt uvicorn
python apps/remote-mcp/server.py
# endpoint MCP: http://localhost:8080/mcp
```

O servidor **não sobe** sem `FABLE_MCP_AUTH_TOKEN` (≥32 caracteres) e
`LEGAL_OWNER_EMAIL`. Toda requisição sem bearer token válido recebe 401.

## Rotas

| Rota | Autenticação | Resposta esperada |
|---|---|---|
| `/health` (e `/healthz`) | pública | `200 {"status":"ok","service":"fable-eixo-manis"}` |
| `/mcp` | bearer token obrigatório | `401` + `WWW-Authenticate` sem token; JSON-RPC do MCP com token válido |
| `/.well-known/oauth-protected-resource` | pública | metadados que o Claude Web usa para descobrir o login |
| `/.well-known/oauth-authorization-server` | pública | metadados do servidor de autorização |
| `/register`, `/authorize`, `/token`, `/revoke` | fluxo OAuth | criados pelo SDK quando `FABLE_MCP_PUBLIC_URL` está definida |
| `/consent` | pública (exige o token no formulário) | tela onde Guilherme autoriza a conexão |

O health check do provedor cloud **deve** apontar para `/health`: `/mcp`
responde 401 por design, e provedores tratam isso como serviço não saudável
(no Render, prende o serviço na tela de "waking up").

## Implantação (após decisão de provedor — ver docs/CLOUD_RUNTIME_FEASIBILITY.md)

1. Build da imagem: `docker build -f apps/remote-mcp/Dockerfile .`
2. Configurar segredos no gerenciador do provedor (nunca no repositório):
   token MCP, e-mail do LEGAL_OWNER, hosts permitidos, chaves Supabase,
   credencial do Drive.
3. Publicar com HTTPS válido.
4. No Claude Web: Settings > Connectors > adicionar a URL
   `https://<dominio>/mcp` com o bearer token.
5. Testar com caso fictício antes de qualquer dado real
   (`docs/DEPLOYMENT_GUIDE.md`).

## Segurança

- Bearer token temporário do piloto: risco documentado em
  `docs/SECURITY_BOUNDARIES.md`; alvo é OAuth 2.0.
- Rate limit por usuário; logs redigidos; ferramentas anotadas como
  leitura/escrita; proteção anti DNS-rebinding via
  `FABLE_MCP_ALLOWED_HOSTS`.
