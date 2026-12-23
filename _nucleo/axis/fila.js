#!/usr/bin/env node
// A FILA DO AXIS (22/12/2026). A Têmis, no Axis Brain, junta o que sabe do caso, cria o pedido e entrega
// o comando `/axis <id>`, que a pessoa cola na conversa do Claude com o GuiLex. Este script pega o pedido, monta a pasta do caso com o briefing pronto e, depois que a
// pessoa disse que a peça está de acordo, devolve o Word e o PDF à Têmis. Quem chama é a skill /axis.
// O Axis nunca entra neste computador: é sempre o GuiLex que pergunta.
//
// Uso:
//   node _nucleo/axis/fila.js abrir <id-do-pedido>   (o pedido colado na conversa)
//   node _nucleo/axis/fila.js pegar                  (o mais antigo esperando)
//   node _nucleo/axis/fila.js escrita <pasta-do-caso>
//   node _nucleo/axis/fila.js entregar <pasta-do-caso> "<nome de quem aprovou>" "<o que a pessoa respondeu>"
//   node _nucleo/axis/fila.js falhou <pasta-do-caso> "motivo"
//
// A CHAVE nunca entra no repositório nem no chat. Ela vem da variável AXIS_GUILEX_TOKEN ou do arquivo
// _nucleo/axis/config.local.json ({"token": "...", "url": "https://..."}), que o .gitignore ignora.
// Quem coloca a chave é o Victor, à mão.

const fs = require("node:fs");
const path = require("node:path");

const RAIZ = path.resolve(__dirname, "..", "..");
const URL_PADRAO = "https://axisbrain.eixomarcas.com.br";

function config() {
  let arquivo = {};
  const local = path.join(__dirname, "config.local.json");
  if (fs.existsSync(local)) {
    try {
      arquivo = JSON.parse(fs.readFileSync(local, "utf8"));
    } catch {
      sair("O arquivo _nucleo/axis/config.local.json não é um JSON válido.");
    }
  }
  const token = (process.env.AXIS_GUILEX_TOKEN || arquivo.token || "").trim();
  const url = (process.env.AXIS_URL || arquivo.url || URL_PADRAO).replace(/\/+$/, "");
  if (!token) sair("Falta a chave do Axis. Peça ao Victor para colocar em _nucleo/axis/config.local.json.");
  return { token, url };
}

function sair(msg) {
  console.error(`ERRO: ${msg}`);
  process.exit(1);
}

async function chamar(rota, opcoes = {}) {
  const { token, url } = config();
  let r;
  try {
    r = await fetch(`${url}${rota}`, { ...opcoes, headers: { ...(opcoes.headers || {}), Authorization: `Bearer ${token}` } });
  } catch (e) {
    sair(`Não consegui falar com o Axis (${e.message}).`);
  }
  let corpo = {};
  try {
    corpo = await r.json();
  } catch {
    sair(`O Axis respondeu ${r.status} sem JSON.`);
  }
  if (!r.ok || corpo.ok === false) sair(corpo.error || `O Axis respondeu ${r.status}.`);
  return corpo;
}

function hoje() {
  const d = new Date(new Date().toLocaleString("en-US", { timeZone: "America/Sao_Paulo" }));
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

function slug(texto) {
  return (texto || "caso")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "")
    .slice(0, 40) || "caso";
}

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

async function abrir(id) {
  if (!UUID.test(id || "")) sair("O id do pedido não é válido.");
  const { pedido } = await chamar(`/api/guilex/pedidos/${id}/pegar`, { method: "POST" });
  montarCaso(pedido);
}

async function pegar() {
  const { pedido } = await chamar("/api/guilex/proximo", { method: "POST" });
  if (!pedido) {
    console.log("FILA_VAZIA: nenhum pedido esperando no Axis.");
    return;
  }
  montarCaso(pedido);
}

function montarCaso(pedido) {
  const cliente = pedido.contexto?.cliente?.nome || pedido.contexto?.processo?.marca || pedido.numero_processo;
  const pasta = path.join(RAIZ, "casos", `${hoje()}_${pedido.modulo}_${slug(cliente)}_axis-${pedido.id.slice(0, 8)}`);
  fs.mkdirSync(path.join(pasta, "entrega"), { recursive: true });
  fs.mkdirSync(path.join(pasta, "evidencias"), { recursive: true });
  fs.writeFileSync(path.join(pasta, "briefing.md"), pedido.briefing, "utf8");
  fs.writeFileSync(path.join(pasta, "pedido_axis.json"), JSON.stringify(pedido, null, 2), "utf8");
  console.log(`PEDIDO: ${pedido.id}`);
  console.log(`MODULO: ${pedido.comando} (${pedido.peca})`);
  console.log(`PASTA: ${pasta}`);
  console.log("O briefing está em briefing.md. Quando terminar, rode: node _nucleo/axis/fila.js entregar <pasta>");
}

function lerPedido(pasta) {
  if (!pasta) sair("Diga a pasta do caso.");
  const arquivo = path.join(path.resolve(pasta), "pedido_axis.json");
  if (!fs.existsSync(arquivo)) sair(`Não achei pedido_axis.json em ${pasta}.`);
  return JSON.parse(fs.readFileSync(arquivo, "utf8"));
}

function json(corpo) {
  return { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo) };
}

// O link já traz a própria autorização: a chave do Axis nunca vai junto.
async function subir(envio, arquivo) {
  let r;
  try {
    r = await fetch(envio.url, { method: "PUT", headers: { "Content-Type": envio.mime, "x-upsert": "false" }, body: fs.readFileSync(arquivo) });
  } catch (e) {
    sair(`Não consegui enviar "${envio.nome}" (${e.message}).`);
  }
  if (!r.ok) sair(`O envio de "${envio.nome}" falhou (${r.status}).`);
}

// `paraValidar`: a peça está escrita e vai para a coluna "Para validar" do quadro da Têmis, antes do sim.
async function entregar(pasta, paraValidar, aprovadoPor, resposta) {
  // Aprovação tem nome (23/12/2026). Sem ele a peça continua em "Para validar", e o Axis recusa do mesmo jeito.
  if (!paraValidar && (!aprovadoPor?.trim() || !resposta?.trim())) sair("Diga quem aprovou e o que a pessoa respondeu: entregar <pasta> \"Nome\" \"resposta\".");
  const pedido = lerPedido(pasta);
  const dirEntrega = path.join(path.resolve(pasta), "entrega");
  const arquivos = fs.existsSync(dirEntrega)
    ? fs.readdirSync(dirEntrega).filter((n) => /\.(docx|pdf)$/i.test(n) && !n.startsWith("~$"))
    : [];
  if (arquivos.length === 0) sair("A pasta entrega/ não tem Word nem PDF.");
  const resumoArq = path.join(dirEntrega, "resumo_para_conferir.md");
  const resumo = fs.existsSync(resumoArq) ? fs.readFileSync(resumoArq, "utf8") : "";

  // OS ARQUIVOS SOBEM DIRETO NO ARMAZENAMENTO (22/12/2026). Mandados juntos pelo Axis, um Word e um PDF de
  // 4 MB paravam em erro 413: o servidor recusa corpo acima de 4,5 MB. O Axis dá um link por arquivo, o
  // envio vai por ele, e a entrega leva só os nomes. Não precisa comprimir imagem nenhuma.
  const lista = arquivos.map((nome) => ({ nome, bytes: fs.statSync(path.join(dirEntrega, nome)).size }));
  const { envios } = await chamar(`/api/guilex/pedidos/${pedido.id}/preparar`, json({ arquivos: lista }));
  await Promise.all(envios.map((e, i) => subir(e, path.join(dirEntrega, arquivos[i]))));
  const r = await chamar(
    `/api/guilex/pedidos/${pedido.id}/entrega`,
    json({ resumo, etapa: paraValidar ? "para_validar" : "validada", aprovado_por: aprovadoPor, resposta, arquivos: envios.map((e) => ({ nome: e.nome, chave: e.chave })) }),
  );
  console.log(
    paraValidar
      ? `PARA_VALIDAR: ${r.arquivos.join(", ")}. A peça está no quadro da Têmis, esperando a aprovação.`
      : `ENTREGUE: ${r.arquivos.join(", ")}. A peça está na Têmis como "aprovada", com o nome de ${aprovadoPor.trim()}.`,
  );
}

async function falhou(pasta, motivo) {
  const pedido = lerPedido(pasta);
  await chamar(`/api/guilex/pedidos/${pedido.id}/falhou`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ motivo: motivo || "" }),
  });
  console.log("DEVOLVIDO_A_FILA: o pedido voltou para a fila do Axis, com o motivo anotado.");
}

const [, , comando, a, b, c] = process.argv;
const acoes = { abrir: () => abrir(a), pegar: () => pegar(), escrita: () => entregar(a, true), entregar: () => entregar(a, false, b, c), falhou: () => falhou(a, b) };
if (!acoes[comando]) sair("Use: abrir <id> | pegar | escrita <pasta> | entregar <pasta> \"Nome\" \"resposta\" | falhou <pasta> \"motivo\"");
acoes[comando]().catch((e) => sair(e.message));
