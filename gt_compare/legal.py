"""/privacidad y /terminos: texto en borrador, a revisar por el dueño o un abogado."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from .pages import PAGE_CACHE, layout
from .site import site_url

router = APIRouter()

UPDATED = "3 de diciembre de 2026"
# Quitar el aviso cuando el dueño o un abogado aprueben el texto.
DRAFT = ('<p class="note"><b>Borrador.</b> Este texto está pendiente de revisión por el dueño del sitio o '
         'un abogado. No es asesoría legal.</p>')

PRIVACY = f"""<h1>Política de privacidad</h1>
<p class="muted">Última actualización: {UPDATED}</p>
{DRAFT}
<h2>Quién es responsable</h2>
<p>Compa AI es un comparador de precios de tiendas de Guatemala. Para cualquier duda sobre tus datos escribinos a
<b>[correo de contacto del dueño]</b>.</p>

<h2>Qué datos guardamos</h2>
<h3>Alertas de precio por WhatsApp</h3>
<p>Si pedís una alerta en la ficha de un producto, guardamos tu número de WhatsApp (en formato +502), el producto, el
precio que indicaste, el texto de permiso que aceptaste y la fecha. Solo lo usamos para avisarte de ese producto. Hoy
el formulario de alertas está desactivado y no enviamos mensajes; esta sección aplica cuando se active.</p>
<p>Para darte de baja o pedir que borremos tu número, escribinos al correo de arriba.</p>

<h3>Registros del servidor (Vercel)</h3>
<p>El sitio está alojado en Vercel. Como cualquier servidor web, Vercel registra datos técnicos de cada visita: la
dirección IP, el navegador, la página pedida y la hora. Los usamos para que el sitio funcione y para detectar abusos.
Vercel los trata según su propia política de privacidad.</p>

<h3>Búsquedas</h3>
<p>Guardamos el texto de las búsquedas, la tienda elegida (si hay), cuántas tiendas tenían precio y la hora, sin tu IP ni
tu número. Sirven para saber qué productos se buscan. Para mostrarte precios, el texto de tu búsqueda se envía a las
tiendas que consultamos en vivo y, cuando está activo, a un proveedor de inteligencia artificial (OpenAI) para
interpretarla.</p>

<h3>Estadísticas de visitas</h3>
<p>El sitio incluye Vercel Web Analytics, que (cuando está activada) cuenta páginas vistas sin cookies de seguimiento y
sin identificarte. No mostramos publicidad.</p>

<h2>Cookies</h2>
<p>No usamos cookies para quienes visitan el sitio. Solo el panel de administración usa una cookie de sesión.</p>

<h2>Enlaces a tiendas</h2>
<p>Al abrir una tienda desde Compa AI salís de nuestro sitio. Agregamos <i>utm_source=compa-ai</i> al enlace para que la
tienda sepa que llegaste desde acá. Lo que la tienda haga con tus datos se rige por su propia política.</p>

<h2>Con quién compartimos datos</h2>
<p>No vendemos tus datos. Tu número de WhatsApp no se comparte con las tiendas. Usamos proveedores para operar el sitio
(alojamiento, base de datos y, cuando corresponda, el envío de mensajes), que solo reciben lo necesario para eso.</p>

<h2>Cambios</h2>
<p>Si cambiamos esta política, actualizaremos la fecha de arriba.</p>
<p><a href="/terminos">Términos de uso</a></p>"""

TERMS = f"""<h1>Términos de uso</h1>
<p class="muted">Última actualización: {UPDATED}</p>
{DRAFT}
<h2>Qué es Compa AI</h2>
<p>Compa AI compara precios públicos de tiendas de Guatemala. No vendemos productos: al elegir una oferta te mandamos a
la tienda, donde hacés la compra con ella.</p>

<h2>Los precios vienen de las tiendas y pueden variar</h2>
<p>Los precios, la disponibilidad y las promociones los publica cada tienda. Los leemos una vez al día o los consultamos
al buscar, así que pueden haber cambiado cuando abrís la tienda: el precio que vale es el que ella te muestra. En
PriceSmart, el precio y la disponibilidad pueden variar por club. Nos esforzamos por que los datos sean correctos, pero
puede haber errores (productos mal emparejados, precios mal publicados por la tienda) y no los garantizamos.</p>

<h2>Ofertas e historial</h2>
<p>Las etiquetas como «oferta» o «más barato que en…» se calculan con el historial de precios que hemos observado y
pueden equivocarse. Son una guía, no una recomendación de compra.</p>

<h2>Alertas</h2>
<p>Una alerta es un aviso de cortesía cuando el precio observado llega al que pediste. No garantizamos que llegue a
tiempo ni que el precio siga vigente al abrir la tienda.</p>

<h2>Uso del sitio</h2>
<p>Podés usar el sitio para tu consulta personal. No podés usarlo para saturarlo con consultas automáticas ni para copiar
sus datos de forma masiva.</p>

<h2>Marcas y contenido de terceros</h2>
<p>Los nombres, imágenes y marcas de productos y tiendas son de sus dueños. Compa AI no tiene relación comercial con las
tiendas, salvo que se indique lo contrario.</p>

<h2>Responsabilidad</h2>
<p>Compa AI se ofrece tal cual. No respondemos por compras hechas en las tiendas ni por decisiones tomadas con la
información del sitio, en la medida que la ley lo permita.</p>

<h2>Cambios y contacto</h2>
<p>Podemos actualizar estos términos; la fecha de arriba dice cuándo. Contacto: <b>[correo de contacto del dueño]</b>.</p>
<p><a href="/privacidad">Política de privacidad</a></p>"""


def _page(title: str, description: str, body: str, path: str) -> HTMLResponse:
    html = layout(title, body, description=description, canonical=f"{site_url()}{path}")
    return HTMLResponse(html, headers={"Cache-Control": PAGE_CACHE})


@router.get("/privacidad", response_class=HTMLResponse)
async def privacidad() -> HTMLResponse:
    return _page("Política de privacidad · Compa AI",
                 "Qué datos guarda Compa AI y para qué se usan.", PRIVACY, "/privacidad")


@router.get("/terminos", response_class=HTMLResponse)
async def terminos() -> HTMLResponse:
    return _page("Términos de uso · Compa AI",
                 "Condiciones de uso de Compa AI y alcance de los precios publicados.", TERMS, "/terminos")
