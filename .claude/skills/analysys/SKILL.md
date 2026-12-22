---
name: analysys
description: Elabora RELATÓRIO DE SITUAÇÃO DE PROCESSOS NO INPI por titular (CNPJ e CPF) ou por nome de marca. Use quando Guilherme pedir análise, levantamento, relatório ou raio X dos processos de um cliente, de um grupo de empresas ou de sócios. Não é peça para o INPI; é relatório timbrado para Guilherme aprovar.
---

# ANALYSYS — Relatório de situação de processos

> **Status: módulo em validação.** A estrutura é a do MODELO v0 proposto em 13/10/2026
> (`ANALYSYS - RELATÓRIOS/build_modelo.js` e `entrega_modelo/`). Guilherme ainda vai
> aperfeiçoar e validar. Cada ajuste dele deve ser gravado em
> `ANALYSYS - RELATÓRIOS/Memoria.txt` e refletido no build do modelo.

## Carregar primeiro (obrigatório)
1. Modelo vigente: `ANALYSYS - RELATÓRIOS/build_modelo.js` (estrutura, tabelas, tom) e
   `ANALYSYS - RELATÓRIOS/Memoria.txt`, se existir.
2. Núcleo: `_nucleo/escritorio.json`, `_nucleo/protocolo_investigacao.md`,
   `_nucleo/lib_peca.js`.

## Briefing (perguntar só o que faltar)
- Lista de titulares: nome, CNPJ ou CPF, vínculo com o cliente (empresa cliente, empresa
  do grupo, sócio). Quem é o cliente e quem é o solicitante.
- Nomes de marca conhecidos (busca complementar por marca).
- Escopo: só marcas ou também patentes, desenhos industriais e programas de computador.
- Destinatário: cliente ou uso interno de Guilherme (muda o tom e o que se expõe de terceiros).
- Só retrato dos fatos ou também a seção de considerações e recomendações.
- Contexto do pedido (ex.: conflito entre sócios, venda da empresa, auditoria).

## Investigação
- Busca por titular no pePI (campo de titular, por CNPJ ou CPF e, de forma complementar,
  por nome), dentro da sessão que Guilherme abrir, somente leitura. Print de cada
  resultado de busca, inclusive os que retornarem zero processos.
- Abrir cada processo: ficha, especificação integral (não a truncada), despachos com RPI
  e data, petições, anotações de transferência, licença ou gravame, procurador.
- Prints de marca pelo APOL quando houver sessão; recorte obrigatório.
- Catalogar tudo em `casos/<data>_analysys_<cliente>/fontes.md`.
- Nenhum dado entra no relatório sem tela capturada. Processo não localizado é informado
  como não localizado, nunca presumido.

## Estrutura do relatório (modelo v0)
Identificação · 1. Síntese · 2. Escopo e método (com limites do levantamento) ·
3. Panorama por titular · 4. Quadro comparativo dos processos (cores por situação) ·
5. Análise por titular, uma ficha por processo (dados, histórico de despachos, leitura) ·
6. Sobreposições e pontos de atenção · 7. Prazos e providências ·
8. Considerações e recomendações (opcional, teses de Guilherme) · 9. Ressalvas ·
Assinatura · Anexo com as telas do INPI.

## Regras próprias
- Prazos calculados a partir de data capturada (concessão, publicação na RPI); alertar
  com destaque se restarem menos de 7 dias.
- Relatório descreve fatos; juízo jurídico e recomendação só na seção 8 e só com a
  orientação de Guilherme. Artigos de lei citados sem transcrição, salvo texto validado.
- CPFs e dados de pessoas físicas ficam restritos ao dossiê e ao relatório.
- Estilo das peças: sem travessão nem hífen como pontuação.
- O JURIS não se aplica, salvo se Guilherme pedir precedente na seção 8.

## Entrega
Dossiê em `casos/<data>_analysys_<cliente>/`, revisor confere números do quadro contra
as fichas e as telas, DOCX timbrado + PDF. Resumo da entrega: total de processos por
titular, prazos abertos, pendências e o que não pôde ser verificado.
