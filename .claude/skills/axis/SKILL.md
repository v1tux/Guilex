---
name: axis
description: Abre um pedido de peça que a Têmis (Axis Brain) mandou para o GuiLex, escreve a peça pelo módulo certo, pede a validação de quem está no computador e só então devolve o Word e o PDF à Têmis. Use quando o atalho guilex:// abrir "/axis <id>", ou quando alguém digitar /axis ou pedir para "pegar o pedido do Axis".
---

# /axis: a central de peças da Têmis

A Têmis, no Axis Brain, junta o que sabe do caso (cliente, processo, decisão do INPI, prazo) e a tese de
quem pediu. Quem clica em "Abrir no GuiLex" abre este computador já com `/axis <id do pedido>`. Este
comando pega o pedido, escreve a peça pelo fluxo padrão do `CLAUDE.md`, pede a validação e devolve tudo
à Têmis.

## Passo a passo

1. **Pegar o pedido.**
   - Veio com id (`/axis 1a2b3c4d-...`): rode `node _nucleo/axis/fila.js abrir <id>`.
   - Veio sem id: rode `node _nucleo/axis/fila.js pegar` (o mais antigo esperando). Se a saída for
     `FILA_VAZIA`, diga isso em uma frase e pare.
   - Se der `ERRO` de chave, diga que a chave do Axis precisa ser colocada pelo Victor em
     `_nucleo/axis/config.local.json` e pare. Nunca peça a chave no chat.
   - Se der `ERRO` dizendo que o pedido já foi aberto em outro computador, diga isso e pare.
2. **Ler o caso.** Abra `briefing.md` e `pedido_axis.json` da pasta que o script criou. Confirme em uma
   frase o módulo e o processo ("Pedido da Têmis: recurso contra indeferimento da marca X, processo N.
   Sigo pelo RéX, ok?").
3. **Escrever pelo módulo.** Chame o comando do módulo (`/rex`, `/cump`, `/manis`, `/opus`, `/nullus`
   ou `/notfy`) usando a pasta criada como pasta do caso:
   - o briefing já está salvo: **não pergunte o que já está nele**;
   - a tese do briefing é a espinha dorsal: preserve. Se houver "Correção pedida na versão anterior",
     ela vem antes de tudo;
   - o que estiver "não consta no Axis" você investiga (etapa 4 do fluxo) ou pergunta;
   - o prazo do Axis é ponto de partida: confira pela publicação real (regra 4).
4. **Conferir.** Rode o `revisor` como em qualquer peça. As regras absolutas do `CLAUDE.md` valem
   inteiras: nada de assinatura, nada de protocolo, nada inventado, nada de travessão.
5. **Validação de quem está aqui.** Mostre o caminho do DOCX e do PDF, as pendências e o prazo, e
   pergunte com todas as letras: **"A peça está de acordo para voltar à Têmis?"**
   - Só um sim claro ("sim", "está de acordo", "pode mandar") vale. Correção não é sim: ajuste e
     pergunte de novo.
6. **Resumo para a Têmis.** Escreva `entrega/resumo_para_conferir.md`, curto, em português simples: o
   que a peça sustenta, as pendências e o prazo. Ele aparece na Têmis ao lado dos arquivos.
7. **Entregar.** Com o sim, o DOCX timbrado e o PDF em `entrega/`, rode
   `node _nucleo/axis/fila.js entregar "<pasta do caso>"`. A peça volta à Têmis como "validada", e é
   dali que a próxima parte (cadastro no INPI e GRU) vai começar.

## Se não der para terminar

Faltou prova, a pessoa precisa parar ou a sessão vai cair: rode
`node _nucleo/axis/fila.js falhou "<pasta do caso>" "motivo em uma frase"`. O pedido volta para a Têmis
com o motivo anotado, e pode ser aberto de novo, aqui ou em outro computador.

## O que este comando nunca faz

- Entregar sem o sim de quem está no computador.
- Protocolar no INPI, assinar, emitir GRU ou mandar qualquer coisa a cliente.
- Pedir, guardar ou repetir a chave do Axis ou qualquer senha.
- Abrir mais de um pedido por vez: termine (ou devolva) um antes de abrir o próximo.

## Instalar o atalho (uma vez por computador)

- Mac: `bash _nucleo/axis/instalar-atalho-mac.sh`
- Windows: `powershell -ExecutionPolicy Bypass -File _nucleo\axis\instalar-atalho-windows.ps1`
