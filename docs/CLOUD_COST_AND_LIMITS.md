# Custos e limites cloud

Data: 31/07/2026. Meta do piloto: **custo zero adicional** dentro das contas
existentes. Valores de cota abaixo refletem o conhecido até jan/2026 —
**revalidar nas páginas oficiais antes da implantação** (regra do pacote).

## Contas existentes (custo já assumido)

| Item | Uso no piloto |
|---|---|
| Claude Pro + Claude Code Web | Fable (raciocínio/redação) + desenvolvimento. Nenhuma chamada de API paga: o raciocínio ocorre na conversa do Fable. |
| GitHub | repositório privado, PRs, Actions (somente lint/testes fictícios — minutos gratuitos de repositório privado são limitados; a suíte roda em ~1 min). |
| Google Drive | binários do caso; 15 GB típicos da conta; PDFs/DOCX/prints de um caso ≈ dezenas de MB → centenas de casos dentro da cota. |

## Supabase Free (projeto novo, separado do Axis)

Limites historicamente aplicáveis ao plano Free (revalidar): banco ~500 MB,
storage ~1 GB, pausa após ~1 semana de inatividade, 2 projetos ativos.

Decisões para caber na cota:
- **binários nunca no Supabase** — apenas Drive IDs, hashes, MIME, tamanho e
  versão (tabela `artifacts`/`evidence_items`);
- registros estruturados de casos encerrados permanecem no banco
  (exportáveis em JSON por caso para futura migração);
- a pausa por inatividade do Free é aceitável no piloto; o runtime trata
  reconexão e o job retoma do checkpoint.

## Hospedagem do runtime

Pendente de decisão — análise comparativa e recomendação em
`docs/CLOUD_RUNTIME_FEASIBILITY.md`. Nada foi contratado. Se nenhuma opção
gratuita for aprovada: `BLOCKED_CLOUD_RUNTIME` (sem gratuidade inventada).

## Custos que NUNCA entram sem autorização expressa

API Anthropic/OpenAI · OCR pago · busca paga · assinatura digital ·
e-mail transacional · renderização paga · provedores com cartão obrigatório
sem aceite formal de Guilherme.
