
from services.mongodb.database import verificar_conexion, obtener_base_datos

try:
    if verificar_conexion():
        print("===================================")
        print(" CONEXION A MONGODB EXITOSA")
        print("===================================")

        db = obtener_base_datos()

        print(f"Base de datos: {db.name}")
        print("MongoDB Atlas esta funcionando.")

except Exception as error:
    print("ERROR AL CONECTAR CON MONGODB:")
    print(error)
