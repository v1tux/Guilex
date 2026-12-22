# Protocolo de Investigação Automática — GuiLex

> **Padrão de excelência (Guilherme, 11/08/2026): investigação exaustiva, não mínima.**
> Esgotar as frentes plausíveis do caso antes de encerrar (todas as fontes da tabela
> abaixo que se apliquem + as sugeridas pelo próprio caso), e alimentar comparativos
> ricos. Critério de parada: novas buscas deixaram de agregar fato novo — nunca
> "já tenho o suficiente para redigir".

Substitui a busca manual de prints que Guilherme fazia. Toda investigação é executada pelo
subagente **investigador** (ou diretamente pelo GuiLex quando for pontual) e segue este protocolo.

## 1. Fontes por tipo de informação

| O que buscar | Onde | Como |
|---|---|---|
| Dados do processo, despachos, marcas anteriores | **Busca INPI (Webseek)** — https://busca.inpi.gov.br/pePI/ | Pesquisa por radical: o campo correto é **"Radical da Marca"** (name=`marca`). Screenshot de cada resultado relevante. |
| RPI (publicações, exigências, indeferimentos) | https://revistas.inpi.gov.br/rpi/ | Confirmar nº da RPI e data — nunca presumir. |
| Situação do processo/andamento | Busca INPI por nº de processo | Print da tela de andamento completa. |
| Site do cliente e da parte contrária | URL fornecida ou Google | Print da home + páginas de produto/serviço relevantes ao conflito. |
| Redes sociais (Instagram, etc.) | Perfis públicos | Print do perfil (bio + grid) e de posts que demonstrem o ramo de atividade/uso da marca. |
| Google Meu Negócio / presença local | Busca Google pelo nome + cidade | Print do painel de resultado. |
| CNPJ e atividade (CNAE) | https://solucoes.receita.fazenda.gov.br / consultas públicas de CNPJ | Print do cartão CNPJ — útil p/ legitimidade e ramo de atividade. |
| Precedentes do INPI (isonomia) | Busca INPI por radical + análise dos despachos | **O INPI se convence melhor com as próprias decisões dele do que com jurisprudência judicial** (aprendizado RéX). Buscar concessões de marcas semelhantes na mesma classe e contradições internas do INPI. |
| **Código de serviço da petição de oposição** | Ficha do processo no pePI, bloco "Petições", coluna Serviço | Se for código restrito (ex.: 3022, oposição com restrição de alegações ao art. 124, XIX), conferir se a oposição argumentou fora do perímetro. Capturar a descrição oficial do serviço como figura. Rende seção preliminar de não conhecimento (modelo elleva.co) |
| **Escopo real do registro invocado pela opoente** | pePI: classe desdobrada em "Deferida" e "Excluída" + bloco Publicações | Reconstruir a exigência de mérito que gerou a exclusão. O registro invocado costuma ser mais estreito do que a oposição sugere |
| **Despachos do portfólio da opoente** | Busca INPI por titular, depois ficha de cada processo | Procurar indeferimentos e sobrestamentos sofridos pela própria opoente com base no art. 124, XIX. Prova, pela decisão do INPI, que ela não detém exclusividade sobre o radical |
| **Pedidos irmãos do cliente** | Busca INPI por titular | Verificar se foram publicados na mesma RPI e se a opoente deixou de opor-se a algum deles |
| **Lista oficial de marcas de alto renome** | https://www.gov.br/inpi/pt-br/servicos/marcas/alto-renome | Derruba alegação de diluição quando a opoente não tem alto renome declarado. Capturar a lista com a data de atualização |
| APOL (sistema interno) | Chrome logado do Guilherme (claude-in-chrome) | O GuiLex **nunca** manuseia credenciais. Se a sessão não estiver logada, pedir a Guilherme que faça login e avise. |

## 2. Onde salvar

Cada caso tem uma pasta em `casos/<AAAA-MM-DD_modulo_cliente>/`:

```
casos/2026-08-05_manis_acme/
├── evidencias/
│   ├── 01_inpi_processo_912345678.png
│   ├── 02_inpi_marca_anterior_905555555.png
│   ├── 03_site_cliente_home.png
│   ├── 04_instagram_contrario_perfil.png
│   └── ...
├── fontes.md          ← catálogo de fontes (obrigatório)
├── rascunho.md        ← texto da peça antes da montagem
└── entrega/           ← DOCX + PDF finais
```

Nomenclatura dos prints: `NN_fonte_descricao.png`, numerados na ordem em que entrarão na peça.

### Recorte obrigatório antes de inserir na peça (regra de Guilherme, 11/08/2026)
Nenhuma imagem entra na peça "crua". Antes da montagem, criar versão `NNb_*_recorte.png`
com o **conteúdo probatório enquadrado**, removendo: barra de navegador/abas, barra de
ferramentas de sistemas (APOL, Spark etc.), dock/barra de tarefas, propagandas e margens
mortas. Vale também para prints fornecidos pelo cliente. O original completo fica
preservado em `evidencias/` (integridade); o recorte é o que vai ao documento. Recortar
é enquadrar — NUNCA apagar/editar conteúdo interno da captura.

## 3. Catálogo de fontes (`fontes.md`) — obrigatório

Para **cada** evidência capturada, registrar:

```markdown
### 01_inpi_processo_912345678.png
- URL: https://busca.inpi.gov.br/pePI/...
- Data/hora da captura: 2026-08-05 14:32
- O que comprova: situação do processo da marca do cliente (aguardando exame de mérito)
- Onde entra na peça: Seção "Breve Relato", Figura 1
```

Sem entrada no catálogo, a imagem **não entra** na peça.

## 3.0 De onde tirar cada tipo de print (regra de Guilherme, 14/08/2026)

| Preciso de... | Fonte preferencial | Por quê |
|---|---|---|
| Print de **registro/pedido de marca** | **APOL** (via sessão logada) | Fica visualmente melhor. Sem acesso ao APOL, usar a Busca INPI (pePI) |
| **Documentos e anexos** (petição inicial, certificado, inteiro teor, procuração) | **INPI (pePI logado)** | Só o INPI disponibiliza os anexos |

**Acesso logado**: o pePI exige login para exibir anexos e certificados. O login é ato
pessoal de Guilherme (o GuiLex nunca pede, digita nem guarda senha). Fluxo: pedir que
ele autentique o pePI/APOL no navegador e avisar; a coleta então roda na sessão aberta,
em modo somente leitura (consultar e capturar, jamais peticionar). Ver seção 5.1.

### 3.3 Figura da marca: baixar SEMPRE junto com a consulta (regra de Guilherme, 09/09/2026)

Toda consulta ao pePI de marca **mista ou figurativa** exige que a figura da marca seja
baixada **no mesmo momento** da consulta, junto com o HTML da página. A figura vem de
`LogoMarcasServletController?Action=image&codProcesso=NNNN`, servlet **preso à sessão**:
renderizar a página salva depois produz um print com uma **caixa vazia** no lugar do
logotipo, defeito apontado por Guilherme nas peças N NULUGAR.

O identificador `codProcesso` também morre com a sessão, então não há como recuperar a
figura mais tarde por aquela URL; seria preciso refazer a busca do zero.

Para montar o print da consulta, usar a ferramenta do núcleo, que embute a figura:

```
python3 _nucleo/print_inpi.py consulta.html --logo figura_da_marca.png --saida-dir prints/
```

Variantes: `--variante completo` (padrão, mantém Petições e Publicações, para provar
despachos e datas) e `--variante ident` (só identificação, classificação, titulares e
datas). O script suprime a barra do Governo Federal, o rodapé do portal e os blocos
"Representante Legal" e "Prazos para prorrogação": é enquadramento, não edição de
conteúdo.

## 3.1 Documentos oficiais OBRIGATÓRIOS (regra de Guilherme, 13/08/2026)

Toda peça fundada em marca própria precisa destes três, buscados ANTES de declarar
qualquer pendência:

| Documento | Onde | Para quê |
|---|---|---|
| **Anexo de protocolo da petição inicial** | pePI → processo → tabela "Petições" → coluna Img/link do serviço 389 (pedido de registro). Se não abrir no pePI, tentar APOL (Chrome logado) | **Qualificação completa do cliente**: nome, CPF/CNPJ, endereço, e-mail, telefone. Nunca redigir com qualificação incompleta enquanto essa fonte não for esgotada |
| **Certificado de registro** | pePI → processo → seção "Publicações" → coluna "Certificado" (PDF). Baixar o arquivo | Prova documental da titularidade; entra como figura/anexo da peça |
| **Print do registro no APOL** | APOL via Chrome logado de Guilherme | Visão consolidada (vigência, apostilas, despachos) — complementa o certificado |

**Especificações**: o pePI trunca a especificação com "...". Sempre obter o **texto
integral** (expandir na tela, ou pegar do XML da RPI em revistas.inpi.gov.br) e salvar
no dossiê — a especificação integral alimenta a tabela comparativa da peça.

## 3.2 Identificação do notificado — esgotar antes de dizer "não identificado"

Checklist obrigatório em qualquer peça extrajudicial (regra de Guilherme, 13/08/2026):
1. Site próprio (do link da bio ou de busca) → rodapé (CNPJ/razão social/endereço),
   páginas de política/troca/privacidade, página "sobre", checkout;
2. WHOIS do domínio, se houver site;
3. Perfil do **WhatsApp Business** (nome da empresa, categoria, e-mail, endereço,
   catálogo são campos públicos);
4. Bio completa do perfil (clicar "mais"), botões de contato, destaques (stories de
   "entregas/pedidos" costumam trazer dados), loja do Instagram;
5. Marketplaces (Shopee, Elo7, Mercado Livre, Nuvemshop) e Google Meu Negócio;
6. Agregadores de CNPJ por **nome fantasia** na UF provável;
7. Busca web do nome + "CNPJ" / cidade.
Só depois disso registrar pendência — dizendo exatamente o que foi tentado.

## 4. Tabelas comparativas

Quando o módulo exigir comparação de marcas (MANIS, OPUS, NULLUS, RéX), montar tabela com:
- apresentação (nominativa/mista/figurativa) lado a lado, com as imagens dos logotipos quando mista/figurativa;
- classes NCL e especificações completas de cada marca;
- análise gráfica, fonética e ideológica (padrão Manual de Marcas, item 5.11.1);
- público-alvo e canal de venda de cada uma.

## 5. Contornos para fontes de difícil acesso (validado no teste Aukai, 05/08/2026)

| Lacuna | Rotas, em ordem de preferência |
|---|---|
| Conteúdo atrás de login (Instagram: data do 1º post, stories, etc.) | 1) **Coleta assistida por sessão logada** (ver 5.1); 2) Print fornecido pelo próprio cliente (dono da conta — melhor valor probatório); 3) Wayback Machine (web.archive.org) — snapshot datado do perfil como reforço neutro. |
| Histórico cadastral (CNAE/endereço antigo de CNPJ) | 1) Arquivo do escritório — perguntar no briefing se há prints antigos capturados à época (padrão da peça Aukai real); 2) Wayback Machine sobre agregadores de CNPJ (casadosdados, cnpj.biz) — snapshot antigo mostra o CNAE anterior com data; 3) JUCESC — consulta pública de atos arquivados (data do arquivamento da alteração é prova direta; teor via certidão simplificada = ato de Guilherme, taxa). |
| Petição/inteiro teor no INPI (APOL) | **Coleta assistida por sessão logada** (ver 5.1); sem sessão, registrar pendência e seguir. |

### 5.1 Coleta assistida por sessão logada (Claude in Chrome)

Fluxo padrão para APOL, Instagram e qualquer fonte que exija login:

1. O GuiLex/investigador identifica a necessidade e PEDE: *"preciso do APOL/Instagram
   para este caso — faça login no seu Chrome e me avise quando estiver pronto"*.
2. Guilherme (ou Victor) faz o login pessoalmente no Chrome dele. Credencial NUNCA
   passa pelo GuiLex — regra absoluta 3 do CLAUDE.md.
3. Com o "pronto", o coletor conecta via **claude-in-chrome** (Chrome real do usuário),
   navega, captura os prints e cataloga em `fontes.md` como qualquer evidência.
4. Regras duras da coleta assistida:
   - NUNCA tocar em campo de login/senha/2FA — se aparecer tela de login, parar e avisar;
   - **APOL é somente leitura**: consultar e capturar; jamais preencher, peticionar ou
     protocolar qualquer coisa;
   - Instagram/redes: apenas visualizar e capturar; nunca curtir, seguir, comentar ou
     enviar mensagem;
   - sessão caiu no meio → parar, avisar, aguardar novo login;
   - ao fim da coleta, avisar que terminou (o usuário pode deslogar se quiser).

**Efeito acervo**: toda captura datada de hoje é a prova contemporânea dos casos futuros.
O diretório `casos/` é o banco de provas do escritório — nunca apagar evidências de casos
encerrados.

## 6. Regras de integridade

1. **Nunca fabricar evidência.** Se não encontrar, registrar "não localizado" no `fontes.md` e informar Guilherme.
2. **Nunca citar doutrina/jurisprudência fora de `_nucleo/fontes_validadas.md`** ou dos modelos aprovados; citação inédita exige validação prévia de Guilherme. Jurisprudência nova é pesquisada pelo plug-in JURIS (skill /juris): STJ oficial e JusBrasil primeiro, Guilherme escolhe na Mesa JURIS; o investigador não pesquisa precedente judicial.
3. Print deve mostrar contexto suficiente (URL visível quando possível; data implícita registrada no catálogo).
4. Módulo NULLUS: escopo probatório restrito a documentos oficiais INPI/APOL, **salvo autorização expressa** (aprendizado da memória do projeto).
5. Datas e prazos: sempre conferir a RPI real — prazo calculado é conferido pelo revisor.
