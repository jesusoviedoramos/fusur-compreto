"""este archivo solo hace tres cosas:
1. inicializar el usuario por defecto si la base esta vacia
2. mostrar el login y esperar credenciales
3. si el login es exitoso, mostrar el menu principal
toda la logica real esta en los modulos de la carpeta logic"""

from logic.usuarios   import inicializar_usuarios, login, menu_usuarios
from logic.proveedores import menu_proveedores
from logic.compradores import menu_compradores
from logic.recepciones import menu_recepciones
from logic.ventas      import menu_ventas
from logic.informes    import menu_informes
from utils             import Color


def menu_principal(usuario_actual):
    """menu raiz del sistema. muestra el nombre y rol del usuario conectado en el encabezado.
    y solo los administradores ven la opción extra de gestión de usuarios."""
    while True:
        print("\n" + "="*40)
        print("        SISTEMA FRUSUR")
        # muestra quien esta usando el sistema y su rol
        print(f"  Usuario: {Color.AZUL}{usuario_actual['usuario']}{Color.RESET} "
              f"({usuario_actual.get('rol','?')})")
        print("="*40)
        print("1. Proveedores")
        print("2. Compradores")
        print("3. Recepciones")
        print("4. Ventas")
        print("5. Informes")
        if usuario_actual.get("rol") == "admin":
            print("6. Usuarios")   # solo visible para administradores
            print("7. Salir")
        else:
            print("6. Salir")

        op = input("Seleccione: ").strip()

        if op == "1":
            menu_proveedores()
        elif op == "2":
            menu_compradores()
        elif op == "3":
            menu_recepciones()
        elif op == "4":
            menu_ventas()
        elif op == "5":
            menu_informes()
        elif op == "6" and usuario_actual.get("rol") == "admin":
            menu_usuarios(usuario_actual)
        elif op in ("6", "7"):
            print("Hasta luego.")
            break

if __name__ == "__main__":
    inicializar_usuarios()   # crea usuario por defecto si la base esta vacia
    usuario = login()        # pide credenciales al usuario
    if usuario:              # solo entra si el login fue exitoso
        menu_principal(usuario)
