# Plano de migração de arquivos reais

Data: 31/07/2026.

## Verificação realizada

O histórico completo do Git deste repositório contém um único commit inicial
(`03dc6af`, "Add files via upload") com apenas o pacote
`FABLE_MANIS_CLOUD_V2/` (17 arquivos de texto/JSON, hashes conferidos).

**Resultado: nenhum DOCX, PDF, credencial ou dado real de cliente está no
repositório nem no histórico.** Não há necessidade de limpeza de histórico,
e nenhuma reescrita foi executada.

> **Esta conclusão estava errada — ver "Incidente 01/08/2026" abaixo.**
> Ela foi mantida no texto para que o erro fique visível, não apagado.

## Incidente 01/08/2026 — 18 PDFs de clientes versionados

**O que aconteceu.** Após a remoção dos arquivos de `NULLUS/` e `Rex/`
(PRs #2–#4), as pastas `OPUS - OPOSIÇÕES/`, `Notfy - NOTIFICAÇÕES/` e
`CUMP - CUMPRIMENTO DE EXIGÊNCIA/` receberam regras no `.gitignore`, mas os
arquivos **continuaram rastreados**: regra de ignore não desrastreia o que
já está no índice. Ficaram versionados 18 PDFs reais de clientes (várias
peças assinadas) e 5 arquivos `.txt` de apoio, dois deles com número de
CNPJ/CPF e números de processo reais.

**Por que o CI não pegou.** `scripts/secret_scan.py` já proibia `.pdf` fora
de `tests/fixtures_fictitious/`, mas lia a saída de `git ls-files` sem `-z`.
O git devolve caminho acentuado entre aspas e com escape octal
(`OPUS - OPOSI\303\207\303\225ES/…`); esse caminho não existe no disco, o
`path.exists()` falhava e a varredura **pulava o arquivo em silêncio**. A
mesma armadilha de citação levou à conclusão errada registrada acima.

**Correção aplicada.**

1. os 23 arquivos foram desrastreados com `git rm --cached` (as cópias
   locais e o backup no Drive foram preservados);
2. `secret_scan.py` passou a usar `git ls-files -z` e a conferir extensão e
   nome **antes** de tocar no disco, para que um caminho ilegível nunca mais
   vire silêncio;
3. `tests/unit/test_no_secrets_in_repo.py` ganhou uma regressão que falha se
   qualquer `.pdf`/`.docx`/`.xlsx` voltar a ser rastreado fora das fixtures
   fictícias, e um teste que reproduz o caminho acentuado.

**Pendente de decisão de Guilherme.** Os 18 PDFs continuam no histórico dos
commits anteriores. Removê-los exige reescrita de histórico, que — como na
limpeza de `NULLUS/Rex` — **não elimina** as refs `refs/pull/*` que o GitHub
mantém dos PRs antigos; isso depende de chamado ao suporte do GitHub.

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
