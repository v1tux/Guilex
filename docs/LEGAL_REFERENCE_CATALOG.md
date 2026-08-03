# Catálogo de referências jurídicas

Regra: somente itens com status `VERIFICADA` podem entrar em peça. A
verificação é uma **fotografia temporal** — revalidar antes da primeira peça
real e sempre que houver indício de mudança. Itens `PENDENTE` são bloqueados
no validador determinístico (`citation_status_check`).

## Fontes oficiais — status VERIFICADA (revalidada em 03/08/2026)

| ID | Fonte | URL | Assunto | Data de consulta | Validade |
|---|---|---|---|---|---|
| LEG-001 | Lei nº 9.279/1996 (LPI), art. 158 § 1º | https://www.planalto.gov.br/ccivil_03/leis/l9279.htm | manifestação do depositante em 60 dias após intimação da oposição | 03/08/2026 | revalidada por Guilherme; reconferir a cada peça |
| LEG-002 | Manual de Marcas do INPI — página inicial | https://manualdemarcas.inpi.gov.br/projects/manual/wiki/Manual_de_Marcas | versão vigente; última atualização informada 23/06/2026 | 03/08/2026 | revalidada por Guilherme; reconferir a cada peça |
| LEG-003 | Manual de Marcas — item 5.11 (disponibilidade) | https://manualdemarcas.inpi.gov.br/projects/manual/wiki/5%C2%B711_An%C3%A1lise_do_requisito_da_disponibilidade_do_sinal_marc%C3%A1rio | 5.11.1 gráfico/fonético/ideológico; 5.11.2 afinidade; 5.11.3 elementos desgastados | 03/08/2026 | revalidada por Guilherme; reconferir a cada peça |
| LEG-004 | Serviço "Manifestação" — código 339 | https://www.gov.br/pt-br/servicos/solicitar-o-registro-de-marca-de-produto-ou-servico | código da petição de manifestação | 03/08/2026 | revalidada por Guilherme; reconferir a cada peça |

## Quarentena — status PENDENTE (uso em peça PROIBIDO)

Origem: `inputs/legal_references/CITACOES_PENDENTES_DE_VALIDACAO.md`.

| ID | Referência | Tipo | Observação |
|---|---|---|---|
| PEND-001 | João da Gama Cerqueira — impressão de conjunto; especialidade | doutrina | exige obra original |
| PEND-002 | Michele Copetti — anterioridade/afinidade | doutrina | exige obra original |
| PEND-003 | Denis Borges Barbosa — requisitos de registrabilidade | doutrina | **transcrição legada expressamente bloqueada (corrupção aparente)** |
| PEND-004 | Lélio Denicoli Schmidt — teoria da distância | doutrina | exige obra original |
| PEND-005 | Carlos Olavo — teoria da distância | doutrina | exige obra original |
| PEND-006 | Parecer Normativo INPI/PROC/DIRAD nº 20/2008 | parecer | exige fonte oficial |
| PEND-007 | REsp 1.338.834 ("INSALATA") | jurisprudência | exige inteiro teor no tribunal |
| PEND-008 | AG 61.688 TRF-2 ("DELTA") | jurisprudência | exige inteiro teor no tribunal |
| PEND-009 | REsp 1.339.817 e REsp 1.819.060 ("ROSE & BLEU") | jurisprudência | exige inteiro teor no tribunal |
| PEND-010 | AC 2018.51.01.050841-9 TRF-2 ("ATACAREJO") | jurisprudência | exige inteiro teor no tribunal |
| PEND-011 | REsp 1.166.498/RJ (marca fraca) | jurisprudência | exige inteiro teor no tribunal |

## Procedimento de liberação (muda status para VERIFICADA)

1. localizar fonte primária oficial ou exemplar original;
2. conferir identificação, texto, contexto e atualidade;
3. registrar URL/referência completa, data de acesso e trecho conferido;
4. explicar pertinência ao caso concreto;
5. obter aprovação de Guilherme (obrigatória para tudo que não seja
   legislação ou Manual oficial);
6. registrar `VERIFICADA` neste catálogo e no registro do caso.

Resultados de buscador, ementas de terceiros e citações presentes nos modelos
**não** bastam para liberação.

Representação máquina-legível: `modules/manis/references/legal_catalog.yaml`.
