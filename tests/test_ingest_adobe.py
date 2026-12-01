"""Ingesta de La Curacao y RadioShack por la API de catálogo de Adobe. Sin red.

Ejecutar:  python tests/test_ingest_adobe.py
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx  # noqa: E402

from gt_compare.ingest import registry  # noqa: E402
from gt_compare.ingest.adobe import enumerate_adobe  # noqa: E402
from gt_compare.ingest.http import PoliteClient  # noqa: E402
from gt_compare.ingest.types import EnumerationStats  # noqa: E402
from gt_compare.stores import load_stores  # noqa: E402

STORES = {s.key: s for s in load_stores()}
failures = []


def check(label, got, want):
    if got != want:
        failures.append(f"{label}\n    esperado: {want!r}\n    obtenido: {got!r}")


def item(sku, price=100.0, regular=None, name=None):
    return {
        "productView": {"externalId": sku, "name": name or f"Producto {sku}", "inStock": True,
                        "url": f"https://www.lacuracaonline.com/guatemala/p-{sku}/p", "images": []},
        "product": {"price_range": {"minimum_price": {
            "final_price": {"value": price}, "regular_price": {"value": regular or price}}}},
    }


CATEGORIES = [{"name": n, "urlPath": p} for n, p in (
    ("Default", ""), ("Productos", "c"), ("Tecnología", "c/tecnologia"),
    ("Televisores", "c/tecnologia/tv"), ("Hogar", "c/hogar"), ("Outlet", "c/outlet"),
    ("Gift Card", "c/gift-card"))]
# Por categoría (None = catálogo entero), sus páginas. El 9 es una gift card.
LISTINGS = {
    None: [[item("1", 90.0, 120.0, "Televisor  Acme "), item("2")], [item("3"), item("9"), item("4")]],
    "c/tecnologia": [[item("1")]],
    "c/hogar": [[item("2")], [item("1")]],
    "c/gift-card": [[item("9")]],
}


def crawl(store="curacao", *, listings=LISTINGS, categories=CATEGORIES, fail=(), limit=0, status=200):
    """`fail`: {(categoría, página)} que responden con error; "categorías" es la lista."""
    asked, sent = [], []

    def handler(request):
        body = json.loads(request.content)
        sent.append((request, body))
        variables = body["variables"]
        if not variables:
            key = "categorías"
        else:
            path = next((f["eq"] for f in variables["filter"] if f["attribute"] == "categoryPath"), None)
            key = (path, variables["page"])
        asked.append(key)
        if key in fail:
            return httpx.Response(status, json={"errors": [{"message": "x"}]})
        if key == "categorías":
            return httpx.Response(200, json={"data": {"categories": categories}})
        pages = listings.get(key[0], [])
        return httpx.Response(200, json={"data": {"productSearch": {
            "total_count": sum(len(p) for p in pages),
            "page_info": {"total_pages": len(pages)},
            "items": pages[key[1] - 1] if pages else [],
        }}})

    async def run():
        stats = EnumerationStats()
        client = PoliteClient(store, min_interval=0, transport=httpx.MockTransport(handler))
        async with client:
            recs = [r async for r in enumerate_adobe(STORES[store], client, stats, limit=limit)]
        return recs, stats

    recs, stats = asyncio.run(run())
    return recs, stats, asked, sent


def skus(recs):
    return [r.store_sku for r in recs]


# --- recorrido completo -------------------------------------------------------
recs, stats, asked, sent = crawl()
check("todo el catálogo, sin la gift card", skus(recs), ["1", "2", "3", "4"])
check("categoría: la más chica que lo lista; sin categoría queda vacía",
      [r.store_category for r in recs], ["Tecnología", "Hogar", None, None])
reordered, _, _, _ = crawl(categories=CATEGORIES[::-1])
check("el orden en que la API da las categorías no cambia nada",
      [r.store_category for r in reordered], [r.store_category for r in recs])
check("precio y lista", [(r.price, r.list_price) for r in recs[:2]], [(90.0, 120.0), (100.0, None)])
check("nombre sin espacios de más", recs[0].name, "Televisor Acme")
check("url, disponibilidad y tienda", (recs[0].url, recs[0].available, recs[0].store_key),
      ("https://www.lacuracaonline.com/guatemala/p-1/p", 1, "curacao"))
check("solo raíces de producto y la de gift cards, con todas sus páginas",
      asked, ["categorías", ("c/tecnologia", 1), ("c/hogar", 1), ("c/hogar", 2), ("c/gift-card", 1),
              (None, 1), (None, 2)])
check("completo", (stats.partial, stats.pages, stats.records, stats.errors), (False, 7, 4, 0))
check("cobertura sin contar la gift card", stats.coverage_note,
      "completo: 4 productos de 4 en stock declarados, cobertura 100.0%")
request, body = sent[-1]
check("solo visibles y en stock", [f["attribute"] for f in body["variables"]["filter"]],
      ["visibility", "inStock"])
check("códigos de La Curacao", request.headers["Magento-Store-View-Code"], "lco_guatemala_sv")
_, _, _, sent = crawl("radioshack")
check("códigos de RadioShack", sent[0][0].headers["Magento-Store-View-Code"], "rso_guatemala_sv")

# --- fallas -------------------------------------------------------------------
recs, stats, _, _ = crawl(fail={("c/hogar", 1)})
check("categoría que falla: precios completos, ese producto sin categoría nueva",
      (skus(recs), recs[1].store_category, stats.partial, stats.errors),
      (["1", "2", "3", "4"], None, False, 1))
check("y se dice cuál", "sin leer: hogar" in stats.coverage_note, True)

recs, stats, _, _ = crawl(fail={"categorías"})
check("sin lista de categorías: se lee el catálogo igual",
      (len(recs), "sin leer: la lista de categorías" in stats.coverage_note), (5, True))

recs, stats, _, _ = crawl(fail={(None, 2)})
check("página del catálogo que falla: parcial, queda lo leído",
      (skus(recs), stats.partial, stats.errors), (["1", "2"], True, 1))
check("la nota dice la cobertura", stats.coverage_note.startswith("parcial: 2 productos de 4"), True)

recs, stats, _, _ = crawl(fail={(None, 1)}, status=403)
check("rechazo total: nada, parcial", (recs, stats.partial, stats.errors), ([], True, 1))

broken = dict(LISTINGS)
broken[None] = [[item("1"), {"productView": {"externalId": "2"}}, item("")]]
recs, stats, _, _ = crawl(listings=broken)
check("sin precio o sin id se salta y baja la cobertura", (skus(recs), stats.partial), (["1"], True))

many = [{"name": f"C{i}", "urlPath": f"c/c{i}"} for i in range(10)]
recs, stats, asked, _ = crawl(categories=many, fail={(f"c/c{i}", 1) for i in range(10)}, status=403)
check("muchos rechazos seguidos: se deja de pedir",
      (recs, len(asked), stats.partial, "cortada" in stats.coverage_note), ([], 9, True, True))

recs, stats, _, _ = crawl(limit=1)
check("límite", (skus(recs), stats.partial, "(límite 1)" in stats.coverage_note), (["1"], False, True))

check("las dos tiendas usan este lector",
      [registry.for_store(STORES[k]) is enumerate_adobe for k in ("curacao", "radioshack", "epa")],
      [True, True, False])

if failures:
    print(f"{len(failures)} fallos:")
    for f in failures:
        print(" -", f)
    sys.exit(1)
print("OK")
