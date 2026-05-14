"""logic/informes.py — informes y reportes del sistema, contiene todos los reportes disponibles:
 - stock actual (con colores por nivel)
 - kilos totales por fruta
 - dinero pagado por proveedor
 - dinero facturado por comprador
 - historial general (compras + ventas ordenadas por fecha)
 - rentabilidad por fruta (ganancia y margen porcentual)"""

from datetime import datetime
from database import db
from utils import Color, formatear_numero
from logic.stock import calcular_stock, precio_promedio_compra


def menu_informes():
    #Submenu que agrupa todos los reportes del sistema
    while True:
        print("\n--- INFORMES ---")
        print("1. Stock actual")
        print("2. Kilos por fruta")
        print("3. Totales por proveedor")
        print("4. Totales por comprador")
        print("5. Historial general")
        print("6. Rentabilidad por fruta")
        print("7. Volver")

        op = input("Seleccione: ").strip()

        if op == "1":
            ver_stock()
        elif op == "2":
            total_kilos_por_fruta()
        elif op == "3":
            total_dinero_proveedor()
        elif op == "4":
            total_dinero_comprador()
        elif op == "5":
            historial_general()
        elif op == "6":
            informe_rentabilidad()
        elif op == "7":
            break


def ver_stock():
    """muestra el stock de todas las frutas con colores segun nivel:
    - verde  : stock OK (>= 100 kg)
    - amarillo: stock bajo (< 100 kg)
    - rojo   : stock negativo (se vendio mas de lo que entro)"""
    print("\n" + "="*40)
    print("         STOCK ACTUAL")
    print("="*40)

    frutas = list(set(
        db.recepciones.distinct("producto") +
        db.ventas.distinct("producto")
    ))

    if not frutas:
        print("No hay datos registrados.")
        return

    for fruta in sorted(frutas):
        stock = calcular_stock(fruta)
        if stock < 0:
            print(Color.ROJO     + f"  {fruta}: STOCK NEGATIVO ({formatear_numero(stock)} kg)" + Color.RESET)
        elif stock < 100:
            print(Color.AMARILLO + f"  {fruta}: STOCK BAJO ({formatear_numero(stock)} kg)"     + Color.RESET)
        else:
            print(Color.VERDE    + f"  {fruta}: {formatear_numero(stock)} kg"                   + Color.RESET)


def total_kilos_por_fruta():
    #Agrupa todas las recepciones por fruta y muestra los kg totales comprados
    print("\n--- TOTAL DE KILOS POR FRUTA ---")
    for r in db.recepciones.aggregate([
        {"$group": {"_id": "$producto", "total": {"$sum": "$cantidad"}}}
    ]):
        print(f"  {r['_id']}: {formatear_numero(r['total'])} kg")


def total_dinero_proveedor():
    #agrupa las recepciones por proveedor y muestra cuanto se le pago a cada uno
    print("\n--- TOTAL PAGADO POR PROVEEDOR ---")
    for r in db.recepciones.aggregate([
        {"$group": {"_id": "$proveedor", "total": {"$sum": "$total"}}}
    ]):
        print(f"  {r['_id']}: ${formatear_numero(r['total'])}")


def total_dinero_comprador():
    #agrupa las ventas por comprador y muestra cuanto facturo cada uno
    print("\n--- TOTAL FACTURADO POR COMPRADOR ---")
    for r in db.ventas.aggregate([
        {"$group": {"_id": "$comprador", "total": {"$sum": "$total"}}}
    ]):
        print(f"  {r['_id']}: ${formatear_numero(r['total'])}")


def informe_rentabilidad():
    """informe completo de rentabilidad por fruta. por cada fruta calcula:
    - total comprado (monto y kg)
    - total vendido (monto y kg)
    - ganancia bruta = venta - costo proporcional de lo vendido
    - margen porcentual = ganancia / venta * 100
    el costo es proporcional: si compraste 1000 kg y vendiste 400, solo se cuenta el costo de esos 400 kg, no el total comprado."""
    ancho = 82
    print("\n" + "=" * ancho)
    print("  INFORME DE RENTABILIDAD POR FRUTA".center(ancho))
    print("=" * ancho)

    frutas = sorted(set(
        db.recepciones.distinct("producto") +
        db.ventas.distinct("producto")
    ))

    if not frutas:
        print("  Sin datos.")
        return

    print(f"  {'Fruta':<14} {'Comprado':>10} {'Kg comp':>8} "
          f"{'Vendido':>10} {'Kg vend':>8} {'Ganancia':>12} {'Margen':>8}")
    print("  " + "-" * (ancho - 2))

    total_comprado = 0
    total_vendido  = 0

    for fruta in frutas:
        # totales de compra para esta fruta
        rc = next(db.recepciones.aggregate([
            {"$match": {"producto": fruta}},
            {"$group": {"_id": None, "monto": {"$sum": "$total"}, "kg": {"$sum": "$cantidad"}}}
        ]), None)
        monto_compra = rc["monto"] if rc else 0
        kg_compra    = rc["kg"]    if rc else 0

        # totales de venta para esta fruta
        rv = next(db.ventas.aggregate([
            {"$match": {"producto": fruta}},
            {"$group": {"_id": None, "monto": {"$sum": "$total"}, "kg": {"$sum": "$cantidad"}}}
        ]), None)
        monto_venta = rv["monto"] if rv else 0
        kg_venta    = rv["kg"]    if rv else 0

        # costo proporcional: precio promedio por kg * kg vendidos
        costo_vendido = (monto_compra / kg_compra * kg_venta) if kg_compra > 0 else 0
        ganancia = monto_venta - costo_vendido
        margen   = (ganancia / monto_venta * 100) if monto_venta > 0 else 0

        total_comprado += monto_compra
        total_vendido  += monto_venta

        # verde si hay ganancia, rojo si hay perdida
        color = Color.VERDE if ganancia >= 0 else Color.ROJO
        print(color +
              f"  {fruta:<14} ${formatear_numero(monto_compra):>9} {formatear_numero(kg_compra):>8} "
              f"${formatear_numero(monto_venta):>9} {formatear_numero(kg_venta):>8} "
              f"${formatear_numero(ganancia):>11} {margen:>7.1f}%" + Color.RESET)

    # fila de totales generales al final
    ganancia_total = total_vendido - total_comprado
    margen_total   = (ganancia_total / total_vendido * 100) if total_vendido > 0 else 0
    print("  " + "-" * (ancho - 2))
    color_t = Color.VERDE if ganancia_total >= 0 else Color.ROJO
    print(f"  {'TOTAL':<14} ${formatear_numero(total_comprado):>9} {'':>8} "
          f"${formatear_numero(total_vendido):>9} {'':>8} " +
          color_t + f"${formatear_numero(ganancia_total):>11} {margen_total:>7.1f}%" + Color.RESET)
    print("=" * ancho)


def historial_general():
    """muestra el historial completo ordenado por fecha. estructura:
    1. resumen arriba (totales compras, ventas y diferencia)
    2. tabla de compras en verde (de más reciente a más antigua)
    3. tabla de ventas en azul con margen de ganancia por operacion"""
    ancho = 80
    encabezado = (f"  {'Fecha':<12} {'Quién':<16} {'Fruta':<12} "
                  f"{'Kg':>8} {'$/kg':>8} {'Total':>12}")
    linea = "  " + "-" * (ancho - 2)

    # recopila todas las compras
    compras = []
    for r in db.recepciones.find():
        fecha = r.get("fecha")
        if not isinstance(fecha, datetime):
            fecha = datetime.min  # fecha minima para registros sin fecha
        compras.append({
            "fecha":     fecha,
            "quien":     r.get("proveedor", "?"),
            "producto":  r.get("producto", "?"),
            "cantidad":  r.get("cantidad", 0),
            "precio_kg": r.get("precio_kg", 0),
            "total":     r.get("total", 0),
        })

    # recopila todas las ventas
    ventas = []
    for v in db.ventas.find():
        fecha = v.get("fecha")
        if not isinstance(fecha, datetime):
            fecha = datetime.min
        ventas.append({
            "fecha":     fecha,
            "quien":     v.get("comprador", "?"),
            "producto":  v.get("producto", "?"),
            "cantidad":  v.get("cantidad", 0),
            "precio_kg": v.get("precio_kg", 0),
            "total":     v.get("total", 0),
        })

    # ordena cada lista de mas reciente a mas antigua
    compras.sort(key=lambda x: x["fecha"], reverse=True)
    ventas.sort(key=lambda x: x["fecha"], reverse=True)

    total_compras = sum(c["total"] for c in compras)
    total_ventas  = sum(v["total"] for v in ventas)
    diferencia    = total_ventas - total_compras

    # resumen arriba
    print("\n" + "=" * ancho)
    print("  HISTORIAL GENERAL".center(ancho))
    print("=" * ancho)
    print(f"  {Color.VERDE}Total compras : ${formatear_numero(total_compras)}{Color.RESET}")
    print(f"  {Color.AZUL}Total ventas  : ${formatear_numero(total_ventas)}{Color.RESET}")
    color_dif = Color.VERDE if diferencia >= 0 else Color.ROJO
    print(f"  {color_dif}Diferencia    : ${formatear_numero(diferencia)}{Color.RESET}")

    # tabla de compras 
    print("\n" + "=" * ancho)
    print("  COMPRAS".center(ancho))
    print("=" * ancho)
    if not compras:
        print("  Sin compras registradas.")
    else:
        print(encabezado)
        print(linea)
        for c in compras:
            fecha_str = (c["fecha"].strftime("%d/%m/%Y") if c["fecha"] != datetime.min else "Sin fecha")
            print(Color.VERDE +
                  f"  {fecha_str:<12} {c['quien']:<16} {c['producto']:<12} "
                  f"{formatear_numero(c['cantidad']):>8} {formatear_numero(c['precio_kg']):>8} "
                  f"${formatear_numero(c['total']):>11}" + Color.RESET)

    # tabla de ventas con margen
    print("\n" + "=" * ancho)
    print("  VENTAS".center(ancho))
    print("=" * ancho)
    if not ventas:
        print("  Sin ventas registradas.")
    else:
        print(encabezado)
        print(linea)
        for v in ventas:
            fecha_str = (v["fecha"].strftime("%d/%m/%Y") if v["fecha"] != datetime.min else "Sin fecha")

            # calcula el margen de esta venta usando el precio promedio de compra
            prom = precio_promedio_compra(v["producto"])
            if prom > 0 and v["cantidad"] > 0:
                costo      = prom * v["cantidad"]
                ganancia   = v["total"] - costo
                margen     = (ganancia / v["total"] * 100) if v["total"] > 0 else 0
                color_m    = Color.VERDE if ganancia >= 0 else Color.ROJO
                margen_str = color_m + f"  margen {margen:+.1f}%" + Color.RESET
            else:
                margen_str = ""  # sin dato de compra, no se puede calcular margen

            print(Color.AZUL +
                  f"  {fecha_str:<12} {v['quien']:<16} {v['producto']:<12} "
                  f"{formatear_numero(v['cantidad']):>8} {formatear_numero(v['precio_kg']):>8} "
                  f"${formatear_numero(v['total']):>11}" + Color.RESET + margen_str)

    print("\n" + "=" * ancho)
