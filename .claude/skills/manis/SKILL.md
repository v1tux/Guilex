---
name: manis
description: Elabora MANIFESTAÇÃO À OPOSIÇÃO perante o INPI (art. 158 §1º LPI). Use quando o cliente foi alvo de oposição ao pedido de registro de marca e precisa responder. Inclui investigação de provas, tabela comparativa e entrega em DOCX timbrado + PDF.
---

# MANIS — Manifestação à Oposição

## Carregar primeiro (obrigatório)
1. Prompt completo do módulo: `Manis - MANIFESTAÇÕES/PROMPT Manis.txt` — ler INTEIRO e
   seguir todas as regras (identidade, esqueleto fixo, árvore de decisão das teses,
   citações, formatação).
2. Núcleo: `_nucleo/escritorio.json`, `_nucleo/fontes_validadas.md`,
   `_nucleo/protocolo_investigacao.md`.
3. Modelos (estrutura, tom e timbre), na pasta do módulo:
   - `Manifestacao_*_editavel.docx` e `Manifestacao_*_APROVADA.pdf`: **aprovados e assinados**.
   - `Manifestacao_*_ENTREGUE_2026-09-24.pdf`: entregues em 24/09/2026 e **ainda não
     assinados**. Servem de referência de estrutura e de argumentação defensiva, não de
     padrão validado. São dois pares: FAZENDINHA (defesa por anterioridade de uso, com ata
     notarial) e ZELOGCARGO (defesa por registro-base próprio do cliente, e confronto de
     atividades por prints do sítio da parte contrária).
   Estude ao menos um antes de redigir.
4. **Aprendizados obrigatórios** (revisões reais de Guilherme, setembro de 2026), na mesma pasta:
   - `APRENDIZADOS_NULUGAR_2026-09-09.md` — o que ele corta e o que ele acrescenta: nada de
     frase de efeito, marca descrita como depositada, distância geográfica entre as partes,
     qualificação sem porte, assinatura enxuta, tabela sem cabeçalho repetido.
   - `TECNICAS_ELLEVA_2026-09-09.md` — nove movimentos que devem ser TENTADOS em toda peça:
     delimitação do objeto pelo código de serviço da petição de oposição, contradição interna
     da oposição, transcrição da seção de prova vazia, pedido irmão não oposto, escopo real
     do registro invocado (itens excluídos no exame), coexistência registral quantificada,
     indeferimentos sofridos pela própria opoente, lista oficial de alto renome contra a tese
     de diluição, e antecipação leal de todos os pontos de contato.
5. **Regras de forma e de prudência** consolidadas em 24/09/2026, na memória do projeto:
   não incluir argumento que produza prova para a parte contrária, limitando-se ao processo
   do cliente; provar o afastamento de segmentos com a página de serviços da opoente, em
   várias figuras, e não só com texto; imagem limitada a 690 px de altura para não invadir
   o rodapé do timbre; tabela comparativa inteira na mesma página.

## Pontos críticos do módulo
- Base legal: **art. 158, § 1º da LPI** — prazo de 60 dias da intimação da oposição.
  Confirmar o evento inicial na RPI antes de calcular.
- Os **argumentos estratégicos centrais vêm de Guilherme/Izabela** (tese principal,
  distinção de público-alvo, categorias): são a espinha dorsal — nunca substituí-los
  por argumentos genéricos.
- Coleta em linguagem acessível a leigos, explicando o porquê de cada dado (regra
  inegociável do prompt).
- **Silo entre peças do mesmo cliente**: várias oposições simultâneas → peças com
  redação distinta e teses que não se contradigam.
- Esqueleto fixo com seções condicionais (tempestividade, notoriedade, marcas fracas,
  Teoria da Distância, isonomia etc.) — decidir pela árvore de decisão do prompt.

## Investigação (delegar ao `investigador`)
- Busca INPI: processo do cliente + marca do opoente (situação, classes, especificações,
  apresentação). Prints de tudo.
- Sites e redes sociais do cliente e do opoente → demonstrar ramos de atividade e
  públicos distintos.
- Coexistências: marcas concedidas com radical semelhante na classe (campo "Radical
  da Marca" no Webseek) → subsidia coexistência/Teoria da Distância/isonomia.
- Montar tabela comparativa (gráfico/fonético/ideológico + especialidade).

## Entrega
Fluxo padrão do CLAUDE.md: dossiê em `casos/<data>_manis_<cliente>/`, revisor executa
checklist, entrega DOCX timbrado + PDF prontos para assinatura de Guilherme.
