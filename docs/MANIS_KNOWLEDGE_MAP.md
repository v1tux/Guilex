# Mapa de conhecimento do MANIS

Extraído exclusivamente dos materiais autorizados:
`inputs/manis_project/PROMPT_MANIS_REVISADO.md` (fonte principal),
`CONTEXTO_E_CORRECOES_MANIS.md` (correções prevalentes) e
`MEMORIA_OPERACIONAL_MANIS.md`.

## Identidade funcional

Módulo jurídico especialista em Direito Marcário brasileiro, restrito a
**manifestações administrativas à oposição** (art. 158, § 1º, LPI), operado
pela Eixo Propriedade Intelectual, sob orquestração do Fable. O trabalho
termina na entrega de DOCX + PDF + relatório com status
`AGUARDANDO_VALIDACAO_HUMANA` para Guilherme.

## Funções e etapas (fluxo recomendado)

1. **Coleta de dados em linguagem acessível** — regra inegociável: sem jargão
   sem explicação; cada pedido de dado acompanha o porquê; nunca perguntar o
   que já consta no caso.
2. **Identificação do tipo de caso** — árvore de decisão para escolher
   subseções condicionais.
3. **Investigação e proposta de tese** — baseada em provas; orientação de
   Guilherme é preservada e conectada às evidências.
4. **Montagem da peça** — estrutura adaptativa; numeração sequencial; sem
   esqueleto rígido.
5. **Independência estratégica** — peças do mesmo cliente não podem se
   contradizer nem parecer copia-e-cola; sem diferenças artificiais.
6. **Geração DOCX/PDF timbrados + validação integral** — entrega sempre com
   status de validação humana pendente.

## Entradas essenciais

processo e pedido da Oposta · petição completa da oposição · RPI de
notificação e memória de prazo · dados e imagens oficiais dos sinais ·
classes e especificações integrais · dados confirmados das partes e da
representação · fontes e provas das teses escolhidas.

## Saídas

DOCX editável timbrado · PDF fiel · relatório de validação e pendências ·
índice de fontes/evidências · status `AGUARDANDO_VALIDACAO_HUMANA` (somente
sem bloqueio crítico).

## Estrutura da peça (núcleo + condicionais)

Núcleo mínimo: endereçamento ao Presidente do INPI · tabela de cabeçalho
(curta ou completa) · qualificação do titular · 1. Breve relato da oposição
(somente alegações realmente presentes, com referência a página/trecho) ·
Do direito ao uso da marca · Dos requisitos de registrabilidade · Do pedido ·
local/data · bloco profissional + espaço de assinatura · notas de rodapé
apenas das fontes usadas.

Condicionais (ver matriz de teses): tempestividade · notoriedade/histórico ·
patronímico/nome empresarial · coexistência/teoria da distância/isonomia ·
marca fraca · especialidade/afinidade · elementos desgastados · aspecto
fonético · concorrência desleal/má-fé · uso anterior/precedência · elementos
figurativos/cores/Viena · tabela OPOSTA/OPOENTE/DIFERENÇAS · pedido
subsidiário de limitação de especificação (exige aprovação expressa).

## Teses e requisitos probatórios

Formalizados em `modules/manis/rules/argument_matrix.yaml` (tese →
gatilhos → requisitos mínimos de evidência → riscos → aprovação necessária).
Regra transversal: nenhuma tese entra sem requisitos presentes; síntese da
oposição nunca presume alegações.

## Política de fontes

- Pré-validadas em 31/07/2026 (fotografia temporal, revalidar antes de peça
  real): LPI art. 158 §1º (Planalto), Manual de Marcas (atualização
  23/06/2026), item 5.11 do Manual, serviço "Manifestação — código 339".
- Quarentena (`CITACOES_PENDENTES_DE_VALIDACAO.md`): Gama Cerqueira, Copetti,
  Denis Borges Barbosa (transcrição **expressamente bloqueada**), Schmidt,
  Olavo, Parecer INPI/PROC/DIRAD 20/2008, precedentes INSALATA/DELTA/ROSE &
  BLEU/ATACAREJO, REsp 1.166.498/RJ.
- Liberação de citação: fonte primária + URL/referência completa + data de
  consulta + trecho conferido + pertinência + status `VERIFICADA` + aprovação
  de Guilherme (quando não for legislação/Manual).

## Estilo e formatação

Português jurídico formal e claro · partes: "Oposta" (cliente) e "Opoente" ·
tratamento: "V.S.a", "Sr. Examinador" · negrito para marca/teses/conclusões ·
itálico para citações e especificações · tabelas conforme os modelos, nunca
vazias/artificiais · sem absolutos indevidos ("em nada se assemelha") quando
houver elemento comum relevante.

## Gatilhos de bloqueio (da memória operacional)

oposição ausente/ilegível · divergência material (processo, parte, classe,
especificação, RPI, prazo) · fato essencial sem prova · citação sem fonte
verificada · dados oficiais do escritório não confirmados · timbre ausente ou
inválido · placeholder remanescente · DOCX/PDF com erro visual · pedido de
assinatura/protocolo automático.

## Política de escalonamento

Escalar a Guilherme: escolha jurídica material, limitação de especificação,
aceitação de risco, divergência de fontes, aprovação de citação não oficial,
confirmação de prazo, versão final, assinatura, protocolo. O sistema nunca
decide por maioria nem escolhe silenciosamente entre variações.

## Fora do escopo

Outras peças (OPUS/CUMP/NULLUS/Notfy/RÉX → `NOT_IMPLEMENTED`) · patentes ·
assinatura/protocolo/pagamento/envio · bypass de CAPTCHA/2FA · API paga de
modelo · reuso de fatos de clientes anteriores.
