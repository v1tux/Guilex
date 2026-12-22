---
name: viability
description: Elabora RELATÓRIO DE VIABILIDADE MARCÁRIA (busca de anterioridades no INPI antes do depósito) e, quando pedido, o quadro comparativo, a mensagem de envio ao cliente e respostas a dúvidas. Use quando Guilherme ou o cliente quiser saber se uma marca pode ser registrada, qual o risco e como depositar.
---

# VIABILITY — Relatório de viabilidade marcária

> **Status: em teste de produção (14/10/2026).** Prompt e modelos vieram de Guilherme;
> o formato foi validado reconstruindo o BASEL aprovado (`VIABILITY - VIABILIDADE/teste_formato/`).
> Falta rodar um caso real completo antes de exportar o módulo.

## Carregar primeiro (obrigatório)
1. Prompt completo: `VIABILITY - VIABILIDADE/Prompt.md`, ler INTEIRO. Ele manda em
   método, critérios, estrutura, escala de risco, redação e checklist.
2. Modelos aprovados (forma e método, nunca conteúdo):
   `Modelo_Relatorio_Viabilidade_BASEL.docx` (registro viável) e
   `Modelo_Quadro_Comparativo_PRINCIPIUM.docx` (quadro; caso de risco alto).
   O relatório PRINCIPIUM citado no item 11 do prompt AINDA NÃO ESTÁ na pasta.
3. Núcleo: `_nucleo/escritorio.json`, `_nucleo/protocolo_investigacao.md`,
   memória de técnicas de captura do pePI.

## Ajustes do GuiLex sobre o prompt (prevalecem)
- **Assinatura**: sai de `_nucleo/escritorio.json` pela `assinatura()` da lib
  (OAB/SC 61.362-A, regra absoluta 5). O prompt e os modelos trazem "61.362".
- **Jurisprudência**: só pelo JURIS (`J.nota(id, "viability")`). O REsp 1.166.498/RJ
  está no acervo; o AgInt nos EREsp 1.778.766/MG citado no item 4.3 do prompt NÃO está:
  não usar até Guilherme aprovar pelo `/juris`. A frase sobre o TRF2 (item 4.4) não tem
  precedente identificado: usar como raciocínio, sem atribuir a julgado.
- **Timbre**: sempre o 2027 (a lib já aplica cabeçalho, rodapé e margens). O timbre dos
  modelos BASEL e PRINCIPIUM é histórico.
- **Estilo**: além do travessão, sem hífen como pontuação (a lib trava o build).
- **Inferências** (códigos de serviço antigos, prorrogação presumida etc.) vão para o
  resumo de entrega a Guilherme, nunca para o relatório (item 3.2 do prompt).

## Fluxo
1. **Entrada** (item 2 do prompt): marca, apresentação, logotipo se mista, classes e
   especificação, atividade real, sócios, desde quando usa. Pedir só o que faltar.
   Dossiê em `casos/<data>_viability_<marca>/briefing.md`.
2. **Busca** (delegar ao `investigador`, Sonnet): todas as variações do item 3.1, com a
   contagem de resultados de cada uma registrada em `fontes.md` (busca, data, total).
   Para cada marca relevante, os dados do item 3.2, com a especificação INTEGRAL
   (o pePI trunca; usar o campo completo) e print do logotipo recortado.
   Prints de marca pelo APOL se houver sessão; senão pePI. Somente leitura.
3. **Análise e redação** pelos itens 4 a 7 do prompt. Prazos (oposição de 60 dias,
   vigência, caducidade) calculados de datas capturadas.
4. **Montagem**: build em `casos/<caso>/build.js` usando
   `VIABILITY - VIABILIDADE/lib_viabilidade.js` (`titulo`, `body`, `item`, `h1`, `h2`,
   `logo`, `quadro`, `logoCelula`, `avisoFinal`, `assinatura`, `salvar`). Exemplo de uso:
   `teste_formato/build_teste.js`. PDF por `_nucleo/exportar_pdf.js`.
5. **Conferência**: checklist do item 10 do prompt + revisor (1 rodada).
6. **Entrega**: DOCX + PDF em `casos/<caso>/entrega/` e, à parte para Guilherme, as
   inferências a conferir, o prazo de oposição aberto mais curto e o que faltou do cliente.
