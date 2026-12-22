// Biblioteca de montagem do relatório de viabilidade e do quadro comparativo (módulo VIABILITY).
// Formato copiado dos modelos aprovados (Relatorio_Viabilidade_BASEL.docx e
// Quadro_Comparativo_PRINCIPIUM.docx), auditados em 14/10/2026:
//   (página, margens, cabeçalho e rodapé: timbre Eixo 2027, obrigatório desde 16/12/2026);
//   Tahoma 12; corpo justificado com entrelinha 1,5; títulos do documento centralizados, negrito, 13 pt;
//   títulos de seção em negrito, 12 pt, entrelinha 1,15, 12 pt antes e 6 pt depois;
//   logotipos centralizados e pequenos (marca do cliente 7,5 cm; anteriores 3 a 5 cm);
//   assinatura centralizada em três linhas, sem data.
// Regras do prompt: negrito só nos títulos, todo o texto em preto, sem travessão nem hífen como pontuação.
const fs = require("fs");
const path = require("path");
const docxLib = require("docx");
const { Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, AlignmentType, BorderStyle, VerticalAlign, ShadingType } = docxLib;
const T = require("../_nucleo/timbre/timbre_docx.js");
const escritorio = require("../_nucleo/escritorio.json");

const MANCHA_DXA = T.MANCHA_DXA; // 9306 no timbre 2027
const FONTE = "Tahoma";
const PRETO = "000000";
const TRAVESSAO = /[–—]|\s-\s/;

function criarRelatorio(BASE) {
  const filhos = [];
  const avisos = [];
  const R = (t, o = {}) => {
    if (TRAVESSAO.test(t)) avisos.push("travessão ou hífen como pontuação: " + t.slice(0, 80));
    return new TextRun({ text: t, font: FONTE, size: 24, color: PRETO, ...o });
  };
  const add = (x) => { Array.isArray(x) ? filhos.push(...x) : filhos.push(x); };

  const titulo = (t) => add(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { line: 360 }, children: [R(t, { bold: true, size: 26 })] }));
  const body = (t) => add(new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { line: 360, after: 200 }, children: [R(t)] }));
  // item de lista com marcador (variações pesquisadas)
  const item = (t) => add(new Paragraph({ bullet: { level: 0 }, alignment: AlignmentType.JUSTIFIED, spacing: { line: 360, after: 0 }, children: [R(t)] }));
  const h1 = (t) => add(new Paragraph({ keepNext: true, spacing: { line: 276, before: 240, after: 120 }, children: [R(t, { bold: true })] }));
  const h2 = h1;
  const vazio = () => add(new Paragraph({ spacing: { line: 360 }, children: [R("")] }));

  // logotipo pelo tamanho real do arquivo, na largura pedida (cm), com legenda opcional
  // marca do cliente (com legenda) centralizada; marcas anteriores à esquerda, logo abaixo do título
  function logo(arquivo, larguraCm, legenda) {
    const arq = path.isAbsolute(arquivo) ? arquivo : path.join(BASE, arquivo);
    if (!fs.existsSync(arq)) throw new Error("logotipo não encontrado: " + arquivo);
    const dados = fs.readFileSync(arq);
    const { w, h } = dimensoes(dados);
    const wpx = Math.round((larguraCm / 2.54) * 96);
    add(new Paragraph({ keepNext: true, alignment: legenda ? AlignmentType.CENTER : AlignmentType.LEFT, spacing: { before: 60, after: 120 },
      children: [new ImageRun({ type: /\.jpe?g$/i.test(arq) ? "jpg" : "png", data: dados, transformation: { width: wpx, height: Math.round((h * wpx) / w) } })] }));
    if (legenda) add(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { line: 360, after: 120 }, children: [R(legenda, { size: 20 })] }));
  }

  // quadro comparativo: células em Tahoma 9, cabeçalho em negrito
  const borda = { style: BorderStyle.SINGLE, size: 4, color: PRETO };
  const bordas = { top: borda, bottom: borda, left: borda, right: borda };
  function celula(conteudo, w, o = {}) {
    const itens = Array.isArray(conteudo) ? conteudo : [conteudo];
    return new TableCell({
      width: { size: w, type: WidthType.DXA }, borders: bordas, verticalAlign: VerticalAlign.CENTER,
      shading: o.cabecalho ? { type: ShadingType.CLEAR, fill: "D9D9D9" } : undefined,
      margins: { top: 60, bottom: 60, left: 90, right: 90 },
      children: itens.map((it) => typeof it === "string"
        ? new Paragraph({ alignment: o.centro ? AlignmentType.CENTER : AlignmentType.LEFT, children: [R(it, { size: 18, bold: !!o.cabecalho })] })
        : it),
    });
  }
  function logoCelula(arquivo, larguraCm) {
    const arq = path.isAbsolute(arquivo) ? arquivo : path.join(BASE, arquivo);
    const dados = fs.readFileSync(arq);
    const { w, h } = dimensoes(dados);
    const wpx = Math.round((larguraCm / 2.54) * 96);
    return new Paragraph({ alignment: AlignmentType.CENTER, children: [new ImageRun({ type: /\.jpe?g$/i.test(arq) ? "jpg" : "png", data: dados, transformation: { width: wpx, height: Math.round((h * wpx) / w) } })] });
  }
  function quadro(larguras, cabecalho, linhas) {
    if (larguras.reduce((a, b) => a + b, 0) > MANCHA_DXA) throw new Error("quadro mais largo que a mancha");
    add(new Table({ columnWidths: larguras, width: { size: larguras.reduce((a, b) => a + b, 0), type: WidthType.DXA }, rows: [
      new TableRow({ tableHeader: true, cantSplit: true, children: cabecalho.map((t, i) => celula(t, larguras[i], { cabecalho: true, centro: true })) }),
      ...linhas.map((l) => new TableRow({ cantSplit: true, children: l.map((t, i) => celula(t, larguras[i])) })),
    ] }));
  }

  const AVISO_FINAL = (doc = "relatório") => `Este ${doc} não representa uma certeza sobre o resultado do pedido, mas um forte indicativo de tudo o que pode acontecer ao longo do processo, com base nos dados disponíveis na data da consulta. A decisão final sobre o registro é sempre do INPI.`;
  function avisoFinal(doc) { body(AVISO_FINAL(doc)); }

  // assinatura: dados SEMPRE de _nucleo/escritorio.json (regra absoluta 5 do CLAUDE.md)
  function assinatura() {
    const adv = escritorio.responsible_lawyer;
    const c = (t) => add(new Paragraph({ keepNext: true, alignment: AlignmentType.CENTER, spacing: { line: 360 }, children: [R(t)] }));
    vazio();
    c(adv.name.toUpperCase());
    c(adv.professional_title);
    c(`OAB/PR ${adv.oab_pr} e OAB/SC ${adv.oab_sc}`);
  }

  async function salvar(saidaDocx) {
    if (avisos.length) throw new Error("estilo: " + avisos.join(" | "));
    const doc = new Document({
      styles: { default: { document: { run: { font: FONTE, size: 24, color: PRETO } } } },
      sections: [{ properties: { page: T.timbrePage() }, ...T.timbreSecao(docxLib), children: filhos }],
    });
    const buf = await Packer.toBuffer(doc);
    fs.mkdirSync(path.dirname(saidaDocx), { recursive: true });
    fs.writeFileSync(saidaDocx, buf);
    console.log(`OK: ${path.basename(saidaDocx)} ${(buf.length / 1024).toFixed(0)} KB`);
  }

  return { R, add, titulo, body, item, h1, h2, vazio, logo, quadro, logoCelula, avisoFinal, assinatura, salvar, MANCHA_DXA };
}

// dimensões em pixels de PNG ou JPEG, sem dependência externa
function dimensoes(buf) {
  if (buf.readUInt32BE(0) === 0x89504e47) return { w: buf.readUInt32BE(16), h: buf.readUInt32BE(20) };
  let i = 2;
  while (i < buf.length) {
    const m = buf[i + 1], len = buf.readUInt16BE(i + 2);
    if (m >= 0xc0 && m <= 0xc3) return { h: buf.readUInt16BE(i + 5), w: buf.readUInt16BE(i + 7) };
    i += 2 + len;
  }
  throw new Error("formato de imagem não reconhecido");
}

module.exports = { criarRelatorio, MANCHA_DXA };
