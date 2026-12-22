// Timbre Eixo 2027 | módulo compartilhado do pipeline DOCX (GuiLex)
// Fonte canônica: _nucleo/timbre/Timbrado_Eixo_2027.docx (Guilherme, 16/12/2026: vale para
// todas as peças e todos os materiais a partir de agora).
// Reproduz fielmente o arquivo oficial:
//   CABEÇALHO: logo eixo (assets/timbre_logo_2027.png, 616x255 px, exibido 1123950x466725 EMU)
//              à esquerda + "Marcas, patentes e software" (Calibri 9 pt, negrito, dourado
//              B8955A, espaçamento 1 pt) em tabulação direita 9026; fio dourado inferior
//              (B8955A, 3/4 pt, espaço 8 pt).
//   RODAPÉ:    fio dourado superior (B8955A, 1/2 pt, espaço 6 pt) + 2 linhas centralizadas,
//              Calibri 7,5 pt, preto, com razão social, CNPJ, endereço, site, e-mail e telefone.
//   PÁGINA:    A4 11906x16838; margens sup. 1650 / dir. 1300 / inf. 1250 / esq. 1300;
//              cabeçalho 500, rodapé 420.
//
// Uso nos builds de caso (o rodapé é OBRIGATÓRIO, o timbre 2027 tem cabeçalho E rodapé):
//   const T = require("../../_nucleo/timbre/timbre_docx.js");
//   sections: [{ properties: { page: T.timbrePage() }, ...T.timbreSecao(docx), children: [...] }]
// ou, no formato antigo:
//   headers: T.timbreHeaders(docx), footers: T.timbreFooters(docx)
//
// Reprodução de casos anteriores a 16/12/2026: timbre_docx_2026_legado.js (fundo A4).
const fs = require("fs");
const path = require("path");

const LOGO = path.join(__dirname, "assets", "timbre_logo_2027.png");
const DOURADO = "B8955A";
const FONTE_TIMBRE = "Calibri";

// Geometria do Timbrado_Eixo_2027.docx (auditada em 16/12/2026), sem ajuste: o texto já
// começa abaixo do fio do cabeçalho e termina acima do fio do rodapé.
const OFICIAL = { top: 1650, right: 1300, bottom: 1250, left: 1300, header: 500, footer: 420 };
const TOP_SEGURO = OFICIAL.top;       // mantidos por compatibilidade com builds antigos
const BOTTOM_SEGURO = OFICIAL.bottom;

const MANCHA_DXA = 11906 - OFICIAL.right - OFICIAL.left; // 9306
const MANCHA_PX = Math.round((MANCHA_DXA / 1440) * 96);  // 620 px @96dpi
const ALTURA_UTIL_DXA = 16838 - OFICIAL.top - OFICIAL.bottom; // 13938 (~929 px)

// Texto do rodapé, literal do arquivo oficial (confere com _nucleo/escritorio.json).
const RODAPE_L1 = "Eixo Propriedade Intelectual Ltda.     CNPJ 43.694.240/0001-46     Rua Doutor Carlos Corrêa, 141, sala 503, Agronômica, Florianópolis/SC, CEP 88025-250";
const RODAPE_L2 = "eixointelectual.com.br     contato@eixointelectual.com.br     (48) 98429-9339";

function timbrePage(overrides = {}) {
  return {
    size: { width: 11906, height: 16838 },
    margin: { ...OFICIAL, gutter: 0, ...overrides },
  };
}

const fonte = { ascii: FONTE_TIMBRE, hAnsi: FONTE_TIMBRE, cs: FONTE_TIMBRE, eastAsia: FONTE_TIMBRE };

// docxLib = objeto do require("docx") do build chamador (evita dupla instalação do pacote)
function timbreHeaders(docxLib) {
  const { Header, Paragraph, ImageRun, TextRun, TabStopType, BorderStyle } = docxLib;
  return {
    default: new Header({
      children: [
        new Paragraph({
          border: { bottom: { style: BorderStyle.SINGLE, color: DOURADO, size: 6, space: 8 } },
          tabStops: [{ type: TabStopType.RIGHT, position: 9026 }],
          spacing: { after: 0 },
          children: [
            new ImageRun({
              type: "png",
              data: fs.readFileSync(LOGO),
              transformation: { width: Math.round(1123950 / 9525), height: Math.round(466725 / 9525) }, // 118 x 49 px
            }),
            new TextRun({ text: "\tMarcas, patentes e software", font: fonte, bold: true, color: DOURADO, characterSpacing: 20, size: 18 }),
          ],
        }),
      ],
    }),
  };
}

function timbreFooters(docxLib) {
  const { Footer, Paragraph, TextRun, AlignmentType, BorderStyle } = docxLib;
  const run = (text) => new TextRun({ text, font: fonte, color: "000000", size: 15 });
  return {
    default: new Footer({
      children: [
        new Paragraph({
          border: { top: { style: BorderStyle.SINGLE, color: DOURADO, size: 4, space: 6 } },
          spacing: { after: 0 },
          alignment: AlignmentType.CENTER,
          children: [run(RODAPE_L1)],
        }),
        new Paragraph({ spacing: { after: 0 }, alignment: AlignmentType.CENTER, children: [run(RODAPE_L2)] }),
      ],
    }),
  };
}

// Atalho: { headers, footers } para espalhar na seção.
function timbreSecao(docxLib) {
  return { headers: timbreHeaders(docxLib), footers: timbreFooters(docxLib) };
}

module.exports = {
  timbreHeaders, timbreFooters, timbreSecao, timbrePage,
  MANCHA_DXA, MANCHA_PX, ALTURA_UTIL_DXA, LOGO, DOURADO, OFICIAL, TOP_SEGURO, BOTTOM_SEGURO,
  VERSAO: "2027",
};
