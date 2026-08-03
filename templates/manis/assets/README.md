# Identidade visual do escritório

`timbre_cabecalho.png` e `timbre_rodape.png` são a papelaria oficial da
Eixo Propriedade Intelectual, enviados por Guilherme em 03/08/2026. O
template canônico os posiciona no cabeçalho e no rodapé de toda peça.

## Por que ficam versionados aqui

São do **próprio escritório**, não de cliente. Versionados no repositório,
o timbre entra no deploy e não depende de leitura do Drive na hora de
gerar a peça — menos um ponto de falha em cima da hora.

`scripts/secret_scan.py` abre exceção para esta pasta, e só para ela.

## Ressalva registrada

A faixa do rodapé **contém o CNPJ do escritório**, impresso na imagem.
A regra 1 do projeto proíbe CNPJ no Git; aqui ele entra como pixels da
papelaria do próprio escritório, que é pública e sai em toda peça
protocolada. A exceção é deliberada e está registrada para não passar por
descuido. Se Guilherme preferir, os dois arquivos saem do repositório e
passam a ser lidos de `FABLE_EIXO/00_REFERENCIAS_E_MODELOS/` no Drive.

## Qualidade

Ambos vieram como captura de tela: cabeçalho 247×112 px, rodapé 792×141 px.
Nas larguras de uso (4 cm e 15,1 cm) isso dá cerca de 157 e 133 DPI —
abaixo dos 300 DPI de padrão gráfico. Serve para conferência e para peça
eletrônica; para impressão de qualidade, substituir pelos originais em
vetor (SVG, PDF ou AI), mantendo os mesmos nomes de arquivo.
