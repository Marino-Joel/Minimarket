import os
import sys
import sqlite3

class GestorRutas:
    @staticmethod
    def obtener_ruta(ruta_relativa):
        """Para recursos estáticos de solo lectura (imágenes, iconos, etc.)"""
        try:
            base_path = sys._MEIPASS
        except Exception:
            base_path = os.path.abspath(".")
        return os.path.join(base_path, ruta_relativa)

    @staticmethod
    def obtener_ruta_datos(ruta_relativa):
        """Guarda database.db y facturas en la misma carpeta donde está MiniMarket.exe"""
        if getattr(sys, 'frozen', False):
            # Apunta directamente a la carpeta del ejecutable (ej. dist\MiniMarket)
            base_path = os.path.dirname(sys.executable)
        else:
            # Si estás programando en VS Code, usa la carpeta del proyecto
            base_path = os.path.dirname(os.path.abspath(__file__))
        
        os.makedirs(base_path, exist_ok=True)
        return os.path.join(base_path, ruta_relativa)

def conectar_db():
    try:
        # Ahora apunta siempre a la ruta segura con permisos de escritura
        db_path = GestorRutas.obtener_ruta_datos("database.db")
        conexion = sqlite3.connect(db_path)
        return conexion
    except Exception as e:
        print(f"Error de conexión con SQLite: {e}")
        return None

def inicializar_base_datos():
    """Crea todas las tablas y columnas necesarias del sistema si no existen."""
    conexion = conectar_db()
    if conexion is not None:
        try:
            cursor = conexion.cursor()
            
            # 1. Tabla de Usuarios
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS usuarios (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL,
                    password TEXT NOT NULL,
                    "key" TEXT,
                    rol TEXT
                )
            """)
            
            # 2. Tabla de Clientes
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS clientes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre TEXT NOT NULL,
                    telefono TEXT,
                    direccion TEXT
                )
            """)
            
            # 3. Tabla de Artículos (con TODAS las columnas: nombre, articulo e itbis)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS articulos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    codigo TEXT,
                    nombre TEXT,
                    articulo TEXT,
                    precio REAL,
                    costo REAL,
                    stock INTEGER,
                    itbis REAL DEFAULT 18.0,
                    estado TEXT,
                    imagen_path TEXT
                )
            """)
            
            # 4. Tabla de Productos (espejo completo)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS productos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    codigo TEXT,
                    nombre TEXT,
                    articulo TEXT,
                    precio REAL,
                    costo REAL,
                    stock INTEGER,
                    itbis REAL DEFAULT 18.0,
                    estado TEXT,
                    imagen_path TEXT
                )
            """)
            
            # 5. Tabla de Proveedores
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS proveedores (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre TEXT NOT NULL,
                    telefono TEXT,
                    direccion TEXT
                )
            """)

            # 6. Tabla de Ventas (con todas las columnas completas)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS ventas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    factura INTEGER,
                    cliente TEXT,
                    articulo TEXT,
                    precio REAL,
                    cantidad INTEGER,
                    total REAL,
                    costo REAL DEFAULT 0.0,
                    ganancia REAL DEFAULT 0.0,
                    metodo_pago TEXT,
                    usuario TEXT,
                    fecha TEXT,
                    hora TEXT
                )
            """)

            # 7. Tabla de Configuración (incluye impresora para abrir caja registradora)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS configuracion (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre_negocio TEXT,
                    direccion TEXT,
                    telefono TEXT,
                    rnc TEXT,
                    mensaje TEXT,
                    impresora_tickets TEXT
                )
            """)
            
            # 8. Migración automática de columnas en articulos y productos
            for tabla in ["articulos", "productos"]:
                cursor.execute(f"PRAGMA table_info({tabla})")
                columnas = [col[1] for col in cursor.fetchall()]
                
                if "imagen_path" not in columnas:
                    cursor.execute(f"ALTER TABLE {tabla} ADD COLUMN imagen_path TEXT")
                if "codigo" not in columnas:
                    cursor.execute(f"ALTER TABLE {tabla} ADD COLUMN codigo TEXT")
                if "nombre" not in columnas:
                    cursor.execute(f"ALTER TABLE {tabla} ADD COLUMN nombre TEXT")
                if "articulo" not in columnas:
                    cursor.execute(f"ALTER TABLE {tabla} ADD COLUMN articulo TEXT")
                if "precio" not in columnas:
                    cursor.execute(f"ALTER TABLE {tabla} ADD COLUMN precio REAL")
                if "costo" not in columnas:
                    cursor.execute(f"ALTER TABLE {tabla} ADD COLUMN costo REAL")
                if "stock" not in columnas:
                    cursor.execute(f"ALTER TABLE {tabla} ADD COLUMN stock INTEGER")
                if "itbis" not in columnas:
                    cursor.execute(f"ALTER TABLE {tabla} ADD COLUMN itbis REAL DEFAULT 18.0")
                if "estado" not in columnas:
                    cursor.execute(f"ALTER TABLE {tabla} ADD COLUMN estado TEXT")

            # 9. Migración automática para la tabla ventas (agrega costo y demás columnas si ya existía)
            cursor.execute("PRAGMA table_info(ventas)")
            cols_ventas = [col[1] for col in cursor.fetchall()]
            
            if "costo" not in cols_ventas:
                cursor.execute("ALTER TABLE ventas ADD COLUMN costo REAL DEFAULT 0.0")
            if "ganancia" not in cols_ventas:
                cursor.execute("ALTER TABLE ventas ADD COLUMN ganancia REAL DEFAULT 0.0")
            if "metodo_pago" not in cols_ventas:
                cursor.execute("ALTER TABLE ventas ADD COLUMN metodo_pago TEXT")
            if "usuario" not in cols_ventas:
                cursor.execute("ALTER TABLE ventas ADD COLUMN usuario TEXT")
            if "hora" not in cols_ventas:
                cursor.execute("ALTER TABLE ventas ADD COLUMN hora TEXT")

            # 10. Migración automática para la tabla configuracion
            cursor.execute("PRAGMA table_info(configuracion)")
            cols_config = [col[1] for col in cursor.fetchall()]
            if "impresora_tickets" not in cols_config:
                cursor.execute("ALTER TABLE configuracion ADD COLUMN impresora_tickets TEXT")

            conexion.commit()
            print("Base de datos y tablas verificadas/actualizadas correctamente en database.db.")
        except Exception as e:
            print(f"Error al crear o actualizar las tablas en la base de datos: {e}")
        finally:
            conexion.close()

if __name__ == "__main__":
    inicializar_base_datos()