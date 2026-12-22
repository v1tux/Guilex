#!/bin/bash
# INSTALA O ATALHO guilex:// NO MAC (22/12/2026). Roda uma vez por computador, de dentro da pasta do
# GuiLex:   bash _nucleo/axis/instalar-atalho-mac.sh
#
# Depois disso, o botão "Abrir no GuiLex" da Têmis abre o Terminal nesta pasta já com /axis e o id do
# pedido. O atalho só aceita um id no formato fechado (8-4-4-4-12 letras e números): qualquer outra coisa
# no link é ignorada, para que um link de fora nunca rode comando neste computador.

set -euo pipefail
RAIZ="$(cd "$(dirname "$0")/../.." && pwd)"
APP="$HOME/Applications/GuiLex Axis.app"
mkdir -p "$HOME/Applications"

FONTE="$(mktemp -t guilex).applescript"
cat > "$FONTE" <<APPLESCRIPT
on open location oLink
  set oId to do shell script "printf '%s' " & quoted form of oLink & " | sed -nE 's#^guilex://pedido/([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})/?\$#\\\\1#p'"
  if oId is "" then
    display dialog "Este link não é um pedido do Axis." buttons {"OK"} default button 1
    return
  end if
  tell application "Terminal"
    activate
    do script "cd " & quoted form of "$RAIZ" & " && claude '/axis " & oId & "'"
  end tell
end open location
APPLESCRIPT

rm -rf "$APP"
osacompile -o "$APP" "$FONTE"
rm -f "$FONTE"

PLIST="$APP/Contents/Info.plist"
/usr/libexec/PlistBuddy -c "Add :CFBundleIdentifier string br.com.eixo.guilex-axis" "$PLIST" 2>/dev/null || \
  /usr/libexec/PlistBuddy -c "Set :CFBundleIdentifier br.com.eixo.guilex-axis" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleURLTypes array" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleURLTypes:0 dict" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleURLTypes:0:CFBundleURLName string GuiLex Axis" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleURLTypes:0:CFBundleURLSchemes array" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleURLTypes:0:CFBundleURLSchemes:0 string guilex" "$PLIST"

/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f "$APP"
echo "Pronto. O botão \"Abrir no GuiLex\" da Têmis agora abre o Terminal em $RAIZ."
echo "Na primeira vez, o navegador pergunta se pode abrir o GuiLex Axis: marque para sempre permitir."
