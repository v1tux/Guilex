# Timbre: fonte visual autorizada

## ✅ PADRÃO CANÔNICO VIGENTE (desde 16/12/2026, por determinação de Guilherme)
**`Timbrado_Eixo_2027.docx`** (nesta pasta): vale para **todas as peças e todos os materiais**
(os 6 módulos, ANALYSYS, relatórios, notificações, qualquer documento do escritório).

- Arquitetura: cabeçalho e rodapé nativos do Word (sem imagem de fundo).
  - Cabeçalho: logo eixo (`assets/timbre_logo_2027.png`, 616x255 px, exibido 3,12 x 1,30 cm)
    à esquerda; "Marcas, patentes e software" à direita (Calibri 9 pt, negrito, dourado
    `B8955A`); fio dourado abaixo.
  - Rodapé: fio dourado acima; 2 linhas centralizadas, Calibri 7,5 pt: razão social, CNPJ,
    endereço; site, e-mail, telefone (dados conferem com `_nucleo/escritorio.json`).
- Margens (iguais ao arquivo oficial, sem ajuste): sup. 1650 / dir. 1300 / inf. 1250 /
  esq. 1300 DXA; cabeçalho 500, rodapé 420.
- Mancha: **`MANCHA_DXA` = 9306** (largura de tabelas e imagens), `MANCHA_PX` = 620,
  `ALTURA_UTIL_DXA` = 13938 (~929 px).

## Como usar nos builds (obrigatório em todo caso novo)
```js
const docx = require("docx");
const T = require("../../_nucleo/timbre/timbre_docx.js");
// sections: [{ properties: { page: T.timbrePage() }, ...T.timbreSecao(docx), children: [...] }]
```
`timbreSecao` entrega `headers` **e** `footers`. Quem usar o formato antigo
(`headers: timbreHeaders(docx)`) tem que acrescentar `footers: timbreFooters(docx)`:
sem rodapé o timbre 2027 fica incompleto. `_nucleo/lib_peca.js` já aplica o 2027.
Larguras sempre por `MANCHA_DXA`, nunca número fixo (8504/8666 eram do timbre antigo).

Validado em 16/12/2026: peça de teste de 3 páginas exportada pelo Word, cabeçalho e rodapé
idênticos ao PDF do arquivo oficial, repetidos em todas as páginas.

## Regras
- É proibido omitir o timbre ou converter texto em imagem para simular fidelidade.
- PDF: sempre exportado do DOCX final.
- Divergência material de renderização → decisão de Guilherme antes de entregar.

## Legado (não usar em peças novas)
- **2026 (11/08 a 15/12/2026)**: `Timbrado_Eixo_OFICIAL.docx` + `assets/timbre_fundo_oficial.jpeg`
  (fundo A4 atrás do texto; margens top 2450 / bottom 1985 / laterais 1701).
  Módulo: `timbre_docx_2026_legado.js` (mesma API). Só para reproduzir peça já entregue;
  ao refazer uma peça antiga com o build original, trocar o `require` por este arquivo
  se o timbre tiver de ficar igual ao entregue.
- **Até 10/08/2026**: `template_timbrado.docx` + `assets/timbre_logo_topo.png` +
  `assets/timbre_faixa_rodape.png` (casos 2026-08-05_manis_aukai_TESTE,
  2026-08-10_notfy_darquitetura e 2026-08-10_opus_mtgraos).
