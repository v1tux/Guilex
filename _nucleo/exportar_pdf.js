// Exportador de PDF multiplataforma (macOS, Windows e Linux).
// Uso:  node _nucleo/exportar_pdf.js caminho/para/arquivo.docx
// O PDF e gerado na mesma pasta do DOCX, a partir do proprio DOCX.
// Ordem de tentativa: LibreOffice (headless) e, no macOS, Microsoft Word via AppleScript.
const { execFileSync } = require("child_process");
const fs = require("fs");
const path = require("path");

const CANDIDATOS = [
  // macOS
  "/Applications/LibreOffice.app/Contents/MacOS/soffice",
  // Windows
  "C:/Program Files/LibreOffice/program/soffice.exe",
  "C:/Program Files (x86)/LibreOffice/program/soffice.exe",
  // Linux e qualquer sistema com o comando no PATH
  "/usr/bin/soffice",
  "/usr/local/bin/soffice",
  "soffice",
];

const WORD_MAC = "/Applications/Microsoft Word.app";
const SCRIPT_WORD = path.join(__dirname, "exportar_pdf_word.applescript");

function localizarLibreOffice() {
  for (const c of CANDIDATOS) {
    try {
      if (c === "soffice") {
        execFileSync(c, ["--version"], { stdio: "ignore" });
        return c;
      }
      if (fs.existsSync(c)) return c;
    } catch (_) { /* tenta o proximo */ }
  }
  return null;
}

function temWord() {
  return process.platform === "darwin" && fs.existsSync(WORD_MAC) && fs.existsSync(SCRIPT_WORD);
}

const docx = process.argv[2];
if (!docx) {
  console.error("Informe o arquivo .docx. Exemplo:");
  console.error("  node _nucleo/exportar_pdf.js casos/meu_caso/entrega/peca.docx");
  process.exit(1);
}
if (!fs.existsSync(docx)) {
  console.error("Arquivo nao encontrado: " + docx);
  process.exit(1);
}

const origem = path.resolve(docx);
const destino = path.dirname(origem);
const pdf = path.join(destino, path.basename(origem).replace(/\.docx$/i, ".pdf"));

function limparLock() {
  const lock = path.join(destino, "~$" + path.basename(origem));
  try { if (fs.existsSync(lock)) fs.unlinkSync(lock); } catch (_) { /* ignora */ }
}

function concluir(via) {
  if (fs.existsSync(pdf)) {
    console.log("PDF gerado (" + via + "): " + pdf);
    return true;
  }
  return false;
}

const soffice = localizarLibreOffice();
if (soffice) {
  try {
    execFileSync(soffice, ["--headless", "--convert-to", "pdf", origem, "--outdir", destino], { stdio: "inherit" });
    if (concluir("LibreOffice")) process.exit(0);
  } catch (_) {
    console.error("LibreOffice falhou na conversao; tentando o Word.");
  }
}

if (temWord()) {
  try {
    execFileSync("osascript", [SCRIPT_WORD, origem, pdf], { stdio: "inherit" });
    limparLock();
    if (concluir("Microsoft Word")) process.exit(0);
  } catch (_) {
    limparLock();
    console.error("Falha na conversao pelo Word. Feche o documento se ele estiver aberto e tente de novo.");
    process.exit(1);
  }
}

console.error("Nenhum conversor disponivel (LibreOffice ou Microsoft Word).");
console.error("No Mac, instale com:  brew install --cask libreoffice");
console.error("Ou abra o DOCX no Word e exporte o PDF manualmente.");
process.exit(1);
