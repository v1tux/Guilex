// O aprendiz do JURIS: aprende o gosto de Guilherme a partir das decisões dele.
// Modelo propositalmente simples e explicável (Naive Bayes sobre traços categóricos):
// cada recomendação vem com o PORQUÊ em linguagem de gente ("aprovou 7 de 8 REsp da
// 3ª Turma"), nunca um número mágico. Sem custo, sem LLM, roda em milissegundos.
//
// Níveis de autonomia (politica.json):
//   aprendiz  mostra as opções sem recomendar (menos de MIN_SUGERIR decisões)
//   sugere    recomenda e explica; Guilherme decide; a concordância é medida em silêncio
//   decide    o JURIS aprova sozinho o que tem p >= limiar. SÓ liga com o comando de
//             Guilherme e com a régua cumprida; desliga sozinho se ele discordar.
const fs = require("fs");
const path = require("path");

const ARQ_DEC = path.join(__dirname, "decisoes.jsonl");
const ARQ_POL = path.join(__dirname, "politica.json");
const POLITICA_PADRAO = {
  nivel: "aprendiz",
  min_sugerir: 10,          // decisões antes de começar a recomendar
  min_decidir: 30,          // decisões antes de poder ligar a autonomia
  janela: 20,               // últimas N previsões medidas
  concordancia_min: 0.9,    // acerto mínimo na janela para ligar
  limiar_auto: 0.85,        // p mínimo para aprovar sozinho
  discordancias_desliga: 2, // em 10 escolhas automáticas corrigidas, volta para "sugere"
  historico: [],
};
// Os traços não são independentes (REsp de mérito recente anda junto): somar tudo dá
// certeza falsa de 100%. Metade do peso deixa as probabilidades honestas.
const AMORTECE = 0.5;
const PESO = { aprovado: 1, recusado: 1, preterido: 0.5 }; // preterido = não escolhido entre as opções

function politica() {
  const p = fs.existsSync(ARQ_POL) ? JSON.parse(fs.readFileSync(ARQ_POL, "utf-8")) : {};
  return { ...POLITICA_PADRAO, ...p };
}
function gravarPolitica(p) { fs.writeFileSync(ARQ_POL, JSON.stringify(p, null, 2) + "\n", "utf-8"); }
function decisoes() {
  if (!fs.existsSync(ARQ_DEC)) return [];
  return fs.readFileSync(ARQ_DEC, "utf-8").split("\n").filter(Boolean).map((l) => JSON.parse(l));
}
function registrar(d) { fs.appendFileSync(ARQ_DEC, JSON.stringify(d) + "\n", "utf-8"); }

const POLO_DO_MODULO = { manis: "convivencia", rex: "convivencia", cump: "convivencia", opus: "protecao", nullus: "protecao", notfy: null, viability: null };

// Traços que Guilherme provavelmente pesa. Novos traços podem entrar aqui sem migrar nada:
// o modelo é recalculado do zero a partir do decisoes.jsonl a cada uso.
function tracos(op, modulo) {
  const ano = +(String(op.julgamento || op.publicacao || "").slice(0, 4)) || null;
  const idade = ano ? new Date().getFullYear() - ano : null;
  const c = String(op.classe || "");
  const esperado = POLO_DO_MODULO[modulo];
  return {
    tribunal: op.tribunal || "?",
    orgao: op.orgao || "?",
    classe: /^(AgInt|AgRg)/.test(c) ? "agravo-interno" : /EDcl/.test(c) ? "embargos" : /AREsp/.test(c) ? "aresp" : /^REsp/.test(c) ? "resp" : c || "?",
    idade: idade == null ? "?" : idade <= 3 ? "0-3 anos" : idade <= 7 ? "4-7 anos" : idade <= 12 ? "8-12 anos" : "13+ anos",
    relator: op.relator || "?",
    polo: !op.polo_estimado || op.polo_estimado === "incerto" || !esperado ? "incerto" : op.polo_estimado === esperado ? "a favor" : "contra",
    sumula7: /s[uú]mula\s*(n[ºo.]*\s*)?7\b|reexame (de|do conjunto) (fatos|f[aá]tico)/i.test(op.ementa || "") ? "barra na Súmula 7" : "mérito",
    fonte: op.fonte || "?",
    modulo,
  };
}
const ROTULO = {
  tribunal: (v) => `do ${v}`, orgao: (v) => `da ${v.toLowerCase()}`, classe: (v) => ({ "agravo-interno": "agravo interno", resp: "REsp", aresp: "AREsp", embargos: "embargos" }[v] || v),
  idade: (v) => `com ${v}`, relator: (v) => `relatados por ${v}`, polo: (v) => ({ "a favor": "a favor do cliente", contra: "contra o cliente", incerto: "de polo incerto" }[v]),
  sumula7: (v) => (v === "mérito" ? "que julgam o mérito" : "que barram na Súmula 7"), fonte: (v) => `vindos de ${v}`, modulo: (v) => `no ${v.toUpperCase()}`,
};

function treinar(lista = decisoes()) {
  const m = { A: 0, R: 0, cont: {} };
  for (const d of lista) {
    if (!d.tracos || !(d.decisao in PESO)) continue;
    const lado = d.decisao === "aprovado" ? "A" : "R";
    const w = PESO[d.decisao];
    m[lado] += w;
    for (const [k, v] of Object.entries(d.tracos)) {
      const c = (m.cont[k + "=" + v] ||= { A: 0, R: 0 });
      c[lado] += w;
    }
  }
  return m;
}

// p de aprovação + os dois traços que mais pesaram, com as contagens reais.
function prever(op, modulo, modelo = treinar()) {
  const tr = tracos(op, modulo);
  if (modelo.A + modelo.R === 0) return { p: null, porque: [], tracos: tr };
  let logit = Math.log((modelo.A + 1) / (modelo.R + 1));
  const contrib = [];
  for (const [k, v] of Object.entries(tr)) {
    const c = modelo.cont[k + "=" + v] || { A: 0, R: 0 };
    if (c.A + c.R === 0) continue;
    const l = Math.log(((c.A + 0.5) / (modelo.A + 1)) / ((c.R + 0.5) / (modelo.R + 1)));
    logit += AMORTECE * l;
    contrib.push({ k, v, l, c });
  }
  const p = 1 / (1 + Math.exp(-logit));
  const porque = contrib.sort((a, b) => Math.abs(b.l) - Math.abs(a.l)).slice(0, 2)
    .map(({ k, v, l, c }) => `${l > 0 ? "a favor" : "contra"}: aprovou ${fmt(c.A)} e recusou ${fmt(c.R)} precedentes ${ROTULO[k] ? ROTULO[k](v) : k + " " + v}`);
  return { p, porque, tracos: tr };
}
const fmt = (x) => (Number.isInteger(x) ? String(x) : x.toFixed(1));

// Concordância: das últimas N decisões em que havia previsão, em quantas o JURIS acertou?
function concordancia(pol = politica(), lista = decisoes()) {
  const medidas = lista.filter((d) => d.previsto_p != null && d.decisao !== "preterido" && d.por !== "JURIS").slice(-pol.janela);
  const acertos = medidas.filter((d) => (d.previsto_p >= 0.5) === (d.decisao === "aprovado")).length;
  return { medidas: medidas.length, acertos, taxa: medidas.length ? acertos / medidas.length : null };
}
function nivelAtual(pol = politica(), lista = decisoes()) {
  if (pol.nivel === "decide") return "decide";
  const humanas = lista.filter((d) => d.por !== "JURIS" && d.decisao !== "preterido").length;
  return humanas >= pol.min_sugerir ? "sugere" : "aprendiz";
}
function podeLigar(pol = politica(), lista = decisoes()) {
  const humanas = lista.filter((d) => d.por !== "JURIS" && d.decisao !== "preterido").length;
  const c = concordancia(pol, lista);
  const faltas = [];
  if (humanas < pol.min_decidir) faltas.push(`${humanas} de ${pol.min_decidir} decisões de Guilherme`);
  if (c.medidas < pol.janela) faltas.push(`${c.medidas} de ${pol.janela} previsões medidas`);
  else if (c.taxa < pol.concordancia_min) faltas.push(`concordância ${(c.taxa * 100).toFixed(0)}%, mínimo ${(pol.concordancia_min * 100).toFixed(0)}%`);
  return { ok: !faltas.length, faltas, concordancia: c, humanas };
}

// O que ele aprendeu, em frases: traços com pelo menos 3 decisões e tendência clara.
function resumo(modelo = treinar()) {
  const linhas = [];
  for (const [kv, c] of Object.entries(modelo.cont)) {
    const n = c.A + c.R; if (n < 3) continue;
    const taxa = c.A / n; if (taxa > 0.25 && taxa < 0.75) continue;
    const [k, v] = kv.split("=");
    linhas.push({ n, taxa, txt: `${taxa >= 0.75 ? "prefere" : "evita"} precedentes ${ROTULO[k] ? ROTULO[k](v) : kv} (aprovou ${fmt(c.A)} de ${fmt(n)})` });
  }
  return linhas.sort((a, b) => b.n - a.n).map((l) => l.txt);
}

// Mediana de aprovados por pesquisa decidida por Guilherme (entre 1 e 3).
function quantosPorTese(lista = decisoes()) {
  const porCaso = {};
  for (const d of lista) if (d.por !== "JURIS" && d.decisao === "aprovado") porCaso[d.caso + "|" + d.tese] = (porCaso[d.caso + "|" + d.tese] || 0) + 1;
  const v = Object.values(porCaso).sort((a, b) => a - b);
  if (!v.length) return 1;
  return Math.min(3, Math.max(1, v[Math.floor(v.length / 2)]));
}

module.exports = { quantosPorTese, politica, gravarPolitica, decisoes, registrar, tracos, treinar, prever, concordancia, nivelAtual, podeLigar, resumo, POLITICA_PADRAO };
