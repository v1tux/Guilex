# Checklist de entrega — GuiLex

Executado pelo subagente **revisor** sobre a peça pronta, ANTES de entregar a Guilherme.
Nenhuma peça é entregue com item reprovado sem justificativa explícita na entrega.

## A. Dados e partes
- [ ] Nº de processo(s), classe(s) NCL e nome da marca conferem com as evidências capturadas (não só com o que foi digitado)
- [ ] Qualificação completa das partes (razão social/nome, CPF/CNPJ, endereço) sem campos vazios — **"qualificação funcional" (só titularidade/site) NÃO substitui**; o anexo de protocolo do INPI deve ter sido esgotado (regra de Guilherme, 13/08/2026)
- [ ] Identificação do notificado: checklist da seção 3.2 do protocolo integralmente esgotado antes de qualquer pendência
- [ ] **Ordem dos blocos em peça extrajudicial**: o procurador aparece na sequência da qualificação do NOTIFICANTE ("...representada por seu procurador X"), nunca como terceiro bloco isolado
- [ ] Dados do escritório idênticos a `_nucleo/escritorio.json`; bloco de assinatura no padrão do módulo
- [ ] Se o escritório é parte: Guilherme como sócio-administrador, ambas as OABs

## B. Prazo
- [ ] Evento inicial do prazo identificado com print da RPI/intimação no dossiê
- [ ] Prazo calculado, informado na entrega e AINDA VÁLIDO (com margem)
- [ ] Se prazo < 7 dias: destaque de urgência no topo da entrega

## C. Conteúdo jurídico
- [ ] Estrutura segue o esqueleto do módulo (prompt da pasta do projeto)
- [ ] Terminologia obrigatória do módulo respeitada (ex.: OPUS: "opoente"/"oposta", nunca "oponente"/"impugnada"; NULLUS: "requerente"/"requerida"/"marca questionada")
- [ ] Toda citação legal/doutrinária consta em `_nucleo/fontes_validadas.md` OU é reprodução fiel de modelo aprovado; citação inédita sem validação prévia de Guilherme = REPROVADA
- [ ] **JURIS**: `node _nucleo/jurisprudencia/juris.js conferir <peca.docx> --modulo <modulo>` deu APROVADA (todo precedente no acervo e validado; nenhum judicial no RéX sem autorização; avisos de polo contrário justificados)
- [ ] Argumentos estratégicos definidos por Guilherme/Izabela preservados como espinha dorsal
- [ ] Peças do mesmo cliente: sem sobreposição perceptível e sem contradição entre teses (regra de silo)
- [ ] Pedido final numerado, explícito e completo

## D. Evidências e imagens
- [ ] Toda imagem no corpo da peça tem entrada correspondente em `fontes.md` (URL + data)
- [ ] Imagens numeradas como figuras, com legenda, na ordem correta
- [ ] Imagens em largura adequada da mancha de texto (até `MANCHA_DXA` = 9306 DXA no timbre 2027; dimensionar por DPI real — `phys_w_emu = w_px / dpi * 914400`), legíveis, sem distorção
- [ ] **Print de consulta ao pePI de marca mista ou figurativa mostra a FIGURA DA MARCA**, e não uma caixa vazia (regra de Guilherme, 09/09/2026; usar `_nucleo/print_inpi.py --logo`)
- [ ] **Toda imagem RECORTADA ao conteúdo probatório** — print com barra de navegador, toolbar de sistema, dock/barra de tarefas, propaganda ou margens mortas = REPROVADA (regra de Guilherme, 11/08/2026; original íntegro fica em evidencias/)
- [ ] Tabela comparativa presente quando o módulo exige (marcas, classes, especificações)
- [ ] **Peça fundada em marca própria traz: certificado de registro + print do registro (APOL) + tabela cruzando as especificações INTEGRAIS (registro concedido e pedidos) com a atividade real da parte contrária** (regra de Guilherme, 13/08/2026)
- [ ] Nenhuma especificação reproduzida truncada ("...") — sempre o texto integral
- [ ] Nenhum placeholder esquecido ([INSERIR...], XXX, lorem, campos entre colchetes)

## E. Forma e entrega
- [ ] Timbre 2027 aplicado (`_nucleo/timbre/Timbrado_Eixo_2027.docx`): logo e "Marcas, patentes e software" no cabeçalho E rodapé com os dados do escritório, em todas as páginas; nenhum fundo A4 do timbre antigo
- [ ] Formatação uniforme: fontes, numeração de seções, negritos sóbrios, paginação
- [ ] Tabela que quebra de página NÃO repete a linha de cabeçalho (sem `tableHeader`)
- [ ] Bloco de assinatura enxuto: linha, nome, "Advogado", OAB/PR e OAB/SC. Sem razão social e sem e-mail, que já constam do timbre
- [ ] Sem frase de efeito, antítese ou ironia dirigida à parte contrária: cada parágrafo encerra no próprio argumento
- [ ] Português jurídico formal revisado (ortografia, concordância, crase)
- [ ] **Sem travessão (—) e sem hífen usado como pontuação** (regra de Guilherme, 14/08/2026): usar vírgula, ponto e vírgula, dois-pontos ou parênteses. Não se aplica a hífen ortográfico de palavras compostas (e-mail, porta-cartões, importação-exportação) nem a códigos (4781-4/00), nem a texto oficial reproduzido literalmente (especificações do INPI)
- [ ] DOCX editável + PDF gerados e abrem corretamente
- [ ] Dossiê do caso completo em `casos/<caso>/` (evidencias/, fontes.md, entrega/)
- [ ] Entrega informa: o que Guilherme precisa conferir, pendências de validação, prazo

## F. Limites absolutos (nunca relaxar)
- [ ] Nenhuma assinatura gráfica ou certificado digital inserido
- [ ] Nenhum protocolo/peticionamento automático realizado ou sugerido como feito
- [ ] Nenhuma credencial manuseada ou gravada
