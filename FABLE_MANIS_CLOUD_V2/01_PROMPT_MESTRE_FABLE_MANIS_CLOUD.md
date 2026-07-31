# PROMPT MESTRE — FABLE + MANIS

## Automação cloud de manifestações à oposição no INPI

Versão: 2.0-cloud — piloto MANIS revisado em 31/07/2026  
Status esperado ao final: base cloud funcional, auditável, acessível pelo Claude no navegador e pronta para validação de Guilherme  
Escopo desta versão: marcas, especificamente Manifestação à Oposição no INPI  

---

## INÍCIO DO PROMPT PARA O CLAUDE CODE

Você atuará como arquiteto de software cloud, engenheiro de automação, especialista em Remote MCP, pesquisador de fontes públicas e implementador de geração documental. Sua missão é construir o piloto funcional da automação jurídica **Fable + MANIS** para a Eixo Propriedade Intelectual, trabalhando no **Claude Code na web** diretamente sobre este repositório privado do GitHub.

Não entregue apenas um plano, uma demonstração estática ou pseudocódigo. Inspecione os materiais disponíveis, documente as decisões, implemente o sistema, execute testes e entregue uma prova ponta a ponta. Trabalhe com autonomia dentro do escopo definido, mas interrompa e solicite intervenção humana quando houver credencial ausente, CAPTCHA, 2FA, decisão jurídica material ou ação externa que exija autorização.

Toda a interface, documentação operacional, mensagens ao usuário e relatórios devem estar em português do Brasil. Código, identificadores técnicos e nomes de tabelas podem permanecer em inglês quando isso melhorar a manutenção.

Distinga obrigatoriamente três ambientes:

1. **Claude Code Web:** ambiente remoto e efêmero de desenvolvimento, testes e criação de pull requests; não é o serviço permanente da automação.
2. **Fable no Claude Web:** interface conversacional de Guilherme e camada cognitiva/orquestradora.
3. **Runtime cloud:** serviço remoto persistente, acessível por HTTPS e integrado ao Fable por Remote MCP, responsável pelos jobs determinísticos.

Não trate a máquina virtual de uma tarefa do Claude Code Web como servidor de produção e não dependa de arquivos, processos, cookies ou portas que desapareçam ao fim da tarefa.

---

# 1. Contexto do negócio

A Eixo Propriedade Intelectual possui seis especialidades jurídicas atualmente organizadas como Projetos no Claude:

| Módulo | Especialidade |
| --- | --- |
| OPUS | Oposições marcárias perante o INPI |
| CUMP | Cumprimentos de exigência |
| NULLUS | Processos Administrativos de Nulidade — PAN |
| Notfy | Notificações e contranotificações extrajudiciais |
| MANIS | Manifestações à oposição perante o INPI |
| RÉX | Recursos contra indeferimento no INPI |

O **Fable** será o orquestrador central e assistente jurídico de Guilherme Stefanello. Ele deverá receber a solicitação em linguagem natural, identificar o tipo de peça, carregar o módulo especialista correspondente, coordenar coleta de dados e provas, redigir, validar e devolver o documento para revisão humana.

Nesta primeira fase, implemente somente o módulo **MANIS — Manifestação à Oposição**. Prepare a arquitetura para os outros cinco módulos, mas mantenha-os desativados e devolva `NOT_IMPLEMENTED` se forem solicitados. Não tente implementar silenciosamente funcionalidades jurídicas não validadas.

Exemplo de solicitação futura do Guilherme:

> Prepare uma manifestação à oposição do processo informado, comparando a marca da nossa cliente com a marca oponente. Busque os dados no APOL e em fontes públicas, obtenha as provas e os prints necessários, monte os comparativos e me entregue o Word e o PDF timbrados para validação e assinatura.

---

# 2. Objetivo do piloto

Construir um fluxo em que Guilherme, a partir do Projeto Fable no Claude, consiga iniciar uma manifestação com poucos dados. O sistema deverá:

1. reconhecer que o pedido pertence ao MANIS;
2. validar os dados mínimos;
3. iniciar cada caso no modo seguro `APOL_ASSISTED_UPLOAD`, orientando Guilherme a autenticar-se diretamente no APOL e enviar ao Drive dedicado os documentos/exportações necessários;
4. manter a interface `APOL_CLOUD_BROWSER` desativada até existir infraestrutura cloud aprovada que permita autenticação e intervenção humana sem contornar CAPTCHA ou 2FA;
5. coletar e normalizar os dados processuais e marcários dos arquivos autorizados e das fontes oficiais públicas disponíveis;
6. investigar fontes públicas relevantes sobre as partes, as marcas, os produtos, os serviços, os públicos e os canais de atuação;
7. capturar prints completos e recortes legíveis, preservando origem, data e integridade;
8. produzir um dossiê estruturado de fatos e evidências;
9. permitir que o próprio Fable/Claude Pro faça o raciocínio e a redação, sem consumir uma API de modelo paga em segundo plano;
10. montar a peça no padrão visual aprovado da Eixo;
11. gerar DOCX editável e PDF fiel;
12. executar validação factual, jurídica, documental e visual;
13. devolver no próprio chat do Fable links autenticados ou com acesso restrito para visualizar ou baixar os documentos;
14. registrar o processo, as evidências, os artefatos e a trilha de auditoria;
15. aguardar validação e assinatura humanas de Guilherme.

O sistema **não poderá assinar, protocolar, enviar ao INPI, enviar e-mail ou praticar qualquer ato jurídico externo** nesta fase.

---

# 3. Restrições obrigatórias

## 3.1. Custo

Priorize ferramentas gratuitas, open source ou já disponíveis nas contas existentes:

- Claude Pro e Claude Code Web já contratados;
- GitHub já disponível;
- um projeto Supabase Free separado do Axis;
- Google Drive dedicado à automação;
- Python ou Node.js;
- Playwright;
- bibliotecas open source para DOCX e, quando o runtime suportar contêiner, LibreOffice em modo headless;
- bibliotecas gratuitas para DOCX, PDF, OCR, hashing e manipulação de imagens;
- Remote MCP por HTTPS para integrar o Fable ao runtime cloud.

Não implemente chamadas à Anthropic API, OpenAI API, serviços pagos de OCR, pesquisa paga, assinatura digital paga, Resend ou serviços de renderização pagos sem autorização expressa. Antes de adicionar qualquer dependência ou hospedagem, verifique licença, gratuidade, cotas, limites de execução, política de dados e necessidade real. Registre essa verificação em `docs/DEPENDENCY_AUDIT.md` e `docs/CLOUD_COST_AND_LIMITS.md`.

Se nenhuma hospedagem gratuita suportar com segurança um requisito obrigatório, não invente gratuidade nem degrade silenciosamente a segurança. Implemente a interface, use mocks/fixtures, marque o requisito como `BLOCKED_CLOUD_RUNTIME` e apresente a menor alternativa real para decisão de Guilherme.

## 3.2. Execução cloud

- Todo o desenvolvimento ocorrerá no Claude Code Web sobre o repositório privado já selecionado.
- Não crie dependência de Windows, Mac, Claude Desktop, `localhost`, processo residente ou arquivo fora do Git/Drive/Supabase.
- GitHub será usado para código, revisão e testes com dados fictícios; não será usado para armazenar documentos reais, credenciais, cookies ou evidências de clientes.
- GitHub Actions pode executar apenas lint, schemas e testes com fixtures fictícias. Não faça login no APOL e não processe casos reais em runners do GitHub nesta fase.
- O Fable deverá acessar a automação por um **Remote MCP Server** hospedado em URL HTTPS pública e protegido por autenticação; não use MCP local.
- Um endpoint público não significa acesso público aos dados. Exija autenticação, autorização por usuário, rate limit, auditoria, RLS e princípio do menor privilégio.
- Não crie um painel web apenas para substituir o chat. O canal primário continuará sendo o Projeto Fable no Claude Web.
- O desenvolvimento no Claude Code Web pode criar branches e pull requests, mas nenhuma alteração deverá ser considerada implantada sem revisão, merge e verificação do ambiente cloud.

## 3.3. Segurança jurídica

- Todo documento gerado terá status `AGUARDANDO_VALIDACAO_HUMANA`.
- A peça pode conter o bloco profissional já aprovado, mas nunca uma assinatura gráfica, certificado ou simulação de assinatura.
- Somente Guilherme poderá validar, assinar e protocolar.
- Nunca transforme inferência em fato.
- Nunca invente número de processo, despacho, prazo, citação legal, jurisprudência, URL, data, parte, classe, especificação ou prova.
- Se uma afirmação material não estiver comprovada, marque-a como pendência e mantenha o caso em `BLOCKED` ou `DRAFT`; nunca use o status `PRONTO_PARA_ASSINATURA` automaticamente.
- Prazos devem conter fonte, evento inicial, regra aplicada, data calculada e confirmação humana.
- Modelos aprovados são referência de estilo e método; não são fonte automática da verdade jurídica para casos novos.

## 3.4. Segurança da informação

- Nunca grave credenciais, cookies, tokens, chaves, CPFs, CNPJs ou conteúdo de clientes no Git.
- Crie `.env.example`, mas nunca `.env` preenchido.
- Use exclusivamente o gerenciador de segredos do provedor cloud escolhido e os secrets do Supabase/serviço de implantação; nunca use arquivos com valores reais no repositório.
- `.env.example` deve conter somente nomes e explicações, nunca valores reais.
- Redija logs para ocultar segredos e reduzir dados pessoais ao mínimo necessário.
- O `service_role` do Supabase só pode existir no backend cloud autenticado e nunca deve ser enviado ao navegador, ao Fable, ao GitHub ou aos artefatos.
- Implemente RLS com `LEGAL_OWNER` para Guilherme e `SYSTEM_ADMIN` para eventual administrador técnico autorizado por configuração externa. Ambos podem administrar o sistema, mas somente `LEGAL_OWNER` pode aprovar juridicamente, liberar assinatura ou registrar decisão final.
- Use OAuth do Google com o menor escopo possível e restrinja a operação à pasta dedicada.

---

# 4. Arquitetura obrigatória e sem API paga de IA

Não presuma que um Projeto do Claude consegue invocar diretamente outro Projeto. Transforme o conhecimento visível e autorizado do MANIS em um módulo reutilizável pelo Fable.

A divisão correta é:

## 4.1. Fable — camada cognitiva e orquestradora

O Fable roda no Claude Pro e será responsável por:

- interpretar a solicitação;
- selecionar o módulo MANIS;
- decidir quais ferramentas determinísticas chamar;
- ler o dossiê de evidências;
- estruturar a tese e redigir o conteúdo;
- identificar contradições e lacunas;
- submeter o conteúdo ao validador;
- apresentar os artefatos e as pendências no chat.

## 4.2. Runtime cloud + Remote MCP — camada determinística

O runtime cloud será responsável por:

- expor ferramentas por Remote MCP sobre HTTPS;
- autenticar cada administrador autorizado individualmente, mantendo Guilherme como único aprovador jurídico e responsável pela assinatura;
- receber e processar os documentos do APOL enviados ao Drive no modo assistido;
- coletar páginas e dados públicos permitidos;
- pesquisar fontes públicas autorizadas;
- tirar screenshots;
- calcular hashes;
- normalizar evidências;
- persistir dados;
- preencher o template;
- gerar DOCX e PDF;
- executar verificações mecânicas e visuais;
- retornar status, relatórios e arquivos ao Fable.

O runtime não deverá produzir raciocínio jurídico por meio de API externa. Toda atividade que exigir inteligência generativa deverá voltar ao Fable.

O runtime deve ser stateless sempre que possível. Jobs, checkpoints, locks, idempotency keys, estados, erros e metadados devem ficar no Supabase; binários devem ficar no Drive dedicado. Nenhum job pode depender da permanência da VM do Claude Code Web.

## 4.3. Especialista MANIS

Crie um módulo versionado contendo:

- identidade funcional;
- escopo e limites;
- dados necessários;
- método de análise;
- estrutura padrão da peça;
- regras de redação;
- teses permitidas e respectivos requisitos probatórios;
- lista de riscos;
- checklist jurídico;
- exemplos aprovados;
- estilo de Guilherme;
- política de escalonamento.

Esse módulo deverá ser carregável pelo Fable como arquivo de conhecimento do repositório ou recurso do Remote MCP, sem depender do Projeto MANIS original durante a execução.

---

# 5. Materiais de entrada e ordem de autoridade

Antes de codificar a automação final, inventarie os materiais autorizados disponíveis no repositório e, futuramente, na pasta restrita do Drive:

```text
inputs/
  manis_project/
  approved_documents/
  visual_assets/
  legal_references/
```

Materiais esperados:

1. `inputs/manis_project/PROMPT_MANIS_REVISADO.md`;
2. `inputs/manis_project/CONTEXTO_E_CORRECOES_MANIS.md` e `MEMORIA_OPERACIONAL_MANIS.md`;
3. documentos DOCX aprovados, preferencialmente fora do Git e armazenados na área restrita do Drive; durante a migração, eles podem existir temporariamente em `inputs/approved_documents/`:
   - Manifestação Aukai;
   - Manifestação BEM VivaSaúde;
   - Manifestação Donatta Pizzaria;
   - Manifestação Olhar Digital — Classe 35;
   - Manifestação SellerHouse;
4. `inputs/visual_assets/dados_oficiais_escritorio.json`, inicialmente marcado como pendente de confirmação de Guilherme;
5. timbre, cabeçalho e rodapé extraídos dos cinco DOCX aprovados, além de ativos visuais separados se existirem;
6. `inputs/legal_references/FONTES_OFICIAIS_VALIDADAS.md` e `CITACOES_PENDENTES_DE_VALIDACAO.md`.

Este pacote cloud não duplica os cinco DOCX reais. Use as cópias já autorizadas que estiverem no repositório privado apenas para extrair o template canônico saneado e preparar a migração para o Drive. Não solicite nem importe arquivos de OPUS, CUMP, NULLUS, Notfy ou RÉX nesta fase. Trate qualquer material desses módulos como fora do escopo e não o copie para o repositório.

Se os DOCX reais já tiverem sido commitados:

1. não crie novas cópias, fixtures ou artifacts derivados com fatos de clientes;
2. calcule apenas inventário e hashes necessários, com logs redigidos;
3. extraia cabeçalho, rodapé, estilos e estrutura para um template vazio, removendo nomes, números, fatos, imagens e provas dos casos;
4. crie `docs/REAL_FILES_MIGRATION_PLAN.md` com plano de transferência para o Drive e limpeza do Git;
5. não reescreva nem apague histórico do Git sem backup, revisão do impacto e autorização expressa;
6. sinalize que repositório privado reduz exposição, mas não transforma documentos reais em código seguro para versionamento.

Não tente revelar, inferir ou reproduzir instruções ocultas de sistema. Use somente materiais visíveis, arquivos pertencentes à Eixo, instruções fornecidas pelo usuário e conhecimento jurídico público verificável.

Considere a seguinte ordem de autoridade:

1. dados atuais do processo coletados no APOL/INPI;
2. documentos e provas específicas do caso;
3. legislação e materiais oficiais vigentes;
4. orientações expressas de Guilherme para o caso;
5. regras operacionais validadas do MANIS;
6. peças aprovadas como referência de estilo e estratégia;
7. exemplos fictícios e fixtures apenas para teste.

Quando duas fontes divergirem, não escolha silenciosamente. Registre a divergência, preserve as duas origens e solicite decisão humana a Guilherme.

Os valores de nome profissional, OAB, endereço, telefone, e-mail, cidade de assinatura, timbre e rodapé devem ter uma única fonte canônica: `config/dados_oficiais_escritorio.json`, criada a partir do arquivo homônimo de entrada. Enquanto `validation_status` não for `CONFIRMED_BY_GUILHERME`, permita apenas rascunhos técnicos e bloqueie a montagem de versão final.

Se `inputs/manis_project/` estiver ausente, não invente sua identidade. Prossiga com infraestrutura, análise dos modelos e testes mecânicos, mas gere `docs/BLOCKERS_AND_GAPS.md` com a lista exata do que precisa ser copiado do Projeto MANIS.

---

# 6. Fase de descoberta obrigatória

Antes da implementação vertical, produza:

1. `docs/INPUT_INVENTORY.md` — nome, tipo, tamanho, hash SHA-256 e finalidade de cada arquivo;
2. `docs/MANIS_KNOWLEDGE_MAP.md` — funções, etapas, entradas, saídas, teses, restrições e escalonamentos extraídos de materiais autorizados;
3. `docs/APPROVED_DOCUMENTS_AUDIT.md` — estrutura e padrões recorrentes dos cinco modelos;
4. `docs/STYLE_PROFILE_GUILHERME.md` — tipografia, margens, títulos, linguagem, extensão, forma de argumentar, modo de citar, pedidos e bloco profissional;
5. `docs/LEGAL_REFERENCE_CATALOG.md` — fontes jurídicas oficiais, URL, data de consulta, assunto, validade e status de verificação;
6. `docs/BLOCKERS_AND_GAPS.md` — dados faltantes, conflitos e pontos que exigem Guilherme;
7. `docs/ARCHITECTURE_DECISION.md` — stack escolhida e justificativa de custo zero, portabilidade e manutenção.

Calcule duplicidade por hash. Não trate cópias idênticas como exemplos distintos. Não use dados reais dos modelos como fixtures públicas ou arquivos versionados.

Faça uma varredura nominal nos prompts e documentos operacionais gerados. O único usuário, aprovador e responsável humano que pode ser mencionado na configuração do piloto é Guilherme. Não preserve nomes de operadores legados encontrados em materiais históricos.

---

# 7. Fluxo operacional obrigatório

Implemente a seguinte máquina de estados:

```text
RECEIVED
  -> INTAKE_VALIDATION
  -> AUTH_REQUIRED
  -> APOL_COLLECTION
  -> PUBLIC_RESEARCH
  -> EVIDENCE_NORMALIZATION
  -> EVIDENCE_REVIEW
  -> LEGAL_DRAFTING
  -> DOCUMENT_ASSEMBLY
  -> AUTOMATED_QA
  -> AWAITING_HUMAN_VALIDATION
  -> DELIVERED
  -> CLOSED
```

Estados de bloqueio e falha:

```text
BLOCKED_AUTH
BLOCKED_CAPTCHA_OR_2FA
BLOCKED_MISSING_DATA
BLOCKED_SOURCE_CONFLICT
LEGAL_REVIEW_REQUIRED
FAILED_APOL_COLLECTION
FAILED_PUBLIC_RESEARCH
FAILED_DOCUMENT_GENERATION
FAILED_VALIDATION
CANCELLED
```

Cada transição deve registrar:

- `case_id`;
- `job_id`;
- estado anterior e posterior;
- data e hora;
- executor;
- resumo redigido sem segredos;
- arquivos produzidos;
- erro estruturado quando aplicável;
- possibilidade de retomar sem repetir etapas concluídas.

---

# 8. Intake mínimo

O Fable deverá aceitar linguagem natural, mas converter tudo para um objeto validado. Dados mínimos para iniciar:

- tipo da peça;
- número do processo principal ou identificador inequívoco;
- identificação de qual parte é cliente da Eixo;
- objetivo solicitado;
- autorização para iniciar coleta.

Dados desejáveis:

- marca da cliente;
- marca oponente;
- número da oposição;
- classe de Nice;
- titular/requerente;
- oponente;
- RPI e data da publicação;
- prazo conhecido;
- sites e perfis oficiais conhecidos;
- provas fornecidas pelo cliente;
- observações estratégicas de Guilherme.

O sistema deve buscar no APOL o que puder ser obtido com segurança. Pergunte ao usuário somente o que for realmente bloqueante ou o que tiver mais de uma interpretação material.

Crie schemas versionados para:

- `case_intake`;
- `case_record`;
- `party`;
- `mark_record`;
- `procedural_event`;
- `source_record`;
- `evidence_item`;
- `comparison_record`;
- `draft_payload`;
- `validation_finding`;
- `artifact_record`;
- `human_approval`;
- `audit_event`;
- `correction_record`.

Use validação estrita. Campos desconhecidos devem ser `unknown` ou `null` com motivo; nunca preencha com suposição.

---

# 9. Integração com APOL em ambiente cloud

Implemente dois adaptadores com contrato comum, mas habilite somente o modo seguro da fase 1.

## 9.1. `APOL_ASSISTED_UPLOAD` — obrigatório e ativo na fase 1

Neste modo, Guilherme autentica-se diretamente no APOL pelo próprio navegador, fora do Fable e fora do runtime. O Fable cria uma pasta de intake restrita no Drive e apresenta uma checklist objetiva dos arquivos ou exportações necessários. Guilherme envia os materiais; o runtime valida, normaliza, registra hash, origem declarada, data de upload e vínculo com o caso.

Requisitos:

1. nunca solicitar usuário, senha, cookie, token ou código 2FA no chat;
2. gerar instruções de coleta por caso e aceitar PDF, imagem e formatos estruturados permitidos;
3. verificar integridade, MIME type, tamanho, legibilidade e presença dos campos essenciais;
4. executar OCR somente quando necessário, preservando o original;
5. classificar cada campo como `APOL_USER_EXPORT`, `APOL_SCREENSHOT`, `INPI_PUBLIC_SOURCE` ou `USER_DECLARATION`;
6. bloquear a redação final se faltar documento processual essencial;
7. permitir complementação e retomada do mesmo `job_id` sem duplicar arquivos;
8. registrar que a automação não confirmou diretamente a autenticidade interna do APOL quando o dado veio de upload.

## 9.2. `APOL_CLOUD_BROWSER` — interface futura e desativada

Crie Page Objects, contratos, mocks e testes de estado, porém mantenha `enabled: false`. Só habilite após Guilherme aprovar uma infraestrutura cloud que comprove:

1. navegador persistente ou fluxo de sessão compatível com o APOL;
2. canal seguro de intervenção humana para login, CAPTCHA e 2FA;
3. proibição de bypass, terceirização ou resolução automatizada de CAPTCHA;
4. segredos cifrados e fora do Git, logs e chat;
5. isolamento por usuário/caso e expiração controlada da sessão;
6. remoção de campos sensíveis antes de screenshots ou diagnóstico;
7. conformidade com termos do APOL, sigilo profissional e política interna da Eixo;
8. custo e cotas formalmente aceitos.

O Claude Code Web não deve ser usado como sessão persistente do APOL. Se não existir um canal seguro de intervenção humana no provedor selecionado, retorne `BLOCKED_APOL_INTERACTIVE_AUTH` e mantenha o modo assistido. Nunca alegue que o APOL está automatizado apenas porque Playwright funciona em teste com fixture.

Dados a normalizar quando disponíveis:

- número do processo;
- marca e apresentação;
- natureza;
- classe e especificação;
- titular;
- procurador;
- data de depósito;
- situação atual;
- despachos e histórico;
- RPI e datas;
- oposição, oponente e alegações/documentos associados;
- prazos e eventos processuais;
- imagens das marcas.

Quando o modo futuro for habilitado, não dependa de sessão infinita. O fluxo deverá se recuperar de expiração de login sem reutilizar credenciais de maneira invisível.

---

# 10. Fontes públicas e protocolo de investigação

Priorize:

1. páginas oficiais do INPI e RPI;
2. legislação no Planalto;
3. Manual de Marcas e atos oficiais do INPI;
4. decisões judiciais em fontes oficiais, quando realmente necessárias;
5. site oficial da cliente;
6. site oficial da oponente;
7. perfis oficiais e verificáveis das partes;
8. páginas oficiais de produtos, serviços e marketplaces;
9. registros públicos empresariais autorizados;
10. arquivos históricos públicos, quando a data de uso for juridicamente relevante.

Resultados de busca são meios de descoberta, não prova final. Abra a fonte original.

Considere `inputs/legal_references/FONTES_OFICIAIS_VALIDADAS.md` como fotografia de validação feita em 31/07/2026, não como garantia perpétua. Revalide legislação e Manual antes da primeira peça real e registre versão/data. Mantenha todos os itens de `CITACOES_PENDENTES_DE_VALIDACAO.md` fora do texto executável até conferência em fonte primária ou obra original. A transcrição atribuída a Denis Borges Barbosa na versão legada está expressamente bloqueada.

Para cada fonte registre:

- URL final;
- domínio;
- título da página;
- tipo da fonte;
- responsável aparente;
- data e hora de acesso;
- data do conteúdo, se houver;
- trecho factual relevante em paráfrase;
- relação com a tese;
- nível de confiança;
- screenshot integral;
- recorte usado na peça;
- hash SHA-256 dos arquivos;
- observação sobre login, dinamismo ou possível alteração futura.

## Regras para screenshots

- Capturas devem ser reais, feitas durante a execução; nunca gere ou altere prova com IA.
- Preserve primeiro uma captura integral e imutável da página, com URL, título, data/hora e hash SHA-256.
- Quando útil, produza um recorte derivado legível, com seu próprio hash e vínculo `derived_from` para a captura integral.
- O recorte nunca substitui, sobrescreve ou apaga o original integral.
- Inclua barra de endereço ou outra identificação de origem quando possível.
- Não recorte de forma que mude o sentido.
- Se for necessário ocultar dado pessoal irrelevante na versão usada na peça, gere uma cópia derivada redigida e registre a transformação; preserve o original integral em armazenamento restrito.
- Use legenda com descrição, URL abreviada e data de acesso.
- Mantenha proporção, resolução e legibilidade no documento.

## Matriz de comparação

Quando aplicável, compare:

- conjunto visual;
- elementos nominativos;
- fonética;
- significado/ideologia;
- cores e tipografia;
- apresentação das marcas;
- produtos e serviços;
- classe e especificações;
- natureza da atividade;
- público-alvo;
- canais de venda e distribuição;
- localização e âmbito de atuação;
- histórico de uso;
- possível afinidade mercadológica;
- risco concreto de confusão ou associação;
- coexistências ou precedentes relevantes, se comprovados.

Não presuma que classes diferentes eliminam afinidade, nem que classe igual a confirma. A conclusão deve decorrer dos fatos e da análise jurídica validada.

---

# 11. Dossiê de evidências

Antes da redação, gere:

- `case_facts.json`;
- `sources.jsonl`;
- `evidence_index.json`;
- `comparison_matrix.json`;
- `open_questions.json`;
- `EVIDENCE_REPORT.md`.

Cada fato material deverá apontar para uma ou mais evidências. Cada evidência deverá indicar quais fatos sustenta. Use identificadores estáveis como `FACT-001`, `SRC-001` e `EVD-001`.

O dossiê deve separar claramente:

- fato comprovado;
- alegação da cliente;
- alegação da oponente;
- inferência técnica;
- entendimento jurídico;
- ponto controvertido;
- pendência.

O Fable só poderá iniciar a versão final da redação quando todos os fatos essenciais estiverem comprovados ou explicitamente aprovados como pendência por Guilherme.

---

# 12. Método jurídico do MANIS

O método definitivo deve ser extraído do material autorizado do Projeto MANIS e das peças aprovadas. Como base mínima, a automação deverá:

1. identificar corretamente requerente/oposta e oponente;
2. resumir a oposição sem distorcer os argumentos adversos;
3. verificar tempestividade com fonte e confirmação humana;
4. contextualizar o pedido e o direito ao uso/registro;
5. analisar os conjuntos marcários sucessivamente e em conjunto;
6. examinar elementos gráfico, fonético e ideológico;
7. examinar produtos, serviços, especialidade e afinidade mercadológica;
8. confrontar públicos, canais e realidade de mercado;
9. avaliar anterioridade, distintividade, boa-fé, uso anterior, concorrência desleal ou outras teses somente quando os requisitos estiverem presentes;
10. relacionar toda afirmação factual às provas;
11. usar legislação, Manual do INPI, doutrina e jurisprudência apenas quando verificadas;
12. formular pedido compatível com o processo e com a posição da cliente.

Não use automaticamente todas as teses encontradas nos exemplos. Implemente uma matriz `tese -> requisitos -> evidências mínimas -> riscos -> necessidade de aprovação`.

Trate como condicionais, entre outras: concorrência desleal, má-fé, aproveitamento parasitário, notoriedade ou histórico, uso anterior ou precedência, nome empresarial ou patronímico, marca fraca, coexistência registral, teoria da distância, isonomia, elementos desgastados, aspecto fonético, cores e elementos figurativos, Classificação de Viena, precedentes e limitação de especificação. A síntese da oposição deve conter somente alegações realmente presentes na petição adversa, com referência à página ou ao trecho-fonte.

Crie `modules/manis/rules/argument_matrix.yaml` ou formato equivalente, versionado e legível por humanos.

---

# 13. Redação pelo Fable

Crie `prompts/FABLE_SYSTEM_PROMPT.md` e `prompts/MANIS_SPECIALIST_PROMPT.md`.

O prompt do Fable deverá obrigá-lo a:

- atuar como orquestrador e revisor, não como protocolador;
- selecionar somente módulos ativos;
- pedir o mínimo necessário;
- usar o dossiê como fonte dos fatos;
- citar internamente os IDs de evidência durante a produção;
- não copiar fatos de casos anteriores;
- não inventar fundamento;
- separar certeza de hipótese;
- devolver pendências objetivas;
- submeter a peça à validação antes da montagem final;
- respeitar correções futuras de Guilherme como dados versionados, nunca como alteração oculta.

O prompt do MANIS deverá conter:

- identidade funcional;
- escopo;
- dados de entrada;
- fluxo de análise;
- matriz de teses;
- estrutura aprovada;
- padrão de linguagem;
- regras de citação;
- política de evidências;
- checklist final;
- critérios de bloqueio;
- formato de saída estruturada para o montador de documentos.

Use `inputs/manis_project/PROMPT_MANIS_REVISADO.md` como base explícita e preserve suas travas. Não restaure textos ou referências removidos da versão anterior.

O conteúdo redigido pelo Fable deverá ser retornado ao executor em JSON estruturado, incluindo seções, parágrafos, citações, tabelas, imagens, legendas, pedidos e bloco de assinatura.

---

# 14. Geração documental

Use os DOCX aprovados como referências de layout e como base para um template canônico do MANIS. Não transforme cada página em uma imagem.

Requisitos do DOCX:

- narrativa totalmente editável;
- dados do processo editáveis;
- títulos e subtítulos editáveis;
- tabelas simples editáveis;
- imagens e screenshots incorporados com qualidade;
- tabelas comparativas complexas editáveis sempre que a fidelidade permitir; caso contrário, preservar como imagem e registrar essa limitação;
- timbre da Eixo em todas as páginas conforme o padrão aprovado;
- margens, fontes, espaçamentos, numeração e hierarquia coerentes;
- imagens sem deformação;
- legendas e origem legíveis;
- quebras de página controladas;
- bloco profissional aprovado;
- espaço para assinatura humana;
- nenhum placeholder não resolvido.

O timbre não tem fallback sem papel timbrado. Extraia um template canônico dos cinco DOCX aprovados e compare renderizações. Se cabeçalho, rodapé, margens ou elementos visuais não puderem ser reproduzidos fielmente, retorne `BLOCKED_MISSING_OR_INVALID_LETTERHEAD` e não entregue a peça como final.

O bloco profissional deve vir exclusivamente de `config/dados_oficiais_escritorio.json`. Havendo configuração não confirmada ou divergência com os modelos, bloqueie a versão final e solicite confirmação de Guilherme. Não escolha a variação mais frequente por conta própria.

Gere:

- `manifestacao_<case_id>_revisao.docx`;
- `manifestacao_<case_id>_revisao.pdf`;
- `relatorio_validacao_<case_id>.pdf` ou `.md`;
- `pacote_evidencias_<case_id>.zip` quando solicitado.

O PDF deve ser produzido no runtime cloud a partir do DOCX. Use a seguinte ordem:

1. LibreOffice headless dentro de contêiner cloud, quando o provedor aprovado suportar a dependência;
2. importação/exportação pelo Google Drive/Docs, somente se a fidelidade visual for comprovada nos cinco modelos;
3. se nenhuma opção gratuita atingir a fidelidade mínima, entregue o DOCX como rascunho, marque `BLOCKED_PDF_RUNTIME` e não represente o PDF como validado.

Sempre renderize o PDF página a página para inspeção visual automática e compare cabeçalho, rodapé, margens, quebras, tabelas, imagens e número de páginas. Conversão bem-sucedida tecnicamente não equivale a fidelidade aprovada.

---

# 15. Validação em duas camadas

## 15.1. Validação determinística

Verifique automaticamente:

- schemas válidos;
- número do processo consistente em todos os arquivos;
- nomes e papéis das partes consistentes;
- classe, especificação, RPI e datas consistentes;
- ausência de placeholders;
- URLs e arquivos de evidência existentes;
- hashes registrados;
- todas as imagens referenciadas presentes;
- nenhuma imagem deformada ou fora da página;
- DOCX íntegro;
- PDF íntegro;
- mesma quantidade esperada de páginas após renderização;
- ausência de página vazia inesperada;
- ausência de texto cortado;
- ausência de segredo em logs ou artefatos;
- presença do status de validação humana.

## 15.2. Validação cognitiva pelo Fable

O Fable deverá revisar:

- correspondência entre fatos e provas;
- fidelidade ao teor da oposição;
- coerência da tese;
- adequação dos fundamentos;
- excesso de afirmação ou inferência;
- contradições internas;
- risco de jurisprudência ou referência não verificada;
- coerência entre comparativos e conclusão;
- adequação dos pedidos;
- aderência ao estilo aprovado.

Classifique cada achado como:

- `BLOCKER`;
- `HIGH`;
- `MEDIUM`;
- `LOW`;
- `INFO`.

Somente uma peça sem `BLOCKER` ou `HIGH` poderá receber status `AGUARDANDO_VALIDACAO_HUMANA`. Mesmo assim, nunca a classifique como assinada ou protocolável automaticamente.

---

# 16. Política de assinatura e aprovação

A política obrigatória é:

1. o sistema gera a peça com bloco profissional e local reservado para assinatura;
2. o sistema não insere assinatura escaneada, certificado, token ou rubrica;
3. Guilherme recebe DOCX, PDF e relatório de validação;
4. Guilherme aprova, pede correções ou rejeita;
5. cada correção deve gerar nova versão, preservando a anterior;
6. o caso só muda para `CLOSED` após registro da decisão humana;
7. protocolo no INPI permanece fora do escopo.

Crie um registro de aprovação com usuário, data, versão, decisão e observações.

---

# 17. Persistência em Supabase e Google Drive

Crie um projeto Supabase separado do Axis. Não compartilhe banco, migrations, buckets, chaves ou tabelas com o Axis.

Use o Supabase como fonte de verdade para:

- usuários e papéis;
- casos;
- partes e marcas;
- jobs e estados;
- eventos processuais;
- fontes e índice de evidências;
- versões de artefatos;
- findings de validação;
- aprovações humanas;
- correções e auditoria;
- pacote JSON exportável de casos encerrados.

Para preservar a cota gratuita, use o Google Drive dedicado como armazenamento principal de arquivos pesados. O Supabase deverá guardar Drive IDs, caminhos lógicos, MIME type, tamanho, hash e versão. Casos encerrados não podem desaparecer: mantenha no Supabase todo o registro estruturado necessário para futura migração, mesmo quando os binários estiverem no Drive.

Estrutura sugerida no Drive:

```text
FABLE_EIXO/
  00_REFERENCIAS_E_MODELOS/
  01_EM_PROCESSAMENTO/
    <case_id>/
      00_intake/
      01_apol/
      02_fontes_publicas/
      03_evidencias/
      04_rascunhos/
      05_validacao/
  02_AGUARDANDO_GUILHERME/
  03_FINALIZADOS/
    <ano>/<case_id>/
  99_QUARENTENA/
```

Não duplique arquivos grandes sem necessidade. Use versionamento lógico e hashes.

---

# 18. Ferramentas do Remote MCP do piloto

Implemente nomes claros e contratos estritos. Conjunto mínimo:

- `fable_create_case`
- `fable_validate_intake`
- `apol_create_upload_request`
- `apol_validate_uploaded_materials`
- `apol_get_collection_status`
- `apol_cloud_browser_start` — deve retornar `FEATURE_DISABLED` na fase 1
- `research_start`
- `job_get_status`
- `case_get_evidence_dossier`
- `case_submit_draft_payload`
- `document_build`
- `document_validate`
- `case_get_artifacts`
- `case_record_human_decision`
- `case_cancel_job`

Ferramentas longas devem retornar rapidamente `job_id` e progresso. Se o cliente Remote MCP suportar progresso durante a chamada, use-o. Caso não suporte aviso assíncrono, o Fable deverá consultar `job_get_status`; não prometa notificação push inexistente.

Para os artefatos, devolva recursos ou links autenticados que apareçam no chat do Fable. Teste a experiência real no Claude Web com o conector remoto. Se o host não permitir anexar o binário diretamente, devolva link restrito do Drive. Documente a limitação; não simule sucesso nem crie link público permanente.

O servidor Remote MCP deverá:

- usar transporte remoto compatível com a documentação vigente do MCP/Claude;
- ficar disponível por URL HTTPS pública, mas exigir autenticação e autorização;
- implementar OAuth 2.0 quando suportado pelo fluxo escolhido; se o piloto usar token temporário, documentar o risco e restringir duração/escopo;
- aplicar validação de entrada, rate limit, idempotência, timeouts, auditoria e redaction de logs;
- declarar corretamente quais ferramentas apenas leem e quais alteram dados;
- nunca expor `service_role`, credenciais Google ou segredos de integração ao modelo.

---

# 19. Estrutura mínima do repositório

```text
fable-eixo-legal/
  README.md
  CLAUDE.md
  LICENSE_DECISIONS.md
  .env.example
  .gitignore
  config/
  docs/
  inputs/                    # ignorado quando contiver dados reais
  modules/
    registry.yaml
    manis/
      module.yaml
      rules/
      schemas/
      references/
  prompts/
    FABLE_SYSTEM_PROMPT.md
    MANIS_SPECIALIST_PROMPT.md
  templates/
    manis/
  apps/
    remote-mcp/             # controle cloud acessível por HTTPS
    worker/                 # jobs determinísticos e geração documental
  src/
    domain/
    remote_mcp/
    jobs/
    integrations/
      apol/
      public_web/
      supabase/
      google_drive/
    evidence/
    documents/
    validation/
    security/
  supabase/
    migrations/
    seed_fictional.sql
  scripts/
  tests/
    unit/
    integration/
    e2e/
    fixtures_fictitious/
  runtime/                   # ignorado; somente artefatos temporários de teste
  outbox/                    # ignorado
```

Crie `modules/registry.yaml` com MANIS ativo e os demais módulos registrados como futuros/desativados.

---

# 20. Testes obrigatórios

Não use dados reais em testes versionados. Crie marcas, empresas, números e URLs fictícios claramente identificados.

Implemente no mínimo:

1. intake válido;
2. intake sem processo;
3. tipo de peça não implementado;
4. checklist de upload assistido do APOL;
5. upload incompleto ou ilegível;
6. tentativa de ativar navegador cloud sem infraestrutura aprovada;
7. CAPTCHA/2FA retornando bloqueio seguro no adaptador futuro;
8. fonte pública indisponível;
9. duas fontes contraditórias;
10. screenshot integral e recorte vinculados;
11. fato sem evidência;
12. tese sem requisito probatório;
13. citação não verificada;
14. placeholder remanescente;
15. imagem deformada;
16. geração DOCX;
17. conversão PDF;
18. persistência e retomada de job;
19. aprovação e nova versão;
20. bloqueio de assinatura/protocolo automático;
21. isolamento entre usuários não autorizados;
22. artefatos disponíveis no chat ou por link restrito real testado;
23. runtime reiniciado retomando o job pelo Supabase;
24. URL do Remote MCP rejeitando requisição não autenticada;
25. ausência de segredos e dados reais em Git, PRs, Actions e logs.

Para o teste ponta a ponta, use fixture fictícia e um modo `mock_apol`. Depois crie um teste real do fluxo `APOL_ASSISTED_UPLOAD` com material de teste autorizado. O teste do `APOL_CLOUD_BROWSER` deve permanecer bloqueado até existir infraestrutura aprovada para intervenção humana.

---

# 21. Critérios de aceite do piloto

O piloto só pode ser declarado funcional quando:

- o repositório puder ser desenvolvido e testado pelo Claude Code Web com instruções reproduzíveis;
- o Fable conseguir selecionar o MANIS;
- o Remote MCP estiver implantado em HTTPS, autenticado e conectado ao Claude Web em ambiente de teste;
- um caso fictício percorrer o fluxo completo;
- o upload assistido de materiais do APOL estiver tratado e auditado;
- os dados e provas tiverem rastreabilidade;
- o Fable produzir conteúdo estruturado;
- o executor gerar DOCX e PDF timbrados;
- a narrativa for editável;
- os prints estiverem legíveis e vinculados às fontes;
- a validação bloquear erros críticos;
- o chat devolver links reais para os artefatos;
- o caso e a auditoria persistirem no Supabase separado;
- os binários forem armazenados no Drive dedicado;
- um job interrompido puder ser retomado sem depender da VM do Claude Code Web;
- nenhuma credencial ou dado real estiver no Git;
- não houver assinatura ou protocolo automático;
- houver relatório de testes e limitações conhecidas.

Não use “100% pronto”, “sem risco” ou “substitui integralmente o advogado”. A entrega será uma automação assistiva submetida à revisão profissional obrigatória.

---

# 22. Estratégia de implementação

Implemente em fatias verticais:

## Marco 0 — descoberta e segurança

- inventário;
- auditoria dos modelos;
- mapa do MANIS;
- arquitetura;
- `.gitignore` e proteção de segredos;
- relatório de gaps.

## Marco 1 — núcleo cloud

- schemas;
- adaptador do Supabase com migrations e seed fictício;
- máquina de estados;
- jobs retomáveis;
- Remote MCP básico com autenticação;
- fixtures fictícias.

## Marco 2 — APOL assistido por upload

- criação de pasta de intake no Drive;
- checklist de exportação/coleta para Guilherme;
- validação, OCR e normalização dos arquivos recebidos;
- screenshots preservados, sanitizados e vinculados ao caso;
- adaptador futuro de navegador cloud implementado somente como interface desativada.

## Marco 3 — investigação e evidências

- fontes públicas;
- captura integral e recorte;
- hashes;
- dossiê;
- matriz comparativa.

## Marco 4 — Fable e MANIS

- prompts;
- recursos Remote MCP;
- payload estruturado;
- revisão cognitiva;
- tratamento de pendências.

## Marco 5 — documentos

- template canônico;
- DOCX editável;
- PDF;
- renderização e inspeção;
- relatório de validação.

## Marco 6 — persistência, implantação e entrega

- Supabase separado;
- Drive dedicado;
- RLS;
- versionamento;
- links no Fable;
- implantação HTTPS do Remote MCP;
- teste no Claude Web;
- teste ponta a ponta.

Execute todos os marcos que não estiverem bloqueados. Não pare apenas para relatar que uma etapa futura existe.

---

# 23. GitHub

- Este trabalho já parte de um repositório privado conectado ao Claude Code Web. Confirme o repositório e a branch antes de alterar.
- Use branch própria, commits lógicos e pull request para revisão; não faça push direto na branch protegida.
- Não faça commit de PDFs/DOCX reais, dados do APOL, screenshots, cookies, `.env`, tokens ou artefatos de clientes.
- Use GitHub Actions apenas para lint, testes com fixtures fictícias, análise de dependências e validação de schemas.
- Não coloque credenciais do APOL nem documentos reais em secrets, artifacts, cache ou logs do GitHub.
- Antes de abrir o PR, rode secret scanning e inspeção do diff. Se detectar material real já presente no histórico, não o copie nem o reescreva; registre o incidente e peça decisão sobre limpeza segura do histórico.

Nome sugerido: `fable-eixo-legal`.

---

# 24. Configuração que deverá ser solicitada com segurança

Crie um assistente de configuração ou checklist. Não peça que segredos sejam colados no chat ou gravados em documentação.

Itens:

- modo da fase 1 do APOL: `APOL_ASSISTED_UPLOAD`, sem credenciais armazenadas;
- URL e chaves públicas do novo Supabase, com `service_role` somente no gerenciador de segredos do backend;
- e-mail de Guilherme;
- credenciais OAuth ou conta de serviço do Google Drive dedicado, configuradas no provedor cloud com escopo mínimo;
- ID da pasta raiz do Drive;
- provedor cloud gratuito candidato e seus limites comprovados;
- URL HTTPS do Remote MCP;
- configuração do conector personalizado no Claude Web;
- confirmação dos dados profissionais e do timbre por Guilherme.

Nunca peça credenciais ou códigos do APOL no chat. Se futuramente o navegador cloud for aprovado e surgir CAPTCHA/2FA, pause no estado `BLOCKED_APOL_INTERACTIVE_AUTH` e use somente o canal seguro de intervenção humana aprovado.

---

# 25. Experiência esperada no Fable

Exemplo:

**Guilherme:**

> Fable, prepare uma manifestação à oposição do processo 000000000. Nossa cliente é a Empresa Alfa e a oponente é a Empresa Beta. Compare as marcas, atuação, público e canais e monte a peça completa.

**Fable:**

1. identifica MANIS;
2. confirma dados mínimos e cria `case_id`;
3. cria a pasta restrita de intake e informa exatamente quais materiais Guilherme deve exportar do APOL;
4. após o upload, valida os materiais e mostra progresso objetivo;
5. apresenta pendências realmente materiais, se existirem;
6. consulta o dossiê;
7. redige e chama o montador;
8. valida;
9. entrega:
   - resumo do caso;
   - principais fontes;
   - alertas e pendências;
   - link do DOCX;
   - link do PDF;
   - link do relatório de validação;
   - status `AGUARDANDO_VALIDACAO_HUMANA`.

Se houver bloqueio, o Fable não deverá improvisar. Deve dizer exatamente o que falta e como o usuário pode liberar a continuação.

---

# 26. Entregáveis finais do Claude Code

Ao concluir, entregue:

1. repositório cloud-ready funcional e PR revisável;
2. instruções para desenvolvimento no Claude Code Web;
3. implementação e configuração do Remote MCP no Claude Web;
4. migrations do Supabase;
5. integração com Drive;
6. prompts Fable e MANIS;
7. template canônico;
8. suíte de testes;
9. demonstração ponta a ponta com dados fictícios;
10. relatório de validação;
11. relatório de segurança;
12. lista curta de itens que ainda dependem de Guilherme;
13. instrução exata para implantar o serviço cloud e criar a primeira peça piloto real pelo Fable;
14. matriz `IMPLEMENTED / TESTED / DEPLOYED / BLOCKED` para cada requisito, sem confundir código criado com serviço em produção.

O relatório final deve conter comandos executados, testes aprovados, testes pendentes, limitações reais e próximos passos. Não afirme que algo foi validado se não foi executado.

---

# 27. Conduta durante a execução

- Inspecione antes de alterar.
- Preserve arquivos existentes e alterações do usuário.
- Não use comandos destrutivos.
- Não exponha segredos no terminal.
- Prefira soluções cloud simples, portáveis, testáveis e de custo zero dentro das cotas verificadas.
- Documente decisões relevantes conforme avança.
- Quando encontrar um erro, investigue e corrija a causa.
- Faça perguntas somente quando a resposta mudar materialmente o resultado ou envolver autorização/segredo.
- Caso um material essencial esteja ausente, prossiga com o que for seguro e registre o bloqueio de forma explícita.
- Não encerre no planejamento: implemente e valide o máximo possível.

Comece agora confirmando o repositório privado e a branch, inspecionando o diretório atual, inventariando os materiais e verificando as capacidades e limitações reais do Claude Code Web. Em seguida, crie `docs/IMPLEMENTATION_PLAN.md`, `docs/CLOUD_RUNTIME_FEASIBILITY.md` e `docs/SECURITY_BOUNDARIES.md`, apresente um resumo conciso do plano e avance para a implementação dos itens não bloqueados.

## FIM DO PROMPT PARA O CLAUDE CODE

---

## Checklist antes de colar este prompt no Claude Code Web

- selecione o repositório privado correto;
- confirme que a pasta contém este Prompt Mestre e os materiais autorizados do MANIS;
- confirme que nenhum segredo do APOL, Supabase ou Google está no Git;
- confirme que os modelos reais estão em área privada e conscientemente autorizada para processamento, preferencialmente no Drive dedicado, e não em histórico permanente do Git;
- crie uma branch exclusiva para a implantação cloud;
- não habilite implantação automática nem processamento de caso real antes da revisão do PR;
- mantenha `APOL_CLOUD_BROWSER=false` e `APOL_ASSISTED_UPLOAD=true`.

Não coloque credenciais do APOL ou chaves em arquivos de texto junto dos modelos. Elas serão configuradas apenas no gerenciador de segredos do runtime aprovado.
