# Relatório de validação do pacote cloud

Data: 31/07/2026  
Pacote: `FABLE_MANIS_CLOUD_V2`  
Status: liberado para o primeiro Prompt Mestre no Claude Code Web

## Resultado

O pacote foi convertido para desenvolvimento e operação cloud. Foram removidas as exigências de Windows, Mac, Claude Desktop, MCP local, navegador `headed` local, cofre do sistema operacional e caminho local do LibreOffice.

O Prompt Mestre agora separa corretamente:

1. Claude Code Web como ambiente efêmero de desenvolvimento e criação de PR;
2. Fable no Claude Web como orquestrador cognitivo;
3. runtime cloud persistente como Remote MCP por HTTPS;
4. Supabase separado como estado e auditoria;
5. Drive dedicado como armazenamento dos binários.

## Decisões de segurança

- `APOL_ASSISTED_UPLOAD=true` na fase 1;
- `APOL_CLOUD_BROWSER=false` até existir navegador cloud seguro com intervenção humana;
- nenhuma credencial ou código 2FA do APOL no chat, Git ou logs;
- nenhuma assinatura, protocolo ou ato externo automático;
- Guilherme permanece como único aprovador jurídico;
- documentos reais não são incluídos novamente neste pacote cloud;
- limpeza de documentos já existentes no histórico do Git exige plano, backup e autorização específica.

## Verificações deste pacote

- Prompt Mestre revisado para cloud;
- guia de lançamento revisado;
- arquitetura e fronteiras de segurança documentadas;
- referências ao ambiente local eliminadas dos arquivos operacionais;
- prompt operacional do MANIS preservado sem inserir nome de operador técnico;
- JSONs validados sintaticamente;
- hashes do novo pacote gerados após a montagem;
- conteúdo do ZIP testado por integridade.

## Bloqueios legítimos antes da primeira peça real

1. criar e configurar o Supabase separado;
2. configurar o Drive dedicado e suas permissões;
3. escolher uma hospedagem cloud compatível com Remote MCP e registrar cotas/custos;
4. implantar HTTPS, autenticação e RLS;
5. confirmar os dados profissionais e o timbre com Guilherme;
6. migrar os modelos reais para armazenamento restrito;
7. validar o fluxo completo com fixture fictícia;
8. validar uma peça real sob supervisão de Guilherme.

Esses bloqueios não impedem o lançamento do Prompt Mestre para construção do piloto.
