import os
import sys

from manager import Manager
from conexion import inicializar_base_datos, GestorRutas

if __name__ == "__main__":
    inicializar_base_datos()
    app = Manager()
    app.mainloop()

# --- 1. DEFINIMOS LA CLASE DE RUTAS AQUÍ ARRIBA ---
class GestorRutas:
    @staticmethod
    def obtener_ruta(ruta_relativa):
        """Para recursos internos de solo lectura (imágenes, iconos)"""
        try:
            base_path = sys._MEIPASS
        except Exception:
            base_path = os.path.abspath(".")
        return os.path.join(base_path, ruta_relativa)

    @staticmethod
    def obtener_ruta_datos(ruta_relativa):
        """Para database.db y carpeta de facturas (siempre con permisos de escritura)"""
        if getattr(sys, 'frozen', False):
            # Cuando corre como .exe instalado, guarda en C:\Users\Usuario\AppData\Local\MiniMarket
            base_path = os.path.join(os.environ['LOCALAPPDATA'], 'MiniMarket')
        else:
            # Cuando estás programando en VS Code, usa la carpeta del proyecto
            base_path = os.path.abspath(".")
        
        os.makedirs(base_path, exist_ok=True)
        return os.path.join(base_path, ruta_relativa)


# --- 2. EJECUCIÓN DEL SISTEMA ---
if __name__ == "__main__":
    # Creamos / actualizamos la base de datos y todas sus columnas primero
    inicializar_base_datos()

    # Luego arrancamos el sistema normal
    app = Manager()
    app.mainloop()