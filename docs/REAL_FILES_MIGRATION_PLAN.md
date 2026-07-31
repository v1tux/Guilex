# Plano de migração de arquivos reais

Data: 31/07/2026.

## Verificação realizada

O histórico completo do Git deste repositório contém um único commit inicial
(`03dc6af`, "Add files via upload") com apenas o pacote
`FABLE_MANIS_CLOUD_V2/` (17 arquivos de texto/JSON, hashes conferidos).

**Resultado: nenhum DOCX, PDF, credencial ou dado real de cliente está no
repositório nem no histórico.** Não há necessidade de limpeza de histórico,
e nenhuma reescrita foi executada.

## Regra permanente

1. Os cinco DOCX aprovados e qualquer material de caso real vivem
   exclusivamente na área restrita do Drive dedicado
   (`FABLE_EIXO/00_REFERENCIAS_E_MODELOS/`);
2. Se algum arquivo real for commitado por engano no futuro:
   - **não** criar cópias, fixtures ou artefatos derivados com fatos de
     clientes;
   - calcular apenas inventário e hashes, com logs redigidos;
   - registrar o incidente em `docs/BLOCKERS_AND_GAPS.md`;
   - **não** reescrever/apagar histórico sem backup, análise de impacto e
     autorização expressa de Guilherme;
   - lembrar: repositório privado reduz exposição, mas não torna documento
     real seguro para versionamento.
3. `scripts/secret_scan.py` e a revisão de PR são gates obrigatórios.

## Migração dos modelos para o Drive (quando disponíveis)

1. Guilherme faz upload dos 5 DOCX na pasta restrita do Drive;
2. `scripts/audit_approved_docx.py` confere os SHA-256 contra os hashes de
   referência de `inputs/approved_documents/README_MODELOS_REAIS.md`;
3. extração do template canônico saneado (sem nomes, números, fatos,
   imagens ou provas de clientes) para `templates/manis/`;
4. somente o template saneado e as métricas de layout entram no Git.
