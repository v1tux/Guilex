#!/usr/bin/env python3
"""
print_web.py — print de PÁGINA INTEIRA de um site, para entrar como prova na peça.

Por que existe (18/09/2026): o Chrome em modo headless com rede habilitada não
devolve o PNG neste ambiente, ele fica pendurado esperando conexões de segundo
plano e é morto antes de desenhar. A solução que funciona é a mesma do
print_inpi.py: baixar a página, EMBUTIR os recursos como data URI e renderizar
offline, com o resolvedor de DNS apontado para o vazio
(--host-resolver-rules=MAP * 127.0.0.1).

Uso:
    python3 _nucleo/print_web.py URL --saida prints/site.png [--altura 3600]
    python3 _nucleo/print_web.py ARQUIVO.html --saida prints/site.png
    python3 _nucleo/print_web.py URL --paginas prints/site --pdf   # pagina inteira,
        paginada como no "salvar como PDF" do navegador; gera site_p01.png, p02...
        (o unico modo que captura paginas longas de rolagem por inteiro)

Regras de prova (memória do projeto): página inteira, sem recorte do conteúdo;
só se apara a margem branca. Nada de tarja, borrão ou retoque.
"""
import argparse, base64, os, re, subprocess, sys, tempfile, urllib.parse, urllib.request

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36")
TIPOS = {".css": "text/css", ".png": "image/png", ".jpg": "image/jpeg",
         ".jpeg": "image/jpeg", ".gif": "image/gif", ".svg": "image/svg+xml",
         ".webp": "image/webp", ".woff": "font/woff", ".woff2": "font/woff2",
         ".ttf": "font/ttf", ".otf": "font/otf", ".ico": "image/x-icon"}


def baixar(url, binario=True):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=30) as r:
        dados = r.read()
    return dados if binario else dados.decode("utf-8", "replace")


def data_uri(url):
    try:
        dados = baixar(url)
    except Exception:
        return None
    ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower()
    mime = TIPOS.get(ext, "application/octet-stream")
    return f"data:{mime};base64," + base64.b64encode(dados).decode()


def absoluto(base, ref):
    return urllib.parse.urljoin(base, ref)


def embutir_css(texto, base):
    def troca(m):
        ref = m.group(2).strip().strip('"\'')
        if ref.startswith(("data:", "#")):
            return m.group(0)
        uri = data_uri(absoluto(base, ref))
        return f"url({uri})" if uri else m.group(0)
    return re.sub(r"url\((\s*)([^)]+)\)", troca, texto)


def preparar(html, base):
    # fora os scripts: sem rede, eles só atrasam ou apagam conteúdo
    html = re.sub(r"<script\b[^>]*>.*?</script>", "", html, flags=re.S | re.I)
    html = re.sub(r"<script\b[^>]*/?>", "", html, flags=re.I)
    html = re.sub(r"<noscript\b[^>]*>|</noscript>", "", html, flags=re.I)

    # folhas de estilo externas viram <style> com os recursos embutidos
    def css(m):
        tag = m.group(0)
        href = re.search(r'href=["\']([^"\']+)["\']', tag)
        if not href or "stylesheet" not in tag.lower():
            return tag
        url = absoluto(base, href.group(1))
        try:
            return "<style>" + embutir_css(baixar(url, False), url) + "</style>"
        except Exception:
            return ""
    html = re.sub(r"<link\b[^>]*>", css, html, flags=re.I)

    # imagens
    def img(m):
        tag = m.group(0)
        for attr in ("srcset", "data-srcset"):
            tag = re.sub(rf'{attr}=["\'][^"\']*["\']', "", tag, flags=re.I)
        src = re.search(r'\ssrc=["\']([^"\']+)["\']', tag, re.I)
        alvo = src.group(1) if src else None
        if not alvo or alvo.startswith("data:"):
            lazy = re.search(r'data-src=["\']([^"\']+)["\']', tag, re.I)
            if not lazy:
                return tag
            alvo = lazy.group(1)
        uri = data_uri(absoluto(base, alvo))
        if not uri:
            return tag
        if src:
            return re.sub(r'\ssrc=["\'][^"\']+["\']', f' src="{uri}"', tag, count=1, flags=re.I)
        return tag[:-1] + f' src="{uri}">'
    html = re.sub(r"<img\b[^>]*>", img, html, flags=re.I)

    # url() dos estilos inline da própria página
    html = re.sub(r"<style\b[^>]*>(.*?)</style>",
                  lambda m: "<style>" + embutir_css(m.group(1), base) + "</style>",
                  html, flags=re.S | re.I)
    return html


def renderizar(html, destino, altura, largura, ancora=None):
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as t:
        t.write(html)
        caminho = t.name
    frag = "#" + ancora.lstrip("#") if ancora else ""
    try:
        subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars",
                        "--no-sandbox", "--virtual-time-budget=4000",
                        "--host-resolver-rules=MAP * 127.0.0.1, EXCLUDE localhost",
                        "--default-background-color=FFFFFF",
                        f"--window-size={largura},{altura}",
                        f"--screenshot={destino}", "file://" + caminho + frag],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    finally:
        os.unlink(caminho)
    if not os.path.exists(destino):
        raise SystemExit("falha ao renderizar: o Chrome nao gerou o PNG")


def paginar(html, prefixo, largura_px=1224):
    """Imprime a pagina inteira em PDF (como o 'salvar como PDF' do navegador) e
    converte cada folha em PNG. E o unico modo que pega uma pagina longa inteira:
    o screenshot do Chrome so devolve a altura da janela."""
    import pymupdf
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as t:
        t.write(html)
        caminho = t.name
    pdf = prefixo + ".pdf"
    try:
        subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-sandbox",
                        "--host-resolver-rules=MAP * 127.0.0.1, EXCLUDE localhost",
                        "--no-pdf-header-footer", f"--print-to-pdf={pdf}",
                        "file://" + caminho],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
    finally:
        os.unlink(caminho)
    if not os.path.exists(pdf):
        raise SystemExit("falha ao imprimir: o Chrome nao gerou o PDF")
    d = pymupdf.open(pdf)
    saidas = []
    for i, p in enumerate(d):
        zoom = largura_px / p.rect.width
        alvo = f"{prefixo}_p{i + 1:02d}.png"
        p.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom)).save(alvo)
        saidas.append(alvo)
    print(f"{len(saidas)} folhas:", ", ".join(os.path.basename(s) for s in saidas))
    return saidas


def aparar(png):
    """Apara só a margem branca das bordas. O conteúdo nunca é cortado."""
    try:
        from PIL import Image, ImageChops
    except ImportError:
        return
    im = Image.open(png).convert("RGB")
    fundo = Image.new("RGB", im.size, (255, 255, 255))
    caixa = ImageChops.difference(im, fundo).getbbox()
    if caixa:
        folga = 12
        caixa = (max(0, caixa[0] - folga), max(0, caixa[1] - folga),
                 min(im.width, caixa[2] + folga), min(im.height, caixa[3] + folga))
        im.crop(caixa).save(png)
    print(png, Image.open(png).size)


def main():
    ap = argparse.ArgumentParser(description="Print de pagina inteira de um site.")
    ap.add_argument("alvo", help="URL ou arquivo HTML local")
    ap.add_argument("--saida")
    ap.add_argument("--paginas", help="prefixo dos PNG no modo --pdf")
    ap.add_argument("--pdf", action="store_true",
                    help="captura a pagina inteira, paginada em folhas")
    ap.add_argument("--altura", type=int, default=3600)
    ap.add_argument("--largura", type=int, default=1280)
    ap.add_argument("--ancora", help="id da seção a exibir (paginas de rolagem por secao)")
    a = ap.parse_args()

    if re.match(r"^https?://", a.alvo):
        base = a.alvo
        html = baixar(a.alvo, False)
    else:
        base = "file://" + os.path.abspath(a.alvo)
        html = open(a.alvo, encoding="utf-8", errors="replace").read()

    destino = a.paginas if a.pdf else a.saida
    if not destino:
        raise SystemExit("informe --saida, ou --paginas com --pdf")
    os.makedirs(os.path.dirname(os.path.abspath(destino)) or ".", exist_ok=True)
    if a.pdf:
        paginar(preparar(html, base), os.path.abspath(destino))
        return
    renderizar(preparar(html, base), os.path.abspath(a.saida), a.altura, a.largura, a.ancora)
    aparar(os.path.abspath(a.saida))


if __name__ == "__main__":
    main()
