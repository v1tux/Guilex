// Coletor do STJ para o JURIS: baixa os "Espelhos de Acórdãos" do Portal de Dados Abertos
// do STJ (fonte OFICIAL, sem captcha, histórico desde 1989) e guarda só o que é direito
// marcário / propriedade industrial em stj_marcas.json. Incremental: cada arquivo mensal
// processado fica anotado em meta.processados e não é baixado de novo.
//   node _nucleo/jurisprudencia/stj_coletor.js            (atualiza)
//   node _nucleo/jurisprudencia/stj_coletor.js --status   (só mostra o que tem)
// O bruto (centenas de MB) nunca é gravado: cada arquivo é baixado, filtrado e descartado.
const fs = require("fs");
const path = require("path");
const zlib = require("zlib");

const API = "https://dadosabertos.web.stj.jus.br/api/3/action/package_show?id=";
// Direito privado (marca, concorrência desleal) julga na 3ª e 4ª Turma e na 2ª Seção.
const ORGAOS = ["espelhos-de-acordaos-terceira-turma", "espelhos-de-acordaos-quarta-turma", "espelhos-de-acordaos-segunda-secao"];
const SAIDA = path.join(__dirname, "stj_marcas.json");

const RE_PI = /\bmarcas?\b|marc[aá]ri|trade dress|\bINPI\b|propriedade industrial|concorr[eê]ncia desleal|nome empresarial|t[ií]tulo de estabelecimento|contrafa[cç]/i;
const RE_MARCA = /\bmarcas?\b|marc[aá]ri|trade dress|nome empresarial|t[ií]tulo de estabelecimento/i;

function carregarIndice() {
  if (!fs.existsSync(SAIDA)) return { meta: { fonte: "STJ, Portal de Dados Abertos, Espelhos de Acórdãos", processados: [], atualizado_em: null }, acordaos: [] };
  return JSON.parse(fs.readFileSync(SAIDA, "utf-8"));
}
const limpa = (s) => String(s || "").replace(/\s+/g, " ").trim();

// "LEG:FED LEI:009279 ANO:1996 ... ART:00124 INC:00019" -> ["124-XIX", ...]
function artigosLPI(refs) {
  const out = new Set();
  for (const r of refs || []) {
    if (!/LEI:009279/.test(r)) continue;
    for (const linha of r.split("\n")) {
      const art = linha.match(/ART:0*(\d+)/g) || [];
      const inc = (linha.match(/INC:0*(\d+)/) || [])[1];
      for (const a of art) out.add(a.replace(/ART:0*/, "") + (inc ? "-" + romano(+inc) : ""));
    }
  }
  return [...out];
}
function romano(n) {
  const t = [[10, "X"], [9, "IX"], [5, "V"], [4, "IV"], [1, "I"]]; let s = "";
  for (const [v, r] of t) while (n >= v) { s += r; n -= v; }
  return s;
}
function data(ddmmaaaa) { const m = String(ddmmaaaa || "").match(/(\d{2})\/(\d{2})\/(\d{4})/); return m ? `${m[3]}-${m[2]}-${m[1]}` : null; }

function filtrar(lista, orgaoSlug) {
  const out = [];
  for (const a of lista) {
    const ementa = a.ementa || "";
    const refs = a.referenciasLegislativas || [];
    const temLPI = refs.some((r) => /LEI:009279/.test(r));
    if (!temLPI && !RE_PI.test(ementa)) continue;
    const dec = String(a.dataDecisao || "");
    out.push({
      id: "stj-" + a.id,
      fonte: "stj-oficial",
      tribunal: "STJ",
      classe: limpa(a.siglaClasse),
      numero: String(a.numeroProcesso || ""),
      registro: a.numeroRegistro,
      orgao: limpa(a.nomeOrgaoJulgador),
      relator: limpa(a.ministroRelator),
      julgamento: dec.length === 8 ? `${dec.slice(0, 4)}-${dec.slice(4, 6)}-${dec.slice(6)}` : null,
      publicacao: data(a.dataPublicacao),
      veiculo: /DJE/i.test(a.dataPublicacao || "") ? "DJe" : /DJ/i.test(a.dataPublicacao || "") ? "DJ" : null,
      ramo: RE_MARCA.test(ementa) ? "marca" : "pi-outros",
      lpi: artigosLPI(refs),
      ementa: limpa(ementa),
      url: `https://processo.stj.jus.br/processo/pesquisa/?tipoPesquisa=tipoPesquisaNumeroRegistro&termo=${a.numeroRegistro}`,
      dataset: orgaoSlug,
    });
  }
  return out;
}

function jsonsDoZip(buf) {
  let eocd = -1;
  for (let i = buf.length - 22; i >= Math.max(0, buf.length - 65557); i--) if (buf.readUInt32LE(i) === 0x06054b50) { eocd = i; break; }
  let pos = buf.readUInt32LE(eocd + 16); const total = buf.readUInt16LE(eocd + 10); const out = [];
  for (let n = 0; n < total; n++) {
    const metodo = buf.readUInt16LE(pos + 10), tam = buf.readUInt32LE(pos + 20);
    const lN = buf.readUInt16LE(pos + 28), lE = buf.readUInt16LE(pos + 30), lC = buf.readUInt16LE(pos + 32), local = buf.readUInt32LE(pos + 42);
    const nome = buf.toString("utf8", pos + 46, pos + 46 + lN);
    if (nome.endsWith(".json")) {
      const ini = local + 30 + buf.readUInt16LE(local + 26) + buf.readUInt16LE(local + 28);
      const d = buf.subarray(ini, ini + tam);
      out.push(JSON.parse((metodo === 8 ? zlib.inflateRawSync(d) : d).toString("utf8")));
    }
    pos += 46 + lN + lE + lC;
  }
  return out;
}

async function baixar(url) {
  for (let t = 1; t <= 3; t++) {
    try {
      const r = await fetch(url);
      if (!r.ok) throw new Error("HTTP " + r.status);
      return Buffer.from(await r.arrayBuffer());
    } catch (e) { if (t === 3) throw e; await new Promise((ok) => setTimeout(ok, 3000 * t)); }
  }
}

async function main() {
  const idx = carregarIndice();
  if (process.argv.includes("--status")) {
    const m = idx.acordaos.filter((a) => a.ramo === "marca").length;
    return console.log(`${idx.acordaos.length} acórdãos de PI (${m} de marca), ${idx.meta.processados.length} arquivos processados, atualizado em ${idx.meta.atualizado_em}`);
  }
  const vistos = new Set(idx.acordaos.map((a) => a.id));
  const feitos = new Set(idx.meta.processados);
  let novos = 0;
  for (const org of ORGAOS) {
    const pac = await (await fetch(API + org)).json();
    for (const r of pac.result.resources) {
      const chave = org + "/" + r.name;
      if (feitos.has(chave) || !/\.(json|zip)$/i.test(r.name)) continue;
      let listas;
      try {
        const buf = await baixar(r.url);
        listas = /\.zip$/i.test(r.name) ? jsonsDoZip(buf) : [JSON.parse(buf.toString("utf8"))];
      } catch (e) {
        // arquivo do STJ corrompido ou download truncado: não trava o resto; tenta na próxima rodada
        idx.meta.falhas = { ...(idx.meta.falhas || {}), [chave]: `${new Date().toISOString().slice(0, 10)}: ${e.message.slice(0, 120)}` };
        fs.writeFileSync(SAIDA, JSON.stringify(idx), "utf-8");
        console.log(`${chave}: FALHOU (${e.message.slice(0, 80)}), segue`);
        continue;
      }
      if (idx.meta.falhas) delete idx.meta.falhas[chave];
      let n = 0;
      for (const l of listas) for (const a of filtrar(l, org)) if (!vistos.has(a.id)) { vistos.add(a.id); idx.acordaos.push(a); n++; }
      novos += n;
      idx.meta.processados.push(chave);
      idx.meta.atualizado_em = new Date().toISOString().slice(0, 10);
      fs.writeFileSync(SAIDA, JSON.stringify(idx) , "utf-8"); // grava a cada arquivo: queda no meio não perde o feito
      console.log(`${chave}: +${n}`);
    }
  }
  console.log(`fim: +${novos} novos, total ${idx.acordaos.length}`);
}
main().catch((e) => { console.error("coletor:", e.message); process.exitCode = 2; });
