// LEGADO (até 15/12/2026): timbre de fundo A4 de 2026. Só para reproduzir casos antigos; peças novas usam timbre_docx.js (2027).
// Fonte canônica: _nucleo/timbre/Timbrado_Eixo_OFICIAL.docx (recebido de Guilherme em 11/08/2026)
// Arquitetura: UMA imagem A4 de fundo (assets/timbre_fundo_oficial.jpeg, 2480x3508 @300dpi)
// ancorada no cabeçalho nativo, behindDoc, alinhada page/top-left — repete em toda página.
//
// Uso nos builds de caso:
//   const { timbreHeaders, timbrePage, MANCHA_DXA, MANCHA_PX } = require("../../_nucleo/timbre/timbre_docx.js");
//   sections: [{ properties: { page: timbrePage() }, headers: timbreHeaders(docxLib), children: [...] }]
const fs = require("fs");
const path = require("path");

const FUNDO = path.join(__dirname, "assets", "timbre_fundo_oficial.jpeg");

// Geometria auditada do Timbrado_Eixo_OFICIAL.docx (11/08/2026):
// pgSz A4 11906x16838 DXA; pgMar top 1417 / right 1701 / bottom 1417 / left 1701, header/footer 708.
// ATENÇÃO: o logo do fundo ocupa o topo até ~3,5cm; com top=1417 (2,5cm) o texto encostaria
// no logo. O pipeline usa top ajustado (ver TOP_SEGURO) — validado visualmente; o restante
// é idêntico ao arquivo oficial.
const OFICIAL = { top: 1417, right: 1701, bottom: 1417, left: 1701, header: 708, footer: 708 };
const TOP_SEGURO = 2450;   // ~4,3cm: primeira linha com respiro abaixo do logotipo do fundo
const BOTTOM_SEGURO = 1985; // ~3,5cm: última linha acima da faixa azul/contatos do fundo

const MANCHA_DXA = 11906 - OFICIAL.right - OFICIAL.left; // 8504
const MANCHA_PX = Math.round((MANCHA_DXA / 1440) * 96);  // ~567 px @96dpi

function timbrePage(overrides = {}) {
  return {
    size: { width: 11906, height: 16838 },
    margin: { top: TOP_SEGURO, right: OFICIAL.right, bottom: BOTTOM_SEGURO, left: OFICIAL.left, header: OFICIAL.header, footer: OFICIAL.footer, gutter: 0, ...overrides },
  };
}

// docxLib = objeto do require("docx") do build chamador (evita dupla instalação do pacote)
function timbreHeaders(docxLib) {
  const { Header, Paragraph, ImageRun, HorizontalPositionRelativeFrom, VerticalPositionRelativeFrom, TextWrappingType, HorizontalPositionAlign, VerticalPositionAlign } = docxLib;
  return {
    default: new Header({
      children: [
        new Paragraph({
          children: [
            new ImageRun({
              type: "jpg",
              data: fs.readFileSync(FUNDO),
              // extent oficial: 7543800 x 10668000 EMU (página A4 completa)
              transformation: { width: Math.round(7543800 / 9525), height: Math.round(10668000 / 9525) },
              floating: {
                horizontalPosition: { relative: HorizontalPositionRelativeFrom.PAGE, align: HorizontalPositionAlign.LEFT },
                verticalPosition: { relative: VerticalPositionRelativeFrom.PAGE, align: VerticalPositionAlign.TOP },
                wrap: { type: TextWrappingType.NONE },
                behindDocument: true,
                allowOverlap: true,
              },
            }),
          ],
        }),
      ],
    }),
  };
}

module.exports = { timbreHeaders, timbrePage, MANCHA_DXA, MANCHA_PX, FUNDO, OFICIAL, TOP_SEGURO, BOTTOM_SEGURO };
