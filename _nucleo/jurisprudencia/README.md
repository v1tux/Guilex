# JURIS, o plug-in de jurisprudência do GuiLex

## Fluxo atual (Victor, 25/09/2026): pesquisa nova, Guilherme decide, o JURIS aprende

**Nunca começar pelas nossas peças.** Toda pesquisa sai de fora:

| Fonte | Como | Arquivo |
|---|---|---|
| STJ, Dados Abertos (oficial, sem captcha, 1989 até o mês passado) | `stj_coletor.js` baixa os espelhos de acórdãos da 3ª e 4ª Turma e da 2ª Seção e guarda só PI | `stj_marcas.json` (1.094 de marca em 25/09/2026) |
| JusBrasil (TRF2, TRF4, TJSP...) | subagente `pesquisador-juris` no Chrome do usuário | `casos/<caso>/jusbrasil.json` |

```
tese ─► pesquisar (STJ) ─► anexar (JusBrasil) ─► cartões A, B, C... ─► Guilherme escolhe
      ─► decidir ─► aprovado entra no acervo  +  decisão vai para decisoes.jsonl (aprendizado)
```

O **aprendiz** (`aprendiz.js`) é um Naive Bayes simples e explicável sobre traços que
Guilherme pesa: classe (REsp, agravo interno), barra na Súmula 7 ou julga mérito, idade,
turma, relator, polo a favor ou contra o cliente, fonte, módulo. Recalcula do zero a cada
uso a partir de `decisoes.jsonl`. Cada recomendação diz o porquê com contagens reais.

| Nível (`politica.json`) | Quando | Efeito |
|---|---|---|
| aprendiz | < 10 decisões | só mostra |
| sugere | >= 10 | recomenda e mede o próprio acerto em silêncio |
| decide | Guilherme liga (`autonomia ligar --por Guilherme`) com 30 decisões e 90% de acerto nas últimas 20 | aprova sozinho as melhores do STJ oficial com polo definido, na quantidade que Guilherme costuma aprovar por tese (1 a 3); status `validado_juris`, marcado na conferência |

Freio: 2 correções (`corrigir`) nas últimas 10 escolhas automáticas desligam a autonomia.
Nada liga sozinho. Simulação de 25/09/2026 (cópia isolada, "Guilherme" fictício que
recusa agravo e Súmula 7): 36 pesquisas, acerto de 95% nas últimas 20, aprendeu as quatro
regras do gosto simulado; no automático escolheu 2 de 6 e pulou polo incerto e Súmula 7.

**Mesa JURIS** (painel do Guilherme): https://claude.ai/artifact/739GDUbxajB7syt7dRw6n2 ,
fonte em `painel/mesa_juris.html`, ponte em `painel.js` (`juris.js painel exportar|estado|aplicar|quem`).
Banco: `pesquisas/<pid>` (GuiLex grava), `respostas/<pid>` (Guilherme grava), `painel/estado`.
Regra de acesso: todos leem, só Editor/dono grava. Treino inicial em `casos/2026-09-25_juris_treino/`.

Comandos novos: `pesquisar`, `anexar`, `decidir`, `corrigir`, `aprendizado`, `autonomia`
(detalhes na skill `/juris`). Motivos de recusa: antigo, agravo-sumula7, fora-do-tema,
polo-contrario, fraco, repetido, fonte-ruim, outro.

---

## Como o acervo protege a peça (continua valendo)

Criado em 25/09/2026. Resolve um problema só: **precedente em peça tem que existir, estar
certo e jogar a favor do cliente**. Antes, a jurisprudência vivia espalhada em quatro
lugares (PROMPT Manis seção 7, PROMPT OPUS 8.3, `lib_peca.js`, builds dos casos), copiada
à mão, e a regra "citação inédita exige Guilherme" dependia de alguém lembrar. Agora é uma
fonte só, e a trava é de código.

| Peça | Arquivo |
|---|---|
| Acervo (fonte única) | `acervo.json` |
| Motor: API dos builds + CLI | `juris.js` (sem dependências) |
| Skill | `.claude/skills/juris/SKILL.md` (`/juris`) |
| Pesquisador (Sonnet) | `.claude/agents/pesquisador-juris.md` |

## Ciclo de vida de um precedente

```
pesquisador-juris ──► juris_candidatos.json ──► juris.js adicionar ──► CANDIDATO
                                                                          │  Guilherme aprova no chat
                                                                          ▼
                               validado_pelo_uso (já estava em peça assinada) / VALIDADO_GUILHERME
                                                                          │
                                                   J.ementa(), J.nota() no build; juris.js conferir no revisor
```

| status | entra em peça? | como chega lá |
|---|---|---|
| `validado_pelo_uso` | sim | já constava de peça assinada (decisão de Guilherme, 05/08/2026) |
| `validado_guilherme` | sim | `juris.js validar <id> --por Guilherme`, só após o ok dele no chat |
| `candidato` | **não** | `juris.js adicionar` (exige URL oficial e ementa copiada) |
| `suspenso` | **não** | marcado à mão quando algo grave aparece (ex.: tese superada) |

`conferencia_fonte.status` é independente do status: `pendente` (ninguém abriu a fonte
oficial ainda; não bloqueia, gera aviso), `conferido` (com URL e data) ou `divergente`
(**bloqueia** até ser corrigido: número, relator ou data não batem com a fonte).

## Polo e módulo

| polo | tese | serve | trava em |
|---|---|---|---|
| `convivencia` | marcas podem coexistir (fracas, evocativas, radical comum) | MANIS, RéX, CUMP, contranotificação | OPUS, NULLUS |
| `protecao` | exclusividade do titular, basta risco de confusão | OPUS, NULLUS, notificação | MANIS, RéX, CUMP |

Notfy tem os dois lados e só gera aviso. Citar precedente do polo contrário para
distingui-lo: `{ poloContrario: "motivo" }` no build (fica registrado no código do caso).

**RéX** veda `tipo: "judicial"` (memória do módulo: o INPI se convence pelas próprias
decisões). `administrativo_inpi` passa. Exceção: `{ permitirJudicial: true }`, só com
autorização expressa de Guilherme. Exceção registrada no próprio precedente:
`liberado_em: ["rex"]` quando ele já saiu em recurso assinado (hoje só o AgInt nos EDcl
no AREsp 936.937/PR, usado em LAGOM, F3NET e Di Cora). Ou seja: a regra "RéX sem
jurisprudência" da memória do módulo não é absoluta nos modelos; Guilherme decide se
vale generalizar.

## Campos de cada precedente

`id` (tribunal-classe-numero-apelido), `tipo` (`judicial` | `administrativo_inpi`),
`tribunal`, `classe`, `numero`, `uf`, `orgao`, `relator`, `julgamento`, `publicacao`,
`veiculo`, `caso` (apelido: INSALATA, DELTA), `temas[]`, `polo`, `tese` (uma linha, nossa),
`ementa_citavel` (recorte fiel, é o que vai no `quote`), `ementa_integral` (da fonte),
`parafrase_padrao` (quando a peça usa paráfrase + nota, como o REsp 954.272 no OPUS),
`nota_rodape`, `status`, `validacao`, `usado_em[]`, `conferencia_fonte`, `cuidados`.

`liberado_em[]` (módulos onde o tipo é vedado mas o precedente já foi usado em peça assinada).

`fora_do_acervo[]`: precedentes que aparecem nos casos mas NÃO são nossos (ex.: citado
pela parte adversa). A conferência avisa quando aparecem.

## Comandos

```bash
node _nucleo/jurisprudencia/juris.js buscar marca fraca --modulo manis
node _nucleo/jurisprudencia/juris.js ver trf2-ag-61688-delta
node _nucleo/jurisprudencia/juris.js conferir casos/<caso>/entrega/<peca>.docx --modulo opus
node _nucleo/jurisprudencia/juris.js pendentes
node _nucleo/jurisprudencia/juris.js adicionar casos/<caso>/juris_candidatos.json
node _nucleo/jurisprudencia/juris.js conferido <id> --url <url> [--divergente "o que não bate"]
node _nucleo/jurisprudencia/juris.js validar <id> --por Guilherme --obs "caso X"
```

`conferir` lê `.docx` (corpo + notas de rodapé, com a nota embutida no ponto da chamada),
`.pdf` (PyMuPDF), `.md` e `.txt`. Exit 1 = reprovada. Testado em 25/09/2026 contra as
peças entregues ELLEVA.CO, POTENCIALIZOU A e B, MT GRÃOS e EIXO x EIXO JURÍDICO: todas
aprovadas, sem falso bloqueio.

## O que o plug-in não faz
- Não decide tese nem valida precedente: sugere, trava e confere.
- Não substitui doutrina, lei e Manual de Marcas, que seguem em `fontes_validadas.md`.
- Não pesquisa sozinho: a pesquisa é ato do `pesquisador-juris`, quando o GuiLex pede.
