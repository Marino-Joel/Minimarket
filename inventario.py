import os
import sqlite3
import threading
import tkinter as tk
from tkinter import *
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk
from conexion import conectar_db as conectar_db_global


class Inventario(tk.Frame):

  def __init__(self, padre):
    super().__init__(padre)
    self.configure(bg="#C6D9E3")

    self.image_folder = "fotos"  # Carpeta donde se encuentran las imágenes
    if not os.path.exists(self.image_folder):
      os.makedirs(self.image_folder)  # Crear la carpeta si no existe

    self.timer_articulos = None
    self.id_seleccionado = (
        None  # Variable para almacenar el ID del artículo seleccionado
    )

    # Aseguramos que la tabla exista con todas sus columnas al iniciar el módulo
    self.verificar_y_crear_tabla()

    self.widgets()
    self.articulos_combobox()
    self.cargar_articulos()  # Carga todos los productos al iniciar

    # Verificamos los permisos de rol al inicializar
    self.verificar_permisos_rol()

  def conectar_db(self):
    """Función auxiliar para conectar a la base de datos SQLite centralizada."""
    try:
      conexion = conectar_db_global()
      return conexion
    except Exception as e:
      print(f"Error de conexión a SQLite en Inventario: {e}")
      return None

  def verificar_y_crear_tabla(self):
    """Crea la tabla 'articulos' con todas sus columnas necesarias si no existe."""
    try:
      conn = self.conectar_db()
      if conn:
        cursor = conn.cursor()
        # Crear tabla asegurando todas las columnas requeridas incluyendo el ITBIS
        cursor.execute("""
                    CREATE TABLE IF NOT EXISTS articulos (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        codigo TEXT,
                        articulo TEXT NOT NULL,
                        precio REAL,
                        costo REAL,
                        stock INTEGER,
                        estado TEXT,
                        imagen_path TEXT,
                        itbis REAL DEFAULT 18.00
                    )
                """)

        # Migración automática por si la tabla ya existía de antes sin alguna columna
        cursor.execute("PRAGMA table_info(articulos)")
        columnas = [col[1] for col in cursor.fetchall()]

        if "codigo" not in columnas:
          cursor.execute("ALTER TABLE articulos ADD COLUMN codigo TEXT")
        if "precio" not in columnas:
          cursor.execute("ALTER TABLE articulos ADD COLUMN precio REAL")
        if "costo" not in columnas:
          cursor.execute("ALTER TABLE articulos ADD COLUMN costo REAL")
        if "stock" not in columnas:
          cursor.execute("ALTER TABLE articulos ADD COLUMN stock INTEGER")
        if "estado" not in columnas:
          cursor.execute("ALTER TABLE articulos ADD COLUMN estado TEXT")
        if "imagen_path" not in columnas:
          cursor.execute("ALTER TABLE articulos ADD COLUMN imagen_path TEXT")
        if "itbis" not in columnas:
          cursor.execute(
              "ALTER TABLE articulos ADD COLUMN itbis REAL DEFAULT 18.00"
          )

        conn.commit()
        conn.close()
    except sqlite3.Error as e:
      messagebox.showerror(
          title="Error de BD",
          message=f"No se pudo configurar la tabla en SQLite: {e}",
      )

  def articulos_combobox(self):
    try:
      conn = self.conectar_db()
      if conn:
        cursor = conn.cursor()
        cursor.execute("SELECT articulo FROM articulos")
        articulos = [row[0] for row in cursor.fetchall()]
        self.comboboxbuscar["values"] = articulos
        conn.close()
    except sqlite3.Error as e:
      print(f"Error al cargar combobox en SQLite: {e}")

  def on_combobox_select(self, event):
    """Método que se ejecuta automáticamente al seleccionar un elemento del Combobox."""
    producto_seleccionado = self.comboboxbuscar.get()
    if producto_seleccionado:
      self.cargar_articulos(filtro=producto_seleccionado)
      self.actualizar_lebel()

  def actualizar_lebel(self, event=None):
    """Actualiza los datos de la sección Selección usando coincidencia parcial (LIKE)."""
    articulo_buscado = self.comboboxbuscar.get().strip()

    if not articulo_buscado:
      self.label1.config(text="Articulo: ")
      self.label2.config(text="Precio: ")
      self.label3.config(text="Costo: ")
      self.label4.config(text="Stock: ")
      self.label5.config(text="Estado: ", fg="black")
      self.id_seleccionado = None
      return

    try:
      conn = self.conectar_db()
      if conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, articulo, precio, costo, stock, estado FROM articulos"
            " WHERE articulo LIKE ? LIMIT 1",
            (f"%{articulo_buscado}%",),
        )
        resultado = cursor.fetchone()
        conn.close()

        if resultado is not None:
          id_art, art, precio, costo, stock, estado = resultado
          self.id_seleccionado = id_art

          self.label1.config(text=f"Articulo: {art}")
          self.label2.config(
              text=f"Precio: ${precio:.2f}" if precio else "Precio: $0.00"
          )
          self.label3.config(
              text=f"Costo: ${costo:.2f}" if costo else "Costo: $0.00"
          )
          self.label4.config(text=f"Stock: {stock}")
          self.label5.config(text=f"Estado: {estado}")

          if estado and estado.lower() == "activo":
            self.label5.config(fg="green")
          elif estado and estado.lower() == "inactivo":
            self.label5.config(fg="red")
          else:
            self.label5.config(fg="black")
        else:
          self.label1.config(text="Articulo: No encontrado")
          self.label2.config(text="Precio: No encontrado")
          self.label3.config(text="Costo: No encontrado")
          self.label4.config(text="Stock: No encontrado")
          self.label5.config(text="Estado: No encontrado", fg="black")
          self.id_seleccionado = None

    except sqlite3.Error as e:
      print(f"Error al actualizar los datos del articulo en SQLite: {e}")

  def seleccionar_tarjeta_directa(
      self, id_art, nombre, precio, costo, stock, estado
  ):
    """Permite seleccionar un producto específico haciendo clic directamente en su tarjeta visual."""
    self.id_seleccionado = id_art
    self.comboboxbuscar.set(nombre)

    self.label1.config(text=f"Articulo: {nombre}")
    self.label2.config(
        text=f"Precio: ${precio:.2f}" if precio else "Precio: $0.00"
    )
    self.label3.config(text=f"Costo: ${costo:.2f}" if costo else "Costo: $0.00")
    self.label4.config(text=f"Stock: {stock}")
    self.label5.config(text=f"Estado: {estado}")

    if estado and estado.lower() == "activo":
      self.label5.config(fg="green")
    elif estado and estado.lower() == "inactivo":
      self.label5.config(fg="red")
    else:
      self.label5.config(fg="black")

  def filtrar_articulos(self, event=None):
    if self.timer_articulos:
      self.after_cancel(self.timer_articulos)
    self.timer_articulos = threading.Timer(0.3, self._filtrar_articulos)
    self.timer_articulos.start()

  def _filtrar_articulos(self):
    typed = self.comboboxbuscar.get().strip()
    if typed == "":
      self.cargar_articulos()
      self.actualizar_lebel()
    else:
      self.cargar_articulos(filtro=typed)
      self.after(0, self.actualizar_lebel)

  def limpiar_filtro(self):
    self.comboboxbuscar.set("")
    self.cargar_articulos()
    self.label1.config(text="Articulo: ")
    self.label2.config(text="Precio: ")
    self.label3.config(text="Costo: ")
    self.label4.config(text="Stock: ")
    self.label5.config(text="Estado: ", fg="black")
    self.id_seleccionado = None

  def limpiar_campos_seleccion(self):
    self.comboboxbuscar.set("")
    self.label1.config(text="Articulo: ")
    self.label2.config(text="Precio: ")
    self.label3.config(text="Costo: ")
    self.label4.config(text="Stock: ")
    self.label5.config(text="Estado: ", fg="black")
    self.id_seleccionado = None

  def cargar_articulos(self, filtro=None):
    """Muestra los artículos de la base de datos SQLite dentro del Canvas en forma de tarjetas."""
    for widget in self.scrollable_frame.winfo_children():
      widget.destroy()

    try:
      conn = self.conectar_db()
      if conn:
        cursor = conn.cursor()

        if filtro:
          cursor.execute(
              "SELECT id, articulo, precio, costo, stock, estado, imagen_path"
              " FROM articulos WHERE articulo LIKE ?",
              (f"%{filtro}%",),
          )
        else:
          cursor.execute(
              "SELECT id, articulo, precio, costo, stock, estado, imagen_path"
              " FROM articulos"
          )

        filas = cursor.fetchall()
        conn.close()

        self.imagenes_cache = (
            []
        )  # Para mantener la referencia de imágenes en memoria

        columna = 0
        fila = 0

        for prod in filas:
          id_art, nombre, precio, costo, stock, estado, img_path = prod

          card = tk.Frame(
              self.scrollable_frame,
              bg="white",
              highlightbackground="gray",
              highlightthickness=1,
              bd=2,
          )
          card.grid(
              row=fila, column=columna, padx=12, pady=12, ipadx=5, ipady=5
          )

          if img_path and os.path.exists(img_path):
            try:
              img = Image.open(img_path)
            except Exception:
              img = Image.new("RGB", (100, 100), color="#D3D3D3")
          else:
            img = Image.new("RGB", (100, 100), color="#D3D3D3")

          img = img.resize((100, 100), Image.LANCZOS)
          img_tk = ImageTk.PhotoImage(img)
          self.imagenes_cache.append(img_tk)

          lbl_img = tk.Label(card, image=img_tk, bg="white")
          lbl_img.pack()

          lbl_nombre = tk.Label(
              card,
              text=nombre,
              font=("Arial", 10, "bold"),
              bg="white",
              wraplength=130,
          )
          lbl_nombre.pack()

          p_val = precio if precio else 0.0
          lbl_precio = tk.Label(
              card, text=f"Precio: ${p_val:.2f}", font=("Arial", 10), bg="white"
          )
          lbl_precio.pack()

          s_val = stock if stock else 0
          lbl_stock = tk.Label(
              card, text=f"Stock: {s_val}", font=("Arial", 10), bg="white"
          )
          lbl_stock.pack()

          for widget_hijo in [card, lbl_img, lbl_nombre, lbl_precio, lbl_stock]:
            widget_hijo.bind(
                "<Button-1>",
                lambda e, ia=id_art, n=nombre, p=p_val, c=costo, s=s_val, est=estado: self.seleccionar_tarjeta_directa(
                    ia, n, p, c, s, est
                ),
            )

          columna += 1
          if columna > 3:
            columna = 0
            fila += 1

    except sqlite3.Error as e:
      print(f"Error al cargar artículos en canvas desde SQLite: {e}")

  def widgets(self):
    panel_izq = tk.Frame(self, bg="#C6D9E3", width=300)
    panel_izq.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)
    panel_izq.pack_propagate(False)

    lblframe_buscar = LabelFrame(
        panel_izq, text="Buscar", bg="#C6D9E3", font=("Arial", 14, "bold")
    )
    lblframe_buscar.pack(side=tk.TOP, fill=tk.X, pady=5)

    self.comboboxbuscar = ttk.Combobox(lblframe_buscar, font="Arial 12")
    self.comboboxbuscar.pack(fill=tk.X, padx=10, pady=5)
    self.comboboxbuscar.bind("<<ComboboxSelected>>", self.on_combobox_select)
    self.comboboxbuscar.bind("<KeyRelease>", self.filtrar_articulos)

    btn_limpiar = tk.Button(
        lblframe_buscar,
        text="Mostrar Todos",
        font=("Arial", 10, "bold"),
        command=self.limpiar_filtro,
    )
    btn_limpiar.pack(fill=tk.X, padx=10, pady=5, ipady=3)

    lblframe_selecion = LabelFrame(
        panel_izq, text="Seleccion", bg="#C6D9E3", font=("Arial", 14, "bold")
    )
    lblframe_selecion.pack(side=tk.TOP, fill=tk.X, pady=10)

    self.label1 = tk.Label(
        lblframe_selecion,
        text="Articulo: ",
        font=("Arial", 11, "bold"),
        bg="#C6D9E3",
        anchor="w",
        wraplength=260,
    )
    self.label1.pack(fill=tk.X, padx=10, pady=2)

    self.label2 = tk.Label(
        lblframe_selecion,
        text="Precio: ",
        font=("Arial", 11, "bold"),
        bg="#C6D9E3",
        anchor="w",
    )
    self.label2.pack(fill=tk.X, padx=10, pady=2)

    self.label3 = tk.Label(
        lblframe_selecion,
        text="Costo: ",
        font=("Arial", 11, "bold"),
        bg="#C6D9E3",
        anchor="w",
    )
    self.label3.pack(fill=tk.X, padx=10, pady=2)

    self.label4 = tk.Label(
        lblframe_selecion,
        text="Stock: ",
        font=("Arial", 11, "bold"),
        bg="#C6D9E3",
        anchor="w",
    )
    self.label4.pack(fill=tk.X, padx=10, pady=2)

    self.label5 = tk.Label(
        lblframe_selecion,
        text="Estado: ",
        font=("Arial", 11, "bold"),
        bg="#C6D9E3",
        anchor="w",
    )
    self.label5.pack(fill=tk.X, padx=10, pady=2)

    lblframe_botones = LabelFrame(
        panel_izq, text="Opciones", bg="#C6D9E3", font=("Arial", 14, "bold")
    )
    lblframe_botones.pack(side=tk.TOP, fill=tk.X, pady=10)

    self.btn_agregar = tk.Button(
        lblframe_botones,
        text="Agregar",
        font=("Arial", 14, "bold"),
        bg="#C6D9E3",
        command=self.agregar_articulo,
    )
    self.btn_agregar.pack(fill=tk.X, padx=20, pady=8, ipady=3)

    self.btn_editar = tk.Button(
        lblframe_botones,
        text="Editar",
        font=("Arial", 14, "bold"),
        bg="#C6D9E3",
        command=self.editar_articulo,
    )
    self.btn_editar.pack(fill=tk.X, padx=20, pady=8, ipady=3)

    self.btn_eliminar = tk.Button(
        lblframe_botones,
        text="Eliminar",
        font=("Arial", 14, "bold"),
        bg="#C6D9E3",
        command=self.eliminar_articulo,
    )
    self.btn_eliminar.pack(fill=tk.X, padx=20, pady=8, ipady=3)

    panel_der = tk.Frame(self, bg="#C6D9E3")
    panel_der.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)

    canvas_articulos = tk.LabelFrame(
        panel_der, text="ARTICULOS", bg="#C6D9E3", font=("Arial", 12, "bold")
    )
    canvas_articulos.pack(fill=tk.BOTH, expand=True)

    self.canvas = tk.Canvas(
        canvas_articulos, bg="#C6D9E3", highlightbackground="gray", highlightthickness=1
    )
    self.scrollbar = tk.Scrollbar(
        canvas_articulos, orient="vertical", command=self.canvas.yview
    )
    self.scrollable_frame = tk.Frame(self.canvas, bg="#C6D9E3")

    self.scrollable_frame.bind(
        "<Configure>",
        lambda e: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")
        ),
    )
    self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
    self.canvas.configure(yscrollcommand=self.scrollbar.set)

    self.scrollbar.pack(side="right", fill="y")
    self.canvas.pack(side="left", fill="both", expand=True)

  def load_image(self):
    file_path = filedialog.askopenfilename()
    if file_path:
      image = Image.open(file_path)
      image = image.resize((200, 200), Image.LANCZOS)
      image_name = os.path.basename(file_path)
      save_path = os.path.join(self.image_folder, image_name)
      image.save(save_path)

      self.image_tk = ImageTk.PhotoImage(image)
      self.image_path = save_path

      if hasattr(self, "frameimg") and self.frameimg:
        for widget in self.frameimg.winfo_children():
          widget.destroy()
        img_label = tk.Label(self.frameimg, image=self.image_tk)
        img_label.pack(fill="both", expand=True)

  def agregar_articulo(self):
    usuario_actual = getattr(self.winfo_toplevel(), "usuario_actual", "Admin")
    if self.es_vendedor(usuario_actual):
      messagebox.showerror(
          "Acceso Denegado",
          "Los usuarios con rol de Vendedor no pueden agregar productos.",
      )
      return

    top = tk.Toplevel(self)
    top.title("Agregar Articulo")
    top.geometry("680x390+250+100")
    top.configure(bg="#C6D9E3")
    top.resizable(False, False)

    top.transient(self)
    top.grab_set()
    top.focus_set()
    top.lift()

    if hasattr(self, "image_path"):
      delattr(self, "image_path")

    tk.Label(
        top, text="Código:", font=("Arial", 11, "bold"), bg="#C6D9E3"
    ).place(x=20, y=20, width=80, height=25)
    entry_codigo = ttk.Entry(top, font=("Arial", 11))
    entry_codigo.place(x=110, y=20, width=200, height=25)

    tk.Label(
        top, text="Articulo:", font=("Arial", 11, "bold"), bg="#C6D9E3"
    ).place(x=20, y=55, width=80, height=25)
    entry_articulo = ttk.Entry(top, font=("Arial", 11))
    entry_articulo.place(x=110, y=55, width=200, height=25)

    tk.Label(
        top, text="Precio:", font=("Arial", 11, "bold"), bg="#C6D9E3"
    ).place(x=20, y=90, width=80, height=25)
    entry_precio = ttk.Entry(top, font=("Arial", 11))
    entry_precio.place(x=110, y=90, width=200, height=25)

    tk.Label(
        top, text="Costo:", font=("Arial", 11, "bold"), bg="#C6D9E3"
    ).place(x=20, y=125, width=80, height=25)
    entry_costo = ttk.Entry(top, font=("Arial", 11))
    entry_costo.place(x=110, y=125, width=200, height=25)

    tk.Label(
        top, text="Stock:", font=("Arial", 11, "bold"), bg="#C6D9E3"
    ).place(x=20, y=160, width=80, height=25)
    entry_stock = ttk.Entry(top, font=("Arial", 11))
    entry_stock.place(x=110, y=160, width=200, height=25)

    # Campo % ITBIS
    tk.Label(top, text="% ITBIS:", font=("Arial", 11, "bold"), bg="#C6D9E3").place(
        x=20, y=195, width=80, height=25
    )
    entry_itbis = ttk.Entry(top, font=("Arial", 11))
    entry_itbis.place(x=110, y=195, width=200, height=25)
    entry_itbis.insert(0, "18.00")

    tk.Label(
        top, text="Estado:", font=("Arial", 11, "bold"), bg="#C6D9E3"
    ).place(x=20, y=230, width=80, height=25)
    entry_estado = ttk.Entry(top, font=("Arial", 11))
    entry_estado.place(x=110, y=230, width=200, height=25)
    entry_estado.insert(0, "Activo")

    self.frameimg = tk.Frame(
        top, bg="white", highlightbackground="gray", highlightthickness=1
    )
    self.frameimg.place(x=430, y=20, width=140, height=140)

    btn_cargar = tk.Button(
        top,
        text="Cargar Imagen",
        font=("Arial", 10, "bold"),
        command=self.load_image,
    )
    btn_cargar.place(x=430, y=170, width=140, height=30)

    def guardar():
      codigo = entry_codigo.get().strip()
      articulo = entry_articulo.get().strip()
      precio_str = entry_precio.get().strip()
      costo_str = entry_costo.get().strip()
      stock_str = entry_stock.get().strip()
      itbis_str = entry_itbis.get().strip()
      estado = entry_estado.get().strip()

      if (
          not articulo
          or not precio_str
          or not costo_str
          or not stock_str
          or not itbis_str
          or not estado
      ):
        messagebox.showerror(
            title="Error",
            message="Todos los campos principales son obligatorios.",
        )
        return

      try:
        precio_base = float(precio_str)
        costo = float(costo_str)
        stock = int(stock_str)
        porcentaje_itbis = float(itbis_str)
      except ValueError:
        messagebox.showerror(
            title="Error",
            message=(
                "Los campos 'Precio', 'Costo', 'Stock' e 'ITBIS' deben ser"
                " números válidos."
            ),
        )
        return

      # CÁLCULO AUTOMÁTICO: Sumar el ITBIS al precio ingresado
      monto_itbis = precio_base * (porcentaje_itbis / 100)
      precio_final_con_itbis = precio_base + monto_itbis

      imagen_path = getattr(self, "image_path", "fotos/default.png")

      try:
        conn = self.conectar_db()
        if conn:
          cursor = conn.cursor()
          # Guardamos el precio ya con el ITBIS sumado y también el porcentaje registrado
          cursor.execute(
              """
                        INSERT INTO articulos (codigo, articulo, nombre, precio, costo, stock, estado, imagen_path, itbis) 
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
              (
                  codigo,
                  articulo,
                  articulo,
                  precio_final_con_itbis,
                  costo,
                  stock,
                  estado,
                  imagen_path,
                  porcentaje_itbis,
              ),
          )
          conn.commit()
          conn.close()

        messagebox.showinfo(
            title="Éxito",
            message=(
                "Artículo agregado correctamente.\nPrecio con ITBIS incluido:"
                f" ${precio_final_con_itbis:.2f}"
            ),
        )
        self.articulos_combobox()
        self.cargar_articulos()
        top.destroy()
      except sqlite3.Error as e:
        messagebox.showerror(
            title="Error",
            message=f"Error al agregar el artículo en SQLite: {e}",
        )

    btn_guardar = tk.Button(
        top,
        text="Guardar",
        font=("Arial", 11, "bold"),
        bg="#4CAF50",
        fg="white",
        command=guardar,
    )
    btn_guardar.place(x=150, y=290, width=130, height=38)

    btn_cancelar = tk.Button(
        top,
        text="Cancelar",
        font=("Arial", 11, "bold"),
        bg="#f44336",
        fg="white",
        command=top.destroy,
    )
    btn_cancelar.place(x=310, y=290, width=130, height=38)

  def editar_articulo(self):
    usuario_actual = getattr(self.winfo_toplevel(), "usuario_actual", "Admin")
    if self.es_vendedor(usuario_actual):
      messagebox.showerror(
          "Acceso Denegado",
          "Los usuarios con rol de Vendedor no pueden editar productos.",
      )
      return

    if hasattr(self, "id_seleccionado") and self.id_seleccionado:
      try:
        conn = self.conectar_db()
        if conn:
          cursor = conn.cursor()
          cursor.execute(
              "SELECT codigo, articulo, precio, costo, stock, estado,"
              " imagen_path FROM articulos WHERE id = ?",
              (self.id_seleccionado,),
          )
          resultado = cursor.fetchone()
          conn.close()
      except sqlite3.Error as e:
        messagebox.showerror(
            "Error", f"Error al consultar la base de datos: {e}"
        )
        return
    else:
      selected_item = self.comboboxbuscar.get()
      if not selected_item:
        messagebox.showerror("Error", "Selecciona un Artículo para editar")
        return
      try:
        conn = self.conectar_db()
        if conn:
          cursor = conn.cursor()
          cursor.execute(
              "SELECT codigo, articulo, precio, costo, stock, estado,"
              " imagen_path FROM articulos WHERE articulo = ? LIMIT 1",
              (selected_item,),
          )
          resultado = cursor.fetchone()
          conn.close()
      except sqlite3.Error as e:
        messagebox.showerror(
            "Error", f"Error al consultar la base de datos: {e}"
        )
        return

    if not resultado:
      messagebox.showerror("Error", "Artículo no encontrado")
      return

    codigo, articulo, precio, costo, stock, estado, img_path = resultado

    top = tk.Toplevel(self)
    top.title("Editar Articulo y Sumar Stock")
    top.geometry("700x450+200+50")
    top.configure(bg="#C6D9E3")
    top.resizable(False, False)

    top.transient(self)
    top.grab_set()
    top.focus_set()
    top.lift()

    self.edit_image_path = img_path

    tk.Label(
        top, text="Código:", font=("Arial", 12, "bold"), bg="#C6D9E3"
    ).place(x=20, y=20, width=80, height=25)
    entry_codigo = ttk.Entry(top, font=("Arial", 12))
    entry_codigo.place(x=120, y=20, width=250, height=30)
    entry_codigo.insert(0, codigo if codigo else "")

    tk.Label(
        top, text="Articulo:", font=("Arial", 12, "bold"), bg="#C6D9E3"
    ).place(x=20, y=60, width=80, height=25)
    entry_articulo = ttk.Entry(top, font=("Arial", 12))
    entry_articulo.place(x=120, y=60, width=250, height=30)
    entry_articulo.insert(0, articulo)

    tk.Label(
        top, text="Precio:", font=("Arial", 12, "bold"), bg="#C6D9E3"
    ).place(x=20, y=100, width=80, height=25)
    entry_precio = ttk.Entry(top, font=("Arial", 12))
    entry_precio.place(x=120, y=100, width=250, height=30)
    entry_precio.insert(0, str(precio) if precio else "0.0")

    tk.Label(
        top, text="Costo:", font=("Arial", 12, "bold"), bg="#C6D9E3"
    ).place(x=20, y=140, width=80, height=25)
    entry_costo = ttk.Entry(top, font=("Arial", 12))
    entry_costo.place(x=120, y=140, width=250, height=30)
    entry_costo.insert(0, str(costo) if costo else "0.0")

    tk.Label(
        top, text="Agregar:", font=("Arial", 12, "bold"), bg="#C6D9E3"
    ).place(x=20, y=180, width=80, height=25)
    entry_stock = ttk.Entry(top, font=("Arial", 12))
    entry_stock.place(x=120, y=180, width=140, height=30)
    entry_stock.insert(0, "0")

    s_actual = stock if stock else 0
    lbl_stock_actual = tk.Label(
        top,
        text=f"(Actual: {s_actual})",
        font=("Arial", 11, "bold"),
        bg="#C6D9E3",
        fg="#003366",
    )
    lbl_stock_actual.place(x=270, y=182, width=100, height=25)

    tk.Label(
        top, text="Estado:", font=("Arial", 12, "bold"), bg="#C6D9E3"
    ).place(x=20, y=220, width=80, height=25)
    entry_estado = ttk.Entry(top, font=("Arial", 12))
    entry_estado.place(x=120, y=220, width=250, height=30)
    entry_estado.insert(0, estado if estado else "")

    self.frameimg = tk.Frame(
        top, bg="white", highlightbackground="gray", highlightthickness=1
    )
    self.frameimg.place(x=440, y=30, width=200, height=200)

    def cargar_image_prev(path_imagen):
      for widget in self.frameimg.winfo_children():
        widget.destroy()
      try:
        ruta_final = path_imagen
        if ruta_final and not os.path.exists(ruta_final):
          nombre_archivo = os.path.basename(path_imagen)
          posible_ruta = os.path.join(
              getattr(self, "image_folder", "fotos"), nombre_archivo
          )
          if os.path.exists(posible_ruta):
            ruta_final = posible_ruta

        if ruta_final and os.path.exists(ruta_final):
          img = Image.open(ruta_final)
          img = img.resize((200, 200), Image.LANCZOS)
          self.edit_img_tk = ImageTk.PhotoImage(img)
          img_label = tk.Label(
              self.frameimg, image=self.edit_img_tk, bg="white"
          )
          img_label.pack(fill="both", expand=True)
        else:
          lbl_no_img = tk.Label(
              self.frameimg,
              text="Sin Imagen",
              font=("Arial", 10),
              bg="white",
              fg="gray",
          )
          lbl_no_img.pack(fill="both", expand=True)
      except Exception as e:
        print("Error cargando imagen previa:", e)

    if img_path:
      cargar_image_prev(img_path)

    def cargar_imagen_editar():
      file_path = filedialog.askopenfilename()
      if file_path:
        img = Image.open(file_path)
        img = img.resize((200, 200), Image.LANCZOS)
        image_name = os.path.basename(file_path)

        folder = getattr(self, "image_folder", "fotos")
        os.makedirs(folder, exist_ok=True)
        save_path = os.path.join(folder, image_name)
        img.save(save_path)

        self.edit_image_path = save_path
        cargar_image_prev(save_path)

    btnimagen = tk.Button(
        top,
        text="Cargar Imagen",
        font=("Arial", 12, "bold"),
        command=cargar_imagen_editar,
    )
    btnimagen.place(x=470, y=260, width=150, height=40)

    def guardar():
      nuevo_codigo = entry_codigo.get().strip()
      nuevo_articulo = entry_articulo.get().strip()
      nuevo_precio = entry_precio.get().strip()
      nuevo_costo = entry_costo.get().strip()
      cantidad_a_agregar = entry_stock.get().strip()
      nuevo_estado = entry_estado.get().strip()

      if (
          not nuevo_articulo
          or not nuevo_precio
          or not nuevo_costo
          or not cantidad_a_agregar
          or not nuevo_estado
      ):
        messagebox.showerror(
            "Error", "Todos los campos principales deben ser completados"
        )
        return

      try:
        nuevo_precio = float(nuevo_precio)
        nuevo_costo = float(nuevo_costo)
        cantidad_agregada = int(cantidad_a_agregar)
      except ValueError:
        messagebox.showerror(
            "Error",
            "Precio, Costo y la cantidad a agregar deben ser números válidos",
        )
        return

      nuevo_stock_total = s_actual + cantidad_agregada
      final_image_path = getattr(self, "edit_image_path", img_path)

      try:
        conn = self.conectar_db()
        if conn:
          cursor = conn.cursor()
          if hasattr(self, "id_seleccionado") and self.id_seleccionado:
            cursor.execute(
                """
                            UPDATE articulos 
                            SET codigo = ?, articulo = ?, precio = ?, costo = ?, stock = ?, imagen_path = ?, estado = ? 
                            WHERE id = ?
                        """,
                (
                    nuevo_codigo,
                    nuevo_articulo,
                    nuevo_precio,
                    nuevo_costo,
                    nuevo_stock_total,
                    final_image_path,
                    nuevo_estado,
                    self.id_seleccionado,
                ),
            )
          conn.commit()
          conn.close()

        messagebox.showinfo(
            "Éxito",
            f"Artículo actualizado correctamente. Stock total: {nuevo_stock_total}",
        )
        self.articulos_combobox()
        self.comboboxbuscar.set(nuevo_articulo)
        self.cargar_articulos(filtro=nuevo_articulo)
        self.actualizar_lebel()
        top.destroy()
      except sqlite3.Error as e:
        messagebox.showerror("Error", f"Error al actualizar en SQLite: {e}")

    btn_guardar = tk.Button(
        top, text="Guardar", font=("Arial", 12, "bold"), command=guardar
    )
    btn_guardar.place(x=260, y=280, width=150, height=40)

  def eliminar_articulo(self):
    usuario_actual = getattr(self.winfo_toplevel(), "usuario_actual", "Admin")
    if self.es_vendedor(usuario_actual):
      messagebox.showerror(
          "Acceso Denegado",
          "Los usuarios con rol de Vendedor no pueden eliminar productos.",
      )
      return

    if not hasattr(self, "id_seleccionado") or not self.id_seleccionado:
      messagebox.showerror(
          "Error",
          (
              "Por favor seleccione un artículo de la lista haciendo clic en su"
              " tarjeta."
          ),
      )
      return

    if messagebox.askyesno(
        "Confirmar", "¿Está seguro de eliminar este artículo del inventario?"
    ):
      try:
        conn = self.conectar_db()
        if conn:
          cursor = conn.cursor()
          cursor.execute(
              "DELETE FROM articulos WHERE id = ?", (self.id_seleccionado,)
          )
          conn.commit()
          conn.close()

        messagebox.showinfo("Éxito", "Artículo eliminado correctamente.")
        self.limpiar_campos_seleccion()
        self.articulos_combobox()
        self.cargar_articulos()

      except sqlite3.Error as e:
        messagebox.showerror(
            "Error", f"No se pudo eliminar el artículo: {e}"
        )

  def verificar_permisos_rol(self):
    usuario_actual = getattr(self.winfo_toplevel(), "usuario_actual", "Admin")
    rol = "Administrador"

    try:
      conn = self.conectar_db()
      if conn:
        c = conn.cursor()
        c.execute("SELECT rol FROM usuarios WHERE username = ?", (usuario_actual,))
        res = c.fetchone()
        if res and res[0]:
          rol = res[0]
        conn.close()
    except Exception as e:
      print("Error al verificar rol en inventario:", e)

    if rol != "Administrador":
      if hasattr(self, "btn_agregar"):
        self.btn_agregar.config(state="disabled")
      if hasattr(self, "btn_editar"):
        self.btn_editar.config(state="disabled")
      if hasattr(self, "btn_eliminar"):
        self.btn_eliminar.config(state="disabled")
    else:
      if hasattr(self, "btn_agregar"):
        self.btn_agregar.config(state="normal")
      if hasattr(self, "btn_editar"):
        self.btn_editar.config(state="normal")
      if hasattr(self, "btn_eliminar"):
        self.btn_eliminar.config(state="normal")

  def es_vendedor(self, usuario):
    try:
      conn = self.conectar_db()
      if conn:
        c = conn.cursor()
        c.execute("SELECT rol FROM usuarios WHERE username = ?", (usuario,))
        res = c.fetchone()
        conn.close()
        if res and res[0] == "Vendedor":
          return True
    except Exception:
      pass
    return False