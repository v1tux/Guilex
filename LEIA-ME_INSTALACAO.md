# GuiLex, guia de instalação e uso (macOS)

Esta pasta é autossuficiente. Copie-a inteira do pendrive para o Mac, de preferência
para a pasta **Documentos**, e siga os passos abaixo.

> A biblioteca que gera os documentos Word já vem instalada dentro da pasta
> (`node_modules`). Não é preciso baixar nada para ela funcionar.

---

## 1. Instalação, uma vez só

### 1.1. Homebrew (o instalador de programas do Mac)

Abra o **Terminal** (Cmd + Espaço, digite "Terminal") e cole:

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

Ao final, ele pode pedir para você rodar dois comandos começando com `echo`. Rode-os.

### 1.2. Os três programas necessários

```bash
brew install node
brew install --cask libreoffice
brew install python
```

| Programa | Para quê |
|---|---|
| **Node.js** | gerar os arquivos Word (.docx) das peças |
| **LibreOffice** | exportar o PDF a partir do Word |
| **Python** | recortar prints e conferir o resultado |

> **No Mac do Guilherme (instalado em 26/08/2026), o LibreOffice não é necessário:**
> o exportador usa o **Microsoft Word** já presente na máquina, via
> `_nucleo/exportar_pdf_word.applescript`. O comando é o mesmo de sempre,
> `node _nucleo/exportar_pdf.js caminho/da/peca.docx`: ele tenta o LibreOffice
> primeiro e, se não o encontrar, exporta pelo Word. Na primeira execução o macOS
> pede autorização para controlar o Word; basta permitir.

Depois, as duas bibliotecas de imagem do Python:

```bash
pip3 install pillow pymupdf
```

### 1.3. Claude Code

```bash
npm install -g @anthropic-ai/claude-code
```

Na primeira execução ele pede login na conta Anthropic.

### 1.4. Conferindo se deu tudo certo

```bash
node --version
python3 --version
claude --version
```

Os três devem responder com um número de versão.

---

## 2. Como usar no dia a dia

Abra o Terminal **dentro da pasta do GuiLex**. O jeito mais fácil: digite `cd ` (com
espaço), arraste a pasta do Finder para o Terminal e aperte Enter. Depois:

```bash
claude
```

O GuiLex carrega sozinho as instruções e já sabe quem ele é.

Para iniciar uma peça, descreva o caso ou chame o módulo direto:

| Comando | Peça |
|---|---|
| `/manis` | Manifestação à oposição |
| `/opus` | Oposição marcária |
| `/notfy` | Notificação ou contranotificação extrajudicial |
| `/cump` | Cumprimento de exigência |
| `/nullus` | Processo administrativo de nulidade |
| `/rex` | Recurso contra indeferimento |

Se você só descrever o caso, ele identifica o módulo e confirma antes de começar.

---

## 3. O que cada pasta contém

```
CLAUDE.md                    quem é o GuiLex e as regras que ele nunca quebra
LEIA-ME_INSTALACAO.md        este arquivo
package.json                 dependência do gerador de DOCX
node_modules/                a biblioteca, já instalada

.claude/
  skills/                    os 6 módulos, um por tipo de peça
  agents/                    investigador (busca provas) e revisor (confere a peça)

_nucleo/                     o que vale para todos os módulos
  escritorio.json            dados oficiais do escritório
  protocolo_investigacao.md  onde buscar cada prova e como recortar
  checklist_entrega.md       o que o revisor confere antes de entregar
  fontes_validadas.md        citações autorizadas
  briefing_por_modulo.md     o que informar para iniciar cada tipo de peça
  timbre/                    timbrado oficial e o módulo que o aplica
  exportar_pdf.js            gera o PDF a partir do DOCX

casos/                       um dossiê por peça produzida
  <data>_<modulo>_<cliente>/
    briefing.md              dados do caso
    evidencias/              prints capturados, íntegros e recortados
    fontes.md                catálogo: URL, data e o que cada prova comprova
    especificacoes.json      textos oficiais do INPI usados nas tabelas
    build_*.js               script que monta o DOCX
    entrega/                 DOCX, PDF e o resumo para conferência

Manis, OPUS, Notfy, CUMP, NULLUS, RéX/   prompts originais e modelos aprovados
```

---

## 4. Acessos que dependem de você

O GuiLex **nunca pede, digita ou guarda senha**. Quando a coleta precisar de área
autenticada, ele avisa e espera. O procedimento é:

1. você faz o login normalmente no navegador (pePI do INPI, APOL, Instagram, etc.);
2. avisa no chat que está logado;
3. ele trabalha dentro da sessão aberta, apenas consultando e capturando.

Ele nunca peticiona, nunca protocola e nunca assina nada.

---

## 5. Regras que ele segue sempre

- A aprovação jurídica final é sua. Ele entrega pronto para conferir e assinar.
- Nunca inventa prova, jurisprudência, número de processo ou data.
- Prova sem fonte catalogada não entra na peça.
- Todo print entra recortado, sem barra de navegador nem margem inútil.
- Sem travessão e sem hífen como pontuação nas peças.
- Prazo sempre calculado da publicação real, com alerta se faltar pouco.

---

## 6. Se algo der errado

**"command not found: claude"**
O Node instalou, mas o Terminal não achou o comando. Feche e abra o Terminal, ou rode
`npm install -g @anthropic-ai/claude-code` de novo.

**"Cannot find module 'docx'"**
Rode `npm install` dentro da pasta do GuiLex.

**O PDF não é gerado**
Confira se o LibreOffice está instalado (`brew install --cask libreoffice`). O arquivo
Word continua válido e pode ser exportado pelo próprio Word. Para gerar manualmente:

```bash
node _nucleo/exportar_pdf.js casos/nome_do_caso/entrega/nome_da_peca.docx
```

**"O macOS não pôde verificar se este app contém software malicioso"** (LibreOffice)
Abra Ajustes do Sistema, Privacidade e Segurança, e clique em "Abrir mesmo assim".

**Imagem cortada ou ilegível na peça**
Peça ao GuiLex para refazer o recorte. Ele guarda o print íntegro em `evidencias/`.

---

## 7. Observação sobre a pasta `casos/`

Ela contém os dossiês completos das peças já produzidas, com prints e dados pessoais de
clientes e de terceiros notificados. Trate a pasta como material sigiloso do escritório:
não subir para nuvem pública e não compartilhar fora dele.
