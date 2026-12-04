"""SITE_URL por entorno y páginas legales.  Ejecutar:  python tests/test_site.py"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402

from gt_compare import pages  # noqa: E402
from gt_compare.site import DEFAULT_SITE_URL, site_url  # noqa: E402
from gt_compare.web import SEO_PAGES, _seo_page_html, app  # noqa: E402

failures = []


def check(label, got, want):
    if got != want:
        failures.append(f"{label}\n    esperado: {want!r}\n    obtenido: {got!r}")


def with_env(value):
    if value is None:
        os.environ.pop("SITE_URL", None)
    else:
        os.environ["SITE_URL"] = value


client = TestClient(app)

# --- site_url ---------------------------------------------------------------
with_env(None)
check("sin variable: valor por defecto", site_url(), "https://gt-compare.vercel.app")
check("el valor por defecto no cambió", DEFAULT_SITE_URL, "https://gt-compare.vercel.app")
for raw, want in [
    ("https://compa.example", "https://compa.example"),
    ("https://compa.example/", "https://compa.example"),
    ("  https://compa.example//  ", "https://compa.example"),
    ("http://localhost:8000", "http://localhost:8000"),
    ("", DEFAULT_SITE_URL),
    ("compa.example", DEFAULT_SITE_URL),
    ("https://", DEFAULT_SITE_URL),
    ("javascript:alert(1)", DEFAULT_SITE_URL),
]:
    with_env(raw)
    check(f"site_url({raw!r})", site_url(), want)

# --- se usa en sitemap, robots, llms.txt y canonical ------------------------------
with_env("https://compa.example/")
sm = client.get("/sitemap.xml").text
check("sitemap: home", "<loc>https://compa.example/</loc>" in sm, True)
check("sitemap: comparar", f"<loc>https://compa.example/comparar/{SEO_PAGES[0].slug}</loc>" in sm, True)
check("sitemap: privacidad", "<loc>https://compa.example/privacidad</loc>" in sm, True)
check("sitemap: terminos", "<loc>https://compa.example/terminos</loc>" in sm, True)
check("sitemap: sin el dominio viejo", "vercel.app" in sm, False)
check("robots", "Sitemap: https://compa.example/sitemap.xml" in client.get("/robots.txt").text, True)
llms = client.get("/llms.txt").text
check("llms: inicio", "(https://compa.example/)" in llms, True)
check("llms: sin el dominio viejo", "vercel.app" in llms, False)
html = _seo_page_html(SEO_PAGES[0], [], None, "local")
check("comparar: canonical", f'href="https://compa.example/comparar/{SEO_PAGES[0].slug}"' in html, True)
check("comparar: og:image", "https://compa.example/og-image.png" in html, True)
check("comparar: sin el dominio viejo", "vercel.app" in html, False)
check("layout: canonical", 'rel="canonical" href="https://compa.example/privacidad"' in client.get("/privacidad").text, True)

with_env(None)
check("sitemap por defecto", "<loc>https://gt-compare.vercel.app/</loc>" in client.get("/sitemap.xml").text, True)
check("robots por defecto", "Sitemap: https://gt-compare.vercel.app/sitemap.xml" in client.get("/robots.txt").text, True)

# --- páginas legales ------------------------------------------------------------
for path, must in [
    ("/privacidad", ["WhatsApp", "Vercel", "borrador", "sin tu IP"]),
    ("/terminos", ["pueden variar", "no es asesoría legal", "tienda"]),
]:
    r = client.get(path)
    check(f"{path}: status", r.status_code, 200)
    check(f"{path}: html", r.headers["content-type"].startswith("text/html"), True)
    low = r.text.lower()
    for word in must:
        check(f"{path}: menciona {word!r}", word.lower() in low, True)
    check(f"{path}: enlaza a la otra", ('href="/terminos"' if path == "/privacidad" else 'href="/privacidad"') in r.text, True)

# --- enlaces en el pie de cada tipo de página -------------------------------------------
links = ('href="/privacidad"', 'href="/terminos"')
check("pie de layout", all(x in pages.layout("t", "<p>x</p>") for x in links), True)
check("pie de página de comparar", all(x in html for x in links), True)
check("pie del inicio", all(x in client.get("/").text for x in links), True)

if failures:
    print(f"{len(failures)} fallas:")
    for f in failures:
        print(" -", f)
    sys.exit(1)
print("ok")
