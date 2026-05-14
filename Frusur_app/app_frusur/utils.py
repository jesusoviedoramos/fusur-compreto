"""utils.py — Utilidades generales
funciones pequeñas que se usan en varios modulos del sistema.
al tenerlas aqui centralizadas, si hay que modificar alguna
se cambia en un solo lugar y afecta a todo el proyecto."""

from datetime import datetime
import hashlib


# COLORES PARA LA TERMINAL

class Color:
    VERDE    = '\033[92m'   # exito, ganancias, stock OK
    ROJO     = '\033[91m'   # errores, stock negativo, pérdidas
    AMARILLO = '\033[93m'   # advertencias, stock bajo
    AZUL     = '\033[94m'   # informacion, ventas
    MAGENTA  = '\033[95m'   # disponible para uso futuro
    RESET    = '\033[0m'    # vuelve al color normal


# FORMATEO DE DATOS

def formatear_numero(num):
    #convierte un número como 1500000 en '1.500.000' para mejor lectura
    return f"{num:,.0f}".replace(",", ".")

def hashear(texto):
    #cifra un texto usando SHA-256. se usa para guardar contraseñas de forma segura: nunca se guarda la contraseña real, solo su hash.
    return hashlib.sha256(texto.encode()).hexdigest()


# FUNCIONES DE INPUT CON VALIDACIÓN

def input_entero(mensaje):
    #pide un numero entero al usuario. si escribe algo invalido, muestra un error y vuelve a preguntar
    while True:
        try:
            return int(input(mensaje))
        except ValueError:
            print(Color.ROJO + "⚠ Ingrese un número entero válido." + Color.RESET)

def input_float(mensaje):
    #pide un numero decimal al usuario. rechaza valores negativos y texto invalido
    while True:
        try:
            valor = float(input(mensaje))
            if valor < 0:
                print(Color.ROJO + "⚠ El valor no puede ser negativo." + Color.RESET)
            else:
                return valor
        except ValueError:
            print(Color.ROJO + "⚠ Ingrese un número válido." + Color.RESET)

def input_fecha(mensaje):
    #pide una fecha en formato DD/MM/AAAA y la convierte a objeto datetime. si el formato es incorrecto te vuelve a pedir
    while True:
        texto = input(mensaje + " (DD/MM/AAAA): ")
        try:
            return datetime.strptime(texto, "%d/%m/%Y")
        except ValueError:
            print(Color.ROJO + "⚠ Formato inválido. Use DD/MM/AAAA." + Color.RESET)


# FUNCIONES DE SELECCIÓN EN LISTAS

def seleccionar_de_lista(lista, campo="nombre", mensaje="Seleccione: "):
    #muestra una lista numerada de documentos MongoDB y retorna el elemento elegido. valida que el indice este dentro del rango valido
    if not lista:
        return None
    for i, item in enumerate(lista, 1):
        print(f"  {i}. {item[campo]}")
    while True:
        idx = input_entero(mensaje) - 1
        if 0 <= idx < len(lista):
            return lista[idx]
        print(Color.ROJO + f"⚠ Ingrese un número entre 1 y {len(lista)}." + Color.RESET)

def seleccionar_fruta_de_lista(frutas, titulo="Frutas disponibles:"):
    #igual que seleccionar_de_lista pero para listas simples de strings (frutas)
    print(f"\n  {titulo}")
    for i, f in enumerate(frutas, 1):
        print(f"    {i}. {f}")
    while True:
        idx = input_entero("  Seleccione: ") - 1
        if 0 <= idx < len(frutas):
            return frutas[idx]
        print(Color.ROJO + f"⚠ Ingrese un número entre 1 y {len(frutas)}." + Color.RESET)

def confirmar(mensaje="¿Está seguro? (s/n): "):
    #pide confirmación antes de una accion destructiva como eliminar. retorna True solo si el usuario escribe 's' 
    return input(mensaje).strip().lower() == "s"
