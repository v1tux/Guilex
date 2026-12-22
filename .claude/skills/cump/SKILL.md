---
name: cump
description: Elabora CUMPRIMENTO DE EXIGÊNCIA do INPI (formal, arts. 157/221 LPI, 5 dias; ou de mérito, art. 159 LPI, 60 dias). Use quando um despacho de exigência foi publicado na RPI e precisa ser respondido. Peça curta (2-3 páginas) com prazo crítico.
---

# CUMP — Cumprimento de Exigência

## Carregar primeiro (obrigatório)
1. Prompt completo: `CUMP - CUMPRIMENTO DE EXIGÊNCIA/Prompt.txt` — ler INTEIRO
   (estrutura, mapa de fundamentação por tipo de exigência, checklist próprio).
2. Memória do módulo: `CUMP - CUMPRIMENTO DE EXIGÊNCIA/Memoria.txt`.
3. Núcleo: `_nucleo/escritorio.json`, `_nucleo/fontes_validadas.md`.
4. Modelos aprovados (PDFs na pasta: Lima Green, Base Barber, Urbanbio 3 classes).

## Pontos críticos do módulo — PRAZO É TUDO
| Tipo | Base | Prazo | Consequência |
|---|---|---|---|
| Formal | arts. 157/221 LPI | **5 dias corridos** da publicação | Pedido inexistente |
| Mérito | art. 159 LPI | **60 dias corridos**, improrrogável | Arquivamento definitivo (§1º), perde prioridade |

- **Primeira ação sempre**: identificar o despacho real (código, texto, RPI nº/data),
  classificar formal × mérito e calcular o prazo. Prazo apertado → alerta imediato.
- **Nunca presumir** que a fundamentação de um modelo anterior serve: cada exigência é
  diferente (especificação genérica, legitimidade PF — art. 128 §1º + item 5.5 do
  Manual —, private label, colidência, documento faltante). Usar o mapa da seção 4
  do prompt.
- Peça enxuta: 2–3 páginas, pedido numerado, sem prolixidade.

## Investigação (geralmente leve — GuiLex pode fazer direto)
- RPI: print do despacho de exigência publicado (obrigatório no dossiê).
- Busca INPI: situação atual do processo.
- Conforme a exigência: provas de atividade (site, CNAE do cartão CNPJ, diplomas,
  contratos, material publicitário fornecido por Guilherme).

## Entrega
Dossiê em `casos/<data>_cump_<cliente>/`, checklist do revisor (atenção dupla ao
prazo), DOCX timbrado + PDF. Entrega destaca: tipo de exigência, prazo restante e
documentos que Guilherme deve anexar ao protocolar.
