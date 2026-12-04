"""URL pública del sitio, configurable con la variable de entorno SITE_URL."""

from __future__ import annotations

import os

DEFAULT_SITE_URL = "https://gt-compare.vercel.app"


def site_url() -> str:
    """SITE_URL sin barra final. Si falta o no es http(s), usa el valor por defecto."""
    raw = (os.getenv("SITE_URL") or "").strip().rstrip("/")
    if raw.startswith(("https://", "http://")) and len(raw.split("://", 1)[1]) > 0:
        return raw
    return DEFAULT_SITE_URL
