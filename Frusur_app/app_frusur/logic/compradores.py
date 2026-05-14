"""logic/compradores.py — Gestion de compradores
CRUD completo de compradores.
cada comprador tiene nombre y pais. no se permiten nombres duplicados."""

from database import db
from utils import Color, seleccionar_de_lista, confirmar


def menu_compradores():
    #menu principal de compradores. opciones: agregar, ver, actualizar pais, eliminar
    while True:
        print("\n--- COMPRADORES ---")
        print("1. Agregar")
        print("2. Ver")
        print("3. Actualizar país")
        print("4. Eliminar")
        print("5. Volver")

        op = input("Seleccione: ").strip()

        if op == "1":
            _agregar_comprador()
        elif op == "2":
            _ver_compradores()
        elif op == "3":
            _actualizar_comprador()
        elif op == "4":
            _eliminar_comprador()
        elif op == "5":
            break


def _agregar_comprador():
    #inserta un nuevo comprador si el nombre no existe ya en la base
    nombre = input("Nombre: ").strip()
    pais   = input("País: ").strip()
    if not nombre or not pais:
        print(Color.ROJO + "⚠ Nombre y país son obligatorios." + Color.RESET)
        return
    if db.compradores.find_one({"nombre": nombre}):
        print(Color.AMARILLO + "⚠ Ya existe un comprador con ese nombre." + Color.RESET)
        return
    db.compradores.insert_one({"nombre": nombre, "pais": pais})
    print(Color.VERDE + "✔ Comprador agregado." + Color.RESET)


def _ver_compradores():
    #lista todos los compradores con su nombre y pais
    compradores = list(db.compradores.find())
    if not compradores:
        print("No hay compradores registrados.")
        return
    for c in compradores:
        print(f"  - {c['nombre']} ({c.get('pais', 'N/A')})")


def _actualizar_comprador():
    #permite cambiar el pais de un comprador existente
    compradores = list(db.compradores.find())
    if not compradores:
        print("No hay compradores.")
        return
    print("\nSeleccione el comprador a actualizar:")
    comprador  = seleccionar_de_lista(compradores)
    if not comprador:
        return
    nuevo_pais = input("Nuevo país: ").strip()
    db.compradores.update_one(
        {"nombre": comprador["nombre"]},
        {"$set": {"pais": nuevo_pais}}
    )
    print(Color.VERDE + "✔ Actualizado." + Color.RESET)


def _eliminar_comprador():
    #elimina un comprador tras confirmacion del usuario
    compradores = list(db.compradores.find())
    if not compradores:
        print("No hay compradores.")
        return
    print("\nSeleccione el comprador a eliminar:")
    comprador = seleccionar_de_lista(compradores)
    if not comprador:
        return
    if confirmar(f"¿Eliminar a '{comprador['nombre']}'? (s/n): "):
        db.compradores.delete_one({"nombre": comprador["nombre"]})
        print(Color.VERDE + "✔ Eliminado." + Color.RESET)
    else:
        print("Cancelado.")
