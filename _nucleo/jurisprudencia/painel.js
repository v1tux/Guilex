// Ponte entre o JURIS e o Painel do Guilherme (página no claude.ai com banco próprio).
// O GuiLex (Claude Code) é quem conversa com o banco da página, pela ferramenta
// ArtifactData; este arquivo só prepara e interpreta os documentos:
//   painel exportar <juris_opcoes.json>              → <caso>/juris_painel.json  (doc pesquisas/<pid>)
//   painel estado                                     → _nucleo/jurisprudencia/painel_estado.json (doc painel/estado)
//   painel aplicar <juris_opcoes.json> <resposta.json> → decidir/corrigir com a resposta do Guilherme
//   painel quem <id> <nome>                           → associa o id do painel a uma pessoa (uma vez, com o Victor confirmando)
const fs = require("fs");
const path = require("path");
const AP = require("./aprendiz.js");
const PQ = require("./pesquisa.js");

const semAcento = (s) => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
function pidDe(o) {
  const slug = semAcento(o.tese).replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 48);
  return `${o.caso}--${slug}`.replace(/[^A-Za-z0-9_\-.~:@+]/g, "-").slice(0, 190);
}

function exportar(arq) {
  const o = JSON.parse(fs.readFileSync(arq, "utf-8"));
  const pid = pidDe(o);
  const doc = {
    pid, caso: o.caso, modulo: o.modulo, tese: o.tese, criado_em: o.criado_em, nivel: o.nivel,
    status: o.decidido_em ? "registrada" : "aberta",
    opcoes: o.opcoes.map((op) => ({
      letra: op.letra, tribunal: op.tribunal, classe: op.classe, numero: op.numero, orgao: op.orgao || null,
      relator: op.relator || null, julgamento: op.julgamento || null, publicacao: op.publicacao || null,
      veiculo: op.veiculo || null, polo_estimado: op.polo_estimado, fonte: op.fonte, lpi: op.lpi || [],
      ementa: op.ementa, url: op.url,
      p: o.nivel === "aprendiz" || !op.previsao || op.previsao.p == null ? null : +op.previsao.p.toFixed(2),
      porque: o.nivel === "aprendiz" ? [] : (op.previsao && op.previsao.porque) || [],
      ja_decidido: op.ja_decidido || null,
      auto: op.auto ? { id: op.auto.id } : null,
    })),
  };
  const saida = path.join(path.dirname(arq), "juris_painel.json");
  fs.writeFileSync(saida, JSON.stringify(doc, null, 2) + "\n", "utf-8");
  return { pid, saida, bytes: Buffer.byteLength(JSON.stringify(doc)) };
}

function estado() {
  const pol = AP.politica(), ds = AP.decisoes();
  const humanas = ds.filter((d) => d.por !== "JURIS" && d.decisao !== "preterido");
  const c = AP.concordancia(pol, ds), r = AP.podeLigar(pol, ds);
  const doc = {
    nivel: AP.nivelAtual(pol, ds),
    decisoes: humanas.length,
    aprovadas: humanas.filter((d) => d.decisao === "aprovado").length,
    automaticas: ds.filter((d) => d.por === "JURIS").length,
    concordancia: c.taxa == null ? null : { acertos: c.acertos, medidas: c.medidas },
    meta: { sugerir: pol.min_sugerir, decidir: pol.min_decidir, janela: pol.janela, concordancia_min: pol.concordancia_min },
    pode_ligar: r.ok, faltas: r.faltas,
    aprendeu: AP.resumo().slice(0, 8),
    atualizado_em: new Date().toISOString().slice(0, 10),
  };
  const saida = path.join(__dirname, "painel_estado.json");
  fs.writeFileSync(saida, JSON.stringify(doc, null, 2) + "\n", "utf-8");
  return saida;
}

function quem(id, nome) {
  const pol = AP.politica();
  pol.painel_ids = { ...(pol.painel_ids || {}), [id]: nome };
  AP.gravarPolitica(pol);
  return `${id} → ${nome}`;
}

// resposta = doc respostas/<pid>: { pid, por, enviado_em, observacao, decisoes: { A: {d, motivo?, polo?} }, discordo: { A: "motivo" } }
function aplicar(arqOpcoes, arqResp) {
  const o = JSON.parse(fs.readFileSync(arqOpcoes, "utf-8"));
  const r = JSON.parse(fs.readFileSync(arqResp, "utf-8"));
  if (r.pid !== pidDe(o)) throw new Error(`a resposta é da pesquisa ${r.pid}, não desta (${pidDe(o)})`);
  const pessoa = (AP.politica().painel_ids || {})[r.por];
  if (!pessoa) throw new Error(`quem respondeu (${r.por}) ainda não está associado a ninguém. Confirme com o Victor e rode: painel quem ${r.por} Guilherme`);
  const out = [];
  if (!o.decidido_em) {
    const aprov = [], recus = [], polos = [];
    for (const [l, d] of Object.entries(r.decisoes || {})) {
      if (d.d === "aprovado") { aprov.push(l); if (d.polo) polos.push(`${l}:${d.polo}`); }
      else if (d.d === "recusado") recus.push(`${l}:${d.motivo || "outro"}`);
    }
    out.push(...PQ.decidir(arqOpcoes, { aprovar: aprov.join(","), recusar: recus.join(","), por: pessoa, polo: polos.join(",") }));
  } else out.push("(pesquisa já registrada antes; só as discordâncias serão aplicadas)");
  for (const [l, motivo] of Object.entries(r.discordo || {})) {
    const op = o.opcoes.find((x) => x.letra === l);
    if (op && op.auto) out.push(PQ.corrigir(op.auto.id, { por: pessoa, motivo: motivo || "discordou no painel" }));
  }
  if (r.observacao) out.push(`observação de ${pessoa}: ${r.observacao}`);
  return out;
}

module.exports = { exportar, estado, aplicar, quem, pidDe };
