import os
import sqlite3
from sqlite3 import Error
import tkinter as tk
from tkinter import *
from tkinter import messagebox, ttk
from conexion import conectar_db as conectar_db_global


class Configuracion(tk.Frame):

  def __init__(self, padre, usuario="Admin"):
    super().__init__(padre)
    self.configure(bg="#C6D9E3")
    self.usuario_actual = usuario

    # Configuramos el grid del frame principal para que se expanda por completo
    self.rowconfigure(0, weight=1)
    self.columnconfigure(0, weight=1)

    # 1. Verificación estricta del rol de Administrador en la base de datos
    self.es_admin = self.verificar_es_admin()

    # 2. Verificamos y actualizamos la estructura de la base de datos
    self.verificar_y_crear_tabla_configuracion()

    # 3. Dibujamos los elementos visuales
    self.widgets()

    # 4. Cargamos los datos actuales
    self.cargar_configuracion()

    # 5. Si NO es administrador, bloqueamos el acceso o mandamos advertencia
    if not self.es_admin:
      self.bloquear_acceso_vendedor()

  def conectar_db(self):
        """Conecta a la base de datos centralizada para guardar y leer la configuración del negocio."""
        try:
            conexion = conectar_db_global()
            return conexion
        except Exception as e:
            print(f"Error de conexión a SQLite en Configuración: {e}")
            return None

  def verificar_es_admin(self):
    """Consulta la base de datos para comprobar si el usuario actual es Administrador"""
    usuario = str(self.usuario_actual).strip()
    if usuario == "Admin":
      return True

    try:
      conn = self.conectar_db()
      if conn:
        c = conn.cursor()
        c.execute("SELECT rol FROM usuarios WHERE username = ?", (usuario,))
        res = c.fetchone()
        conn.close()

        if res and res[0]:
          rol_en_db = res[0].strip().lower()
          if rol_en_db in ("administrador", "admin"):
            return True
    except Exception as e:
      print("Error al verificar rol en base de datos:", e)

    return False

  def bloquear_acceso_vendedor(self):
    """Muestra un aviso si un vendedor intenta entrar y deshabilita los campos"""
    messagebox.showerror(
        "Acceso Denegado",
        "Área restringida. Solo los usuarios con rol de Administrador pueden"
        " acceder a la configuración del sistema.",
    )

  def verificar_y_crear_tabla_configuracion(self):
    try:
      conn = self.conectar_db()
      if conn:
        c = conn.cursor()
        c.execute("""
                    CREATE TABLE IF NOT EXISTS configuracion (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        nombre_negocio TEXT,
                        direccion TEXT,
                        telefono TEXT,
                        correo TEXT,
                        tipo_papel TEXT DEFAULT '3 1/8'
                    )
                """)
        c.execute("PRAGMA table_info(configuracion)")
        columnas_existentes = [col[1] for col in c.fetchall()]

        if "direccion" not in columnas_existentes:
          c.execute("ALTER TABLE configuracion ADD COLUMN direccion TEXT")
        if "telefono" not in columnas_existentes:
          c.execute("ALTER TABLE configuracion ADD COLUMN telefono TEXT")
        if "correo" not in columnas_existentes:
          c.execute("ALTER TABLE configuracion ADD COLUMN correo TEXT")
        if "tipo_papel" not in columnas_existentes:
          c.execute(
              "ALTER TABLE configuracion ADD COLUMN tipo_papel TEXT DEFAULT"
              " '3 1/8'"
          )

        c.execute("SELECT COUNT(*) FROM configuracion")
        if c.fetchone()[0] == 0:
          c.execute("""
                        INSERT INTO configuracion (id, nombre_negocio, direccion, telefono, correo, tipo_papel)
                        VALUES (1, 'THE FLOW Mini Market', 'Calle Duarte Vieja #46, Plaza Don Pablo (local 106), Km 22, La Guáyiga, Santo Domingo. Oeste', '809-331-4356', 'minimarketflow@gmail.com', '3 1/8')
                    """)
        conn.commit()
        conn.close()
    except Exception as e:
      print("Error al verificar la tabla configuración:", e)

  def cargar_configuracion(self):
    try:
      conn = self.conectar_db()
      if conn:
        c = conn.cursor()
        c.execute(
            "SELECT nombre_negocio, direccion, telefono, correo, tipo_papel FROM"
            " configuracion LIMIT 1"
        )
        resultado = c.fetchone()
        conn.close()

        if resultado:
          nombre_negocio, direccion, telefono, correo, tipo_papel = resultado

          self.entry_nombre_negocio.delete(0, tk.END)
          self.entry_nombre_negocio.insert(0, nombre_negocio or "")

          self.entry_direccion.delete(0, tk.END)
          self.entry_direccion.insert(0, direccion or "")

          self.entry_telefono.delete(0, tk.END)
          self.entry_telefono.insert(0, telefono or "")

          self.entry_correo.delete(0, tk.END)
          self.entry_correo.insert(0, correo or "")

          self.combo_tipo_papel.set(tipo_papel or "3 1/8")
    except Exception as e:
      print("Error al cargar la configuración en pantalla:", e)

  def guardar_configuracion(self):
    if not self.es_admin:
      messagebox.showerror(
          "Acceso Denegado",
          "No tienes permisos de Administrador para guardar cambios.",
      )
      return

    nombre_negocio = self.entry_nombre_negocio.get().strip()
    direccion = self.entry_direccion.get().strip()
    telefono = self.entry_telefono.get().strip()
    correo = self.entry_correo.get().strip()
    tipo_papel = self.combo_tipo_papel.get().strip()

    try:
      conn = self.conectar_db()
      if conn:
        c = conn.cursor()
        c.execute(
            """
                    UPDATE configuracion 
                    SET nombre_negocio = ?, direccion = ?, telefono = ?, correo = ?, tipo_papel = ?
                    WHERE id = 1
                """,
            (nombre_negocio, direccion, telefono, correo, tipo_papel),
        )
        conn.commit()
        conn.close()
        messagebox.showinfo(
            "Éxito", "Configuración actualizada correctamente."
        )
    except Exception as e:
      messagebox.showerror("Error", f"Error al guardar configuración: {e}")

  def widgets(self):
    frame_config = tk.LabelLabelFrame if hasattr(tk, "LabelLabelFrame") else tk.LabelFrame
    frame_config = tk.LabelFrame(
        self,
        text="Configuración General del Sistema",
        font="sans 14 bold",
        bg="#C6D9E3",
    )
    frame_config.grid(
        row=0, column=0, sticky="nsew", padx=40, pady=30, ipadx=20, ipady=20
    )
    frame_config.columnconfigure(1, weight=1)

    estado_campos = "normal" if self.es_admin else "disabled"
    estado_combo = "readonly" if self.es_admin else "disabled"

    lbl_opts = {"font": "sans 11 bold", "bg": "#C6D9E3", "anchor": "w"}

    # 1. Nombre del Negocio
    tk.Label(frame_config, text="Nombre del Negocio:", **lbl_opts).grid(
        row=0, column=0, sticky="w", padx=20, pady=12
    )
    self.entry_nombre_negocio = ttk.Entry(
        frame_config, font="sans 11", state=estado_campos
    )
    self.entry_nombre_negocio.grid(
        row=0, column=1, sticky="ew", padx=20, pady=12, ipady=4
    )

    # 2. Dirección
    tk.Label(frame_config, text="Dirección:", **lbl_opts).grid(
        row=1, column=0, sticky="w", padx=20, pady=12
    )
    self.entry_direccion = ttk.Entry(
        frame_config, font="sans 11", state=estado_campos
    )
    self.entry_direccion.grid(
        row=1, column=1, sticky="ew", padx=20, pady=12, ipady=4
    )

    # 3. Teléfono
    tk.Label(frame_config, text="Teléfono:", **lbl_opts).grid(
        row=2, column=0, sticky="w", padx=20, pady=12
    )
    self.entry_telefono = ttk.Entry(
        frame_config, font="sans 11", state=estado_campos
    )
    self.entry_telefono.grid(
        row=2, column=1, sticky="ew", padx=20, pady=12, ipady=4
    )

    # 4. Correo Electrónico
    tk.Label(frame_config, text="Correo Electrónico:", **lbl_opts).grid(
        row=3, column=0, sticky="w", padx=20, pady=12
    )
    self.entry_correo = ttk.Entry(
        frame_config, font="sans 11", state=estado_campos
    )
    self.entry_correo.grid(
        row=3, column=1, sticky="ew", padx=20, pady=12, ipady=4
    )

    # 5. Tamaño de Impresión (CREACIÓN DEL COMBOBOX PRIMERO)
    tk.Label(frame_config, text="Tamaño de Impresión de Factura:", **lbl_opts).grid(
        row=4, column=0, sticky="w", padx=20, pady=12
    )
    
    self.combo_tipo_papel = ttk.Combobox(
        frame_config,
        font="sans 11",
        state=estado_combo,
        values=(
            "70mm",
            "3 1/8",
            "80mm (Ticket)",
            "Carta (8.5x11)",
        ),
    )
    self.combo_tipo_papel.grid(
        row=4, column=1, sticky="w", padx=20, pady=12, ipady=4
    )
    self.combo_tipo_papel.set("3 1/8")

    # Advertencia visual si no es Administrador
    if not self.es_admin:
      tk.Label(
          frame_config,
          text=(
              "⚠️ Acceso restringido: Los usuarios con rol de Vendedor no"
              " pueden modificar esta configuración."
          ),
          font="sans 10 italic bold",
          bg="#C6D9E3",
          fg="#D32F2F",
      ).grid(row=5, column=0, columnspan=2, sticky="w", padx=20, pady=10)

    # Botón Guardar Cambios
    btn_estado = "normal" if self.es_admin else "disabled"
    btn_bg = "#4CAF50" if self.es_admin else "#B0BEC5"

    btn_guardar = tk.Button(
        frame_config,
        text="Guardar Cambios",
        font="sans 11 bold",
        bg=btn_bg,
        fg="white",
        state=btn_estado,
        command=self.guardar_configuracion,
    )
    btn_guardar.grid(
        row=6, column=0, sticky="w", padx=20, pady=20, ipadx=20, ipady=5
    )