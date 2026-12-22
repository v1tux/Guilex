---
name: nullus
description: Elabora PROCESSO ADMINISTRATIVO DE NULIDADE (PAN) perante o INPI (arts. 168-175 LPI, prazo de 180 dias da concessão). Use quando um registro de marca JÁ CONCEDIDO a terceiro precisa ser anulado por colidência, má-fé ou violação do art. 124 LPI.
---

# NULLUS — Processo Administrativo de Nulidade (PAN)

## Carregar primeiro (obrigatório)
1. Prompt completo: `NULLUS - Nulidades/Prompt.txt` — ler INTEIRO (5 blocos de coleta,
   fundamentos, terminologia).
2. Memória do módulo: `NULLUS - Nulidades/Memória.txt` — contém aprendizados
   operacionais importantes.
3. Núcleo: `_nucleo/escritorio.json`, `_nucleo/fontes_validadas.md`,
   `_nucleo/protocolo_investigacao.md`.
4. Modelos aprovados (PDFs: Fio Dendê, Grupo Andreis, Biami).

## Pontos críticos do módulo
- **Prazo: 180 dias contados da CONCESSÃO do registro** (art. 169 LPI). Confirmar a
  data de concessão na RPI e computar a tempestividade — ela entra na petição.
- **Terminologia inegociável**: "requerente" (nosso cliente), "requerida" (parte
  contrária), "nula"/"marca questionada". NUNCA "oponente", "impugnada" ou "oposta".
- NULLUS nunca elabora oposições — se o registro contrário ainda não foi concedido,
  redirecionar para `/opus`.
- Fundamentos usuais: art. 124 XIX (colidência), VI (uso comum), X (nome empresarial),
  arts. 129/130 (anterioridade), má-fé.
- **Escopo probatório restrito** (aprendizado da memória): somente documentos oficiais
  INPI/APOL, salvo autorização expressa de Guilherme para usar site/redes/notas fiscais.
- Elementos estruturais dos modelos: tabelas de identificação das marcas, tabela de
  anterioridades do requerente, análise comparativa, figuras numeradas com legenda.

## Investigação (delegar ao `investigador` — escopo INPI)
- Busca INPI: registro questionado (concessão, classe, especificação) + marca(s) do
  cliente (anterioridade principal + pedidos complementares). Prints oficiais de tudo.
- APOL (Chrome logado de Guilherme) quando necessário.
- Só ampliar para provas de mercado com autorização expressa.

## Entrega
Dossiê em `casos/<data>_nullus_<cliente>/`, checklist do revisor (tempestividade em
destaque), DOCX timbrado + PDF prontos para assinatura.
