"""logic/usuarios.py — Seguridad, login y gestión de usuarios
- crear el usuario por defecto al iniciar por primera vez
- verificar credenciales al hacer login (máx. 3 intentos)
- CRUD de usuarios (solo para administradores)
las contraseñas nunca se guardan en texto plano, siempre como hash SHA-256."""

import getpass
from database import db
from utils import Color, hashear, confirmar


def inicializar_usuarios():
    #crea el usuario administrador por defecto si no existe ningún usuario. se ejecuta una sola vez al iniciar el sistema por primera vez.
    if db.usuarios.count_documents({}) == 0:
        db.usuarios.insert_one({
            "usuario": "jesus",
            "password": hashear("jeshu123"),  # contraseña cifrada, nunca en texto plano
            "rol": "admin"
        })


def login():
    """muestra la pantalla de inicio de sesion. permite hasta 3 intentos antes de cerrar el sistema.
    retorna el documento del usuario si las credenciales son correctas, o None si se agotan los intentos."""
    MAX_INTENTOS = 3
    print("\n" + "="*40)
    print("        SISTEMA FRUSUR")
    print("="*40)
    print("       Inicie sesión para continuar")
    print("="*40)

    for intento in range(1, MAX_INTENTOS + 1):
        usuario  = input("  Usuario: ").strip()
        password = getpass.getpass("  Contraseña: ")  # getpass oculta lo que se escribe

        # busca en MongoDB un usuario cuyo nombre Y contraseña (hasheada) coincidan
        usuario_db = db.usuarios.find_one({
            "usuario": usuario,
            "password": hashear(password)
        })

        if usuario_db:
            print(Color.VERDE + f"\n  ✔ Bienvenido, {usuario}!" + Color.RESET)
            return usuario_db
        else:
            restantes = MAX_INTENTOS - intento
            if restantes > 0:
                print(Color.ROJO + f"  ❌ Usuario o contraseña incorrectos. "
                      f"Intentos restantes: {restantes}" + Color.RESET)
            else:
                print(Color.ROJO + "  ❌ Demasiados intentos fallidos. "
                      "Cerrando sistema." + Color.RESET)

    return None  # retorna None si se agotaron los intentos


def menu_usuarios(usuario_actual):
    #menu de gestion de usuarios. solo accesible para administradores. permite agregar, ver, cambiar contraseña y eliminar usuarios
    if usuario_actual.get("rol") != "admin":
        print(Color.ROJO + "⚠ No tiene permisos para acceder a esta sección." + Color.RESET)
        return

    while True:
        print("\n--- USUARIOS ---")
        print("1. Agregar usuario")
        print("2. Ver usuarios")
        print("3. Cambiar contraseña")
        print("4. Eliminar usuario")
        print("5. Volver")

        op = input("Seleccione: ").strip()

        if op == "1":
            nuevo = input("Nuevo usuario: ").strip()
            if not nuevo:
                print(Color.ROJO + "⚠ El nombre no puede estar vacío." + Color.RESET)
                continue
            if db.usuarios.find_one({"usuario": nuevo}):
                print(Color.AMARILLO + "⚠ Ya existe ese usuario." + Color.RESET)
                continue
            pwd  = getpass.getpass("Contraseña: ")
            pwd2 = getpass.getpass("Repetir contraseña: ")
            if pwd != pwd2:
                print(Color.ROJO + "⚠ Las contraseñas no coinciden." + Color.RESET)
                continue
            rol = input("Rol (admin/operador): ").strip().lower()
            if rol not in ("admin", "operador"):
                rol = "operador"  # si ingresa algo invalido, asigna operador por defecto
            db.usuarios.insert_one({
                "usuario":  nuevo,
                "password": hashear(pwd),
                "rol":      rol
            })
            print(Color.VERDE + f"✔ Usuario '{nuevo}' creado como {rol}." + Color.RESET)

        elif op == "2":
            # muestra tabla simple con usuario y rol
            usuarios = list(db.usuarios.find())
            print(f"\n  {'Usuario':<15} {'Rol':<12}")
            print("  " + "-"*27)
            for u in usuarios:
                print(f"  {u['usuario']:<15} {u.get('rol','?'):<12}")

        elif op == "3":
            nombre = input("Usuario a modificar: ").strip()
            u = db.usuarios.find_one({"usuario": nombre})
            if not u:
                print(Color.ROJO + "⚠ Usuario no encontrado." + Color.RESET)
                continue
            nueva  = getpass.getpass("Nueva contraseña: ")
            nueva2 = getpass.getpass("Repetir contraseña: ")
            if nueva != nueva2:
                print(Color.ROJO + "⚠ Las contraseñas no coinciden." + Color.RESET)
                continue
            db.usuarios.update_one({"usuario": nombre}, {"$set": {"password": hashear(nueva)}})
            print(Color.VERDE + "✔ Contraseña actualizada." + Color.RESET)

        elif op == "4":
            nombre = input("Usuario a eliminar: ").strip()
            # evita que el admin se elimine a si mismo
            if nombre == usuario_actual["usuario"]:
                print(Color.ROJO + "⚠ No puede eliminar su propio usuario." + Color.RESET)
                continue
            u = db.usuarios.find_one({"usuario": nombre})
            if not u:
                print(Color.ROJO + "⚠ Usuario no encontrado." + Color.RESET)
                continue
            if confirmar(f"¿Eliminar usuario '{nombre}'? (s/n): "):
                db.usuarios.delete_one({"usuario": nombre})
                print(Color.VERDE + "✔ Usuario eliminado." + Color.RESET)

        elif op == "5":
            break
