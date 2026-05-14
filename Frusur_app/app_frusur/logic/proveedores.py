"""logic/proveedores.py — Gestión de proveedores
CRUD completo de proveedores. un proveedor puede tener multiples frutas en una lista.
si se agrega un nombre ya existente, se añade la fruta a su lista en vez de crear un proveedor duplicado."""

from database import db
from utils import Color, seleccionar_de_lista, input_entero, confirmar


def menu_proveedores(): 
    while True:
        print("\n--- PROVEEDORES ---")
        print("1. Agregar / Agregar fruta a existente")
        print("2. Ver")
        print("3. Eliminar fruta de proveedor")
        print("4. Eliminar proveedor")
        print("5. Volver")

        op = input("Seleccione: ").strip()

        if op == "1":
            _agregar_proveedor()
        elif op == "2":
            _ver_proveedores()
        elif op == "3":
            _eliminar_fruta()
        elif op == "4":
            _eliminar_proveedor()
        elif op == "5":
            break


def _agregar_proveedor():
    """Si el proveedor ya existe, agrega la fruta a su lista con $push.
    Si no existe, crea el proveedor nuevo con esa fruta."""
    nombre = input("Nombre: ").strip()
    fruta  = input("Fruta: ").strip()
    if not nombre or not fruta:
        print(Color.ROJO + "⚠ Nombre y fruta son obligatorios." + Color.RESET)
        return

    existente = db.proveedores.find_one({"nombre": nombre})
    if existente:
        frutas_actuales = existente.get("frutas", [])
        if fruta in frutas_actuales:
            print(Color.AMARILLO + f"⚠ '{nombre}' ya tiene '{fruta}' registrada." + Color.RESET)
        else:
            # $push agrega la fruta a la lista sin reemplazar las existentes
            db.proveedores.update_one({"nombre": nombre}, {"$push": {"frutas": fruta}})
            print(Color.VERDE + f"✔ Fruta '{fruta}' agregada a '{nombre}'." + Color.RESET)
    else:
        db.proveedores.insert_one({"nombre": nombre, "frutas": [fruta]})
        print(Color.VERDE + "✔ Proveedor agregado." + Color.RESET)


def _ver_proveedores():
    """muestra los proveedores en formato tabla: nombre | fruta.
    si un proveedor tiene varias frutas, ocupa varias filas pero el nombre solo aparece en la primera."""
    proveedores = list(db.proveedores.find())
    if not proveedores:
        print("No hay proveedores registrados.")
        return

    col_n, col_f = 15, 15
    print(f"\n  {'Nombre':<{col_n}} │ {'Fruta':<{col_f}}")
    print(f"  {'─'*col_n}─┼─{'─'*col_f}──")
    for p in sorted(proveedores, key=lambda x: x["nombre"]):
        frutas = p.get("frutas", [p.get("fruta", "N/A")])
        for i, fruta in enumerate(frutas):
            nombre_col = p["nombre"] if i == 0 else ""  # nombre solo en primera fila
            print(f"  {nombre_col:<{col_n}} │ {fruta:<{col_f}}")
        print(f"  {'─'*col_n}─┼─{'─'*col_f}──")


def _eliminar_fruta():
    #elimina una fruta especifica de un proveedor usando $pull. el proveedor permanece aunque quede sin frutas
    proveedores = list(db.proveedores.find())
    if not proveedores:
        print("No hay proveedores.")
        return

    print("\nSeleccione el proveedor:")
    proveedor = seleccionar_de_lista(proveedores)
    if not proveedor:
        return

    frutas = proveedor.get("frutas", [])
    if not frutas:
        print(Color.AMARILLO + "⚠ Sin frutas registradas." + Color.RESET)
        return

    print("Frutas actuales:")
    for i, f in enumerate(frutas, 1):
        print(f"  {i}. {f}")
    print("  0. Cancelar")

    idx = input_entero("Seleccione la fruta a eliminar (0 para cancelar): ")
    if idx == 0:
        print("Cancelado.")
        return
    if 1 <= idx <= len(frutas):
        fruta_eliminar = frutas[idx - 1]
        # $pull elimina el valor especifico de la lista
        db.proveedores.update_one(
            {"nombre": proveedor["nombre"]},
            {"$pull": {"frutas": fruta_eliminar}}
        )
        print(Color.VERDE + f"✔ Fruta '{fruta_eliminar}' eliminada." + Color.RESET)
    else:
        print(Color.ROJO + "⚠ Opción inválida." + Color.RESET)


def _eliminar_proveedor():
    #elimina el proveedor completo (con todas sus frutas) tras confirmacion
    proveedores = list(db.proveedores.find())
    if not proveedores:
        print("No hay proveedores.")
        return

    print("\nSeleccione el proveedor a eliminar:")
    proveedor = seleccionar_de_lista(proveedores)
    if not proveedor:
        return

    if confirmar(f"¿Eliminar a '{proveedor['nombre']}'? (s/n): "):
        db.proveedores.delete_one({"nombre": proveedor["nombre"]})
        print(Color.VERDE + "✔ Eliminado." + Color.RESET)
    else:
        print("Cancelado.")
