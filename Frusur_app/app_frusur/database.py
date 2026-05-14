"""este archivo es el unico punto de conexión a la base de datos.
todos los modulos importan 'db' desde aqui, asi si se cambia la base de datos, solo se modifica este archivo."""

from pymongo import MongoClient

# conecta con MongoDB corriendo localmente en el puerto por defecto
client = MongoClient("mongodb://localhost:27017")

# base de datos del sistema Frusur
db = client["frusur_db"]
