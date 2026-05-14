""" logic/ventas.py — Gestión de ventas (salidas de mercadería)
registra ventas de frutas del inventario.
antes de confirmar la venta:
 - muestra el stock disponible por fruta
 - muestra el precio promedio de compra de cada fruta
 - calcula y muestra el margen de ganancia estimado
 - valida que la cantidad no supere el stock disponible"""

from datetime import datetime
from database import db
from utils import (Color, formatear_numero, input_entero, input_float, input_fecha, seleccionar_de_lista)
from logic.stock import calcular_stock, precio_promedio_compra, frutas_en_stock


def menu_ventas():
    #menu principal de ventas. opciones: registrar nueva venta, ver historial
    while True:
        print("\n--- VENTAS ---")
        print("1. Registrar venta")
        print("2. Ver ventas")
        print("3. Volver")

        op = input("Seleccione: ").strip()

        if op == "1":
            _registrar_venta()
        elif op == "2":
            _ver_ventas()
        elif op == "3":
            break


def _registrar_venta():
    #registra una nueva venta.
    #flujo: elegir comprador - ver frutas en stock - elegir fruta - ingresar kg - ver margen estimado - ingresar precio y fecha

    # verifica que existan compradores antes de continuar
    compradores = list(db.compradores.find())
    if not compradores:
        print(Color.ROJO + "No hay compradores registrados." + Color.RESET)
        return

    print("\nCompradores disponibles:")
    comprador = seleccionar_de_lista(compradores)
    if not comprador:
        return

    # solo muestra frutas que tienen stock disponible (> 0 kg)
    stock_disponible = frutas_en_stock()
    if not stock_disponible:
        print(Color.ROJO + "❌ No hay frutas con stock disponible." + Color.RESET)
        return

    # muestra cada fruta con su stock y precio promedio de compra
    print(f"\n  Frutas en stock:")
    for i, (fruta, stock) in enumerate(stock_disponible, 1):
        prom       = precio_promedio_compra(fruta)
        precio_str = f"  prom. compra ${formatear_numero(prom)}/kg" if prom > 0 else ""
        color      = Color.AMARILLO if stock < 100 else Color.VERDE
        print(f"    {i}. {fruta:<15} {color}{formatear_numero(stock)} kg{Color.RESET}{precio_str}")

    # seleccion de fruta con validación de indice
    while True:
        idx = input_entero("  Seleccione la fruta a vender: ") - 1
        if 0 <= idx < len(stock_disponible):
            producto, stock = stock_disponible[idx]
            break
        print(Color.ROJO + f"⚠ Ingrese un número entre 1 y {len(stock_disponible)}." + Color.RESET)

    cantidad = input_entero("Kg a vender: ")
    if cantidad > stock:
        print(Color.ROJO + f"❌ Stock insuficiente. Disponible: {formatear_numero(stock)} kg." + Color.RESET)
        return

    precio = input_float("Precio/kg: $")

    # muestra el margen estimado antes de confirmar la venta
    prom = precio_promedio_compra(producto)
    if prom > 0:
        ganancia_est = (precio - prom) * cantidad
        margen_est   = ((precio - prom) / precio * 100) if precio > 0 else 0
        color_m      = Color.VERDE if ganancia_est >= 0 else Color.ROJO
        print(color_m + f"  → Margen estimado: {margen_est:+.1f}%  |  "
              f"Ganancia: ${formatear_numero(ganancia_est)}" + Color.RESET)

    fecha = input_fecha("Fecha")

    db.ventas.insert_one({
        "comprador": comprador["nombre"],
        "producto":  producto,
        "cantidad":  cantidad,
        "precio_kg": precio,
        "total":     cantidad * precio,
        "fecha":     fecha
    })
    print(Color.VERDE + f"✔ Venta realizada. Total: ${formatear_numero(cantidad * precio)}" + Color.RESET)


def _ver_ventas():
    #muestra todas las ventas registradas ordenadas de mas reciente a mas antigua
    ventas = list(db.ventas.find().sort("fecha", -1))
    if not ventas:
        print("No hay ventas registradas.")
        return
    for v in ventas:
        fecha_str = (v["fecha"].strftime("%d/%m/%Y")
                     if isinstance(v.get("fecha"), datetime)
                     else str(v.get("fecha")))
        print(f"  {fecha_str} | {v.get('comprador','?')} | {v.get('producto','?')} | "
              f"{formatear_numero(v.get('cantidad',0))} kg | ${formatear_numero(v.get('total',0))}")
