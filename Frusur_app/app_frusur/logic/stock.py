"""logic/stock.py — calculos de stock y precios ademas contiene todas las funciones matematicas del inventario:
cuanto hay en stock, cuanto costo en promedio, que frutas tienen stock.
estas funciones son usadas tanto por los menus de terminal como por la interfaz grafica."""

from database import db


def calcular_stock(fruta):
    """calcula el stock actual de una fruta.
    stock = total kg recibidos (recepciones) - total kg vendidos (ventas).
    retorna 0 si no hay ningun registro."""
    entradas = db.recepciones.aggregate([
        {"$match": {"producto": fruta}},
        {"$group": {"_id": None, "total": {"$sum": "$cantidad"}}}
    ])
    total_entrada = next((e["total"] for e in entradas), 0)

    salidas = db.ventas.aggregate([
        {"$match": {"producto": fruta}},
        {"$group": {"_id": None, "total": {"$sum": "$cantidad"}}}
    ])
    total_salida = next((s["total"] for s in salidas), 0)

    return total_entrada - total_salida


def precio_promedio_compra(fruta):
    """calcula el precio promedio ponderado de compra de una fruta.
    promedio ponderado = total pagado / total kg comprados.
    es mas preciso que un promedio simple cuando hay compras de distintas cantidades a distintos precios. retorna 0 si no hay datos."""
    res = next(db.recepciones.aggregate([
        {"$match": {"producto": fruta}},
        {"$group": {"_id": None,
                    "total_kg":   {"$sum": "$cantidad"},
                    "total_pago": {"$sum": "$total"}}}
    ]), None)
    if res and res["total_kg"] > 0:
        return res["total_pago"] / res["total_kg"]
    return 0


def frutas_en_stock():
    """retorna una lista de tuplas (fruta, stock) solo para frutas con stock > 0.
    se usa al registrar una venta para mostrar solo las opciones disponibles."""
    todas = list(set(
        db.recepciones.distinct("producto") +
        db.ventas.distinct("producto")
    ))
    resultado = []
    for f in sorted(todas):
        s = calcular_stock(f)
        if s > 0:
            resultado.append((f, s))
    return resultado
