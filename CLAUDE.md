# CLAUDE.md — regras deste repositório

Automação jurídica assistiva **Fable + MANIS** (Eixo Propriedade Intelectual).
Idioma de interface, docs operacionais e mensagens: **português do Brasil**.
Código e identificadores técnicos: inglês.

## Regras que nunca podem ser violadas

1. **Sem dados reais no Git**: nenhum DOCX/PDF de cliente, credencial, cookie,
   token, CPF/CNPJ ou evidência real. Testes usam apenas
   `tests/fixtures_fictitious/` com dados claramente fictícios.
2. **Sem assinatura/protocolo automático**: toda peça sai com
   `AGUARDANDO_VALIDACAO_HUMANA`; somente Guilherme (LEGAL_OWNER) aprova.
3. **Sem API paga de IA**: o raciocínio jurídico é do Fable (Claude Pro).
   O runtime é determinístico. Não adicionar chamadas à Anthropic/OpenAI API.
4. **APOL fase 1 = `APOL_ASSISTED_UPLOAD`**. `APOL_CLOUD_BROWSER` permanece
   `enabled: false`; CAPTCHA/2FA nunca são contornados.
5. **Nunca inventar** número de processo, despacho, prazo, citação, URL, data,
   parte, classe ou prova. Campo desconhecido = `null` com motivo.
6. **Fontes jurídicas**: apenas as com status `VERIFICADA` entram em peça.
   Itens de `inputs/legal_references/CITACOES_PENDENTES_DE_VALIDACAO.md`
   continuam bloqueados (inclusive a transcrição de Denis Borges Barbosa).
7. **Único módulo ativo: MANIS.** Demais módulos retornam `NOT_IMPLEMENTED`.
8. **Único aprovador humano configurado: Guilherme.** Não reintroduzir nomes
   de operadores legados.

## Comandos

```bash
pip install -r requirements.txt
python -m pytest tests/ -q            # suíte completa
python scripts/run_e2e_demo.py        # e2e fictício (mock_apol)
python scripts/secret_scan.py         # varredura de segredos antes do PR
```

## Convenções

- Python 3.11+, pydantic v2 com `extra="forbid"` nos schemas de domínio.
- Estados e transições: `src/fable_eixo/domain/states.py` — não criar estados
  novos sem atualizar docs e testes.
- Artefatos temporários somente em `runtime/` (gitignored).
- Toda ferramenta MCP valida entrada, exige autenticação e registra auditoria.
- Antes de abrir PR: rodar `python scripts/secret_scan.py` e a suíte completa.

## Fluxo de entrega (definido por Guilherme em 02/08/2026)

- **Abrir o PR sempre, sem perguntar.** Terminou o trabalho, abre o PR e
  avisa que está pronto para merge. Não pedir autorização para abrir.
- **Conferência dupla antes de avisar.** Nunca dizer que está pronto sem
  antes verificar que nada quebra: suíte completa, varredura de segredos,
  schemas exportados em dia e uma releitura do que foi feito procurando o
  que o teste não cobriu. Se a releitura achar algo, corrigir antes de
  avisar — não avisar e corrigir depois.
- Contrato do MCP: ao mexer numa ferramenta em `remote_mcp/tools.py`,
  conferir o invólucro correspondente em `remote_mcp/server.py`. Foi essa
  divergência que quebrou `research_start` em produção sem nenhum teste
  reclamar, porque os testes chamavam `FableTools` direto.
