"""logic/recepciones.py — Gestion de recepciones (entradas de mercaderia)
registra la entrada de frutas al inventario. al elegir un proveedor, muestra automaticamente sus frutas disponibles
para que el usuario no tenga que escribirlas a mano."""

from datetime import datetime
from database import db
from utils import (Color, formatear_numero, input_entero, input_float, input_fecha, seleccionar_de_lista, seleccionar_fruta_de_lista)


def menu_recepciones():
    """menu principal de recepciones.
    opciones: registrar nueva recepcion, ver historial."""
    while True:
        print("\n--- RECEPCIONES ---")
        print("1. Registrar recepción")
        print("2. Ver recepciones")
        print("3. Volver")

        op = input("Seleccione: ").strip()

        if op == "1":
            _registrar_recepcion()
        elif op == "2":
            _ver_recepciones()
        elif op == "3":
            break


def _registrar_recepcion():
    """registra una nueva entrada de mercaderia.
    flujo: elegir proveedor - elegir fruta de su lista - ingresar kg, precio y fecha."""
    proveedores = list(db.proveedores.find())
    if not proveedores:
        # si no hay proveedores, no se puede registrar una recepción
        print(Color.ROJO + "No hay proveedores registrados." + Color.RESET)
        return

    print("\nProveedores disponibles:")
    proveedor = seleccionar_de_lista(proveedores)
    if not proveedor:
        return

    #obtiene la lista de frutas del proveedor (compatible con datos viejos que usaban el campo "fruta" en singular)
    frutas_proveedor = proveedor.get("frutas", [proveedor.get("fruta")])
    frutas_proveedor = [f for f in frutas_proveedor if f]  # Elimina valores None

    if not frutas_proveedor:
        print(Color.AMARILLO + "⚠ Este proveedor no tiene frutas registradas." + Color.RESET)
        return

    # muestra las frutas del proveedor para elegir directamente
    producto = seleccionar_fruta_de_lista(
        frutas_proveedor,
        titulo=f"Frutas que ofrece {Color.AZUL}{proveedor['nombre']}{Color.RESET}:"
    )

    cantidad = input_entero("Kg: ")
    precio   = input_float("Precio/kg: $")
    fecha    = input_fecha("Fecha")

    db.recepciones.insert_one({
        "proveedor": proveedor["nombre"],
        "producto":  producto,
        "cantidad":  cantidad,
        "precio_kg": precio,
        "total":     cantidad * precio,  # total pagado en esta recepción
        "fecha":     fecha
    })
    print(Color.VERDE + "✔ Recepción registrada." + Color.RESET)


def _ver_recepciones():
    """muestra todas las recepciones en formato tabla, ordenadas de mas reciente a mas antigua.
    Usa .get() en cada campo para no crashear si algun documento antiguo le falta un campo."""
    print("\n" + "="*75)
    print(f"  {'Proveedor':<15} {'Fruta':<15} {'Kg':>10} {'Precio/kg':>10} {'Fecha':<12}")
    print("="*75)

    registros = list(db.recepciones.find().sort("fecha", -1))
    if not registros:
        print("  Sin registros.")
        return

    for r in registros:
        fecha_str = (r["fecha"].strftime("%d/%m/%Y")
                     if isinstance(r.get("fecha"), datetime)
                     else str(r.get("fecha", "Sin fecha")))
        print(f"  {r.get('proveedor','?'):<15} {r.get('producto','?'):<15} "
              f"{formatear_numero(r.get('cantidad', 0)):>10} "
              f"{formatear_numero(r.get('precio_kg', 0)):>10} "
              f"{fecha_str:<12}")
