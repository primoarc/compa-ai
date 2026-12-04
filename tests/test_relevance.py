"""Casos reales que llegaron a encabezar una búsqueda en producción.

Se ejecuta sin dependencias:  python tests/test_relevance.py

Cada entrada marcada False es un falso positivo que de verdad apareció como
"precio más bajo" en el sitio. Ese puesto es el más visible de la página, así
que un accesorio o un homónimo ahí cuesta credibilidad.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gt_compare.relevance import is_relevant  # noqa: E402

CASES = [
    # --- juguetes y adornos vendidos como el aparato de verdad -------------
    ("laptop", "Winfun Laptop Unicornio Juniorr", False),
    ("laptop", "Laptop Kids Montessori juguete modelo W12B303", False),
    ("laptop", "Laptop Bilingüe Winfun Infantil", False),
    ("televisor", "Villa navideña televisor con luz y música", False),
    # pero si el usuario los pide, salen
    ("laptop juguete", "Laptop Kids Montessori juguete modelo W12B303", True),
    ("laptop infantil", "Laptop Bilingüe Winfun Infantil", True),

    # --- "portatil" es adjetivo, no sustantivo ----------------------------
    ("laptop", "Mesa portátil de computadora 67x34.5x27cm azul wengué", False),
    ("laptop", "Estación de energía portátil de 90 Wh con inversor", False),
    ('laptop', 'Harkn 39.62 cm / 15.6" Pulgadas Monitor Portátil FHD', False),
    ("laptop", "Stand Targus Portable laptop stand", False),
    ("monitor portatil", 'Harkn 15.6" Monitor Portátil FHD', True),
    ("laptop", "Memoria portátil RadioShack 64 GB 4401194", False),
    ("laptop", "Parlante Portátil RadioShack 120 W Bluetooth Negro 4001987", False),
    ("laptop", 'RCA 39.62 cm / 15.6" Pulgadas Portátil Intel N100 4 Gigabytes / 128 Gigabytes', True),
    ("laptop", 'Dell 39.6 cm / 15.6" Pulgadas Portátil AMD Ryzen 3 Inspirion / 8 Gigabytes', True),
    ("laptop", 'Acer 39.6 cm / 15.6" Pulgadas Computador Portátil Aspire Go AMD Ryzen 7', True),

    # --- homónimos por subcadena y accesorios "compatible con" -------------
    ("iphone", "Guitarra Eléctrica Epiphone Firebird EIFBVSNH1 Color Caoba Vintage", False),
    ("iphone", "Micrófono inalámbrico de solapa compatible Iphone y Android", False),
    ("iphone", "Iphone 17 Pro 12 GB + 256 GB Cosmic Orange", True),
    ("iphone", "Celular Liberado Iphone 15 128Gb Negro", True),
    ("iphone 15", "Apple iPhone 15, 128GB, Liberado (Negro)", True),
    ("samsung", "SamsungTV 55 pulgadas", True),
    ("licuadora", "Licuadora Ninja Profesional Plus con accesorios 4 velocidades", True),

    # --- "pantalla" es homónimo: tulipa, cámara, reloj, celular -----------
    ("televisor", "Lámpara Colgante 1 Luz Satín Níquel Pantalla Opal Blanco", False),
    ("televisor", "Cámara inteligente para interior con pantalla para videollamadas", False),
    ("televisor samsung", 'Celular Samsung Galaxy A07 Pantalla De 6.7"', False),
    # y sigue siendo sinónimo legítimo de televisor
    ("televisor 55", 'Pantalla Samsung 55" LED Crystal UHD 4K', True),
    ("pantalla 55", 'Pantalla Samsung 55" LED Crystal UHD 4K', True),
    # cuando el usuario pide ese otro aparato, aparece
    ("lampara colgante", "Lámpara Colgante Pantalla Opal Blanco", True),
    ("camara", "Cámara inteligente para interior con pantalla", True),
    ("celular samsung", 'Celular Samsung Galaxy A07 Pantalla De 6.7"', True),

    # --- tomas y conectores de pared no son el aparato --------------------
    ("televisor", "TOMA TV COAXIAL", False),
    ("toma coaxial", "TOMA TV COAXIAL", True),

    # --- muebles, soportes y accesorios de TV no son el televisor ---------
    # Caso real: "tv 65" mostraba este módulo (max, Q1,399) como el más barato.
    ("tv 65", 'Módulo de TV Aurum de hasta 65" Natural Beige Claro', False),
    ("televisor 65", 'Módulo de TV Aurum de hasta 65" Natural Beige Claro', False),
    ("tv 65", 'Mesa de TV Oslo 65" negra', False),
    ("tv 65", "Mueble de TV Nordic hasta 65 pulgadas", False),
    ("tv 65", 'Mueble para TV hasta 65" Roble', False),
    ("tv 65", 'Soporte de pared inclinable TV 65"', False),
    ("televisor 65", 'Soporte de pared para TV 65"', False),
    ("tv 65", "Rack TV 65 pulgadas negro", False),
    ("tv 65", 'Accesorios de montaje TV 65" universal', False),
    ("tv 65", "Control remoto universal para TV Samsung 65", False),
    # quien los busca expresamente, los encuentra
    ("módulo de tv", 'Módulo de TV Aurum de hasta 65" Natural Beige Claro', True),
    ("modulo tv 65", 'Módulo de TV Aurum de hasta 65" Natural Beige Claro', True),
    ("mesa tv", 'Mesa de TV Oslo 65" negra', True),
    ("mueble", "Mueble de TV Nordic hasta 65 pulgadas", True),
    ("mueble tv", "Mueble de TV Nordic hasta 65 pulgadas", True),
    ("soporte de tv", 'Soporte de pared inclinable TV 65"', True),
    ("soporte tv 65", 'Soporte de pared inclinable TV 65"', True),
    ("accesorios tv", 'Accesorios de montaje TV 65" universal', True),
    # y el televisor real sigue saliendo
    ("tv 65", 'Televisor Westinghouse 65" QLED 4K UHD TVW65QL', True),
    ("tv 65", "Pantalla Durabrand Led Smart 4k Google Tv DURA65GFU - 65 Pulgadas", True),

    # --- accesorios clásicos ----------------------------------------------
    ("licuadora", "Vaso para licuadora Oster", False),
    ("licuadora", "Empaque licuadora 4900-011 oster", False),
    ("mini split", "Control remoto para mini split", False),
    ("mochila", "Mochila para Laptop Durham", True),

    # --- electrodomésticos: homónimos y aparatos de otra categoría --------
    # "refri" (5 letras) calzaba dentro de "REFRIgerante para radiador", y el
    # anticongelante de carro salía como la refrigeradora más barata.
    ("refrigeradora", "Refrigerante para radiador 946 ml", False),
    ("refrigeradora", "Traba plástica para puerta refrigeradora Joy", False),
    ("refrigeradora", "Refrigeradora Whirlpool 14 pies No Frost", True),
    ("refrigeradora", "Refrigeradora French Door de 2 puertas Samsung 22 pies", True),
    ("refri", "Refrigeradora Mabe 11 pies", True),
    # una hidrolavadora lleva la palabra "lavadora" y no lava ropa
    ("lavadora", "Yato Hidro lavadora 1400W", False),
    ("lavadora", "Lavadora de presión bare tool 550psi 20v", False),
    ("lavadora", "Lavadora de Tapicería Aksi Home 450w", False),
    ("lavadora", "Sylvanian Families Set de Lavadora y Aspiradora", False),
    ("lavadora", "Lavadora LG Superior Digital 25 kg WT25EWTX6", True),
    ("lavadora", "Lavadora Mabe Superior Análogo 19 kg LMA79113VBAB0", True),
    ("hidrolavadora", "Yato Hidro lavadora 1400W", True),
    ("lavadora de presion", "Lavadora de presión bare tool 550psi 20v", True),
    # la regla "para X" admite palabras en medio sin comerse productos reales
    ("licuadora", "Licuadora para batidos Hamilton Beach 1.4L blanca", True),

    # --- "tablet" contra la farmacia --------------------------------------
    # "tablet" es subcadena de "tabletas": la farmacia entera de Walmart
    # competía con las Galaxy Tab.
    ("tablet", "Nexium Astra Zeneca 14 Tabletas - 20 mg", False),
    ("tablet", "Belarina 28 Tabletas.", False),
    ("tablet", "Multivitamínico Centrum Caja 45 Tabletas", False),
    ("tablet", "Antipulgas para perro Simparica trio 3mg (3 tabletas)", False),
    ("tablet", "Eutirox 200 Mcg Tabletas Una Caja", False),
    # y las tablets de verdad, que traen alguna seña técnica
    ("tablet", 'Tablet Redmi Pad 2 9.7" WiFi 4GB RAM 128GB', True),
    ("tablet", "Tablet RCA 7 3G modelo RC7T3G21 con 2GB RAM y 16GB", True),
    ("tablet", 'Apple iPad Air 11" Chip M3 Wi-Fi 128GB', True),
    ("tablet", "Tableta Onn Silver Oscuro - 8.7 Pulgadas", True),
    ("tableta", 'Tablet Lenovo 10.1" 4gb 64gb ips wifi', True),
    ("ipad", 'Apple iPad Air 11" Chip M3 Wi-Fi 128GB', True),
    ("mousepad", "Mouse pad Maxell Gaming RGB", True),

    # --- productos reales que deben seguir apareciendo --------------------
    ("laptop", "Laptop Lenovo IdeaPad Slim 3 15AMN8 AMD Ryzen 3 7320U 8GB", True),
    ("laptop", 'Dell 33.8 cm / 13.3" Pulgadas Computadora Portátil Intel Core i3', True),
    ("laptop", 'Laptop HP 15.6" Core i5 16GB teclado retroiluminado pantalla FHD', True),
    ("televisor", 'Televisor Compaq HD LED Modelo QWS32PHD - 32"', True),
    ("televisor 55", 'Televisor Smart de 55" LED Ultra HD 4K con HDR', True),
    ("televisor samsung", 'Televisor Samsung 32" LED HD UN32H5000FPXPA', True),
    ("mini split", "Aire Acondicionado Mini Split Inverter MSAFB-12CR 12,000 BTU", True),
    ("licuadora", "Licuadora Black and Decker plástica de 2 velocidades", True),
    ("audifonos bluetooth", "Audífonos Bluetooth In Ear Sony WF-C510", True),
    # --- intención de precio: "barata" no se exige en el nombre ---
    ("tele 55 barata", 'Televisor Samsung 55" 4K UHD', True),
    ("tele 55 barata", 'Televisor Samsung 65" 4K UHD', False),
    ("laptop mas barata", "Laptop HP 15 Intel Core i5 8GB", True),
    ("ofertas", "Televisor Samsung 55", False),
    ("barato", "Licuadora Oster", False),
]

failures = []
for query, name, want in CASES:
    got = is_relevant(query, name)
    if got != want:
        failures.append(
            f"q={query!r}\n    name={name!r}\n    esperado={want} obtenido={got}"
        )

if failures:
    print(f"\n{len(failures)} FALLA(S) de {len(CASES)}:\n")
    for f in failures:
        print("  " + f + "\n")
    sys.exit(1)
print(f"relevancia: {len(CASES)}/{len(CASES)} casos OK")
