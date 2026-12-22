---
name: notfy
description: Elabora NOTIFICAÇÃO ou CONTRANOTIFICAÇÃO EXTRAJUDICIAL sobre uso indevido de marca, conflito marcário, disputa de domínio ou infração na internet. Use quando o cliente quer exigir que alguém pare de usar sua marca, ou quando recebeu uma notificação e precisa responder.
---

# Notfy — Notificações e Contranotificações Extrajudiciais

## Carregar primeiro (obrigatório)
1. Prompt completo: `Notfy - NOTIFICAÇÕES/Prompt.txt` — ler INTEIRO (fluxos separados
   para notificação × contranotificação, coleta passo a passo).
2. Memória do módulo: `Notfy - NOTIFICAÇÕES/Memoria.txt`.
3. Núcleo: `_nucleo/escritorio.json`, `_nucleo/fontes_validadas.md`,
   `_nucleo/protocolo_investigacao.md`.
4. Modelos aprovados (PDFs assinados na pasta: notificações de uso indevido,
   contranotificações) — espelhar estilo, seções, profundidade e encerramento.

## Pontos críticos do módulo
- **Primeira pergunta do fluxo**: é notificação (exigir que parem de usar) ou
  contranotificação (responder a uma recebida)? Os fluxos são diferentes.
- Coleta do prompt é UMA pergunta por mensagem, em linguagem leiga, aceitando dados
  parciais ("não sei" → segue adiante). No modo GuiLex, se Guilherme já passou os dados
  em bloco, não repetir perguntas — usar o que já veio.
- Peça extrajudicial: destinatário é a parte contrária (não o INPI) — tom firme,
  fundamentado, com prazo para resposta/cessação e ressalva de medidas cabíveis.
- **Estrutura do preâmbulo (Guilherme, 13/08/2026)**: NOTIFICANTE (qualificação
  completa + "...neste ato representada por seu procurador, Guilherme Stefanello,
  OAB..., endereço/contatos") e depois NOTIFICADA. O procurador NUNCA é bloco isolado
  em terceiro lugar — gera dúvida sobre de quem ele é.
- **Lastro documental obrigatório** quando a peça se funda em marca registrada:
  certificado de registro (baixado do INPI) + print do registro no APOL + tabela
  comparando as especificações integrais (registro e pedidos) com a atividade real do
  notificado. Sem isso a peça é reprovada.
- Base usual: arts. 129/130 LPI (direitos do titular), 189/190 (crimes contra a marca),
  195 (concorrência desleal) — conferir em `_nucleo/fontes_validadas.md`.

## Investigação (delegar ao `investigador`)
- **Provar o uso indevido é o coração da peça**: prints datados do site, Instagram,
  Google Meu Negócio, marketplace, fachada (quando fornecida) do notificado.
- Busca INPI: registro/pedido do cliente (nº, classe, situação) + eventual pedido do
  notificado (agrava a má-fé ou muda a estratégia).
- Cartão CNPJ do notificado (endereço correto para envio + CNAE do ramo).
- Comparativo visual marca registrada × uso infrator.

## Entrega
Dossiê em `casos/<data>_notfy_<cliente>/`, checklist do revisor, DOCX timbrado + PDF.
Incluir na entrega o endereço/canal de envio sugerido — o envio em si é ato de Guilherme.
