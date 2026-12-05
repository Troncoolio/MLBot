"""Prueba qué puede consultar tu app en la API de Mercado Libre.

    python probar_api.py           -> prueba con el token de la app
    python probar_api.py --login   -> inicia sesión con tu cuenta y prueba con token de usuario

No envía nada a Telegram. Copia el resultado completo y compártelo.
"""
import json
import sys

import api_ml

CATEGORIAS_BUSCADAS = ["celular", "electrónica", "computación", "electrodomésticos", "consolas"]


def corto(obj, n=400):
    return json.dumps(obj, ensure_ascii=False)[:n]


def prueba(nombre, ruta, **params):
    try:
        status, datos = api_ml.get(ruta, **params)
    except Exception as e:
        print(f"[ERROR] {nombre}: {e}")
        return None
    marca = "OK " if status == 200 else "NO "
    print(f"[{marca}] {status} {nombre}: {ruta}")
    if status != 200:
        print(f"        {corto(datos, 200)}")
        return None
    return datos


def main():
    if "--login" in sys.argv:
        print("1. Abre esta dirección, inicia sesión y autoriza la app:\n")
        print("   " + api_ml.url_login() + "\n")
        print("2. Te mandará a otra página. Copia de la barra de direcciones")
        print("   lo que va después de 'code=' (empieza con TG-) y pégalo aquí.")
        api_ml.login_con_codigo(input("\n   Código: "))
        print("\n✅ Sesión iniciada (token de usuario guardado).\n")

    print("=== Token ===")
    try:
        api_ml.access_token()
        tokens = api_ml._cargar() or {}
        tipo = "usuario" if tokens.get("user_id") and tokens.get("refresh_token") else "app"
        print(f"[OK ] token de {tipo} (user_id={tokens.get('user_id')})")
    except Exception as e:
        print(f"[ERROR] no se pudo obtener token: {e}")
        return

    print("\n=== Endpoints ===")
    cats = prueba("categorías de México", "/sites/MLM/categories") or []
    elegidas = [c for c in cats if any(b in c["name"].lower() for b in CATEGORIAS_BUSCADAS)]
    print("        " + ", ".join(f"{c['name']} ({c['id']})" for c in elegidas))

    prueba("búsqueda pública", "/sites/MLM/search", q="iphone", limit=3)

    ids_item, ids_producto = [], []
    for c in elegidas[:3]:
        datos = prueba(f"más vendidos de {c['name']}", f"/highlights/MLM/category/{c['id']}")
        if datos:
            contenido = datos.get("content", [])
            print(f"        {len(contenido)} resultados, ej.: {corto(contenido[:3], 300)}")
            ids_item += [x["id"] for x in contenido if x.get("type") == "ITEM"]
            ids_producto += [x["id"] for x in contenido if x.get("type") == "PRODUCT"]

    if ids_producto:
        p = prueba("detalle de producto", f"/products/{ids_producto[0]}")
        if p:
            print(f"        nombre: {p.get('name')}")
            print(f"        buy_box_winner: {corto(p.get('buy_box_winner'), 400)}")
            print(f"        campos: {sorted(p.keys())}")
        prueba("items de producto", f"/products/{ids_producto[0]}/items")

    item_id = ids_item[0] if ids_item else None
    if not item_id and ids_producto:
        st, datos = api_ml.get(f"/products/{ids_producto[0]}/items")
        if st == 200 and datos.get("results"):
            item_id = datos["results"][0].get("item_id")
    if item_id:
        i = prueba("detalle de item", "/items", ids=item_id)
        if i:
            body = i[0].get("body", {})
            print(f"        code={i[0].get('code')} title={body.get('title')!r}")
            print(f"        price={body.get('price')} original_price={body.get('original_price')}")
            print(f"        permalink={body.get('permalink')}")
        prueba("precios de item", f"/items/{item_id}/prices")
        prueba("precio de venta", f"/items/{item_id}/sale_price", context="channel_marketplace")

    print("\nListo. Copia todo lo de arriba y compártelo.")


if __name__ == "__main__":
    main()
