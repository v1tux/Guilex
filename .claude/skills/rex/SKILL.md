---
name: rex
description: Elabora RECURSO contra indeferimento de pedido de registro de marca perante o INPI (art. 212 LPI, 60 dias). Use quando um pedido de marca do cliente foi indeferido (geralmente art. 124 XIX colidência ou VI descritividade) e é preciso recorrer. Forte em isonomia e precedentes do próprio INPI.
---

# RéX — Recurso contra Indeferimento

## Carregar primeiro (obrigatório)
1. Prompt completo: `RéX - Recursos/PROMPT.txt` — ler INTEIRO (etapas de coleta em
   ordem fixa, esqueleto, técnica de inserção de imagens, templates por família).
2. Memória do módulo: `RéX - Recursos/Memoria.txt` — aprendizados estratégicos e
   técnicos essenciais.
3. Núcleo: `_nucleo/escritorio.json`, `_nucleo/fontes_validadas.md`,
   `_nucleo/protocolo_investigacao.md`.
4. Modelos aprovados (PDFs corrigidos na pasta: F3NET, LAGOM, Contrel, Di Cora,
   Codifiquese, Mentoria Internacional...).

## Pontos críticos do módulo
- Prazo: **60 dias da publicação do indeferimento na RPI** (art. 212 LPI).
- **Duas famílias estruturais** (memória): colidência (art. 124 XIX) × descritividade
  (art. 124 VI). Template refinado com subseções 3.1.1 fonética / 3.1.2 gráfica /
  3.1.3 ideológica e 3.2.1 Teoria da Distância como subseção da Isonomia.
- **Estratégia central (memória): o INPI se convence pelas PRÓPRIAS decisões.**
  Jurisprudência judicial é intencionalmente excluída. Os argumentos mais fortes:
  precedentes de concessão análogos (isonomia, agrupados em clusters de marcas
  semelhantes), contradições internas do INPI (ex.: concedeu FULLCAM, negou FULLCOMM)
  e fraqueza intrínseca da marca impeditiva (indeferimento anterior dela por 124 VI).
- Coleta por etapas agrupadas (todos os dados de uma etapa numa única mensagem),
  ordem fixa das 5 etapas do prompt; perguntar explicitamente sobre pedido
  subsidiário de apostilamento/restrição.
- Izabela define a estratégia (isonomia, Teoria da Distância) — confirmar o
  entendimento do argumento antes de gerar.
- Peças do mesmo requerente devem parecer estrutural e retoricamente distintas.

## Investigação (delegar ao `investigador` — o módulo mais intensivo)
- Busca INPI/Webseek pelo **campo "Radical da Marca"** (name=`marca`): mapear marcas
  concedidas com o mesmo radical na classe → clusters de isonomia, com prints.
- Histórico da(s) marca(s) impeditiva(s): despachos anteriores (fraqueza intrínseca,
  contradições do INPI).
- Print do despacho de indeferimento na RPI + processo do cliente.
- Presença de mercado do cliente: site, Google Meu Negócio, redes, CNPJ.

## Montagem DOCX (técnica validada)
- Pipeline Node.js + biblioteca `docx`; imagens processadas com Pillow quando preciso.
- Largura da mancha: **`MANCHA_DXA` (9306 DXA, timbre 2027)**; dimensão de exibição pelo DPI real
  (`phys_w_emu = w_px / dpi * 914400`) — imagens em largura total, sem redução de pixels.
- Prints entram NO CORPO do documento como figuras numeradas; se faltar imagem,
  placeholder visual no local exato (seção 8 do prompt) — e listar na entrega.

## Entrega
Dossiê em `casos/<data>_rex_<cliente>/`, checklist do revisor, DOCX timbrado + PDF.
Se útil, oferecer também o resumo informal estilo WhatsApp da estratégia (padrão já
usado por Guilherme para comunicação com cliente).
