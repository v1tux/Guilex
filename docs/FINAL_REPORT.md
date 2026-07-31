# Relatório final de execução — piloto Fable + MANIS Cloud

Data: 31/07/2026 · Executor: Claude Code Web ·
Branch: `claude/fable-manis-cloud-pilot-6ijx6a` (repositório privado
`v1tux/Guilex`)

Esta é uma **automação assistiva** submetida à revisão profissional
obrigatória. Nada aqui substitui o advogado; nenhuma peça é assinada ou
protocolada automaticamente.

## Comandos executados e resultados

| Comando | Resultado |
|---|---|
| `sha256sum` sobre os 17 arquivos do pacote vs `SHA256SUMS.txt` | todos conferem; `.gitignore` do pacote ausente do upload (recriado; registrado) |
| `pip install -r requirements.txt` | OK (dependências MIT/BSD/PSF — ver DEPENDENCY_AUDIT) |
| `apt-get install libreoffice-writer` | necessário: a VM tinha só o libreoffice-core, que **não converte DOCX**; o Dockerfile do runtime já inclui o writer |
| `python scripts/export_schemas.py` | 15 JSON Schemas exportados para `modules/manis/schemas/` |
| `python -m pytest tests/ -q` | **70 testes aprovados, 0 falhas** (inclui e2e fictício) |
| `python scripts/run_e2e_demo.py` | fluxo RECEIVED→CLOSED completo com DOCX+PDF reais gerados e trilha de auditoria íntegra |
| `python scripts/secret_scan.py` | PASS — nenhum segredo/dado real em arquivos versionáveis |

## Testes aprovados (mapeamento com a §20 do Prompt Mestre)

intake válido · intake sem processo · tipo de peça não implementado (5
módulos) · checklist do upload assistido · upload incompleto/ilegível/
formato falso · navegador cloud desativado (FEATURE_DISABLED) · CAPTCHA/2FA
com bloqueio seguro · fonte pública indisponível (exceção e HTTP≥400) ·
duas fontes contraditórias (BLOCKED_SOURCE_CONFLICT com ambas preservadas) ·
screenshot integral + recorte vinculado (e cópia redigida) · fato sem
evidência · tese sem requisito probatório (e limitação de especificação
nunca automática) · citação não verificada (quarentena bloqueada) ·
placeholder remanescente · imagem deformada · geração DOCX · conversão PDF
+ inspeção · persistência/retomada de job (checkpoint, idempotência) ·
aprovação e nova versão (anterior preservada como SUPERSEDED) · bloqueio de
assinatura/protocolo automático · isolamento de papéis (SYSTEM_ADMIN não
aprova) · artefatos com link restrito (mock, claramente não real) · runtime
reiniciado retomando pelo banco · MCP rejeita requisição não autenticada
(401) · ausência de segredos no repositório.

## Testes pendentes (não executáveis nesta fase — motivo real)

1. **Conector no Claude Web com o servidor implantado** — exige implantação
   HTTPS (BLOCKED_CLOUD_RUNTIME) e configuração do conector;
2. **Links restritos reais do Drive no chat** — exige credencial do Drive;
3. **RLS contra Postgres real** — exige o projeto Supabase;
4. **Fluxo APOL_ASSISTED_UPLOAD com material de teste autorizado real** —
   exige implantação + material fornecido por Guilherme;
5. **Fidelidade visual do timbre** — exige os 5 DOCX aprovados;
6. **APOL_CLOUD_BROWSER** — permanece bloqueado por design da fase 1.

## Limitações reais (sem eufemismo)

- Toda saída documental atual é **rascunho técnico**: o timbre canônico não
  existe ainda (DOCX aprovados ausentes) e os dados oficiais não foram
  confirmados; o validador rebaixa/impede a versão final nesses casos.
- O e2e fictício usa fixtures "aprovadas" claramente rotuladas para
  percorrer o fluxo completo; em produção os mesmos pontos bloqueiam.
- O runtime não está implantado; o Fable ainda não consegue chamar as
  ferramentas fora do ambiente de teste.
- A captura de páginas públicas reais (Playwright) está reservada ao runtime
  implantado; os testes usam mocks fictícios rotulados.
- Auth do MCP no piloto é bearer token (não OAuth) — risco documentado.

## O que depende de Guilherme (lista curta)

1. Confirmar `config/dados_oficiais_escritorio.json` (+ endereço/telefone se
   quiser incluí-los);
2. Disponibilizar os 5 DOCX aprovados na pasta restrita do Drive e aprovar o
   template canônico gerado;
3. Escolher o provedor cloud (recomendação: HF Space privado ou Render Free)
   e autorizar a implantação;
4. Criar o projeto Supabase e o Drive dedicado (roteiro pronto no
   DEPLOYMENT_GUIDE);
5. Adicionar o conector no Claude Web e rodar o caso fictício de aceitação;
6. Revalidar as 4 fontes oficiais antes da primeira peça real.

## Próximos passos técnicos (após decisões acima)

Implantar contêiner → aplicar migrations → conector → ensaio fictício no
Claude Web → teste assistido real → primeira peça real supervisionada
(roteiro completo: `docs/DEPLOYMENT_GUIDE.md`).

## Estrutura de rastreabilidade

Matriz requisito a requisito: `docs/STATUS_MATRIX.md` ·
Segurança: `docs/SECURITY_REPORT.md` · Bloqueios: `docs/BLOCKERS_AND_GAPS.md`.
