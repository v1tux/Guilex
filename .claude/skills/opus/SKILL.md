---
name: opus
description: Elabora OPOSIÇÃO MARCÁRIA perante o INPI (art. 158 LPI). Use quando o cliente tem marca anterior (depositada ou registrada) e quer impedir o registro de uma marca posterior colidente. Inclui investigação de provas, comparativos e entrega em DOCX timbrado + PDF.
---

# OPUS — Oposição Marcária

## Carregar primeiro (obrigatório)
1. Prompt completo: `OPUS - OPOSIÇÕES/PROMPT.txt` — ler INTEIRO (identidade, 5 blocos
   de coleta, estrutura da petição, fundamentos).
2. Núcleo: `_nucleo/escritorio.json`, `_nucleo/fontes_validadas.md`,
   `_nucleo/protocolo_investigacao.md`.
3. Modelos aprovados (PDFs de oposições assinadas na mesma pasta) — estudar estrutura e tom.

## Pontos críticos do módulo
- Prazo: **60 dias da publicação do pedido oposto na RPI** (art. 158 LPI). Confirmar a
  RPI real antes de calcular.
- **Terminologia inegociável**: "opoente" (nunca "oponente"); "oposta"/"marca oposta"
  (nunca "impugnada"/"marca impugnada").
- Coleta em 5 blocos obrigatórios, bloco a bloco, linguagem acessível — nunca redigir
  sem completar os 5.
- **Regra especial**: se o próprio escritório for o opoente, Guilherme assina como
  sócio-administrador (não como procurador), com ambas as OABs.
- Não confundir com PAN (`/nullus`): se o registro da marca contrária JÁ FOI CONCEDIDO,
  o caminho é nulidade, não oposição.

## Investigação (delegar ao `investigador`)
- Busca INPI: pedido oposto (nº, classe, especificação, apresentação, RPI de publicação)
  + marca(s) anterior(es) do cliente. Prints de tudo.
- Sites/redes do depositante oposto → demonstrar afinidade de ramo, risco de confusão.
- Provas de uso e anterioridade do cliente (site, redes, materiais).
- Tabela comparativa das marcas + análise gráfica/fonética/ideológica.

## Entrega
Fluxo padrão do CLAUDE.md: dossiê em `casos/<data>_opus_<cliente>/`, checklist do
revisor, DOCX timbrado + PDF prontos para assinatura.
