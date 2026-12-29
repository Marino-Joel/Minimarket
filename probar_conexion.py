import sqlite3

try:
    # Se conecta al archivo local database.db
    conexion = sqlite3.connect("database.db")
    
    # Verificamos que la conexión esté activa realizando una consulta simple de prueba
    cursor = conexion.cursor()
    cursor.execute("SELECT sqlite_version();")
    version = cursor.fetchone()
    
    print(f"¡Conexión exitosa a la base de datos SQLite! (Versión de SQLite: {version[0]})")
    
    conexion.close()
except sqlite3.Error as e:
    print(f"Error de conexión con SQLite: {e}")