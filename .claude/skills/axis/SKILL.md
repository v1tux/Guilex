---
name: axis
description: Abre um pedido de peça que a Têmis (Axis Brain) mandou para o GuiLex, escreve a peça pelo módulo certo, pede a validação de quem está na conversa e só então devolve o Word e o PDF à Têmis. Use quando alguém colar "/axis <id>" (o comando que a Têmis copia), digitar /axis ou pedir para "pegar o pedido do Axis".
---

# /axis: a central de peças da Têmis

A Têmis, no Axis Brain, junta o que sabe do caso (cliente, processo, decisão do INPI, prazo) e a tese de
quem pediu, e entrega o comando `/axis <id do pedido>`, que a pessoa cola aqui na conversa. Este comando
pega o pedido, escreve a peça pelo fluxo padrão do `CLAUDE.md`, pede a validação e devolve tudo à Têmis.

## Passo a passo

1. **Pegar o pedido.**
   - Veio com id (`/axis 1a2b3c4d-...`): rode `node _nucleo/axis/fila.js abrir <id>`.
   - Veio sem id: rode `node _nucleo/axis/fila.js pegar` (o mais antigo esperando). Se a saída for
     `FILA_VAZIA`, diga isso em uma frase e pare.
   - Se der `ERRO` de chave, diga que a chave do Axis precisa ser colocada pelo Victor em
     `_nucleo/axis/config.local.json` e pare. Nunca peça a chave no chat.
   - Se der `ERRO` dizendo que o pedido já foi aberto em outra conversa, diga isso e pare.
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
5. **Resumo para a Têmis.** Escreva `entrega/resumo_para_conferir.md`, curto, em português simples: o
   que a peça sustenta, as pendências e o prazo. Ele aparece na Têmis ao lado dos arquivos.
6. **Avisar que está escrita.** Com o DOCX timbrado, o PDF e o resumo em `entrega/`, rode
   `node _nucleo/axis/fila.js escrita "<pasta do caso>"`. A peça aparece no quadro da Têmis em "Para
   validar". Isto não é aprovação, e não precisa de sim. Se der erro, siga para a validação do mesmo jeito.
   Arquivo grande não é problema (até 15 MB cada): nunca comprima imagem nem corte prova para caber.
7. **Validação de quem está na conversa.** Mostre o caminho do DOCX e do PDF, as pendências e o prazo, e
   pergunte com todas as letras: **"A peça está de acordo para voltar à Têmis?"**
   - Só um sim claro ("sim", "está de acordo", "pode mandar") vale. Correção não é sim: ajuste, rode o
     passo 6 de novo e pergunte outra vez.
   - Alguém pode pedir um ajuste pelo quadro da Têmis: a pessoa cola o texto aqui, e vale o mesmo.
8. **Entregar.** Com o sim, pergunte **"Qual é o seu nome, para eu registrar quem aprovou?"** e rode
   `node _nucleo/axis/fila.js entregar "<pasta do caso>" "<nome>" "<a resposta, com as palavras da pessoa>"`.
   A peça vai para "Aprovada" na Têmis com o nome, e é dali que o cadastro no INPI e a GRU vão começar.
   - O nome é o que a pessoa disse nesta conversa. Nunca deduza pelo computador, pelo e-mail, pelo pedido
     ou por conversa anterior, e nunca invente a resposta.
   - Só administrador do Axis aprova. Se o Axis recusar o nome, a peça continua em "Para validar": diga
     isso e peça para um administrador aprovar no quadro da Têmis.
   - Se a resposta disser que o pedido já está "Aprovada", alguém aprovou pelo quadro. Diga isso e pare:
     não há nada a reenviar.

## Se não der para terminar

Faltou prova, a pessoa precisa parar ou a sessão vai cair: rode
`node _nucleo/axis/fila.js falhou "<pasta do caso>" "motivo em uma frase"`. O pedido volta para a Têmis
com o motivo anotado, e pode ser aberto de novo, nesta conversa ou em outra.

## O que este comando nunca faz

- Rodar `entregar` sem o sim e sem o nome de quem está na conversa (o `escrita` só avisa que a peça está pronta para ler).
- Protocolar no INPI, assinar, emitir GRU ou mandar qualquer coisa a cliente.
- Pedir, guardar ou repetir a chave do Axis ou qualquer senha.
- Abrir mais de um pedido por vez: termine (ou devolva) um antes de abrir o próximo.
