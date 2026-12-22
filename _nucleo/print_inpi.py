#!/usr/bin/env python3
"""
print_inpi.py — gera o PRINT de uma consulta do pePI a partir do HTML salvo.

Motivo (regra de Guilherme, 09/09/2026): o print da consulta ao INPI precisa sair
COM A FIGURA DA MARCA. Na página do pePI a figura vem de um servlet de sessão
(LogoMarcasServletController?Action=image&codProcesso=...), que não carrega quando a
página é renderizada fora da sessão. O resultado é um print com uma caixa vazia no
lugar do logotipo. Este script embute a imagem da marca como data URI antes de
renderizar, de modo que o logotipo sempre aparece.

Uso:
    python3 _nucleo/print_inpi.py CONSULTA.html --logo logo.png --saida-dir prints/
    python3 _nucleo/print_inpi.py CONSULTA.html --logo logo.png --variante ident

Variantes:
    completo  (padrão) mantém Petições e Publicações, para provar despachos e datas
    ident     só identificação, classificação, titulares e datas

Requisitos: Google Chrome e Pillow. As folhas de estilo do pePI são baixadas uma vez
para _nucleo/cache_css_inpi/ (assets estáticos, não exigem sessão).
"""
import argparse, base64, os, re, subprocess, sys, tempfile, urllib.request

RAIZ = os.path.dirname(os.path.abspath(__file__))
CACHE_CSS = os.path.join(RAIZ, "cache_css_inpi")
CSS_INPI = ["inpi.css", "accordions.css", "MarcaDetalhe.css", "captcha.css"]
BASE_CSS_URL = "https://busca.inpi.gov.br/pePI/jsp/css/"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

ESCONDE_COMUM = """
 #barra-brasil,#menu-barra-temp,#footer,#texto_footer,#bottom_principal,
 #janelaModalCaptchaDownload,#overlay,#loader,
 img[src*="faleconosco"],img[src*="help.gif"],img[src*="loading"]{display:none !important}
 .accordions:has(#accordion-representantes),
 .accordions:has(#accordion-prazos){display:none !important}
 body{background:#fff !important}
 #principal,#mainContainer{box-shadow:none !important;border:0 !important;margin:0 auto !important}
 .accordion-content{max-height:none !important;overflow:visible !important}
 #especificacao0{display:table-row !important}
"""
ESCONDE_IDENT = ".accordions:has(#accordion-1),.accordions:has(#accordion-2){display:none !important}"


def baixar_css():
    os.makedirs(CACHE_CSS, exist_ok=True)
    for nome in CSS_INPI:
        destino = os.path.join(CACHE_CSS, nome)
        if os.path.exists(destino) and os.path.getsize(destino) > 0:
            continue
        try:
            with urllib.request.urlopen(BASE_CSS_URL + nome, timeout=20) as r:
                open(destino, "wb").write(r.read())
        except Exception as e:
            print(f"aviso: nao foi possivel baixar {nome} ({e})", file=sys.stderr)


def ler_html(caminho):
    b = open(caminho, "rb").read()
    for cod in ("utf-8", "latin-1"):
        try:
            s = b.decode(cod)
            if "do Processo" in s:
                return s
        except UnicodeDecodeError:
            continue
    return b.decode("latin-1", errors="replace")


def data_uri(caminho):
    ext = os.path.splitext(caminho)[1].lower()
    mime = "image/jpeg" if ext in (".jpg", ".jpeg") else "image/png"
    return f"data:{mime};base64," + base64.b64encode(open(caminho, "rb").read()).decode()


def preparar(html, logo, variante):
    # 1. figura da marca: troca o servlet de sessao pela imagem local
    if logo:
        uri = data_uri(logo)
        html, n = re.subn(
            r"""(<img[^>]*src=['"])[^'"]*LogoMarcasServletController[^'"]*(['"])""",
            lambda m: m.group(1) + uri + m.group(2), html)
        if n == 0:
            print("aviso: nenhuma tag de figura da marca encontrada na pagina", file=sys.stderr)
    else:
        print("aviso: sem --logo, o print sairia com a caixa vazia da figura da marca",
              file=sys.stderr)

    # 2. CSS local e charset
    links = "".join(f'<link rel="stylesheet" href="cache_css_inpi/{n}">' for n in CSS_INPI)
    html = re.sub(r"(?i)<base[^>]*>", "", html)
    html = re.sub(r"(?i)<meta[^>]*charset[^>]*>", "", html)
    html = re.sub(r'(?i)<link[^>]*\.css"[^>]*>', "", html)
    estilo = "<style>" + ESCONDE_COMUM + (ESCONDE_IDENT if variante == "ident" else "") + "</style>"
    html = re.sub(r"(?i)(<head[^>]*>)", r"\1" + '<meta charset="utf-8">' + links, html, count=1)
    html = re.sub(r"(?i)(</head>)", estilo + r"\1", html, count=1)
    return html


def renderizar(html, destino_png, altura=2600):
    tmp = tempfile.NamedTemporaryFile(dir=RAIZ, suffix=".html", delete=False, mode="w",
                                      encoding="utf-8")
    tmp.write(html); tmp.close()
    try:
        subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                        "--virtual-time-budget=2500",
                        "--host-resolver-rules=MAP * 127.0.0.1, EXCLUDE localhost",
                        f"--window-size=1000,{altura}",
                        f"--screenshot={destino_png}", "file://" + tmp.name],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
    finally:
        os.unlink(tmp.name)
    if not os.path.exists(destino_png):
        raise SystemExit("falha ao renderizar: o Chrome nao gerou o PNG")


def recortar(png):
    from PIL import Image, ImageChops
    im = Image.open(png).convert("RGB")
    fundo = Image.new("RGB", im.size, (255, 255, 255))
    bb = ImageChops.difference(im, fundo).convert("L").point(lambda p: 255 if p > 10 else 0).getbbox()
    if bb:
        im = im.crop((max(bb[0] - 6, 0), max(bb[1] - 6, 0),
                      min(bb[2] + 6, im.width), min(bb[3] + 6, im.height)))
        im.save(png)
    return im.size


def main():
    ap = argparse.ArgumentParser(description="Gera o print de uma consulta do pePI, com a figura da marca.")
    ap.add_argument("html", help="HTML da consulta salvo do pePI")
    ap.add_argument("--logo", help="arquivo da figura da marca baixada do pePI")
    ap.add_argument("--variante", choices=["completo", "ident"], default="completo")
    ap.add_argument("--saida", help="caminho do PNG de saida")
    ap.add_argument("--saida-dir", default=".", help="diretorio de saida")
    a = ap.parse_args()

    baixar_css()
    base = os.path.splitext(os.path.basename(a.html))[0]
    destino = a.saida or os.path.join(a.saida_dir, f"{base}_{a.variante}.png")
    os.makedirs(os.path.dirname(os.path.abspath(destino)), exist_ok=True)

    html = preparar(ler_html(a.html), a.logo, a.variante)
    renderizar(html, os.path.abspath(destino))
    print(destino, recortar(destino))


if __name__ == "__main__":
    main()
