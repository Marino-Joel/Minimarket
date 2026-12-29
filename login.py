import os
import sqlite3
import tkinter as tk
from tkinter import *
from tkinter import messagebox, ttk
from PIL import Image, ImageTk
from conexion import GestorRutas, conectar_db as conectar_db_global
from container import DashboardContainer


def _ruta_imagen(relativa):
    """Resuelve rutas de recursos estáticos tanto en desarrollo como en PyInstaller."""
    if hasattr(GestorRutas, "obtener_ruta"):
        ruta = GestorRutas.obtener_ruta(relativa)
        if os.path.exists(ruta):
            return ruta
    if hasattr(GestorRutas, "obtener_recurso"):
        ruta = GestorRutas.obtener_recurso(relativa)
        if os.path.exists(ruta):
            return ruta
    return relativa


class Login(tk.Frame):

  def __init__(self, padre, controlador):
    super().__init__(padre)
    self.grid(row=0, column=0, sticky="nsew")
    self.controlador = controlador
    self.configure(bg="#C6D9E3")

    self.rowconfigure(0, weight=1)
    self.columnconfigure(0, weight=1)

    # Asegurar que las tablas existan en AppData desde el arranque del Login
    self.verificar_y_crear_todas_las_tablas()
    self.widgets()

  def tkraise(self, aboveThis=None):
    """Se ejecuta también si regresas a la pantalla de login desde el registro"""
    super().tkraise(aboveThis)
    self.after(100, lambda: self.username.focus_set())

  def conectar_db(self):
    """Conecta a la base de datos centralizada en AppData."""
    try:
      return conectar_db_global()
    except Exception as e:
      print(f"Error de conexión a SQLite en Login: {e}")
      return None

  def verificar_y_crear_todas_las_tablas(self):
    """Crea o actualiza todas las tablas y columnas necesarias del sistema."""
    conn = None
    try:
      conn = self.conectar_db()
      if conn is None:
        return

      cursor = conn.cursor()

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

      # Si es la primera instalación y no existe ningún usuario, crear admin por defecto
      cursor.execute("SELECT COUNT(*) FROM usuarios")
      if cursor.fetchone()[0] == 0:
        cursor.execute(
            'INSERT INTO usuarios (username, password, "key", rol) VALUES (?, ?, ?, ?)',
            ("admin", "admin123", "1234", "Administrador"),
        )

      # 2. Tabla de Clientes
      cursor.execute("""
          CREATE TABLE IF NOT EXISTS clientes (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              nombre TEXT NOT NULL,
              telefono TEXT,
              direccion TEXT
          )
      """)

      # 3. Tabla de Artículos
      cursor.execute("""
          CREATE TABLE IF NOT EXISTS articulos (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              codigo TEXT,
              articulo TEXT,
              nombre TEXT,
              precio REAL,
              costo REAL,
              stock INTEGER,
              itbis REAL DEFAULT 18.0,
              estado TEXT
          )
      """)

      # 4. Tabla de Productos (espejo por compatibilidad)
      cursor.execute("""
          CREATE TABLE IF NOT EXISTS productos (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              codigo TEXT,
              articulo TEXT,
              nombre TEXT,
              precio REAL,
              costo REAL,
              stock INTEGER,
              estado TEXT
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

      # 6. Auto-migración por seguridad
      for tabla in ["articulos", "productos"]:
        cursor.execute(f"PRAGMA table_info({tabla})")
        columnas = [col[1] for col in cursor.fetchall()]

        if "codigo" not in columnas:
          cursor.execute(f"ALTER TABLE {tabla} ADD COLUMN codigo TEXT")
        if "articulo" not in columnas:
          cursor.execute(f"ALTER TABLE {tabla} ADD COLUMN articulo TEXT")
        if "nombre" not in columnas:
          cursor.execute(f"ALTER TABLE {tabla} ADD COLUMN nombre TEXT")
        if "precio" not in columnas:
          cursor.execute(f"ALTER TABLE {tabla} ADD COLUMN precio REAL")
        if "costo" not in columnas:
          cursor.execute(f"ALTER TABLE {tabla} ADD COLUMN costo REAL")
        if "stock" not in columnas:
          cursor.execute(f"ALTER TABLE {tabla} ADD COLUMN stock INTEGER")
        if "estado" not in columnas:
          cursor.execute(f"ALTER TABLE {tabla} ADD COLUMN estado TEXT")

      conn.commit()
      cursor.close()
      conn.close()
    except sqlite3.Error as e:
      print(f"Error al configurar las tablas en SQLite: {e}")
      if conn:
        conn.close()

  def validcion(self, user, pas):
    return len(user) > 0 and len(pas) > 0

  def login(self):
    user = self.username.get().strip()
    pas = self.password.get()

    if self.validcion(user, pas):
      consulta = "SELECT * FROM usuarios WHERE username = ? AND password = ?"
      parametros = (user, pas)

      try:
        conn = self.conectar_db()
        if conn:
          cursor = conn.cursor()
          cursor.execute(consulta, parametros)
          resultado = cursor.fetchall()
          conn.close()

          if resultado:
            self.winfo_toplevel().usuario_actual = user
            self.control1()
          else:
            self.username.delete(0, tk.END)
            self.password.delete(0, tk.END)
            messagebox.showerror(
                title="Error", message="Usuario y/o contraseña incorrectos"
            )
            self.username.focus_set()
        else:
          messagebox.showerror(
              title="Error",
              message="No se pudo abrir la base de datos del sistema.",
          )
      except sqlite3.Error as e:
        messagebox.showerror(
            title="Error",
            message="No se pudo conectar a la base de datos: {0}".format(e),
        )
    else:
      messagebox.showerror(title="Error", message="Llene todos los campos")

  def control1(self):
    self.controlador.show_frame(DashboardContainer)

  def control2(self):
    self.controlador.show_frame(Registro)

  def verificar_admin_y_abrir_registro(self):
    """Muestra un modal de autorización y solo abre Gestión de Usuarios si el rol es Administrador."""
    try:
      conn = self.conectar_db()
      if conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM usuarios")
        total_usuarios = cursor.fetchone()[0]
        conn.close()
        if total_usuarios == 0:
          messagebox.showinfo(
              "Primer Acceso",
              "No hay usuarios registrados. Cree primero un usuario con rol Administrador.",
          )
          self.control2()
          return
    except Exception as e:
      print(f"Error verificando usuarios iniciales: {e}")

    modal = tk.Toplevel(self)
    modal.title("Autorización de Administrador")
    modal.geometry("350x230")
    modal.resizable(False, False)
    modal.configure(bg="#FFFFFF")
    modal.transient(self)
    modal.grab_set()

    self.update_idletasks()
    x = self.winfo_rootx() + (self.winfo_width() // 2) - 175
    y = self.winfo_rooty() + (self.winfo_height() // 2) - 115
    modal.geometry(f"+{x}+{y}")

    tk.Label(
        modal,
        text="Acceso Restringido",
        font=("Arial", 13, "bold"),
        bg="#FFFFFF",
        fg="#1A365D",
    ).pack(pady=(15, 2))

    tk.Label(
        modal,
        text="Ingrese credenciales de Administrador:",
        font=("Arial", 9),
        bg="#FFFFFF",
        fg="#555555",
    ).pack(pady=(0, 10))

    tk.Label(
        modal, text="Usuario:", font=("Arial", 10, "bold"), bg="#FFFFFF"
    ).pack()
    entry_user = tk.Entry(modal, font=("Arial", 11), width=25, justify="center")
    entry_user.pack(pady=(2, 8))
    entry_user.focus_set()

    tk.Label(
        modal, text="Contraseña:", font=("Arial", 10, "bold"), bg="#FFFFFF"
    ).pack()
    entry_pass = tk.Entry(
        modal, font=("Arial", 11), width=25, show="*", justify="center"
    )
    entry_pass.pack(pady=(2, 12))

    def validar():
      usuario = entry_user.get().strip()
      clave = entry_pass.get().strip()

      if not usuario or not clave:
        messagebox.showwarning(
            "Campos vacíos", "Ingrese usuario y contraseña.", parent=modal
        )
        return

      try:
        conn = self.conectar_db()
        if conn:
          cursor = conn.cursor()
          cursor.execute(
              "SELECT rol FROM usuarios WHERE username = ? AND password = ?",
              (usuario, clave),
          )
          fila = cursor.fetchone()
          conn.close()

          if fila and str(fila[0]).strip().lower() == "administrador":
            modal.destroy()
            self.control2()
          else:
            messagebox.showerror(
                "Acceso Denegado",
                "Credenciales incorrectas o el usuario no tiene rol de Administrador.",
                parent=modal,
            )
            entry_pass.delete(0, tk.END)
            entry_pass.focus_set()
      except Exception as err:
        messagebox.showerror(
            "Error", f"Error al validar administrador: {err}", parent=modal
        )

    modal.bind("<Return>", lambda event: validar())

    frame_botones = tk.Frame(modal, bg="#FFFFFF")
    frame_botones.pack(pady=5)

    tk.Button(
        frame_botones,
        text="Aceptar",
        font=("Arial", 10, "bold"),
        bg="#2E7D32",
        fg="white",
        width=11,
        command=validar,
    ).pack(side=tk.LEFT, padx=5)

    tk.Button(
        frame_botones,
        text="Cancelar",
        font=("Arial", 10),
        bg="#C62828",
        fg="white",
        width=11,
        command=modal.destroy,
    ).pack(side=tk.LEFT, padx=5)

  def widgets(self):
    self.bg_label = tk.Label(self, bg="#C6D9E3")
    self.bg_label.place(x=0, y=0, relwidth=1, relheight=1)
    self.bg_label.bind("<Configure>", self.actualizar_fondo)

    try:
      self.imagen_original = Image.open(_ruta_imagen("imagenes/fondo.png"))
    except Exception as e:
      print("No se pudo cargar la imagen de fondo:", e)
      self.imagen_original = None

    frame1 = tk.Frame(
        self,
        bg="#FFFFFF",
        highlightbackground="#000000",
        highlightthickness=1,
    )
    frame1.place(relx=0.5, rely=0.5, width=400, height=560, anchor="center")

    try:
      self.supermercado_image_login = Image.open(
          _ruta_imagen("imagenes/supermercado.png")
      )
      self.supermercado_image_login = self.supermercado_image_login.resize(
          (150, 150)
      )
      self.supermercado_tk_login = ImageTk.PhotoImage(
          self.supermercado_image_login
      )
      self.supermercado_label_login = ttk.Label(
          frame1, image=self.supermercado_tk_login, background="#FFFFFF"
      )
      self.supermercado_label_login.place(x=125, y=20)
    except Exception as e:
      print("No se pudo cargar el logo en Login:", e)

    user = tk.Label(
        frame1,
        text="Nombre de Usuario",
        font=("Arial", 14, "bold"),
        bg="#FFFFFF",
    )
    user.place(x=100, y=200)

    self.username = ttk.Entry(frame1, font=("Arial", 14))
    self.username.place(x=80, y=240, width=240, height=35)

    passw = tk.Label(
        frame1, text="Contraseña", font=("Arial", 14, "bold"), bg="#FFFFFF"
    )
    passw.place(x=100, y=290)

    self.password = ttk.Entry(frame1, font=("Arial", 14), show="*")
    self.password.place(x=80, y=330, width=240, height=35)

    self.username.bind("<Return>", lambda event: self.login())
    self.password.bind("<Return>", lambda event: self.login())

    btn1 = tk.Button(
        frame1,
        text="Iniciar Sesión",
        font=("Arial", 14, "bold"),
        command=self.login,
    )
    btn1.place(x=80, y=410, width=240, height=40)

    btn2 = tk.Button(
        frame1,
        text="Registrar / Gestionar",
        font=("Arial", 13, "bold"),
        command=self.verificar_admin_y_abrir_registro,
    )
    btn2.place(x=80, y=470, width=240, height=40)

  def actualizar_fondo(self, event):
    if self.imagen_original and event.width > 1 and event.height > 1:
      imagen_redimensionada = self.imagen_original.resize(
          (event.width, event.height), Image.Resampling.LANCZOS
      )
      self.bg_image_tk = ImageTk.PhotoImage(imagen_redimensionada)
      self.bg_label.config(image=self.bg_image_tk)


class Registro(tk.Frame):

  def __init__(self, padre, controlador):
    super().__init__(padre)
    self.grid(row=0, column=0, sticky="nsew")
    self.controlador = controlador
    self.configure(bg="#C6D9E3")

    self.rowconfigure(0, weight=1)
    self.columnconfigure(0, weight=1)

    self.id_usuario_seleccionado = None
    self.verificar_y_crear_tabla()
    self.widgets()
    self.cargar_usuarios()

    # Al iniciar por primera vez, el formulario empieza apagado
    self.cambiar_estado_formulario("disabled")

  def tkraise(self, aboveThis=None):
    """Se ejecuta automáticamente cada vez que se navega a esta pantalla"""
    super().tkraise(aboveThis)
    self.id_usuario_seleccionado = None
    self.cargar_usuarios()

    # Habilitar temporalmente para poder limpiar los textos
    self.username.config(state="normal")
    self.password.config(state="normal")
    self.key.config(state="normal")
    self.combo_rol.config(state="readonly")

    self.username.delete(0, tk.END)
    self.password.delete(0, tk.END)
    self.key.delete(0, tk.END)
    self.combo_rol.current(0)

    # Apagar/deshabilitar los campos al entrar a la vista
    self.cambiar_estado_formulario("disabled")

  def conectar_db(self):
    """Conecta a la base de datos centralizada para validar o registrar usuarios."""
    try:
      return conectar_db_global()
    except Exception as e:
      print(f"Error de conexión a SQLite en Registro: {e}")
      return None

  def verificar_y_crear_tabla(self):
    conn = None
    try:
      conn = self.conectar_db()
      if conn is None:
        return

      cursor = conn.cursor()
      cursor.execute("""
          CREATE TABLE IF NOT EXISTS usuarios (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              username TEXT NOT NULL,
              password TEXT NOT NULL,
              "key" TEXT,
              rol TEXT
          )
      """)

      cursor.execute("PRAGMA table_info(usuarios)")
      columnas = [col[1] for col in cursor.fetchall()]

      if "key" not in columnas:
        cursor.execute('ALTER TABLE usuarios ADD COLUMN "key" TEXT')

      if "rol" not in columnas:
        cursor.execute("ALTER TABLE usuarios ADD COLUMN rol TEXT")

      conn.commit()
      cursor.close()
      conn.close()
    except sqlite3.Error as e:
      print(f"Error al configurar la tabla en SQLite: {e}")
      if conn:
        conn.close()

  def validcion(self, user, pas):
    return len(user) > 0 and len(pas) > 0

  def cambiar_estado_formulario(self, estado):
    """Habilita ('normal') o deshabilita ('disabled') los campos y el botón de guardar"""
    self.username.config(state=estado)
    self.password.config(state=estado)
    self.key.config(state=estado)
    self.combo_rol.config(state=estado if estado == "disabled" else "readonly")
    self.btn_guardar.config(state=estado)

  def cargar_usuarios(self):
    for row in self.tabla.get_children():
      self.tabla.delete(row)
    try:
      conn = self.conectar_db()
      if conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, rol FROM usuarios")
        for row in cursor.fetchall():
          self.tabla.insert("", tk.END, values=row)
        conn.close()
    except sqlite3.Error as e:
      print("Error al cargar usuarios desde SQLite:", e)

  def seleccionar_usuario(self, event):
    selected_item = self.tabla.focus()
    if selected_item:
      values = self.tabla.item(selected_item, "values")
      self.id_usuario_seleccionado = values[0]

      try:
        conn = self.conectar_db()
        if conn:
          cursor = conn.cursor()
          cursor.execute(
              'SELECT username, password, "key", rol FROM usuarios WHERE id = ?',
              (self.id_usuario_seleccionado,),
          )
          res = cursor.fetchone()
          conn.close()
          if res:
            self.cambiar_estado_formulario("normal")

            self.username.delete(0, tk.END)
            self.username.insert(0, res[0])
            self.password.delete(0, tk.END)
            self.password.insert(0, res[1])
            self.key.delete(0, tk.END)
            self.key.insert(0, res[2] if res[2] else "")
            if res[3] in ("Administrador", "Vendedor"):
              self.combo_rol.set(res[3])
      except sqlite3.Error as e:
        print("Error al seleccionar usuario desde SQLite:", e)

  def nuevo_usuario(self):
    """Método exclusivo para el botón 'Nuevo' que limpia y enciende el formulario"""
    self.id_usuario_seleccionado = None
    self.username.config(state="normal")
    self.password.config(state="normal")
    self.key.config(state="normal")
    self.combo_rol.config(state="readonly")

    self.username.delete(0, tk.END)
    self.password.delete(0, tk.END)
    self.key.delete(0, tk.END)
    self.combo_rol.current(0)

    self.cambiar_estado_formulario("normal")

  def registrar_o_modificar(self):
    user = self.username.get().strip()
    pas = self.password.get()
    key = self.key.get().strip()
    rol = self.combo_rol.get()

    if self.validcion(user, pas):
      if len(pas) < 6:
        messagebox.showerror(
            title="Error",
            message="La contraseña debe tener al menos 6 caracteres",
        )
        return

      if key != "1234":
        messagebox.showerror(
            title="Seguridad", message="Clave de seguridad incorrecta"
        )
        return

      try:
        conn = self.conectar_db()
        if conn:
          cursor = conn.cursor()
          if self.id_usuario_seleccionado:
            cursor.execute(
                """
                UPDATE usuarios SET username = ?, password = ?, "key" = ?, rol = ? WHERE id = ?
                """,
                (user, pas, key, rol, self.id_usuario_seleccionado),
            )
            messagebox.showinfo("Éxito", "Usuario modificado correctamente")
          else:
            cursor.execute(
                """
                INSERT INTO usuarios (username, password, "key", rol) VALUES (?, ?, ?, ?)
                """,
                (user, pas, key, rol),
            )
            messagebox.showinfo("Éxito", "Usuario registrado correctamente")
          conn.commit()
          conn.close()

          self.tkraise()
      except sqlite3.Error as e:
        messagebox.showerror("Error", f"No se pudo guardar en SQLite: {e}")
    else:
      messagebox.showerror("Error", "Llene los campos obligatorios")

  def eliminar_usuario(self):
    if not self.id_usuario_seleccionado:
      messagebox.showwarning(
          "Aviso", "Seleccione un usuario de la tabla para eliminar"
      )
      return

    if messagebox.askyesno(
        "Confirmar", "¿Está seguro de eliminar este usuario?"
    ):
      try:
        conn = self.conectar_db()
        if conn:
          cursor = conn.cursor()
          cursor.execute(
              "DELETE FROM usuarios WHERE id = ?",
              (self.id_usuario_seleccionado,),
          )
          conn.commit()
          conn.close()

        messagebox.showinfo("Éxito", "Usuario eliminado correctamente")
        self.tkraise()
      except sqlite3.Error as e:
        messagebox.showerror("Error", f"No se pudo eliminar en SQLite: {e}")

  def control2(self):
    self.controlador.show_frame(Login)

  def widgets(self):
    self.bg_label = tk.Label(self, bg="#C6D9E3")
    self.bg_label.place(x=0, y=0, relwidth=1, relheight=1)
    self.bg_label.bind("<Configure>", self.actualizar_fondo)

    try:
      self.imagen_original = Image.open(_ruta_imagen("imagenes/fondo.png"))
    except Exception:
      self.imagen_original = None

    frame1 = tk.Frame(
        self,
        bg="#FFFFFF",
        highlightbackground="#000000",
        highlightthickness=1,
    )
    frame1.place(relx=0.5, rely=0.5, width=780, height=520, anchor="center")

    tk.Label(
        frame1,
        text="Gestión de Usuarios",
        font=("Arial", 14, "bold"),
        bg="#FFFFFF",
        fg="#003366",
    ).place(x=40, y=20)

    tk.Label(
        frame1, text="Usuario:", font=("Arial", 11, "bold"), bg="#FFFFFF"
    ).place(x=40, y=70)
    self.username = ttk.Entry(frame1, font=("Arial", 11))
    self.username.place(x=40, y=95, width=220, height=30)

    tk.Label(
        frame1, text="Contraseña:", font=("Arial", 11, "bold"), bg="#FFFFFF"
    ).place(x=40, y=135)
    self.password = ttk.Entry(frame1, font=("Arial", 11), show="*")
    self.password.place(x=40, y=160, width=220, height=30)

    tk.Label(
        frame1,
        text="Clave de Seguridad:",
        font=("Arial", 11, "bold"),
        bg="#FFFFFF",
    ).place(x=40, y=200)
    self.key = ttk.Entry(frame1, font=("Arial", 11), show="*")
    self.key.place(x=40, y=225, width=220, height=30)

    tk.Label(frame1, text="Rol:", font=("Arial", 11, "bold"), bg="#FFFFFF").place(
        x=40, y=265
    )
    self.combo_rol = ttk.Combobox(frame1, font=("Arial", 11), state="readonly")
    self.combo_rol.place(x=40, y=290, width=220, height=30)
    self.combo_rol["values"] = ("Administrador", "Vendedor")
    self.combo_rol.current(0)

    self.btn_guardar = tk.Button(
        frame1,
        text="Guardar / Modificar",
        font=("Arial", 11, "bold"),
        bg="#4CAF50",
        fg="white",
        command=self.registrar_o_modificar,
    )
    self.btn_guardar.place(x=40, y=345, width=220, height=35)

    btn_eliminar = tk.Button(
        frame1,
        text="Eliminar",
        font=("Arial", 11, "bold"),
        bg="#D9534F",
        fg="white",
        command=self.eliminar_usuario,
    )
    btn_eliminar.place(x=40, y=390, width=105, height=35)

    btn_limpiar = tk.Button(
        frame1,
        text="Nuevo",
        font=("Arial", 11, "bold"),
        bg="#f0ad4e",
        fg="white",
        command=self.nuevo_usuario,
    )
    btn_limpiar.place(x=155, y=390, width=105, height=35)

    btn_regresar = tk.Button(
        frame1,
        text="Regresar al Login",
        font=("Arial", 11, "bold"),
        command=self.control2,
    )
    btn_regresar.place(x=40, y=440, width=220, height=35)

    tk.Label(
        frame1, text="Lista de Usuarios", font=("Arial", 12, "bold"), bg="#FFFFFF"
    ).place(x=310, y=70)

    self.tabla = ttk.Treeview(
        frame1, columns=("ID", "Usuario", "Rol"), show="headings", height=15
    )
    self.tabla.heading("ID", text="ID")
    self.tabla.heading("Usuario", text="Usuario")
    self.tabla.heading("Rol", text="Rol")

    self.tabla.column("ID", width=40, anchor=tk.CENTER)
    self.tabla.column("Usuario", width=180, anchor=tk.W)
    self.tabla.column("Rol", width=160, anchor=tk.W)

    self.tabla.place(x=310, y=105, width=430, height=320)
    self.tabla.bind("<<TreeviewSelect>>", self.seleccionar_usuario)

  def actualizar_fondo(self, event):
    if self.imagen_original and event.width > 1 and event.height > 1:
      imagen_redimensionada = self.imagen_original.resize(
          (event.width, event.height), Image.Resampling.LANCZOS
      )
      self.bg_image_tk = ImageTk.PhotoImage(imagen_redimensionada)
      self.bg_label.config(image=self.bg_image_tk)