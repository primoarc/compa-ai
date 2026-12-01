"""Enumerador de La Curacao y RadioShack por la API de catálogo de Adobe.

Sus páginas de categoría ya no traen productos. Primero se recorre cada categoría
raíz para saber de cuál es cada producto y después el catálogo en stock entero,
que es lo que se registra. El id de Magento (externalId) es el mismo que se leía
del HTML, así que el historial continúa.
"""

from __future__ import annotations

import logging
from typing import AsyncIterator, Optional

import httpx

from ..scraper import _ADOBE_ENDPOINT, _ADOBE_GUEST, _parse_adobe, adobe_headers
from ..stores import Store
from .http import PoliteClient, StoreBlocked
from .types import EnumerationStats, ProductRecord

logger = logging.getLogger("gt_compare.ingest")

PAGE_SIZE = 500
# Regla del dueño: leyendo menos de esto, la corrida es parcial.
MIN_COVERAGE = 0.95
# Raíces del menú que repiten productos de otras categorías: no dan nombre.
SHOWCASES = {"combos", "envio-rapido", "exclusivos-web", "garantias", "lo-mas-nuevo",
             "los-mas-vendidos", "outlet", "promociones-gt", "radioshack"}
NOT_PRODUCTS = "gift-card"
# Lo visible y en stock, que es lo que listaban las páginas.
FILTER = [
    {"attribute": "visibility", "in": ["Search", "Catalog", "Catalog, Search"]},
    {"attribute": "inStock", "eq": "true"},
]
CATEGORIES_QUERY = "{ categories { name urlPath } }"
QUERY = """
query($page: Int, $pageSize: Int, $filter: [SearchClauseInput!], $context: QueryContextInput) {
  productSearch(phrase: "", current_page: $page, page_size: $pageSize, filter: $filter, context: $context) {
    total_count
    page_info { total_pages }
    items {
      productView { externalId name inStock url images { url roles } }
      product { price_range { minimum_price { final_price { value } regular_price { value } } } }
    }
  }
}
"""


class _Unreadable(RuntimeError):
    """Una respuesta de la API no se pudo leer."""


async def _query(store: Store, client: PoliteClient, stats: EnumerationStats,
                 query: str, variables: Optional[dict] = None) -> dict:
    try:
        resp = await client.post(_ADOBE_ENDPOINT, headers=adobe_headers(store.key),
                                 json={"query": query, "variables": variables or {}})
        stats.pages += 1
        payload = resp.json()
        if resp.status_code != 200 or payload.get("errors") or not payload.get("data"):
            raise ValueError(f"HTTP {resp.status_code} {str(payload.get('errors'))[:300]}")
    except (httpx.HTTPError, ValueError) as exc:
        stats.errors += 1
        logger.warning("%s: la API de Adobe falló: %r", store.key, exc)
        raise _Unreadable from exc
    return payload["data"]


async def _pages(store: Store, client: PoliteClient, stats: EnumerationStats,
                 filters: list) -> AsyncIterator[tuple[list, int]]:
    """(productos, total declarado) de cada página del listado."""
    page, last = 1, 1
    while page <= last:
        data = await _query(store, client, stats, QUERY, {
            "page": page, "pageSize": PAGE_SIZE, "filter": filters,
            "context": {"customerGroup": _ADOBE_GUEST},
        })
        try:
            search = data["productSearch"]
            items, total = search["items"], search["total_count"]
            last = search["page_info"]["total_pages"]
        except (KeyError, TypeError) as exc:
            stats.errors += 1
            raise _Unreadable from exc
        yield items, total
        page += 1


def _sku(item: dict) -> str:
    return str((item.get("productView") or {}).get("externalId") or "")


def _record(store: Store, item: dict, category: Optional[str]) -> Optional[ProductRecord]:
    parsed = _parse_adobe(store, [item])
    if not parsed or not _sku(item):
        return None
    p = parsed[0]
    return ProductRecord(
        store_key=store.key, store_sku=_sku(item), url=p.url, name=" ".join(p.name.split()),
        price=p.price, list_price=p.list_price, available=p.available, image=p.image,
        store_category=category,
    )


async def enumerate_adobe(
    store: Store, client: PoliteClient, stats: EnumerationStats, *, limit: int = 0
) -> AsyncIterator[ProductRecord]:
    listings: list[tuple[int, str, str, list[str]]] = []   # (tamaño, ruta, nombre, skus)
    categories: dict[str, str] = {}
    excluded: set[str] = set()
    seen: set[str] = set()
    unnamed: list[str] = []           # categorías que no se pudieron leer
    declared = 0
    complete = cut = False

    try:
        try:
            roots = (await _query(store, client, stats, CATEGORIES_QUERY)).get("categories") or []
        except _Unreadable:
            roots = []
            unnamed.append("la lista de categorías")
        for root in roots:
            path = root.get("urlPath") or ""
            slug = path[2:]
            if not path.startswith("c/") or "/" in slug or slug in SHOWCASES:
                continue
            skus: list[str] = []
            try:
                async for items, _ in _pages(store, client, stats,
                                             FILTER + [{"attribute": "categoryPath", "eq": path}]):
                    skus += [_sku(item) for item in items]
            except _Unreadable:
                unnamed.append(slug)
                continue
            if slug == NOT_PRODUCTS:
                excluded.update(skus)
            else:
                listings.append((len(skus), path, root["name"].strip(), skus))
        # La API cambia el orden de las categorías entre consultas. Gana la más
        # chica (la más específica), así un producto no cambia de categoría cada día.
        for _, _, name, skus in sorted(listings):
            for sku in skus:
                categories.setdefault(sku, name)

        async for items, declared in _pages(store, client, stats, FILTER):
            for item in items:
                rec = _record(store, item, categories.get(_sku(item)))
                if rec is None or rec.store_sku in seen or rec.store_sku in excluded:
                    continue
                seen.add(rec.store_sku)
                stats.records += 1
                yield rec
                if limit and stats.records >= limit:
                    return
        complete = True
    except _Unreadable:
        pass
    except StoreBlocked:
        stats.errors += 1
        cut = True
    finally:
        hit_limit = bool(limit) and stats.records >= limit
        expected = max(declared - len(excluded), 0)
        coverage = len(seen) / expected if expected else 0.0
        stats.partial = not hit_limit and (not complete or coverage < MIN_COVERAGE)
        note = (f"{'parcial' if stats.partial else 'completo'}: {stats.records:,} productos de "
                f"{expected:,} en stock declarados, cobertura {coverage:.1%}")
        if unnamed:
            note += f"; sin leer: {', '.join(unnamed[:8])}"
        if hit_limit:
            note += f" (límite {limit})"
        if cut:
            note += " (cortada por errores seguidos)"
        stats.coverage_note = note
