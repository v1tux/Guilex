// JURIS, o plug-in de jurisprudencia do GuiLex.
// Uma fonte so (acervo.json) e duas portas:
//  1. API para os builds: J.ementa(id, modulo), J.nota(id, modulo), J.notas(modulo).
//     Recusa, por construcao, precedente que nao pode entrar na peca: candidato ainda
//     nao validado por Guilherme, suspenso, judicial no RéX, ou do polo contrario ao
//     do modulo (tese de convivencia numa oposicao, tese de protecao numa manifestacao).
//  2. CLI para o GuiLex e o revisor:
//       node juris.js buscar <termos> [--modulo manis]
//       node juris.js ver <id>
//       node juris.js conferir <peca.docx|.md|.txt|.pdf> --modulo opus
//       node juris.js pendentes
//       node juris.js adicionar <candidato.json>
//       node juris.js conferido <id> --url <url> [--divergente "o que nao bate"]
//       node juris.js validar <id> --por Guilherme   (so depois do OK dele no chat)
// Sem dependencias: o .docx e lido com um leitor de zip minimo (zlib nativo).
const fs = require("fs");
const path = require("path");
const zlib = require("zlib");
const { execFileSync } = require("child_process");

const ARQ = path.join(__dirname, "acervo.json");
const HOJE = () => new Date().toISOString().slice(0, 10);

// Polo esperado por modulo. "convivencia" = defende que as marcas podem coexistir
// (quem esta sendo atacado); "protecao" = defende a exclusividade do titular.
// Notfy tem os dois lados (notificacao x contranotificacao): so avisa, nao trava.
// Viability pesa os dois lados (risco do cliente e chance de convivência): só avisa, não trava.
const POLO_DO_MODULO = { manis: "convivencia", rex: "convivencia", cump: "convivencia", opus: "protecao", nullus: "protecao", notfy: null, viability: null };
const MODULOS = Object.keys(POLO_DO_MODULO);
// RéX: o INPI se convence pelas proprias decisoes (memoria do modulo). Judicial fica fora.
const TIPOS_VEDADOS = { rex: ["judicial"] };
const USAVEIS = ["validado_pelo_uso", "validado_guilherme", "validado_juris"];

function carregar() { return JSON.parse(fs.readFileSync(ARQ, "utf-8")); }
function gravar(acervo) {
  acervo.atualizado_em = HOJE();
  fs.writeFileSync(ARQ, JSON.stringify(acervo, null, 2) + "\n", "utf-8");
}
const digitos = (s) => String(s || "").replace(/\D/g, "");
const semAcento = (s) => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

function achar(id, acervo = carregar()) {
  const p = acervo.precedentes.find((x) => x.id === id);
  if (!p) throw new Error(`JURIS: precedente inexistente no acervo: ${id}`);
  return p;
}

// Por que este precedente nao pode entrar numa peca deste modulo? null = pode.
function impedimento(p, modulo, opcoes = {}) {
  if (!USAVEIS.includes(p.status)) return `status "${p.status}": só entra depois de validado por Guilherme`;
  if (p.conferencia_fonte && p.conferencia_fonte.status === "divergente") return `conferência na fonte DIVERGENTE: ${p.conferencia_fonte.observacao || "ver acervo"}`;
  if (modulo) {
    if (!MODULOS.includes(modulo)) throw new Error(`JURIS: módulo desconhecido "${modulo}" (use ${MODULOS.join(", ")})`);
    // liberado_em: o tipo e vedado no modulo, mas o precedente ja saiu em peca assinada dele
    const liberado = (p.liberado_em || []).includes(modulo);
    if ((TIPOS_VEDADOS[modulo] || []).includes(p.tipo) && !liberado && !opcoes.permitirJudicial)
      return `precedente ${p.tipo} vedado no ${modulo.toUpperCase()} (o INPI se convence pelas próprias decisões); só com autorização expressa de Guilherme`;
    const esperado = POLO_DO_MODULO[modulo];
    if (esperado && p.polo && p.polo !== esperado && !opcoes.poloContrario)
      return `polo "${p.polo}" joga contra o cliente no ${modulo.toUpperCase()} (espera "${esperado}"); se for para distinguir o precedente, passe { poloContrario: "motivo" }`;
  }
  return null;
}

function usar(id, modulo, opcoes = {}) {
  if (!modulo) throw new Error(`JURIS: informe o módulo ao usar ${id}`);
  const p = achar(id);
  const imp = impedimento(p, modulo, opcoes);
  if (imp) throw new Error(`JURIS: ${id} não pode entrar na peça: ${imp}`);
  return p;
}
// Texto para quote(): a ementa citavel (ou a integral conferida). Nunca a de memoria.
function ementa(id, modulo, opcoes = {}) {
  const p = usar(id, modulo, opcoes);
  const t = opcoes.integral ? p.ementa_integral : (p.ementa_citavel || p.ementa_integral);
  if (!t) throw new Error(`JURIS: ${id} não tem ementa ${opcoes.integral ? "integral" : "citável"} no acervo; use J.parafrase() ou traga a ementa conferida`);
  return t;
}
function parafrase(id, modulo, opcoes = {}) {
  const p = usar(id, modulo, opcoes);
  if (!p.parafrase_padrao) throw new Error(`JURIS: ${id} não tem paráfrase padrão no acervo`);
  return p.parafrase_padrao;
}
function nota(id, modulo, opcoes = {}) { return usar(id, modulo, opcoes).nota_rodape; }
// Para criarPeca(BASE, { notasBase: { ...NOTAS_MANIS, ...J.notas("manis") } }):
// so os precedentes que este modulo pode usar, com chave = id do acervo.
function notas(modulo) {
  const out = {};
  for (const p of carregar().precedentes) if (!impedimento(p, modulo)) out[p.id] = p.nota_rodape;
  return out;
}

function buscar(termos, { modulo } = {}) {
  const qs = semAcento(termos).split(/\s+/).filter(Boolean);
  const todos = carregar().precedentes.map((p) => {
    const alvo = semAcento([p.id, p.tribunal, p.classe, p.numero, p.caso, p.tese, (p.temas || []).join(" "), p.relator].join(" "));
    const pontos = qs.filter((q) => alvo.includes(q)).length;
    return { p, pontos, impedimento: impedimento(p, modulo) };
  });
  // todos os termos primeiro; se nenhum item tiver todos, cai para qualquer termo
  const completos = todos.filter((x) => x.pontos === qs.length);
  const lista = !qs.length ? todos : completos.length ? completos : todos.filter((x) => x.pontos > 0);
  return lista.sort((a, b) => (!!a.impedimento - !!b.impedimento) || b.pontos - a.pontos);
}

// ---------- leitura da peca ----------
function lerZip(arquivo, nomes) {
  const b = fs.readFileSync(arquivo);
  let eocd = -1;
  for (let i = b.length - 22; i >= Math.max(0, b.length - 65557); i--) if (b.readUInt32LE(i) === 0x06054b50) { eocd = i; break; }
  if (eocd < 0) throw new Error("arquivo não é um .docx válido (zip sem diretório central)");
  let pos = b.readUInt32LE(eocd + 16);
  const total = b.readUInt16LE(eocd + 10);
  const out = {};
  for (let n = 0; n < total; n++) {
    const metodo = b.readUInt16LE(pos + 10), tam = b.readUInt32LE(pos + 20);
    const lNome = b.readUInt16LE(pos + 28), lExtra = b.readUInt16LE(pos + 30), lCom = b.readUInt16LE(pos + 32);
    const local = b.readUInt32LE(pos + 42);
    const nome = b.toString("utf8", pos + 46, pos + 46 + lNome);
    if (nomes.includes(nome)) {
      const ini = local + 30 + b.readUInt16LE(local + 26) + b.readUInt16LE(local + 28);
      const dados = b.subarray(ini, ini + tam);
      out[nome] = (metodo === 8 ? zlib.inflateRawSync(dados) : dados).toString("utf8");
    }
    pos += 46 + lNome + lExtra + lCom;
  }
  return out;
}
function xmlParaTexto(x) {
  return (x || "").replace(/<\/w:p>/g, "\n").replace(/<w:tab\/>/g, " ").replace(/<[^>]+>/g, "")
    .replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&");
}
function lerPeca(arquivo) {
  const ext = path.extname(arquivo).toLowerCase();
  if (ext === ".docx") {
    const z = lerZip(arquivo, ["word/document.xml", "word/footnotes.xml", "word/endnotes.xml"]);
    // a nota de rodape entra no ponto em que e chamada: assim a mencao "o STJ assentou"
    // enxerga o numero do precedente que esta na nota, e nao vira falso "sem lastro"
    const notasTxt = {};
    for (const [arq, tag] of [["word/footnotes.xml", "footnote"], ["word/endnotes.xml", "endnote"]]) {
      const re = new RegExp(`<w:${tag}\\b[^>]*w:id="(-?\\d+)"[^>]*>([\\s\\S]*?)</w:${tag}>`, "g");
      let m; while ((m = re.exec(z[arq] || ""))) notasTxt[tag + m[1]] = xmlParaTexto(m[2]).replace(/\s+/g, " ").trim();
    }
    const corpo = (z["word/document.xml"] || "").replace(/<w:(footnote|endnote)Reference\b[^>]*w:id="(-?\d+)"[^>]*\/>/g,
      (_, tag, id) => `<w:t> [nota: ${(notasTxt[tag + id] || "").replace(/[<>&]/g, " ")}] </w:t>`);
    return xmlParaTexto(corpo);
  }
  if (ext === ".pdf") {
    const py = "import fitz,sys\nsys.stdout.reconfigure(encoding='utf-8')\nprint('\\n'.join(p.get_text() for p in fitz.open(sys.argv[1])))";
    // Mac chama de python3, Windows de python
    let ultimo;
    for (const bin of ["python3", "python"]) {
      try { return execFileSync(bin, ["-c", py, arquivo], { encoding: "utf-8", maxBuffer: 64 << 20, stdio: ["ignore", "pipe", "pipe"] }); }
      catch (e) { ultimo = e; }
    }
    throw new Error("não consegui ler o PDF com Python (python3 + pymupdf): " + String((ultimo && ultimo.stderr) || ultimo).slice(0, 200));
  }
  return fs.readFileSync(arquivo, "utf-8");
}

// Citacoes com numero: classe processual seguida do numero. Mencao sem numero vira aviso.
const CLASSES = [
  "Agravo Interno no Recurso Especial", "Agravo Regimental no Recurso Especial", "Agravo em Recurso Especial",
  "Recurso Especial", "Recurso Extraordin[aá]rio", "Apela[cç][aã]o C[ií]vel", "Remessa Necess[aá]ria",
  "Agravo de Instrumento", "Embargos de Declara[cç][aã]o",
  "AgInt no AREsp", "AgInt no REsp", "AgRg no REsp", "AgRg no AREsp", "EDcl no REsp", "AREsp", "REsp", "ARE", "RE",
  "REOAC", "APELREEX", "AC", "AG", "AI", "ApCiv",
];
const RE_CITACAO = new RegExp(`\\b(${CLASSES.join("|")})\\b\\.?\\s*(?:n[ºo°.]*\\s*)?(\\d[\\d.\\-/]{2,}\\d)`, "g");
const RE_CNJ = /\b\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}\b/g;
const RE_GENERICA = /(jurisprud[eê]ncia|Superior Tribunal de Justi[cç]a|Supremo Tribunal Federal|Tribunal Regional Federal|Tribunal de Justi[cç]a|\bSTJ\b|\bSTF\b|\bTRF-?\s?\d)/gi;

function conferirTexto(texto, modulo) {
  const acervo = carregar();
  const porNumero = new Map();
  for (const p of acervo.precedentes) porNumero.set(digitos(p.numero), p);
  for (const f of acervo.fora_do_acervo || []) for (const d of (f.referencia.match(/\d[\d.\-/]{4,}\d/g) || [])) porNumero.set(digitos(d), { foraDoAcervo: f });
  const achados = new Map();
  const registrar = (bruto, num, idx) => {
    const d = digitos(num);
    if (d.length < 4 || achados.has(d)) return;
    const trecho = texto.slice(Math.max(0, idx - 90), idx + bruto.length + 40).replace(/\s+/g, " ").trim();
    achados.set(d, { citado: bruto.replace(/\s+/g, " ").trim(), trecho, p: porNumero.get(d) });
  };
  let m;
  while ((m = RE_CITACAO.exec(texto))) registrar(m[0], m[2], m.index);
  while ((m = RE_CNJ.exec(texto))) registrar(m[0], m[0], m.index);

  const res = { ok: [], bloqueios: [], avisos: [] };
  for (const a of achados.values()) {
    if (!a.p) { res.bloqueios.push({ ...a, motivo: "NÃO está no acervo: citação inédita ou número errado. Não entra sem validação de Guilherme (juris.js adicionar)." }); continue; }
    if (a.p.foraDoAcervo) { res.avisos.push({ ...a, motivo: `fora do acervo: ${a.p.foraDoAcervo.motivo}` }); continue; }
    const imp = impedimento(a.p, modulo);
    if (imp) {
      // polo contrario pode ser legitimo (distinguir o precedente da parte adversa): avisa, nao bloqueia
      if (/^polo /.test(imp)) res.avisos.push({ ...a, id: a.p.id, motivo: imp });
      else res.bloqueios.push({ ...a, id: a.p.id, motivo: imp });
      continue;
    }
    res.ok.push({ ...a, id: a.p.id });
    if (a.p.status === "validado_juris")
      res.avisos.push({ ...a, id: a.p.id, motivo: "ESCOLHIDO PELO JURIS SOZINHO (autonomia ligada): listar na entrega para Guilherme conferir" });
    if (!a.p.conferencia_fonte || a.p.conferencia_fonte.status !== "conferido")
      res.avisos.push({ ...a, id: a.p.id, motivo: "validado pelo uso, mas ainda sem conferência na fonte oficial (não bloqueia)" });
  }
  // menções a tribunal/jurisprudencia sem nenhum numero por perto: afirmação sem lastro?
  const semNumero = [];
  while ((m = RE_GENERICA.exec(texto))) {
    const janela = texto.slice(Math.max(0, m.index - 250), m.index + 400);
    RE_CITACAO.lastIndex = 0;
    if (!RE_CITACAO.test(janela) && !RE_CNJ.test(janela)) semNumero.push(texto.slice(Math.max(0, m.index - 60), m.index + 80).replace(/\s+/g, " ").trim());
    RE_CITACAO.lastIndex = 0; RE_CNJ.lastIndex = 0;
  }
  for (const s of [...new Set(semNumero)]) res.avisos.push({ citado: "(sem número)", trecho: s, motivo: "menção a tribunal/jurisprudência sem precedente identificado por perto; conferir se há nota de rodapé ou se é afirmação sem lastro" });
  return res;
}

// ---------- CLI ----------
function arg(nome) { const i = process.argv.indexOf("--" + nome); return i > 0 ? process.argv[i + 1] : undefined; }
function linhaCurta(p) {
  const dt = p.publicacao || p.julgamento || "s/data";
  return `${p.tribunal} ${p.classe} ${p.numero}${p.uf ? "/" + p.uf : ""}${p.caso ? " (" + p.caso + ")" : ""}, ${p.relator || "relator ?"}, ${dt}`;
}
function cli() {
  const [cmd, ...resto] = process.argv.slice(2).filter((x, i, a) => !x.startsWith("--") && !(i > 0 && a[i - 1].startsWith("--")));
  const modulo = arg("modulo");
  // fluxo novo: a pesquisa começa FORA de casa (STJ oficial + JusBrasil), nunca no acervo
  const PQ = require("./pesquisa.js");
  if (cmd === "pesquisar") {
    const arq = PQ.pesquisar(resto.join(" "), { modulo, caso: arg("caso"), n: +(arg("n") || 6) });
    return console.log(fs.readFileSync(arq.replace(/\.json$/, ".md"), "utf-8") + `\n(gravado em ${arq})`);
  }
  if (cmd === "anexar") { PQ.anexar(resto[0], resto[1]); return console.log(fs.readFileSync(resto[0].replace(/\.json$/, ".md"), "utf-8")); }
  if (cmd === "decidir") return console.log(PQ.decidir(resto[0], { aprovar: arg("aprovar"), recusar: arg("recusar"), por: arg("por"), polo: arg("polo") }).join("\n"));
  if (cmd === "corrigir") return console.log(PQ.corrigir(resto[0], { por: arg("por"), motivo: arg("motivo") }));
  if (cmd === "aprendizado") return console.log(PQ.aprendizado());
  if (cmd === "painel") {
    const PN = require("./painel.js");
    const [sub, a1, a2] = resto;
    if (sub === "exportar") return console.log(JSON.stringify(PN.exportar(a1)));
    if (sub === "estado") return console.log(PN.estado());
    if (sub === "aplicar") return console.log(PN.aplicar(a1, a2).join("\n"));
    if (sub === "quem") return console.log(PN.quem(a1, a2));
    throw new Error("uso: painel exportar|estado|aplicar|quem");
  }
  if (cmd === "autonomia") return console.log(PQ.autonomia(resto[0], { por: arg("por") }));
  if (cmd === "buscar") {
    const r = buscar(resto.join(" "), { modulo });
    if (!r.length) return console.log("Nada no acervo para esses termos. Precedente novo: pesquisador-juris → juris.js adicionar → validação de Guilherme.");
    for (const { p, impedimento: imp } of r) {
      console.log(`${imp ? "✖" : "✔"} ${p.id}\n   ${linhaCurta(p)}\n   polo: ${p.polo} | ${p.status} | fonte: ${p.conferencia_fonte?.status || "?"}\n   tese: ${p.tese}${imp ? "\n   IMPEDIDO: " + imp : ""}`);
    }
    return;
  }
  if (cmd === "ver") return console.log(JSON.stringify(achar(resto[0]), null, 2));
  if (cmd === "conferir") {
    if (!resto[0]) throw new Error("uso: conferir <arquivo> --modulo <modulo>");
    if (!modulo) throw new Error("conferir exige --modulo (a regra de polo e de tipo depende dele)");
    const r = conferirTexto(lerPeca(resto[0]), modulo);
    console.log(`JURIS, conferência de ${path.basename(resto[0])} (${modulo.toUpperCase()})\n`);
    console.log(`✔ Validados (${r.ok.length}):`); r.ok.forEach((a) => console.log(`   ${a.id}  ← "${a.citado}"`));
    console.log(`\n✖ BLOQUEIOS (${r.bloqueios.length}):`); r.bloqueios.forEach((a) => console.log(`   "${a.citado}": ${a.motivo}\n      …${a.trecho}…`));
    console.log(`\n⚠ Avisos (${r.avisos.length}):`); r.avisos.forEach((a) => console.log(`   "${a.citado}": ${a.motivo}${a.citado === "(sem número)" ? "\n      …" + a.trecho + "…" : ""}`));
    console.log(`\nVEREDITO JURIS: ${r.bloqueios.length ? "REPROVADA (item C do checklist)" : "APROVADA"}`);
    process.exitCode = r.bloqueios.length ? 1 : 0;
    return;
  }
  if (cmd === "pendentes") {
    const ac = carregar();
    const cand = ac.precedentes.filter((p) => !USAVEIS.includes(p.status));
    const semFonte = ac.precedentes.filter((p) => USAVEIS.includes(p.status) && p.conferencia_fonte?.status !== "conferido");
    console.log(`Esperando validação de Guilherme (${cand.length}):`);
    cand.forEach((p) => console.log(`   ${p.id} [${p.status}]\n      ${linhaCurta(p)}\n      tese: ${p.tese}\n      pesquisado para: ${p.pesquisado_para || "?"}`));
    console.log(`\nValidados pelo uso, sem conferência na fonte oficial (${semFonte.length}):`);
    semFonte.forEach((p) => console.log(`   ${p.id}${p.conferencia_fonte?.status === "divergente" ? "  ← DIVERGENTE" : ""}`));
    return;
  }
  if (cmd === "adicionar") {
    const novo = JSON.parse(fs.readFileSync(resto[0], "utf-8"));
    const itens = Array.isArray(novo) ? novo : [novo];
    const ac = carregar();
    const obrig = ["id", "tipo", "tribunal", "classe", "numero", "tese", "polo", "nota_rodape", "conferencia_fonte"];
    for (const n of itens) {
      const falta = obrig.filter((k) => !n[k]);
      if (falta.length) throw new Error(`${n.id || "?"}: faltam campos ${falta.join(", ")}`);
      if (!n.conferencia_fonte.url) throw new Error(`${n.id}: candidato sem URL da fonte oficial não entra nem na fila`);
      if (!n.ementa_integral && !n.ementa_citavel) throw new Error(`${n.id}: sem ementa copiada da fonte`);
      if (ac.precedentes.some((p) => p.id === n.id || digitos(p.numero) === digitos(n.numero))) throw new Error(`${n.id}: já existe no acervo (mesmo id ou número)`);
      n.status = "candidato"; // quem entra, entra como candidato. Sempre.
      n.validacao = null;
      n.usado_em = [];
      n.adicionado_em = HOJE();
      ac.precedentes.push(n);
      console.log(`+ ${n.id} (candidato, aguarda Guilherme)`);
    }
    gravar(ac);
    return;
  }
  if (cmd === "conferido") {
    const ac = carregar(), p = achar(resto[0], ac), url = arg("url"), div = arg("divergente");
    if (!url) throw new Error("conferido exige --url da fonte oficial");
    p.conferencia_fonte = { status: div ? "divergente" : "conferido", url, data: HOJE(), observacao: div || p.conferencia_fonte?.observacao || null };
    gravar(ac);
    return console.log(`${p.id}: fonte ${p.conferencia_fonte.status}`);
  }
  if (cmd === "validar") {
    const por = arg("por");
    if (!por) throw new Error("validar exige --por <nome> (só Guilherme valida precedente novo)");
    const ac = carregar(), p = achar(resto[0], ac);
    if (p.conferencia_fonte?.status === "divergente") throw new Error(`${p.id}: fonte divergente; corrija antes de validar`);
    p.status = "validado_guilherme";
    p.validacao = { por, data: HOJE(), base: arg("obs") || "validação expressa no chat" };
    gravar(ac);
    return console.log(`${p.id}: validado por ${por} em ${p.validacao.data}`);
  }
  console.log("uso: node juris.js pesquisar|anexar|decidir|corrigir|aprendizado|autonomia|buscar|ver|conferir|pendentes|adicionar|conferido|validar (ver README.md)");
}

module.exports = { carregar, buscar, usar, ementa, parafrase, nota, notas, impedimento, conferirTexto, lerPeca, POLO_DO_MODULO };
if (require.main === module) {
  try { cli(); } catch (e) { console.error(e.message); process.exitCode = 2; }
}
