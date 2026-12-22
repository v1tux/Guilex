// MODELO v0 (PROPOSTA) | Relatório de situação de processos por titular | módulo ANALYSYS
// Primeira estrutura proposta pelo GuiLex em 13/10/2026, a pedido de Guilherme, para ele aperfeiçoar e validar.
// TODOS OS DADOS SÃO FICTÍCIOS: titulares, marcas, números de processo, datas e despachos servem só para
// mostrar a forma do relatório. Nenhum relatório real pode reaproveitar estes valores.
// Estilo: sem travessão e sem hífen como pontuação.
const { criarPeca } = require("../_nucleo/lib_peca.js");
const { Paragraph } = require("docx");

const p = criarPeca(__dirname, { figurasJson: "figuras.json" });
const { R, P, body, h1, h2, center, item, espaco, cell, linha, tabela, add, assinatura } = p;
const hd = (t, w) => cell(t, { bold: true, centered: true, shade: true, w, size: 16 });
const c = (t, w, o = {}) => cell(t, { w, size: 16, ...o });
const cc = (t, w, o = {}) => cell(t, { w, size: 16, centered: true, ...o });
const VERDE = "E2EFDA", AMARELO = "FFF2CC", VERMELHO = "F8D7DA";
const rotulo = (k, v) => P([R(k + ": ", { bold: true }), R(v)], { spacing: { line: 276, after: 60 } });
const respiro = () => new Paragraph({ spacing: { after: 120 }, children: [] });

// ------------------------------------------------------------------ aviso de modelo
add(tabela([8504], [linha([cell("MODELO v0, PROPOSTA DE ESTRUTURA PARA VALIDAÇÃO DE GUILHERME\nTodos os titulares, marcas, números de processo, datas e despachos deste documento são fictícios e servem apenas para ilustrar a forma do relatório.", { w: 8504, shade: AMARELO, centered: true, size: 17, bold: true })])]));
add(espaco());

// ------------------------------------------------------------------ título e identificação
add(center([R("RELATÓRIO DE SITUAÇÃO DE PROCESSOS NO INPI", { bold: true, size: 26 })], { spacing: { after: 60 } }));
add(center([R("Levantamento por titular (CNPJ e CPF)", { size: 21 })], { spacing: { after: 320 } }));

add(rotulo("Cliente", "ALFA COMÉRCIO DE ALIMENTOS LTDA, CNPJ 00.000.000/0001-00"));
add(rotulo("Solicitante", "Sócio 1 (nome completo), CPF 000.000.000-00"));
add(rotulo("Objeto", "situação dos pedidos e registros de marca vinculados às empresas do grupo e aos seus sócios"));
add(rotulo("Titulares pesquisados", "2 pessoas jurídicas e 2 pessoas físicas, relacionadas no item 2"));
add(rotulo("Data-base da consulta", "13/10/2026, RPI nº 0000, de 00/00/2026"));
add(rotulo("Responsável", "Guilherme Stefanello, OAB/SC 61.362-A e OAB/PR 102.296"));
add(espaco());

// ------------------------------------------------------------------ 1
add(h1("1. SÍNTESE"));
add(body("Este relatório apresenta todos os processos de marca localizados no INPI em nome das empresas e dos sócios indicados pelo cliente, com a situação de cada um na data-base da consulta. O levantamento responde a três perguntas: o que existe, em nome de quem está e o que exige providência."));
add(body("Foram localizados 7 processos. Em resumo:"));
add(item("a) 4 processos estão em nome das pessoas jurídicas e 3 estão em nome de pessoas físicas;"));
add(item("b) 3 registros estão em vigor, 2 pedidos estão em andamento e 2 processos estão encerrados (1 arquivado e 1 indeferido);"));
add(item("c) a marca principal do negócio, ALFA SABOR, tem registro na classe 43 em nome da empresa e pedido na classe 30 em nome do Sócio 2, pessoa física (item 6.1);"));
add(item("d) há 1 prazo correndo, de prorrogação de registro, com término em 10/03/2027 (item 7);"));
add(item("e) não foi localizada anotação de transferência de titularidade em nenhum dos processos."));

// ------------------------------------------------------------------ 2
add(h1("2. ESCOPO E MÉTODO"));
add(body("A pesquisa foi feita na base de marcas do INPI (Busca Web, pePI), pelo campo de titular, com o CNPJ ou o CPF de cada pessoa indicada e, de forma complementar, pelo nome. Cada processo localizado foi aberto individualmente para leitura da ficha, da especificação, dos despachos e das petições. As telas consultadas estão reproduzidas no Anexo."));
add(tabela([600, 3704, 2300, 1900], [
  linha([hd("Ref.", 600), hd("Titular pesquisado", 3704), hd("Documento", 2300), hd("Vínculo", 1900)], { header: true }),
  linha([cc("T1", 600), c("ALFA COMÉRCIO DE ALIMENTOS LTDA", 3704), cc("CNPJ 00.000.000/0001-00", 2300), cc("Empresa cliente", 1900)]),
  linha([cc("T2", 600), c("BETA FRANQUIAS LTDA", 3704), cc("CNPJ 11.111.111/0001-11", 2300), cc("Empresa do grupo", 1900)]),
  linha([cc("T3", 600), c("Sócio 1 (nome completo)", 3704), cc("CPF 000.000.000-00", 2300), cc("Sócio, solicitante", 1900)]),
  linha([cc("T4", 600), c("Sócio 2 (nome completo)", 3704), cc("CPF 111.111.111-11", 2300), cc("Sócio", 1900)]),
]));
add(espaco());
add(body("Limites do levantamento: (i) o relatório retrata a situação na data-base e não substitui o acompanhamento semanal da RPI; (ii) a busca por titular depende do documento e da grafia cadastrados no INPI, de modo que processos depositados com outro CNPJ, outro CPF ou por terceiros (familiares, outras empresas) não aparecem; (iii) o escopo abrange somente marcas; patentes, desenhos industriais e programas de computador não foram pesquisados."));

// ------------------------------------------------------------------ 3
add(h1("3. PANORAMA POR TITULAR"));
const W3 = [2504, 1150, 1150, 1300, 1250, 1150];
const tot = (t, w) => cc(t, w, { bold: true, shade: true });
add(tabela(W3, [
  linha([hd("Titular", W3[0]), hd("Processos", W3[1]), hd("Registros em vigor", W3[2]), hd("Pedidos em andamento", W3[3]), hd("Encerrados", W3[4]), hd("Com prazo aberto", W3[5])], { header: true }),
  linha([c("T1, ALFA COMÉRCIO DE ALIMENTOS LTDA", W3[0]), cc("3", W3[1]), cc("2", W3[2]), cc("0", W3[3]), cc("1", W3[4]), cc("1", W3[5])]),
  linha([c("T2, BETA FRANQUIAS LTDA", W3[0]), cc("1", W3[1]), cc("0", W3[2]), cc("1", W3[3]), cc("0", W3[4]), cc("0", W3[5])]),
  linha([c("T3, Sócio 1", W3[0]), cc("1", W3[1]), cc("1", W3[2]), cc("0", W3[3]), cc("0", W3[4]), cc("0", W3[5])]),
  linha([c("T4, Sócio 2", W3[0]), cc("2", W3[1]), cc("0", W3[2]), cc("1", W3[3]), cc("1", W3[4]), cc("0", W3[5])]),
  linha([c("TOTAL", W3[0], { bold: true, shade: true }), tot("7", W3[1]), tot("3", W3[2]), tot("2", W3[3]), tot("2", W3[4]), tot("1", W3[5])]),
]));
add(espaco());

// ------------------------------------------------------------------ 4
add(h1("4. QUADRO COMPARATIVO DOS PROCESSOS"));
add(body("O quadro reúne todos os processos localizados, ordenados por marca, para que as sobreposições entre titulares fiquem visíveis. As cores indicam a situação: verde para registro em vigor, amarelo para pedido em andamento e vermelho para processo encerrado."));
const W4 = [460, 1300, 1500, 1100, 550, 700, 1150, 1744];
const l4 = (n, proc, marca, apres, ncl, tit, dep, sit, cor) => linha([cc(n, W4[0]), cc(proc, W4[1]), c(marca, W4[2], { bold: true }), cc(apres, W4[3]), cc(ncl, W4[4]), cc(tit, W4[5]), cc(dep, W4[6]), c(sit, W4[7], { shade: cor })]);
add(tabela(W4, [
  linha([hd("Nº", W4[0]), hd("Processo", W4[1]), hd("Marca", W4[2]), hd("Apres.", W4[3]), hd("NCL", W4[4]), hd("Tit.", W4[5]), hd("Depósito", W4[6]), hd("Situação na data-base", W4[7])], { header: true }),
  l4("1", "9XX.XXX.001", "ALFA SABOR", "Mista", "43", "T1", "05/08/2015", "Registro em vigor até 10/03/2027", VERDE),
  l4("2", "9XX.XXX.002", "ALFA SABOR", "Nominativa", "30", "T4", "14/02/2026", "Pedido aguardando exame de mérito", AMARELO),
  l4("3", "9XX.XXX.003", "ALFA SABOR EXPRESS", "Mista", "43", "T2", "20/11/2025", "Pedido com oposição, aguardando exame", AMARELO),
  l4("4", "9XX.XXX.004", "ALFA", "Nominativa", "35", "T1", "05/08/2015", "Arquivado por falta de pagamento da concessão", VERMELHO),
  l4("5", "9XX.XXX.005", "CASA ALFA", "Mista", "43", "T1", "09/06/2020", "Registro em vigor até 18/01/2032", VERDE),
  l4("6", "9XX.XXX.006", "DONA BETA", "Nominativa", "43", "T3", "22/03/2019", "Registro em vigor até 04/11/2030", VERDE),
  l4("7", "9XX.XXX.007", "DONA BETA GOURMET", "Mista", "29", "T4", "30/07/2022", "Indeferido, sem recurso; decisão definitiva", VERMELHO),
]));
add(espaco());

// ------------------------------------------------------------------ 5
add(h1("5. ANÁLISE DOS PROCESSOS POR TITULAR"));
add(body("Cada processo é descrito em uma ficha com os dados de identificação, o histórico relevante de despachos e a leitura da situação atual. Os processos são referidos pelo número de ordem do quadro do item 4."));

function ficha(titulo, dados, historico, leitura) {
  add(h2(titulo));
  add(tabela([2300, 6204], dados.map(([k, v]) => linha([c(k, 2300, { bold: true, shade: true }), c(v, 6204)]))));
  add(respiro());
  add(tabela([1300, 1000, 6204], [
    linha([hd("Data", 1300), hd("RPI", 1000), hd("Despacho ou evento", 6204)], { header: true }),
    ...historico.map(([d, r, t]) => linha([cc(d, 1300), cc(r, 1000), c(t, 6204)])),
  ]));
  add(respiro());
  leitura.forEach((t) => add(body(t)));
}

add(h1("5.1. T1, ALFA COMÉRCIO DE ALIMENTOS LTDA (3 processos)"));
ficha("Processo 1, nº 9XX.XXX.001, ALFA SABOR", [
  ["Marca e apresentação", "ALFA SABOR, mista"],
  ["Classe e especificação", "NCL 43: serviços de restaurante; lanchonete; serviços de bufê."],
  ["Titular atual", "ALFA COMÉRCIO DE ALIMENTOS LTDA, CNPJ 00.000.000/0001-00"],
  ["Procurador", "Eixo Propriedade Intelectual"],
  ["Depósito e concessão", "Depositado em 05/08/2015; registro concedido em 10/03/2017"],
  ["Vigência", "Até 10/03/2027"],
  ["Situação", "Registro de marca em vigor"],
], [
  ["05/08/2015", "0000", "Depósito do pedido de registro"],
  ["00/00/2016", "0000", "Publicação do pedido para oposição; sem oposições"],
  ["00/00/2017", "0000", "Deferimento do pedido"],
  ["10/03/2017", "0000", "Concessão do registro"],
], [
  "Situação atual: o registro está concedido e em vigor. O pedido passou por todas as fases sem incidentes (publicação, prazo de oposição sem manifestações, deferimento e pagamento da concessão) e não há petição pendente de exame, exigência a cumprir, processo de nulidade ou pedido de caducidade em andamento. Na prática, a titular tem hoje o direito de uso exclusivo do sinal na classe 43, em todo o território nacional, até o fim da vigência.",
  "É o registro mais antigo e o principal ativo marcário do grupo: protege o sinal ALFA SABOR justamente na atividade central do negócio. Está em nome da pessoa jurídica desde o depósito e não há anotação de transferência, licença ou gravame.",
  "Ponto de atenção: o registro está no último ano de vigência. O pedido de prorrogação pode ser apresentado até 10/03/2027 no prazo ordinário e, com retribuição adicional, nos seis meses seguintes (art. 133 da LPI). Sem prorrogação, o registro se extingue.",
]);
ficha("Processo 4, nº 9XX.XXX.004, ALFA", [
  ["Marca e apresentação", "ALFA, nominativa"],
  ["Classe e especificação", "NCL 35: comércio de produtos alimentícios."],
  ["Titular", "ALFA COMÉRCIO DE ALIMENTOS LTDA, CNPJ 00.000.000/0001-00"],
  ["Depósito", "05/08/2015"],
  ["Situação", "Pedido definitivamente arquivado"],
], [
  ["05/08/2015", "0000", "Depósito do pedido de registro"],
  ["00/00/2017", "0000", "Deferimento do pedido"],
  ["00/00/2017", "0000", "Arquivamento por falta de pagamento da retribuição de concessão"],
], [
  "Situação atual: o processo está encerrado de forma definitiva. O último despacho é o de arquivamento, publicado em 2017; não houve petição posterior e o prazo para qualquer providência no próprio processo se esgotou há anos. Não há como reativá-lo: a proteção do sinal depende de um novo pedido.",
  "O pedido foi deferido, mas a taxa de concessão não foi paga e o processo foi arquivado. Não gera nenhum direito hoje. O sinal ALFA, isolado, está sem proteção na classe 35, e um novo depósito seria examinado do zero, sujeito às marcas de terceiros depositadas desde então.",
]);
add(body("[O processo 5 (CASA ALFA) segue o mesmo formato de ficha. Neste modelo ele foi omitido para não alongar o exemplo.]"));

add(h1("5.2. T4, Sócio 2, pessoa física (2 processos)"));
ficha("Processo 2, nº 9XX.XXX.002, ALFA SABOR", [
  ["Marca e apresentação", "ALFA SABOR, nominativa"],
  ["Classe e especificação", "NCL 30: molhos; temperos; massas alimentícias."],
  ["Titular", "Sócio 2 (nome completo), CPF 111.111.111-11"],
  ["Procurador", "Outro escritório (nome conforme a ficha)"],
  ["Depósito", "14/02/2026"],
  ["Situação", "Pedido publicado, sem oposição, aguardando exame de mérito"],
], [
  ["14/02/2026", "0000", "Depósito do pedido de registro"],
  ["00/00/2026", "0000", "Publicação do pedido para oposição"],
  ["00/00/2026", "0000", "Decurso do prazo de oposição, sem manifestações"],
], [
  "Situação atual: o pedido está em andamento, na fila do exame de mérito. Foi publicado, o prazo de oposição terminou sem manifestações de terceiros e não há exigência pendente. Enquanto não houver decisão, o depositante tem apenas expectativa de direito; o INPI ainda pode deferir, indeferir ou formular exigência, e não há prazo legal para que isso ocorra.",
  "O pedido reproduz o elemento nominativo da marca registrada da empresa (processo 1), em classe diferente e em nome de pessoa física. Foi depositado em 2026, por procurador distinto do que atende a empresa.",
  "O prazo de oposição já se encerrou. O exame de mérito ainda não ocorreu, e a anterioridade da empresa na classe 43 pode ou não ser apontada de ofício pelo examinador, conforme a afinidade que ele reconheça entre os serviços de restaurante e os produtos da classe 30.",
]);
add(body("[As seções dos titulares T2 e T3 e a ficha do processo 7 seguem o mesmo formato.]"));

// ------------------------------------------------------------------ 6
add(h1("6. SOBREPOSIÇÕES E PONTOS DE ATENÇÃO"));
add(h2("6.1. Mesma marca em titulares diferentes"));
add(tabela([1700, 2268, 2268, 2268], [
  linha([hd("Sinal", 1700), hd("Em nome de pessoa jurídica", 2268), hd("Em nome de pessoa física", 2268), hd("Observação", 2268)], { header: true }),
  linha([c("ALFA SABOR", 1700, { bold: true }), c("Proc. 1 (T1), NCL 43, registro em vigor\nProc. 3 (T2), NCL 43, pedido com oposição", 2268), c("Proc. 2 (T4), NCL 30, pedido em andamento", 2268), c("Três titulares distintos para o mesmo núcleo ALFA SABOR", 2268)]),
  linha([c("DONA BETA", 1700, { bold: true }), c("Nenhum", 2268), c("Proc. 6 (T3), NCL 43, registro em vigor\nProc. 7 (T4), NCL 29, indeferido", 2268), c("Marca usada pela empresa, registrada apenas em nome de sócio", 2268)]),
]));
add(espaco());
add(body("O sinal ALFA SABOR está distribuído entre a empresa cliente, outra empresa do grupo e um dos sócios. Enquanto os titulares atuam em conjunto, a situação tende a ser tolerada. Em caso de separação, cada titular passa a ter direito próprio e autônomo sobre o seu processo, e os sinais podem se tornar obstáculo recíproco."));
add(body("A marca DONA BETA identifica uma unidade explorada pela empresa, mas o registro pertence ao Sócio 1, pessoa física. Não foi localizada anotação de licença de uso em favor da empresa."));
add(h2("6.2. Processos encerrados que deixaram lacuna"));
add(body("Os processos 4 (ALFA, NCL 35) e 7 (DONA BETA GOURMET, NCL 29) não geram direitos. As atividades que eles cobririam estão hoje sem proteção marcária."));
add(h2("6.3. Transferências e anotações"));
add(body("Nenhum dos 7 processos registra petição ou anotação de transferência de titularidade, alteração de nome ou sede, licença ou limitação. Qualquer reorganização da titularidade entre os sócios e as empresas ainda está por ser formalizada no INPI."));

// ------------------------------------------------------------------ 7
add(h1("7. PRAZOS E PROVIDÊNCIAS"));
const W7 = [1300, 1650, 2754, 1400, 1400];
add(tabela(W7, [
  linha([hd("Processo", W7[0]), hd("Marca", W7[1]), hd("Providência", W7[2]), hd("Prazo final", W7[3]), hd("A quem cabe", W7[4])], { header: true }),
  linha([cc("9XX.XXX.001", W7[0]), c("ALFA SABOR", W7[1]), c("Pedido de prorrogação do registro (prazo ordinário)", W7[2]), cc("10/03/2027", W7[3], { bold: true }), cc("T1", W7[4])]),
  linha([cc("9XX.XXX.003", W7[0]), c("ALFA SABOR EXPRESS", W7[1]), c("Acompanhar o exame da oposição; sem prazo aberto para o titular", W7[2]), cc("Sem prazo", W7[3]), cc("T2", W7[4])]),
  linha([cc("9XX.XXX.002", W7[0]), c("ALFA SABOR", W7[1]), c("Acompanhar o exame de mérito; eventual decisão abre prazo de recurso ou de nulidade", W7[2]), cc("Sem prazo", W7[3]), cc("T4", W7[4])]),
]));
add(espaco());

// ------------------------------------------------------------------ 8
add(h1("8. CONSIDERAÇÕES E RECOMENDAÇÕES"));
add(body("[Seção opcional. Entra apenas quando Guilherme quiser que o relatório vá além do retrato dos fatos. O conteúdo abaixo é exemplo de formato; as teses e recomendações de cada caso são definidas por Guilherme.]"));
add(item("a) Prorrogar o registro nº 9XX.XXX.001 dentro do prazo ordinário, por ser o principal ativo do grupo."));
add(item("b) Definir, no acordo entre os sócios, a quem caberá cada marca, e formalizar as cessões no INPI. Na cessão, observar que ela deve abranger todos os registros e pedidos do cedente de marcas iguais ou semelhantes para produtos ou serviços idênticos, semelhantes ou afins (art. 135 da LPI)."));
add(item("c) Avaliar medida em face do pedido nº 9XX.XXX.002, depositado em nome de pessoa física com o sinal da empresa."));
add(item("d) Avaliar novo depósito para as atividades descobertas pelos processos encerrados."));

// ------------------------------------------------------------------ 9
add(h1("9. RESSALVAS"));
add(body("As informações deste relatório foram extraídas da base pública do INPI na data-base indicada e refletem o que estava publicado naquele momento. Despachos posteriores podem alterar a situação descrita. O relatório não examina o uso efetivo das marcas, os contratos entre as partes nem os atos societários, salvo quando expressamente mencionados."));

assinatura();

// ------------------------------------------------------------------ anexo
add(h1("ANEXO. TELAS CONSULTADAS NO INPI"));
add(body("[No relatório real, este anexo traz o print da busca por titular de cada CNPJ e CPF e o print da ficha de cada processo, recortados e numerados como Figuras, com a data da consulta na legenda. Neste modelo não há figuras porque os dados são fictícios.]"));

p.salvar(__dirname + "/entrega_modelo/MODELO_v0_Relatorio_AnalySys_PROPOSTA.docx");
