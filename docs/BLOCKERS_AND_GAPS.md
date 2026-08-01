# Bloqueios e lacunas — o que depende de Guilherme

Atualizado em: 31/07/2026 (fase de implementação do piloto)

## Bloqueios ativos

| # | Código | Descrição | Como desbloquear |
|---|---|---|---|
| 1 | `BLOCKED_MISSING_APPROVED_DOCX` | Os 5 DOCX aprovados não estão no repositório (apenas hashes de referência). Sem eles não há auditoria de layout, perfil tipográfico medido nem template canônico do timbre. | Guilherme coloca os 5 DOCX em `FABLE_EIXO/00_REFERENCIAS_E_MODELOS/` no Drive dedicado (nunca no Git) e roda `scripts/audit_approved_docx.py` em ambiente autorizado. |
| 2 | `BLOCKED_MISSING_OR_INVALID_LETTERHEAD` | Timbre canônico não pode ser extraído nem validado (consequência do item 1). Toda peça sai como **rascunho técnico**, nunca como final. | Após item 1: gerar template, comparar renderizações e registrar aprovação em `templates/manis/letterhead_status.json`. |
| 3 | `PENDING_CONFIRMATION_BY_GUILHERME` (dados oficiais) | `config/dados_oficiais_escritorio.json` tem valores candidatos (nome, OAB/PR 102.296, OAB/SC 61.362-A, Florianópolis, e-mail). Endereço, telefone e site estão `null`. | Guilherme confere e a confirmação é registrada (`confirmed_by`, `confirmed_at`), mudando `validation_status` para `CONFIRMED_BY_GUILHERME`. |
| 4 | `BLOCKED_CLOUD_RUNTIME` (implantação) | O runtime cloud persistente ainda não foi implantado. Código pronto; falta escolher/aprovar o provedor gratuito e configurar segredos. | Guilherme escolhe entre as opções de `docs/CLOUD_RUNTIME_FEASIBILITY.md` e autoriza a implantação. |
| 5 | `BLOCKED_SUPABASE_PROJECT` | Projeto Supabase separado do Axis ainda não existe (migrations prontas em `supabase/migrations/`). | Criar projeto Supabase Free novo, aplicar migrations, configurar chaves no gerenciador de segredos do provedor. |
| 6 | `BLOCKED_DRIVE_DEDICATED` | Drive dedicado sem credencial OAuth/conta de serviço configurada. Adapter implementado com mock local para testes. | Criar credencial com escopo mínimo (`drive.file`), restrita à pasta `FABLE_EIXO/`, registrar ID da pasta raiz no gerenciador de segredos. |
| 7 | `BLOCKED_APOL_INTERACTIVE_AUTH` | `APOL_CLOUD_BROWSER` permanece desativado: não existe infraestrutura aprovada com canal seguro de intervenção humana para login/CAPTCHA/2FA. | Decisão futura de Guilherme, com os 8 requisitos da seção 9.2 do Prompt Mestre comprovados. Não é meta desta fase. |
| 8 | `PENDING_REMOTE_MCP_CONNECTOR` | Conector personalizado no Claude Web só pode ser configurado após implantação HTTPS (itens 4–6). | Após implantação: adicionar URL em Settings > Connectors e testar com caso fictício. |
| 9 | Citações em quarentena | 11 referências doutrinárias/jurisprudenciais pendentes (ver `docs/LEGAL_REFERENCE_CATALOG.md`); a transcrição de Denis Borges Barbosa segue expressamente bloqueada. | Validação em fonte primária + aprovação de Guilherme, item a item, quando forem necessárias a um caso concreto. |
| 10 | Revalidação temporal das fontes oficiais | As 4 fontes oficiais foram conferidas em 31/07/2026 (fotografia). | Revalidar antes da primeira peça real; registrar versão/data no caso. |

## Lacunas de dados (não bloqueiam o desenvolvimento)

- `office.street_address`, `office.phone`, `office.website` — `null` na
  configuração candidata, com motivo registrado (não fornecidos);
- ativos visuais do timbre isolados (logo, imagens) — não fornecidos; a única
  fonte visual autorizada são os 5 DOCX ausentes.

## INCIDENTE REGISTRADO — documentos reais na branch `main` (31/07/2026)

O check de CI do PR #1 detectou **10 PDFs reais de clientes commitados na
`main`** após a criação desta branch, nas pastas `NULLUS - Nulidades/` e
`Rex - Recursos/` (materiais de módulos **fora do escopo** deste piloto).

Conduta adotada (conforme §23 do Prompt Mestre):
- os arquivos **não** foram copiados, processados nem reescritos;
- o histórico do Git **não** foi alterado;
- o scanner de segredos **não** foi enfraquecido — a falha do CI é o
  comportamento correto.

Andamento:
1. ✔ **31/07/2026 — PDFs removidos da árvore do repositório** (`git rm`,
   autorizado por Guilherme). Os 10 PDFs permanecem **recuperáveis no
   histórico do Git** até a decisão do item 2; antes de qualquer limpeza de
   histórico, confirmar que as cópias estão guardadas no Drive dedicado.
2. ✔ **31/07/2026 — histórico reescrito** com autorização expressa de
   Guilherme e backup integral confirmado no Drive. `git filter-repo`
   removeu as pastas `NULLUS - Nulidades/` e `Rex - Recursos/` de todos os
   commits; verificação pós-reescrita: zero PDFs e zero referências às
   pastas em `git log --all`; `main` e a branch de trabalho foram
   force-pushed com a nova história.
   **Ressalva honesta:** o GitHub mantém refs internas de PR
   (`refs/pull/1..3`) apontando para commits antigos; os arquivos podem
   permanecer recuperáveis por essas refs até a coleta interna do GitHub.
   Para remoção garantida do lado do GitHub, abrir chamado no suporte
   pedindo a purga dos objetos órfãos do repositório privado.
3. ✔ **31/07/2026 — `.txt` dos módulos fora do escopo removidos da árvore**
   (`NULLUS - Nulidades/Prompt.txt`, `Rex - Recursos/Memoria.txt`,
   `Rex - Recursos/PROMPT.txt`), autorizado por Guilherme com backup no
   Drive confirmado.
4. O `.gitignore` passou a bloquear PDFs/DOCX nessas pastas para evitar
   reenvio acidental.

## INCIDENTE REGISTRADO — 18 PDFs de clientes ainda versionados (01/08/2026)

A limpeza de 31/07 cobriu apenas `NULLUS - Nulidades/` e `Rex - Recursos/`.
As pastas `OPUS - OPOSIÇÕES/`, `Notfy - NOTIFICAÇÕES/` e
`CUMP - CUMPRIMENTO DE EXIGÊNCIA/` receberam regra no `.gitignore` mas
**continuaram rastreadas** — ignore não desrastreia o que já está no índice.
Permaneceram na `main` 18 PDFs reais (várias peças assinadas) e 5 `.txt`,
dois deles com CNPJ/CPF e números de processo reais.

O CI não acusou por um defeito meu no `scripts/secret_scan.py`: ele lia
`git ls-files` sem `-z`, e o git devolve caminho acentuado entre aspas com
escape octal (`OPUS - OPOSI\303\207\303\225ES/…`). Esse caminho não existe
no disco, o `path.exists()` falhava e o arquivo era **pulado em silêncio**.
A mesma armadilha me levou a relatar a limpeza como concluída quando não
estava — o erro foi de verificação minha, não do merge de Guilherme.

Andamento:
1. ✔ **01/08/2026 — 23 arquivos desrastreados** (`git rm --cached`,
   autorizado por Guilherme), preservando cópias locais e o backup no Drive.
2. ✔ **01/08/2026 — varredura corrigida e blindada**: `git ls-files -z`,
   conferência de extensão/nome antes de tocar no disco, regressão em
   `tests/unit/test_no_secrets_in_repo.py` que falha se qualquer
   `.pdf`/`.docx`/`.xlsx` voltar a ser rastreado fora das fixtures.
3. ⏳ **Pendente de decisão de Guilherme — reescrita de histórico.** Os 18
   PDFs seguem recuperáveis nos commits anteriores. Vale a mesma ressalva do
   incidente anterior: a reescrita não elimina as refs `refs/pull/*` que o
   GitHub mantém, o que exige chamado ao suporte.

## Divergências registradas (nenhuma escolha silenciosa)

- `.gitignore` do pacote listado no manifesto mas ausente do upload —
  recriado na raiz; registrado em `docs/INPUT_INVENTORY.md`.

## O que NÃO está bloqueado

Desenvolvimento e testes com fixtures fictícias; máquina de estados; APOL
assistido (lógica e validação); evidências e dossiê; matriz de teses;
prompts; geração de DOCX/PDF como rascunho técnico; servidor Remote MCP
(local/teste); migrations e RLS (código); e2e fictício.
