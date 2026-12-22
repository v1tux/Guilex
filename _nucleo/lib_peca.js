// lib_peca.js | biblioteca comum de montagem de peças e relatórios timbrados do GuiLex
// Reconstruída em 13/10/2026 a partir do DOCX do MODELO v0 do ANALYSYS, para reproduzir
// a mesma formatação: A4, Arial 10,5, tabelas com bordas simples e cabeçalho cinza.
// Timbre e margens: Timbrado_Eixo_2027 (cabeçalho + rodapé), via _nucleo/timbre/timbre_docx.js
// (Guilherme, 16/12/2026).
//
// Uso:
//   const { criarPeca } = require("../_nucleo/lib_peca.js");
//   const p = criarPeca(__dirname, { figurasJson: "figuras.json" });
//   p.add(p.h1("1. SÍNTESE")); p.add(p.body("Texto..."));
//   p.assinatura();
//   p.salvar(__dirname + "/entrega/Peca.docx");
//
// Dados do escritório: lidos de _nucleo/escritorio.json quando existir; na falta de um campo,
// vale o bloco confirmado por Guilherme em 03/08/2026 (abaixo).
// Timbre: sempre o canônico de _nucleo/timbre/timbre_docx.js (hoje, o 2027).
// Teste sem sobrescrever a entrega: PECA_SAIDA=/caminho/teste.docx node build.js
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType,
  BorderStyle, ShadingType, VerticalAlign, AlignmentType, Header, ImageRun,
  HorizontalPositionRelativeFrom, VerticalPositionRelativeFrom,
  HorizontalPositionAlign, VerticalPositionAlign, TextWrappingType,
} = require("docx");

const NUCLEO = __dirname;
const FONTE = "Arial";
const TAM = 21;            // meia-pontos: 10,5 pt
const CINZA = "DDDDDD";    // sombreado padrão (cabeçalho de tabela, rótulos)
const TIMBRE = require("./timbre/timbre_docx.js");
const LARGURA_UTIL = TIMBRE.MANCHA_DXA; // twips: largura útil do timbre vigente (2027: 9306)

const PADRAO_ESCRITORIO = {
  advogado: "Guilherme Stefanello",
  titulo: "Advogado",
  oab: "OAB/SC 61.362-A | OAB/PR 102.296",
  email: "contato@eixointelectual.com.br",
  cidade: "Florianópolis/SC",
};

function lerJson(arq) {
  try { return JSON.parse(fs.readFileSync(arq, "utf8")); } catch { return null; }
}

// Aceita escritorio.json em formatos diferentes; só usa o campo se for texto.
function dadosEscritorio() {
  const j = lerJson(path.join(NUCLEO, "escritorio.json")) || {};
  const pega = (...caminhos) => {
    for (const c of caminhos) {
      const v = c.split(".").reduce((o, k) => (o == null ? undefined : o[k]), j);
      if (typeof v === "string" && v.trim()) return v.trim();
    }
    return undefined;
  };
  const oabSc = pega("oab_sc", "advogado.oab_sc", "responsible_lawyer.oab_sc");
  const oabPr = pega("oab_pr", "advogado.oab_pr", "responsible_lawyer.oab_pr");
  return {
    advogado: pega("advogado.nome", "advogado", "nome_advogado", "responsible_lawyer.name") || PADRAO_ESCRITORIO.advogado,
    titulo: pega("advogado.titulo", "titulo", "responsible_lawyer.professional_title") || PADRAO_ESCRITORIO.titulo,
    oab: pega("oab", "advogado.oab") || (oabSc && oabPr ? `OAB/SC ${oabSc} | OAB/PR ${oabPr}` : PADRAO_ESCRITORIO.oab),
    email: pega("email", "escritorio.email", "office.email") || PADRAO_ESCRITORIO.email,
    cidade: pega("cidade", "escritorio.cidade", "office.city_state") || PADRAO_ESCRITORIO.cidade,
  };
}

function criarPeca(dirPeca, opcoes = {}) {
  const filhos = [];
  const esc = dadosEscritorio();
  const figuras = opcoes.figurasJson ? lerJson(path.join(dirPeca, opcoes.figurasJson)) || {} : {};
  const usadas = [];
  const notas = [];

  // ---------------------------------------------------------------- texto
  const R = (texto, o = {}) => new TextRun({
    text: String(texto), font: FONTE, size: o.size || TAM,
    bold: o.bold, italics: o.italics, underline: o.underline ? {} : undefined, color: o.color,
  });
  const runs = (x) => (Array.isArray(x) ? x : [typeof x === "string" ? R(x) : x]);
  const P = (filhosP, o = {}) => new Paragraph({
    children: runs(filhosP), alignment: o.alignment || AlignmentType.JUSTIFIED,
    spacing: o.spacing || { after: 160, line: 276 }, indent: o.indent,
    keepNext: o.keepNext, keepLines: o.keepLines,
  });
  const body = (t) => P(runs(t), { spacing: { after: 160, line: 276 } });
  const item = (t) => P(runs(t), { spacing: { after: 160, line: 276 }, indent: { left: 566 } });
  const center = (filhosP, o = {}) => new Paragraph({
    children: runs(filhosP), alignment: AlignmentType.CENTER, spacing: o.spacing || { after: 160 },
  });
  const titulo = (t, size, antes, depois) => new Paragraph({
    children: [R(t, { bold: true, size })], keepNext: true, spacing: { before: antes, after: depois },
  });
  const h1 = (t) => titulo(t, TAM, 320, 200);
  const h2 = (t) => titulo(t, 20, 260, 180);
  const espaco = () => new Paragraph({ children: [R("")], spacing: { after: 240 } });

  // ---------------------------------------------------------------- tabelas
  const borda = { style: BorderStyle.SINGLE, size: 4 };
  // cell(texto, { w, bold, centered, shade: true|"RRGGBB", size, italics })
  // Quebras de linha (\n) viram parágrafos separados dentro da célula.
  const cell = (texto, o = {}) => {
    const partes = String(texto).split("\n");
    const varias = partes.length > 1;
    return new TableCell({
      width: o.w ? { size: o.w, type: WidthType.DXA } : undefined,
      borders: { top: borda, left: borda, bottom: borda, right: borda },
      shading: o.shade ? { fill: o.shade === true ? CINZA : o.shade, type: ShadingType.CLEAR } : undefined,
      margins: { top: 70, bottom: 70, left: 110, right: 110 },
      verticalAlign: VerticalAlign.CENTER,
      children: partes.map((t) => new Paragraph({
        alignment: o.centered ? AlignmentType.CENTER : AlignmentType.LEFT,
        spacing: { after: varias ? 40 : 0, line: 240 },
        children: [new TextRun({ text: t, font: FONTE, size: o.size || 18, bold: !!o.bold, italics: !!o.italics })],
      })),
    });
  };
  const linha = (celulas, o = {}) => new TableRow({ children: celulas, cantSplit: true, tableHeader: !!o.header });
  const tabela = (larguras, linhas) => new Table({
    width: { size: larguras.reduce((a, b) => a + b, 0), type: WidthType.DXA },
    columnWidths: larguras,
    rows: linhas,
  });

  // ---------------------------------------------------------------- figuras
  // figuras.json: { "chave": { "arquivo": "prints/x.png", "legenda": "...", "largura": 560, "altura": 320 } }
  let nFig = 0;
  const figura = (chave) => {
    const f = figuras[chave];
    if (!f) throw new Error(`Figura "${chave}" não está em ${opcoes.figurasJson}`);
    const arq = path.join(dirPeca, f.arquivo);
    nFig += 1;
    usadas.push({ chave, numero: nFig, arquivo: f.arquivo, legenda: f.legenda || "" });
    filhos.push(new Paragraph({
      alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 60 },
      children: [new ImageRun({
        type: path.extname(arq).slice(1).toLowerCase().replace("jpeg", "jpg"),
        data: fs.readFileSync(arq),
        transformation: { width: f.largura || 560, height: f.altura || 320 },
      })],
    }));
    filhos.push(center([R(`Figura ${nFig}. ${f.legenda || ""}`.trim(), { size: 18, italics: true })], { spacing: { after: 240 } }));
    return nFig;
  };
  const nota = (t) => notas.push(String(t));

  // ---------------------------------------------------------------- montagem
  const add = (x) => { filhos.push(x); return x; };

  const assinatura = (o = {}) => {
    const ano = o.ano || new Date().getFullYear();
    const data = o.data || `${esc.cidade}, ______ de ____________________ de ${ano}.`;
    add(new Paragraph({
      children: [R(data)], alignment: AlignmentType.RIGHT,
      keepNext: true, keepLines: true, spacing: { before: 320, after: 560 },
    }));
    add(new Paragraph({ children: [R("______________________________________________")], alignment: AlignmentType.CENTER, keepNext: true, spacing: { after: 60 } }));
    add(new Paragraph({ children: [R(`${esc.advogado}, ${esc.titulo}`, { bold: true })], alignment: AlignmentType.CENTER, keepNext: true, spacing: { after: 40 } }));
    add(new Paragraph({ children: [R(esc.oab, { size: 19 })], alignment: AlignmentType.CENTER, keepNext: true, spacing: { after: 40 } }));
    add(new Paragraph({ children: [R(esc.email, { size: 19 })], alignment: AlignmentType.CENTER }));
  };

  const salvar = async (destino) => {
    if (process.env.PECA_SAIDA) destino = process.env.PECA_SAIDA;
    const doc = new Document({
      styles: { default: { document: { run: { font: FONTE, size: TAM } } } },
      sections: [{
        properties: {
          page: TIMBRE.timbrePage(),
        },
        ...TIMBRE.timbreSecao(require("docx")),
        children: filhos,
      }],
    });
    fs.mkdirSync(path.dirname(destino), { recursive: true });
    fs.writeFileSync(destino, await Packer.toBuffer(doc));
    const manifesto = destino.replace(/\.docx$/i, "_manifesto.json");
    fs.writeFileSync(manifesto, JSON.stringify({ figuras: usadas, notas }, null, 2));
    console.log("Gerado:", destino);
    return destino;
  };

  return {
    R, P, body, h1, h2, center, item, espaco, cell, linha, tabela, add,
    assinatura, figura, nota, salvar, LARGURA_UTIL, escritorio: esc,
  };
}

module.exports = { criarPeca };
