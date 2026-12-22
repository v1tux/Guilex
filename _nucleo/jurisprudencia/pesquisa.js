// Pesquisa do JURIS: SEMPRE começa fora de casa (STJ oficial + JusBrasil), nunca nas
// nossas peças. Mostra opções com letra para Guilherme escolher; cada escolha vira
// aprendizado (aprendiz.js) e o aprovado entra no acervo pronto para o build.
//   pesquisar "<tese>" --modulo X --caso <pasta do caso> [--n 6]
//   anexar <juris_opcoes.json> <jusbrasil.json>      (resultado do pesquisador-juris)
//   decidir <juris_opcoes.json> --aprovar A,C --recusar B:motivo,D:motivo --por Guilherme [--polo A:convivencia]
//   corrigir <id> --por Guilherme --motivo "..."     (discorda de escolha automática)
//   aprendizado                                      (o que aprendeu + nível + concordância)
//   autonomia ligar|desligar --por Guilherme
const fs = require("fs");
const path = require("path");
const AP = require("./aprendiz.js");

const IDX = path.join(__dirname, "stj_marcas.json");
const ACERVO = path.join(__dirname, "acervo.json");
const HOJE = () => new Date().toISOString().slice(0, 10);
const LETRAS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
const MOTIVOS = ["antigo", "agravo-sumula7", "fora-do-tema", "polo-contrario", "fraco", "repetido", "fonte-ruim", "outro"];

const semAcento = (s) => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
const STOP = new Set("a o os as de da do das dos e em no na nos nas um uma por para com que se ao aos sua seu suas seus ou mais sobre entre pelo pela pelos pelas nao sem como ser sao ja tem ter este esta isso essa esse quando".split(" "));
const raiz = (w) => w.replace(/(coes|soes)$/, "c").replace(/(cao|sao)$/, "c").replace(/(mente)$/, "").replace(/(ais|eis)$/, "").replace(/(es|s)$/, "").slice(0, 7);
const tokens = (s) => semAcento(s).split(/[^a-z0-9]+/).filter((w) => w.length > 2 && !STOP.has(w)).map(raiz);

// Polo pela ementa: heurística assumida como palpite. Guilherme corrige na decisão
// (--polo A:protecao) e a correção fica no acervo.
function poloEstimado(ementa) {
  const e = semAcento(ementa);
  const conv = (e.match(/conviv|coexist|marca fraca|marcas fracas|evocativ|uso comum|mitigac|baixo poder distintivo|nao ha (risco de )?confus|ausencia de confus|inexistencia de confus|especialidade/g) || []).length;
  const prot = (e.match(/colidencia|imitac|reproduc|contrafac|abstenc|uso indevido|parasit|diluic|alto renome|notoriamente conhecid|risco de confus|possibilidade de confus|exclusividade|nulidade do registro|trade dress|conjunto.imagem|concorrencia desleal|aproveitamento parasit/g) || []).length;
  if (conv >= prot + 2) return "convivencia";
  if (prot >= conv + 2) return "protecao";
  return "incerto";
}

function bm25(docs, q) {
  const N = docs.length, df = new Map(), k1 = 1.4, b = 0.75;
  const toks = docs.map((d) => tokens(d.ementa));
  const media = toks.reduce((s, t) => s + t.length, 0) / Math.max(1, N);
  for (const t of toks) for (const w of new Set(t)) df.set(w, (df.get(w) || 0) + 1);
  const qs = [...new Set(tokens(q))];
  return toks.map((t) => {
    const tf = new Map(); for (const w of t) tf.set(w, (tf.get(w) || 0) + 1);
    let s = 0;
    for (const w of qs) {
      const f = tf.get(w); if (!f) continue;
      const idf = Math.log(1 + (N - df.get(w) + 0.5) / (df.get(w) + 0.5));
      s += idf * (f * (k1 + 1)) / (f + k1 * (1 - b + b * t.length / media));
    }
    return s;
  });
}

function jaDecidido(numero, tribunal) {
  const d = AP.decisoes().filter((x) => x.numero === numero && x.tribunal === tribunal && x.decisao !== "preterido");
  return d.length ? d[d.length - 1] : null;
}

function montarOpcao(a, modulo, modelo) {
  const op = { ...a, polo_estimado: a.polo_estimado || poloEstimado(a.ementa) };
  const pv = AP.prever(op, modulo, modelo);
  const jd = jaDecidido(op.numero, op.tribunal);
  let p = pv.p;
  if (jd && p != null) p = jd.decisao === "aprovado" ? Math.max(p, 0.9) : Math.min(p, 0.1);
  op.previsao = { p, porque: pv.porque };
  op.tracos = pv.tracos;
  op.ja_decidido = jd ? { decisao: jd.decisao, motivo: jd.motivo || null, data: jd.data, caso: jd.caso } : null;
  return op;
}

function pesquisar(tese, { modulo, caso, n = 6 }) {
  if (!fs.existsSync(IDX)) throw new Error("índice do STJ ausente: rode node _nucleo/jurisprudencia/stj_coletor.js");
  if (!AP.tracos({}, modulo).modulo || !(modulo in { manis: 1, rex: 1, cump: 1, opus: 1, nullus: 1, notfy: 1, viability: 1 })) throw new Error("--modulo obrigatório (manis, opus, nullus, cump, notfy, rex, viability)");
  if (!caso) throw new Error("--caso obrigatório (pasta em casos/)");
  const idx = JSON.parse(fs.readFileSync(IDX, "utf-8"));
  // sem número não há como citar: fica fora das opções
  const docs = idx.acordaos.filter((a) => /[1-9]/.test(a.numero) && (a.ramo === "marca" || /concorr|nome empresarial/i.test(tese)));
  const s = bm25(docs, tese);
  const max = Math.max(...s, 1e-9);
  const modelo = AP.treinar();
  const nivel = AP.nivelAtual();
  // relevância manda; o aprendizado reordena dentro do que é relevante
  const cand = docs.map((a, i) => ({ a, r: s[i] / max })).filter((x) => x.r >= 0.35).sort((x, y) => y.r - x.r).slice(0, 60);
  const porProcesso = new Map(); // AgInt, EDcl e REsp do mesmo processo: fica o mais recente
  for (const { a, r } of cand) {
    const op = montarOpcao(a, modulo, modelo);
    op.relevancia = +r.toFixed(2);
    op.nota_final = nivel === "aprendiz" || op.previsao.p == null ? r : 0.6 * r + 0.4 * op.previsao.p;
    const k = a.numero, atual = porProcesso.get(k);
    if (!atual || (op.julgamento || "") > (atual.julgamento || "")) porProcesso.set(k, op);
  }
  const opcoes = [...porProcesso.values()].sort((x, y) => y.nota_final - x.nota_final).slice(0, n)
    .map((op, i) => ({ letra: LETRAS[i], ...op }));
  const pasta = path.resolve(caso);
  fs.mkdirSync(pasta, { recursive: true });
  const saida = { caso: path.basename(pasta), modulo, tese, criado_em: HOJE(), nivel, opcoes };
  const arq = path.join(pasta, "juris_opcoes.json");
  fs.writeFileSync(arq, JSON.stringify(saida, null, 2) + "\n", "utf-8");
  if (nivel === "decide") autoDecidir(arq);
  escreverCartoes(arq);
  return arq;
}

function anexar(arqOpcoes, arqExtra) {
  const o = JSON.parse(fs.readFileSync(arqOpcoes, "utf-8"));
  const extra = JSON.parse(fs.readFileSync(arqExtra, "utf-8"));
  const modelo = AP.treinar();
  for (const e of Array.isArray(extra) ? extra : [extra]) {
    for (const k of ["tribunal", "classe", "numero", "ementa", "url"]) if (!e[k]) throw new Error(`opção do JusBrasil sem ${k}: não entra (ementa e link são obrigatórios)`);
    // JusBrasil sem login mascara o número ("REsp XXXXX SP"): sem número não se cita
    if (/X{3,}/i.test(e.numero) || !/\d{3,}/.test(e.numero)) throw new Error(`número mascarado (${e.numero}): o JusBrasil só mostra o número com login; peça a Guilherme para entrar no JusBrasil no Chrome dele`);
    if (o.opcoes.some((x) => x.numero === e.numero && x.tribunal === e.tribunal)) continue;
    const op = montarOpcao({ fonte: "jusbrasil", ...e }, o.modulo, modelo);
    o.opcoes.push({ letra: LETRAS[o.opcoes.length], ...op });
  }
  fs.writeFileSync(arqOpcoes, JSON.stringify(o, null, 2) + "\n", "utf-8");
  escreverCartoes(arqOpcoes);
}

const fmtNum = (n) => /^\d+$/.test(n) ? Number(n).toLocaleString("pt-BR") : n;
const br = (d) => (d ? d.split("-").reverse().join("/") : "s/d");
const titulo = (s) => String(s || "").toLowerCase().replace(/(^|\s)(\S)/g, (m, a, b) => a + b.toUpperCase()).replace(/\b(Da|De|Do|Das|Dos|E)\b/g, (m) => m.toLowerCase());

function escreverCartoes(arq) {
  const o = JSON.parse(fs.readFileSync(arq, "utf-8"));
  const L = [`# Opções de jurisprudência: ${o.caso}`, "", `**Tese:** ${o.tese}  `, `**Módulo:** ${o.modulo.toUpperCase()} | **Nível do JURIS:** ${o.nivel}`, ""];
  if (o.nivel === "aprendiz") L.push("_O JURIS ainda está aprendendo: mostra as opções sem recomendar._", "");
  for (const op of o.opcoes) {
    const rec = op.auto ? `APROVADO PELO JURIS (p ${(op.previsao.p * 100).toFixed(0)}%)` : op.previsao.p == null || o.nivel === "aprendiz" ? "" : op.previsao.p >= 0.5 ? `recomendo (${(op.previsao.p * 100).toFixed(0)}%)` : `não recomendo (${(op.previsao.p * 100).toFixed(0)}%)`;
    L.push(`## ${op.letra}) ${op.tribunal} ${op.classe} ${fmtNum(op.numero)}${rec ? "  ·  " + rec : ""}`);
    L.push(`${titulo(op.orgao)} · Rel. ${titulo(op.relator)} · julgado ${br(op.julgamento)} · ${op.veiculo || "publicação"} ${br(op.publicacao)} · polo estimado: **${op.polo_estimado}** · fonte: ${op.fonte}${op.lpi && op.lpi.length ? " · LPI " + op.lpi.join(", ") : ""}`);
    if (op.ja_decidido) L.push(`> Já decidido: **${op.ja_decidido.decisao}** em ${br(op.ja_decidido.data)} (${op.ja_decidido.caso})${op.ja_decidido.motivo ? ", motivo: " + op.ja_decidido.motivo : ""}`);
    for (const q of op.previsao.porque || []) if (o.nivel !== "aprendiz") L.push(`> ${q}`);
    L.push("", op.ementa.length > 1400 ? op.ementa.slice(0, 1400) + " (...) [ementa integral no JSON]" : op.ementa, "", `[fonte oficial](${op.url})`, "");
  }
  L.push("---", "Resposta esperada: letras aprovadas e recusadas, com o motivo da recusa quando der", `(motivos: ${MOTIVOS.join(", ")}). Ex.: \"A e C sim; B não, agravo-sumula7\".`);
  fs.writeFileSync(arq.replace(/\.json$/, ".md"), L.join("\n") + "\n", "utf-8");
}

function notaRodape(op) {
  const partes = [op.tribunal === "STJ" ? "STJ" : op.tribunal, `${op.classe} nº ${fmtNum(op.numero)}`];
  if (op.orgao) partes.push(titulo(op.orgao));
  if (op.relator) partes.push(`Rel. ${op.tribunal === "STJ" ? "Min." : "Des."} ${titulo(op.relator)}`);
  if (op.julgamento) partes.push(`j. ${br(op.julgamento)}`);
  if (op.publicacao) partes.push(`${op.veiculo || "publ."} ${br(op.publicacao)}`);
  return partes.join(", ") + ".";
}

function paraAcervo(op, o, status, por, polo) {
  const ac = JSON.parse(fs.readFileSync(ACERVO, "utf-8"));
  const dig = (s) => String(s).replace(/\D/g, "");
  const existente = ac.precedentes.find((p) => dig(p.numero) === dig(op.numero) && p.tribunal === op.tribunal);
  if (existente) { existente.usado_em = [...new Set([...(existente.usado_em || []), "aprovado de novo: " + o.caso])]; fs.writeFileSync(ACERVO, JSON.stringify(ac, null, 2) + "\n"); return existente.id; }
  const id = `${op.tribunal.toLowerCase()}-${semAcento(op.classe).replace(/[^a-z0-9]+/g, "-")}-${dig(op.numero)}`;
  ac.precedentes.push({
    id, tipo: "judicial", tribunal: op.tribunal, classe: op.classe, numero: fmtNum(op.numero), uf: op.uf || null,
    orgao: op.orgao ? titulo(op.orgao) : null, relator: op.relator ? titulo(op.relator) : null,
    julgamento: op.julgamento || null, publicacao: op.publicacao || null, veiculo: op.veiculo || null, caso: null,
    temas: [...new Set((o.tese.match(/[\wÀ-ú-]{5,}/g) || []).map(semAcento))].slice(0, 8), polo,
    tese: o.tese, ementa_citavel: op.ementa, ementa_integral: op.ementa, parafrase_padrao: null,
    nota_rodape: notaRodape(op), status,
    validacao: { por, data: HOJE(), base: `escolhido entre as opções do caso ${o.caso}` },
    usado_em: [o.caso], pesquisado_para: `${o.caso}, ${o.tese}`,
    conferencia_fonte: { status: op.fonte === "stj-oficial" ? "conferido" : "pendente", url: op.url, data: HOJE(), observacao: op.fonte === "stj-oficial" ? "Dados Abertos do STJ (espelho de acórdão)" : `veio do ${op.fonte}: conferir no tribunal antes de protocolar` },
    cuidados: null,
  });
  ac.atualizado_em = HOJE();
  fs.writeFileSync(ACERVO, JSON.stringify(ac, null, 2) + "\n", "utf-8");
  return id;
}

function decidir(arq, { aprovar = "", recusar = "", por, polo = "" }) {
  if (!por) throw new Error("decidir exige --por (quem decidiu)");
  const o = JSON.parse(fs.readFileSync(arq, "utf-8"));
  const aprov = new Set(aprovar.split(",").map((s) => s.trim().toUpperCase()).filter(Boolean));
  const recus = new Map(recusar.split(",").filter(Boolean).map((s) => { const [l, m] = s.split(":"); return [l.trim().toUpperCase(), (m || "outro").trim()]; }));
  const polos = new Map(polo.split(",").filter(Boolean).map((s) => { const [l, p] = s.split(":"); return [l.trim().toUpperCase(), p.trim()]; }));
  for (const l of [...aprov, ...recus.keys()]) if (!o.opcoes.some((x) => x.letra === l)) throw new Error(`letra ${l} não existe nas opções`);
  for (const m of recus.values()) if (!MOTIVOS.includes(m)) throw new Error(`motivo "${m}" fora da lista: ${MOTIVOS.join(", ")}`);
  const saida = [];
  for (const op of o.opcoes) {
    if (op.auto) continue; // escolha automática já registrada; discordar é com "corrigir"
    const decisao = aprov.has(op.letra) ? "aprovado" : recus.has(op.letra) ? "recusado" : "preterido";
    const poloFinal = polos.get(op.letra) || op.polo_estimado;
    const tracos = { ...op.tracos };
    if (polos.has(op.letra)) tracos.polo = AP.tracos({ ...op, polo_estimado: poloFinal }, o.modulo).polo;
    let id = null;
    if (decisao === "aprovado") {
      if (poloFinal === "incerto") throw new Error(`${op.letra}: polo incerto; informe --polo ${op.letra}:convivencia ou ${op.letra}:protecao`);
      id = paraAcervo(op, o, "validado_guilherme", por, poloFinal);
    }
    AP.registrar({ data: HOJE(), caso: o.caso, modulo: o.modulo, tese: o.tese, letra: op.letra, tribunal: op.tribunal, numero: op.numero, classe: op.classe,
      decisao, motivo: recus.get(op.letra) || null, por, nivel: o.nivel, previsto_p: op.previsao && op.previsao.p != null && o.nivel !== "aprendiz" ? +op.previsao.p.toFixed(3) : null, tracos, id_acervo: id });
    saida.push(`${op.letra}: ${decisao}${id ? " → " + id : ""}${recus.get(op.letra) ? " (" + recus.get(op.letra) + ")" : ""}`);
  }
  o.decidido_em = HOJE();
  fs.writeFileSync(arq, JSON.stringify(o, null, 2) + "\n", "utf-8");
  return saida;
}

function autoDecidir(arq) {
  const pol = AP.politica();
  const o = JSON.parse(fs.readFileSync(arq, "utf-8"));
  // escolhe como Guilherme escolhe: só os melhores, na quantidade que ele costuma aprovar por tese
  const limite = AP.quantosPorTese();
  const elegiveis = o.opcoes.filter((op) => op.previsao.p != null && op.previsao.p >= pol.limiar_auto && op.polo_estimado !== "incerto" && op.fonte === "stj-oficial")
    .sort((x, y) => y.nota_final - x.nota_final).slice(0, limite);
  for (const op of elegiveis) {
    const p = op.previsao.p;
    const id = paraAcervo(op, o, "validado_juris", "JURIS", op.polo_estimado);
    op.auto = { id, p };
    AP.registrar({ data: HOJE(), caso: o.caso, modulo: o.modulo, tese: o.tese, letra: op.letra, tribunal: op.tribunal, numero: op.numero, classe: op.classe,
      decisao: "aprovado", por: "JURIS", nivel: "decide", previsto_p: +p.toFixed(3), tracos: op.tracos, id_acervo: id });
  }
  fs.writeFileSync(arq, JSON.stringify(o, null, 2) + "\n", "utf-8");
}

function corrigir(id, { por, motivo }) {
  if (!por || !motivo) throw new Error("corrigir exige --por e --motivo");
  const ac = JSON.parse(fs.readFileSync(ACERVO, "utf-8"));
  const p = ac.precedentes.find((x) => x.id === id);
  if (!p) throw new Error("id inexistente: " + id);
  p.status = "suspenso";
  p.cuidados = `Suspenso por ${por} em ${HOJE()}: ${motivo}`;
  fs.writeFileSync(ACERVO, JSON.stringify(ac, null, 2) + "\n", "utf-8");
  const auto = AP.decisoes().find((d) => d.id_acervo === id && d.por === "JURIS");
  AP.registrar({ data: HOJE(), caso: auto ? auto.caso : null, modulo: auto ? auto.modulo : null, tribunal: p.tribunal, numero: String(p.numero).replace(/\D/g, ""), classe: p.classe,
    decisao: "recusado", motivo: "outro", obs: motivo, por, corrige_auto: !!auto, previsto_p: auto ? auto.previsto_p : null, tracos: auto ? auto.tracos : null, id_acervo: id });
  // freio: discordou de 2 das últimas 10 escolhas automáticas → volta a sugerir
  const pol = AP.politica();
  const autos = AP.decisoes().filter((d) => d.por === "JURIS").slice(-10).map((d) => d.id_acervo);
  const discord = AP.decisoes().filter((d) => d.corrige_auto && autos.includes(d.id_acervo)).length;
  if (pol.nivel === "decide" && discord >= pol.discordancias_desliga) {
    pol.nivel = "sugere";
    pol.historico.push({ data: HOJE(), evento: "desligou sozinho", motivo: `${discord} correções nas últimas 10 escolhas automáticas` });
    AP.gravarPolitica(pol);
    return `${id} suspenso. AUTONOMIA DESLIGADA: ${discord} correções recentes; o JURIS volta a só sugerir.`;
  }
  return `${id} suspenso e registrado como discordância.`;
}

function autonomia(acao, { por }) {
  if (por !== "Guilherme") throw new Error("autonomia só liga/desliga com --por Guilherme");
  const pol = AP.politica();
  if (acao === "desligar") { pol.nivel = "sugere"; pol.historico.push({ data: HOJE(), evento: "desligada", por }); AP.gravarPolitica(pol); return "Autonomia desligada: o JURIS volta a só sugerir."; }
  if (acao !== "ligar") throw new Error("use: autonomia ligar|desligar");
  const r = AP.podeLigar(pol);
  if (!r.ok) throw new Error("ainda não: " + r.faltas.join("; "));
  pol.nivel = "decide"; pol.historico.push({ data: HOJE(), evento: "ligada", por, concordancia: r.concordancia }); AP.gravarPolitica(pol);
  return `Autonomia LIGADA por ${por}. Concordância ${(r.concordancia.taxa * 100).toFixed(0)}% em ${r.concordancia.medidas} previsões. O JURIS aprova sozinho o que tiver p >= ${pol.limiar_auto}; tudo o que ele escolher aparece marcado na entrega.`;
}

function aprendizado() {
  const pol = AP.politica(), ds = AP.decisoes();
  const humanas = ds.filter((d) => d.por !== "JURIS" && d.decisao !== "preterido");
  const c = AP.concordancia(pol, ds), r = AP.podeLigar(pol, ds);
  const L = [`Nível: ${AP.nivelAtual(pol, ds)} | decisões de Guilherme: ${humanas.length} (aprovou ${humanas.filter((d) => d.decisao === "aprovado").length}) | escolhas automáticas: ${ds.filter((d) => d.por === "JURIS").length}`,
    `Concordância nas últimas ${pol.janela}: ${c.taxa == null ? "sem medida ainda" : `${c.acertos}/${c.medidas} (${(c.taxa * 100).toFixed(0)}%)`}`,
    `Pode ligar a autonomia? ${r.ok ? "SIM (Guilherme decide: juris.js autonomia ligar --por Guilherme)" : "não: " + r.faltas.join("; ")}`, "", "O que aprendeu:"];
  const res = AP.resumo();
  L.push(...(res.length ? res.map((x) => "  · " + x) : ["  (nada firme ainda: precisa de pelo menos 3 decisões por traço)"]));
  const motivos = {}; for (const d of ds) if (d.motivo) motivos[d.motivo] = (motivos[d.motivo] || 0) + 1;
  if (Object.keys(motivos).length) L.push("", "Motivos de recusa: " + Object.entries(motivos).sort((a, b) => b[1] - a[1]).map(([m, n]) => `${m} ${n}`).join(", "));
  return L.join("\n");
}

module.exports = { pesquisar, anexar, decidir, corrigir, autonomia, aprendizado, poloEstimado, escreverCartoes, MOTIVOS };
