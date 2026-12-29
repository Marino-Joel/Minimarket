import datetime
import os
import sqlite3
from sqlite3 import Error
import sys
import threading
import tkinter as tk
from tkinter import *
from tkinter import messagebox, simpledialog, ttk
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from conexion import conectar_db as conectar_db_global, GestorRutas

try:
    import win32print  # type: ignore
    import win32api    # type: ignore
    WIN32_DISPONIBLE = True
except ImportError:
    WIN32_DISPONIBLE = False


class Ventas(tk.Frame):
    def __init__(self, padre, usuario="Admin"):
        super().__init__(padre)
        self.configure(bg="#C6D9E3")
        self.usuario_actual = usuario  # Captura el usuario que hizo login

        # Inicializamos variables de control
        self.productos_seleccionados = []
        self.timer_producto = None
        self.timer_cliente = None
        self.lista_clientes_global = []
        self.products = []

        # Construcción inicial de la interfaz y base de datos
        self.verificar_y_crear_tabla_ventas()
        self.numero_factura = self.obtener_numero_factura_actual()
        self.widgets()
        self.cargar_productos()
        self.cargar_clientes()

        # Colocamos el foco en el combobox al iniciar
        if hasattr(self, "entry_producto"):
            self.entry_producto.focus_set()

    def conectar_db(self):
        """Conecta siempre a la base de datos centralizada en AppData con permisos de escritura."""
        return conectar_db_global()

    def tkraise(self, aboveThis=None):
      super().tkraise(aboveThis)
      # Refrescamos los datos cada vez que se abre la pestaña de ventas
      self.cargar_clientes()
      self.cargar_productos()
      self.numero_factura = self.obtener_numero_factura_actual()
      if hasattr(self, "lebel_numero_factura"):
        self.lebel_numero_factura.config(text=str(self.numero_factura))

      # <--- AQUÍ: Aseguramos que el cursor vaya al combobox de producto al cambiar de pestaña
      if hasattr(self, "entry_producto"):
        self.entry_producto.focus_set()

    def conectar_db(self):
        """Conecta a la base de datos centralizada en AppData (o carpeta del proyecto en desarrollo)."""
        try:
            conexion = conectar_db_global()
            if conexion is not None:
                conexion.execute("PRAGMA foreign_keys = ON;")
            return conexion
        except Exception as e:
            print(f"Error de conexión a SQLite en Ventas: {e}")
            return None

    def verificar_y_crear_tabla_ventas(self):
        """Verifica y asegura que la tabla ventas y sus columnas existan en SQLite."""
        try:
            conn = self.conectar_db()
            if conn:
                c = conn.cursor()
                c.execute("""
                    CREATE TABLE IF NOT EXISTS ventas (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        factura INTEGER,
                        cliente TEXT,
                        articulo TEXT,
                        precio REAL,
                        cantidad INTEGER,
                        total REAL,
                        costo REAL DEFAULT 0.0,
                        fecha TEXT,
                        hora TEXT,
                        usuario TEXT
                    )
                """)
                c.execute("PRAGMA table_info(ventas)")
                columnas = [col[1] for col in c.fetchall()]
                if "costo" not in columnas:
                    c.execute("ALTER TABLE ventas ADD COLUMN costo REAL DEFAULT 0.0")
                if "hora" not in columnas:
                    c.execute("ALTER TABLE ventas ADD COLUMN hora TEXT")
                if "usuario" not in columnas:
                    c.execute("ALTER TABLE ventas ADD COLUMN usuario TEXT")
                conn.commit()
                conn.close()
        except Error as e:
            print("Error al verificar la tabla ventas en SQLite:", e)

    def obtener_numero_factura_actual(self):
        try:
            conn = self.conectar_db()
            if conn:
                c = conn.cursor()
                c.execute("SELECT MAX(factura) FROM ventas")
                resultado = c.fetchone()
                conn.close()
                last_invoice_number = resultado[0] if resultado and resultado[0] is not None else 0
                return last_invoice_number + 1
            return 1
        except Error as e:
            print("Error obteniendo el numero de factura actual desde SQLite:", e)
            return 1

    def cargar_productos(self):
        try:
            conn = self.conectar_db()
            if conn:
                c = conn.cursor()
                c.execute("SELECT COALESCE(NULLIF(articulo, ''), nombre) FROM articulos")
                self.products = [product[0] for product in c.fetchall() if product[0]]
                conn.close()
                self.entry_producto["values"] = self.products
        except Exception as e:
            print("Error cargando productos desde SQLite:", e)

    def cargar_clientes(self):
        """Carga los clientes reales desde la base de datos y deja el espacio en blanco para venta libre."""
        try:
            conn = self.conectar_db()
            if conn:
                c = conn.cursor()
                c.execute("SELECT nombre FROM clientes")
                resultados = c.fetchall()
                conn.close()

                self.lista_clientes_global = [row[0] for row in resultados if row[0]]
                self.lista_clientes_global.sort()

                clientes_con_vacio = [""] + self.lista_clientes_global
                self.entry_cliente["values"] = clientes_con_vacio
        except sqlite3.Error as e:
            print("Error al cargar clientes en ventas:", e)

    def _filtrar_clientes(self, event=None):
        """Filtra la lista de clientes en tiempo real según lo que escribe el usuario"""
        if event and event.keysym in ("Up", "Down", "Left", "Right", "Return", "Escape", "Tab"):
            return

        typed = self.entry_cliente.get().lower()

        if not typed:
            data = [""] + self.lista_clientes_global
        else:
            data = [item for item in self.lista_clientes_global if typed in item.lower()]

        if data:
            self.entry_cliente["values"] = data
        else:
            self.entry_cliente["values"] = ["No se encontraron resultados"]

        try:
            self.entry_cliente.event_generate("<Down>")
        except Exception:
            pass

    def filtrar_productos(self, event):
        if self.timer_producto:
            self.timer_producto.cancel()
        self.timer_producto = threading.Timer(0.3, self._filter_producto)
        self.timer_producto.start()

    def _filtrar_clientes(self, event=None):
        """Filtra la lista de clientes en tiempo real desde memoria sin saturar SQLite"""
        if event and event.keysym in ("Up", "Down", "Left", "Right", "Return", "Escape", "Tab"):
            return

        typed = self.entry_cliente.get().lower()
        if not typed:
            data = [""] + self.lista_clientes_global
        else:
            data = [item for item in self.lista_clientes_global if typed in item.lower()]

        if data:
            self.entry_cliente["values"] = data
        else:
            self.entry_cliente["values"] = ["No se encontraron resultados"]

    def _filter_producto(self):
        typed = self.entry_producto.get()
        if not typed:
            data = self.products
        else:
            data = [item for item in self.products if typed.lower() in item.lower()]

        def _actualizar_combo():
            if data:
                self.entry_producto["values"] = data
                try:
                    self.entry_producto.event_generate("<Down>")
                except Exception:
                    pass
            else:
                self.entry_producto["values"] = ("No se encontraron resultados",)

        self.after(0, _actualizar_combo)

    def agregar_articulo(self):
        cliente = self.entry_cliente.get().strip()
        if not cliente:
            cliente = "Cliente General"

        producto = self.entry_producto.get().strip()
        cantidad = self.entry_cantidad.get().strip()

        if not producto:
            messagebox.showerror("Error", "Por favor seleccione un producto.")
            return

        if not cantidad.isdigit() or int(cantidad) <= 0:
            messagebox.showerror("Error", "Por favor ingrese una cantidad válida.")
            return

        cantidad = int(cantidad)

        try:
            conn = self.conectar_db()
            if not conn:
                messagebox.showerror("Error", "No se pudo conectar a la base de datos.")
                return

            c = conn.cursor()
            c.execute(
                "SELECT precio, COALESCE(costo, 0), COALESCE(stock, 0) FROM articulos WHERE articulo = ? OR nombre = ?",
                (producto, producto),
            )
            resultado = c.fetchone()
            conn.close()

            if resultado is None:
                messagebox.showerror("Error", "Producto no encontrado.")
                return

            precio, costo, stock = resultado

            if cantidad > stock:
                messagebox.showerror("Error", f"Stock insuficiente. Solo hay {stock} unidades disponibles.")
                return

            total = precio * cantidad
            total_cop = f"{total:,.0f}"

            self.tre.insert(
                "",
                "end",
                values=(self.numero_factura, cliente, producto, f"{precio:,.0f}", cantidad, total_cop),
            )
            self.productos_seleccionados.append(
                (self.numero_factura, cliente, producto, precio, cantidad, total_cop, costo)
            )

            self.entry_producto.set("")
            self.entry_cantidad.delete(0, "end")
            self.calcular_precio_total()
            self.entry_producto.focus_set()

        except Error as e:
            print("Error al agregar el articulo en SQLite:", e)

    def calcular_precio_total(self):
        total_pagar = sum(
            float(str(self.tre.item(item)["values"][-1]).replace(",", ""))
            for item in self.tre.get_children()
        )
        self.label_precio_total.config(text=f"Precio a Pagar: $ {total_pagar:,.0f}")
    
    def actualizar_stock(self, event=None):
        producto_selecciona = self.entry_producto.get().strip()
        stock = 0
        try:
            conn = self.conectar_db()
            if conn:
                c = conn.cursor()
                c.execute(
                    "SELECT COALESCE(stock, 0) FROM articulos WHERE articulo = ? OR nombre = ?",
                    (producto_selecciona, producto_selecciona),
                )
                res = c.fetchone()
                conn.close()
                stock = res[0] if res else 0

            self.label_stock.config(text=f"Stock: {stock}")
        except Error as e:
            print("Error al obtener el stock del producto desde SQLite:", e)

    def realizar_pago(self, event=None):
        if not self.tre.get_children():
            messagebox.showerror("Error", "No hay productos seleccionados para realizar el pago.")
            return

        total_venta = sum(float(str(item[5]).replace(",", "")) for item in self.productos_seleccionados)
        total_formateado = f"{total_venta:,.0f}"

        ventana_pago = tk.Toplevel(self)
        ventana_pago.title("Realizar Pago")
        ventana_pago.geometry("400x400+450+80")
        ventana_pago.config(bg="#C6D9E3")
        ventana_pago.resizable(False, False)
        ventana_pago.transient(self.master)
        ventana_pago.grab_set()
        ventana_pago.focus_set()
        ventana_pago.lift()

        tk.Label(ventana_pago, text="Realizar Pago", font="sans 22 bold", bg="#C6D9E3").place(x=70, y=10)
        tk.Label(ventana_pago, text=f"Total a pagar: {total_formateado}", font="sans 14 bold", bg="#C6D9E3").place(x=80, y=90)
        tk.Label(ventana_pago, text="Ingrese el monto pagado:", font="sans 14 bold", bg="#C6D9E3").place(x=80, y=150)

        entry_monto = ttk.Entry(ventana_pago, font="sans 14 bold")
        entry_monto.place(x=80, y=200, width=240, height=40)
        entry_monto.focus_set()

        def confirmar_con_enter(event=None):
            self.procesar_pago(entry_monto.get(), ventana_pago, total_venta)

        entry_monto.bind("<Return>", confirmar_con_enter)

        Button_confirmar_pago = tk.Button(ventana_pago, text="Confirmar pago", font="sans 14 bold", command=confirmar_con_enter)
        Button_confirmar_pago.place(x=80, y=270, width=240, height=40)

    def procesar_pago(self, cantidad_pagada, ventana_pago, total_venta):
        try:
            cantidad_pagada = float(cantidad_pagada)
        except ValueError:
            messagebox.showerror("Error", "Por favor ingrese un monto válido.")
            return

        if cantidad_pagada < total_venta:
            messagebox.showerror("Error", "La cantidad pagada es insuficiente.")
            return

        cambio = cantidad_pagada - total_venta
        cliente_actual = (
            self.productos_seleccionados[0][1]
            if self.productos_seleccionados
            else "Cliente General"
        )

        # 1. Guardamos la venta en la base de datos primero
        try:
            conn = self.conectar_db()
            if not conn:
                messagebox.showerror(
                    "Error", "No se pudo abrir la base de datos en AppData."
                )
                return

            c = conn.cursor()
            fecha_actual = datetime.datetime.now().strftime("%Y-%m-%d")
            hora_actual = datetime.datetime.now().strftime("%H:%M:%S")

            for item in self.productos_seleccionados:
                factura, cliente, producto, precio, cantidad, total, costo = item
                total_limpio = float(str(total).replace(",", ""))
                costo_val = float(costo or 0.0)

                c.execute(
                    """
                    INSERT INTO ventas(factura, cliente, articulo, precio, cantidad, total, costo, fecha, hora, usuario) 
                    VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        factura,
                        cliente,
                        producto,
                        precio,
                        cantidad,
                        total_limpio,
                        costo_val * cantidad,
                        fecha_actual,
                        hora_actual,
                        self.usuario_actual,
                    ),
                )

                c.execute(
                    "UPDATE articulos SET stock = stock - ? WHERE articulo = ? OR nombre = ?",
                    (cantidad, producto, producto),
                )

            conn.commit()
            conn.close()
        except Exception as e:
            messagebox.showerror(
                "Error", f"Error al Registrar la venta en SQLite: {e}"
            )
            return

        ventana_pago.destroy()

        # 2. CREAMOS EL MODAL DE ÉXITO CON EL SELECTOR DE TAMAÑO DE PAPEL RESTRINGIDO
        modal_impresion = tk.Toplevel(self)
        modal_impresion.title("Pago Realizado con Éxito")
        modal_impresion.geometry("460x290+450+230")
        modal_impresion.config(bg="#C6D9E3")
        modal_impresion.resizable(False, False)
        modal_impresion.transient(self.master)
        modal_impresion.grab_set()
        modal_impresion.focus_set()
        modal_impresion.lift()

        info_texto = f"Total: ${total_venta:,.0f}  |  Pagado: ${cantidad_pagada:,.0f}  |  Cambio: ${cambio:,.0f}"
        tk.Label(
            modal_impresion,
            text="¡Venta Registrada Correctamente!",
            font="sans 13 bold",
            bg="#C6D9E3",
            fg="#2E7D32",
        ).pack(pady=10)
        tk.Label(
            modal_impresion, text=info_texto, font="sans 10", bg="#C6D9E3"
        ).pack(pady=2)

        # --- SELECTOR DE TAMAÑO DE PAPEL CON VALIDACIÓN DE ADMINISTRADOR ---
        frame_papel = tk.Frame(modal_impresion, bg="#C6D9E3")
        frame_papel.pack(pady=8)

        tk.Label(
            frame_papel,
            text="Formato de Papel:",
            font="sans 10 bold",
            bg="#C6D9E3",
        ).pack(side=tk.LEFT, padx=5)

        # Consultamos cuál formato está guardado actualmente por defecto
        papel_actual_db = "80mm (Ticket)"
        try:
            conn_c = self.conectar_db()
            if conn_c:
                cur_c = conn_c.cursor()
                cur_c.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='configuracion'"
                )
                if cur_c.fetchone():
                    cur_c.execute("PRAGMA table_info(configuracion)")
                    cols_c = [col[1] for col in cur_c.fetchall()]
                    if "tipo_papel" in cols_c:
                        cur_c.execute("SELECT tipo_papel FROM configuracion LIMIT 1")
                        res_p = cur_c.fetchone()
                        if res_p and res_p[0]:
                            papel_actual_db = res_p[0]
                conn_c.close()
        except Exception:
            pass

        # Validamos si el usuario actual tiene rol de Administrador
        es_admin = str(self.usuario_actual).strip().lower() == "admin"
        estado_combobox = "readonly" if es_admin else "disabled"

        combo_papel_modal = ttk.Combobox(
            frame_papel,
            font="sans 10",
            values=["80mm (Ticket)", "Carta (8.5x11)"],
            state=estado_combobox,
            width=18,
        )
        combo_papel_modal.pack(side=tk.LEFT, padx=5)
        combo_papel_modal.set(papel_actual_db)

        if not es_admin:
            tk.Label(
                modal_impresion,
                text="(Solo el Administrador puede cambiar el formato)",
                font="sans 8 italic",
                bg="#C6D9E3",
                fg="#555555",
            ).pack(pady=1)

        tk.Label(
            modal_impresion,
            text="¿Desea imprimir la factura y abrir la caja en este momento?",
            font="sans 10 bold",
            bg="#C6D9E3",
        ).pack(pady=5)

        # Función auxiliar para generar y guardar el PDF en la carpeta segura del sistema
        def generar_y_guardar_pdf(formato_elegido):
            if es_admin:
                try:
                    conn_u = self.conectar_db()
                    if conn_u:
                        cur_u = conn_u.cursor()
                        cur_u.execute("PRAGMA table_info(configuracion)")
                        cols_u = [col[1] for col in cur_u.fetchall()]
                        if "tipo_papel" not in cols_u:
                            cur_u.execute(
                                "ALTER TABLE configuracion ADD COLUMN tipo_papel TEXT"
                            )
                        cur_u.execute(
                            "UPDATE configuracion SET tipo_papel = ? WHERE id = 1",
                            (formato_elegido,),
                        )
                        conn_u.commit()
                        conn_u.close()
                except Exception:
                    pass

            self.generar_factura_pdf(
                total_venta,
                cliente_actual,
                mostrar_automatico=False,
                forzar_formato=formato_elegido,
            )

        # Funciones internas para los botones
        def accion_imprimir(event=None):
            formato_elegido = combo_papel_modal.get()
            generar_y_guardar_pdf(formato_elegido)
            modal_impresion.destroy()

            # 1. ABRIMOS LA CAJA REGISTRADORA (Pulso ESC/POS a la impresora térmica)
            self.abrir_cajon_dinero()

            # 2. MANDAMOS A IMPRIMIR FÍSICAMENTE DESDE LA RUTA SEGURA EN APPDATA
            try:
                import subprocess

                carpeta_facturas = GestorRutas.obtener_ruta_datos("facturas")
                pdf_path = os.path.join(
                    carpeta_facturas, f"Factura_{self.numero_factura}.pdf"
                )
                if os.name == "nt":
                    os.startfile(pdf_path, "print")
                else:
                    subprocess.run(["lpr", pdf_path])
            except Exception as ex:
                messagebox.showwarning(
                    "Aviso",
                    f"La venta se guardó y se envió señal a la caja, pero hubo un problema al imprimir el PDF: {ex}",
                )

            self.finalizar_ciclo_venta()

        def accion_cancelar(event=None):
            formato_elegido = combo_papel_modal.get()
            generar_y_guardar_pdf(formato_elegido)
            modal_impresion.destroy()
            messagebox.showinfo(
                "Información",
                "La venta se ha guardado y el archivo PDF se ha generado en la carpeta correctamente (sin impresión física).",
            )
            self.finalizar_ciclo_venta()

        # Contenedor de botones
        frame_botones = tk.Frame(modal_impresion, bg="#C6D9E3")
        frame_botones.pack(pady=10)

        btn_imprimir = tk.Button(
            frame_botones,
            text="Imprimir y Abrir Caja",
            font="sans 10 bold",
            bg="#4CAF50",
            fg="white",
            width=20,
            command=accion_imprimir,
        )
        btn_imprimir.pack(side=tk.LEFT, padx=8)

        btn_cancelar = tk.Button(
            frame_botones,
            text="Cancelar Impresión",
            font="sans 10 bold",
            bg="#E53935",
            fg="white",
            width=16,
            command=accion_cancelar,
        )
        btn_cancelar.pack(side=tk.LEFT, padx=8)

        modal_impresion.bind("<Return>", accion_imprimir)
        modal_impresion.bind("<Escape>", accion_cancelar)
        btn_imprimir.focus_set()

    def limpiar_campos(self):
        for item in self.tre.get_children():
            self.tre.delete(item)
        self.label_precio_total.config(text="Precio a Pagar: $ 0")
        self.entry_producto.set("")
        self.entry_cliente.set("")
        self.entry_cantidad.delete(0, "end")

    def limpiar_lista(self):
        self.tre.delete(*self.tre.get_children())
        self.productos_seleccionados.clear()
        self.calcular_precio_total()

    def eliminar_articulo(self):
        item_seleccionado = self.tre.selection()
        if not item_seleccionado:
            messagebox.showerror("Error", "No hay ningun articulo seleccionado")
            return
        item_id = item_seleccionado[0]
        valores_item = self.tre.item(item_id)["values"]
        factura, cliente, articulo, precio, cantidad, total = valores_item

        self.tre.delete(item_id)
        self.productos_seleccionados = [
            producto for producto in self.productos_seleccionados if producto[2] != articulo
        ]
        self.calcular_precio_total()

    def editar_articulo(self):
        selected_item = self.tre.selection()
        if not selected_item:
            messagebox.showerror("Error", "Por favor seleccione un articulo para editar")
            return
        
        item_values = self.tre.item(selected_item[0], 'values')
        if not item_values:
            return

        current_producto = item_values[2]
        current_cantidad = int(item_values[4])

        new_cantidad = simpledialog.askinteger("Editar articulo", "Ingrese la nueva cantidad:", initialvalue=current_cantidad)

        if new_cantidad is not None:
            if new_cantidad <= 0:
                messagebox.showerror("Error", "La cantidad debe ser mayor a 0.")
                return

            try:
                conn = self.conectar_db()
                if not conn:
                    messagebox.showerror("Error", "No se pudo conectar a la base de datos.")
                    return

                c = conn.cursor()
                # Búsqueda robusta tanto en 'articulo' como en 'nombre'
                c.execute("""
                    SELECT precio, COALESCE(costo, 0), COALESCE(stock, 0) 
                    FROM articulos 
                    WHERE articulo = ? OR nombre = ?
                """, (current_producto, current_producto))
                resultado = c.fetchone()
                conn.close()

                if resultado is None:
                    messagebox.showerror("Error", "Producto no encontrado en la base de datos.")
                    return

                precio, costo, stock = resultado

                if new_cantidad > stock:
                    messagebox.showerror("Error", f"Stock insuficiente. Solo hay {stock} unidades disponibles.")
                    return

                total = precio * new_cantidad
                total_cop = "{:,.0f}".format(total)

                cliente_actual = item_values[1]
                self.tre.item(selected_item[0], values=(self.numero_factura, cliente_actual, current_producto, "{:,.0f}".format(precio), new_cantidad, total_cop))

                for idx, producto in enumerate(self.productos_seleccionados):
                    if producto[2] == current_producto:
                        self.productos_seleccionados[idx] = (self.numero_factura, cliente_actual, current_producto, precio, new_cantidad, total_cop, costo)
                        break

                self.calcular_precio_total()

            except Exception as e:
                print("Error al editar el articulo:", e)
                
    def ver_venta_realizada(self):
        try:
            conn = self.conectar_db()
            if conn:
                c = conn.cursor()
                c.execute("SELECT factura, cliente, articulo, precio, cantidad, total, costo, fecha, hora, usuario FROM ventas")
                ventas = c.fetchall()
                conn.close()
            else:
                ventas = []

            ventana_ventas = tk.Toplevel(self)
            ventana_ventas.title("Ventas Realizadas")
            ventana_ventas.geometry("1150x700+120+20")
            ventana_ventas.configure(bg="#C6D9E3")
            ventana_ventas.resizable(False, False)
            ventana_ventas.transient(self.master)
            ventana_ventas.grab_set()
            ventana_ventas.focus_set()
            ventana_ventas.lift()

            def filtrar_ventas():
                factura_a_buscar = entry_factura.get().strip()
                cliente_a_buscar = entry_cliente_filtro.get().strip()
                for item in tree.get_children():
                    tree.delete(item)

                ventas_filtradas = [
                    venta for venta in ventas
                    if (str(venta[0]) == factura_a_buscar or not factura_a_buscar) and
                       (str(venta[1] or "").lower() == cliente_a_buscar.lower() or not cliente_a_buscar)
                ]

                for venta in ventas_filtradas:
                    venta = list(venta)
                    venta[3] = "{:,.0f}".format(venta[3] or 0)
                    venta[5] = "{:,.0f}".format(venta[5] or 0)
                    tree.insert("", "end", values=venta)

            def eliminar_venta_seleccionada():
                seleccion = tree.selection()
                if not seleccion:
                    messagebox.showerror("Error", "Por favor seleccione una venta de la tabla para eliminar.")
                    return

                item = seleccion[0]
                num_factura = tree.item(item, "values")[0]

                if messagebox.askyesno("Confirmar", f"¿Está seguro de eliminar los registros de la Factura #{num_factura}?"):
                    try:
                        conn = self.conectar_db()
                        if conn:
                            c = conn.cursor()
                            c.execute("DELETE FROM ventas WHERE factura = ?", (num_factura,))
                            conn.commit()
                            conn.close()

                        messagebox.showinfo("Éxito", f"Factura #{num_factura} eliminada correctamente.")
                        ventana_ventas.destroy()
                        self.ver_venta_realizada()
                    except Error as e:
                        messagebox.showerror("Error", f"No se pudo eliminar la venta: {e}")

            def eliminar_todo_el_historial():
                if messagebox.askyesno("ADVERTENCIA CRÍTICA", "¿Está completamente seguro de eliminar TODAS las ventas?\n\nEsta acción borrará todo el historial y la numeración de las facturas reiniciará desde 1."):
                    try:
                        conn = self.conectar_db()
                        if conn:
                            c = conn.cursor()
                            c.execute("DELETE FROM ventas")
                            conn.commit()
                            conn.close()

                        self.numero_factura = 1
                        self.lebel_numero_factura.config(text=str(self.numero_factura))

                        messagebox.showinfo("Éxito", "Historial vaciado por completo. Las facturas ahora iniciarán desde 1.")
                        ventana_ventas.destroy()
                        self.ver_venta_realizada()
                    except Error as e:
                        messagebox.showerror("Error", f"No se pudo vaciar el historial: {e}")

            label_ventas_realizada = tk.Label(ventana_ventas, text="Ventas Realizadas", font="sans 26 bold", bg="#C6D9E3")
            label_ventas_realizada.place(x=380, y=20)

            filtro_frame = tk.Frame(ventana_ventas, bg="#C6D9E3")
            filtro_frame.place(x=20, y=70, width=1110, height=60)

            label_factura = tk.Label(filtro_frame, text="Factura", bg="#C6D9E3", font="sans 14 bold")
            label_factura.place(x=10, y=15)

            entry_factura = ttk.Entry(filtro_frame, font="sans 14 bold")
            entry_factura.place(x=100, y=10, width=150, height=40)

            label_cliente = tk.Label(filtro_frame, text="Cliente", bg="#C6D9E3", font="sans 14 bold")
            label_cliente.place(x=280, y=15)
            
            entry_cliente_filtro = ttk.Entry(filtro_frame, font="sans 14 bold")
            entry_cliente_filtro.place(x=360, y=10, width=200, height=40)

            btn_filtrar = tk.Button(filtro_frame, text="Filtrar", font="sans 14 bold", command=filtrar_ventas)
            btn_filtrar.place(x=580, y=10)

            tree_Frame = tk.Frame(ventana_ventas, bd=2)
            tree_Frame.place(x=20, y=140, width=1110, height=470)

            scrol_y = ttk.Scrollbar(tree_Frame)
            scrol_y.pack(side=RIGHT, fill=Y)

            scrol_x = ttk.Scrollbar(tree_Frame, orient=HORIZONTAL)
            scrol_x.pack(side=BOTTOM, fill=X)

            tree = ttk.Treeview(tree_Frame, yscrollcommand=scrol_y.set, xscrollcommand=scrol_x.set, columns=("Factura", "Cliente", "Producto", "Precio", "Cantidad", "Total", "Costo", "Fecha", "Hora", "Usuario"), show="headings")
            tree.pack(expand=True, fill=BOTH)

            scrol_y.config(command=tree.yview)
            scrol_x.config(command=tree.xview)

            tree.heading("Factura", text="Factura")
            tree.heading("Cliente", text="Cliente")
            tree.heading("Producto", text="Producto")
            tree.heading("Precio", text="Precio")
            tree.heading("Cantidad", text="Cantidad")
            tree.heading("Total", text="Total")
            tree.heading("Costo", text="Costo")
            tree.heading("Fecha", text="Fecha")
            tree.heading("Hora", text="Hora")
            tree.heading("Usuario", text="Vendedor")

            tree.column("Factura", width=60, anchor="center")
            tree.column("Cliente", width=110, anchor="center")
            tree.column("Producto", width=110, anchor="center")
            tree.column("Precio", width=80, anchor="center")
            tree.column("Cantidad", width=70, anchor="center")
            tree.column("Total", width=80, anchor="center")
            tree.column("Costo", width=80, anchor="center")
            tree.column("Fecha", width=90, anchor="center")
            tree.column("Hora", width=80, anchor="center")
            tree.column("Usuario", width=100, anchor="center")

            for venta in ventas:
                venta = list(venta)
                venta[3] = "{:,.0f}".format(venta[3] or 0)
                venta[5] = "{:,.0f}".format(venta[5] or 0)
                tree.insert("", "end", values=venta)

            btn_eliminar_uno = tk.Button(ventana_ventas, text="Eliminar Venta Seleccionada", font="sans 12 bold", bg="#FF9800", fg="white", command=eliminar_venta_seleccionada)
            btn_eliminar_uno.place(x=20, y=630, width=280, height=45)

            btn_eliminar_todo = tk.Button(ventana_ventas, text="Eliminar Todo / Reiniciar a 1", font="sans 12 bold", bg="#F44336", fg="white", command=eliminar_todo_el_historial)
            btn_eliminar_todo.place(x=320, y=630, width=280, height=45)

        except Error as e:
            messagebox.showerror("Error", f"Error al obtener las ventas: {e}")

    def abrir_cajon_dinero(self, nombre_impresora=None):
        """Envía el pulso eléctrico ESC/POS a la impresora térmica para abrir la caja registradora."""
        if not WIN32_DISPONIBLE:
            print("Aviso: pywin32 no está instalado; no se puede abrir el cajón.")
            return

        try:
            # 1. Si no se pasa impresora, intentamos leerla de la tabla configuracion
            if not nombre_impresora:
                conn = self.conectar_db()
                if conn:
                    cursor = conn.cursor()
                    cursor.execute("PRAGMA table_info(configuracion)")
                    cols = [c[1] for c in cursor.fetchall()]
                    if "impresora_tickets" in cols:
                        cursor.execute("SELECT impresora_tickets FROM configuracion LIMIT 1")
                        fila = cursor.fetchone()
                        if fila and fila[0]:
                            nombre_impresora = fila[0]
                    conn.close()

            # 2. Si sigue vacía, usamos la impresora predeterminada de Windows
            if not nombre_impresora:
                nombre_impresora = win32print.GetDefaultPrinter()

            # 3. Comando estándar ESC/POS para abrir gaveta (Pin 2 y Pin 5 por compatibilidad universal)
            comando_pin2 = b"\x1b\x70\x00\x19\xfa"
            comando_pin5 = b"\x1b\x70\x01\x19\xfa"

            hPrinter = win32print.OpenPrinter(nombre_impresora)
            try:
                hJob = win32print.StartDocPrinter(hPrinter, 1, ("Abrir Cajon POS", None, "RAW"))
                try:
                    win32print.StartPagePrinter(hPrinter)
                    win32print.WritePrinter(hPrinter, comando_pin2)
                    win32print.WritePrinter(hPrinter, comando_pin5)
                    win32print.EndPagePrinter(hPrinter)
                finally:
                    win32print.EndDocPrinter(hPrinter)
            finally:
                win32print.ClosePrinter(hPrinter)

        except Exception as e:
            print(f"No se pudo accionar la caja registradora: {e}")

    def generar_factura_pdf(
        self, total_venta, cliente, mostrar_automatico=True, forzar_formato=None, imprimir_directo=False
    ):
        """Genera la factura en PDF en ruta segura, acciona la caja registradora e imprime/muestra."""
        try:
            # RUTA SEGURA EN APPDATA (Evita errores de permisos en Windows al instalar)
            carpeta_facturas = GestorRutas.obtener_ruta_datos("facturas")
            os.makedirs(carpeta_facturas, exist_ok=True)
            factura_path = os.path.join(carpeta_facturas, f"Factura_{self.numero_factura}.pdf")

            # VALORES POR DEFECTO POR SEGURIDAD
            empresa_nombre = "Mini Market Version 1.0"
            empresa_direccion = "Calle Mexico #31 Buenos Aires de Herrera"
            empresa_telefono = "829-532-4348"
            empresa_email = "marinovargas289@gmail.com"
            empresa_website = "www.marketsystem.com"
            tipo_papel = "carta"
            impresora_configurada = None

            # LEEMOS CONFIGURACIÓN DESDE LA BASE DE DATOS
            try:
                conn = self.conectar_db()
                if conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        "SELECT name FROM sqlite_master WHERE type='table' AND name='configuracion'"
                    )
                    if cursor.fetchone():
                        cursor.execute("PRAGMA table_info(configuracion)")
                        columnas = [info[1] for info in cursor.fetchall()]

                        cursor.execute("SELECT * FROM configuracion LIMIT 1")
                        res = cursor.fetchone()
                        if res:
                            if "nombre_negocio" in columnas:
                                empresa_nombre = res[columnas.index("nombre_negocio")] or empresa_nombre
                            elif "nombre" in columnas:
                                empresa_nombre = res[columnas.index("nombre")] or empresa_nombre

                            if "direccion" in columnas:
                                empresa_direccion = res[columnas.index("direccion")] or empresa_direccion
                            if "telefono" in columnas:
                                empresa_telefono = res[columnas.index("telefono")] or empresa_telefono
                            if "email" in columnas:
                                empresa_email = res[columnas.index("email")] or empresa_email
                            if "website" in columnas:
                                empresa_website = res[columnas.index("website")] or empresa_website
                            if "impresora_tickets" in columnas:
                                impresora_configurada = res[columnas.index("impresora_tickets")]
                            if "tipo_papel" in columnas and not forzar_formato:
                                tp = res[columnas.index("tipo_papel")]
                                if tp and any(x in str(tp).lower() for x in ["70mm", "80mm", "3 1/8", "termico"]):
                                    tipo_papel = "termico"
                    conn.close()
            except Exception as db_err:
                print("Usando valores por defecto para el membrete:", db_err)

            # SI SE FORZÓ UN FORMATO DESDE EL MODAL DE PAGO, LO USAMOS DIRECTAMENTE
            if forzar_formato:
                if any(x in str(forzar_formato).lower() for x in ["70mm", "80mm", "3 1/8", "termico"]):
                    tipo_papel = "termico"
                else:
                    tipo_papel = "carta"

            # CONFIGURACIÓN DE TAMAÑOS DE PÁGINA
            if tipo_papel and tipo_papel.lower() == "termico":
                ancho_termico = 198.425
                alto_termico = 600
                c = canvas.Canvas(factura_path, pagesize=(ancho_termico, alto_termico))

                y = 580
                c.setFont("Helvetica-Bold", 10)
                c.drawCentredString(ancho_termico / 2, y, str(empresa_nombre))

                y -= 12
                c.setFont("Helvetica", 7)
                c.drawCentredString(ancho_termico / 2, y, f"Dir: {empresa_direccion}")
                y -= 10
                c.drawCentredString(ancho_termico / 2, y, f"Tel: {empresa_telefono}")

                y -= 12
                c.line(5, y, ancho_termico - 5, y)

                y -= 12
                c.drawString(5, y, f"Factura #: {self.numero_factura}")
                y -= 10
                c.drawString(5, y, f"Fecha: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}")
                y -= 10
                c.drawString(5, y, f"Cliente: {cliente}")

                y -= 12
                c.line(5, y, ancho_termico - 5, y)

                y -= 12
                c.setFont("Helvetica-Bold", 6)
                c.drawString(5, y, "Prod")
                c.drawString(95, y, "Cant")
                c.drawString(115, y, "Neto")
                c.drawString(142, y, "ITBIS")
                c.drawString(170, y, "Total")

                y -= 10
                c.setFont("Helvetica", 6)
                
                subtotal_general = 0
                itbis_general = 0

                for item in self.productos_seleccionados:
                    factura, cliente_item, producto, precio, cantidad, total, costo = item
                    tasa_itbis = 18.0
                    try:
                        conn_db = self.conectar_db()
                        if conn_db:
                            cur_db = conn_db.cursor()
                            cur_db.execute("SELECT itbis FROM articulos WHERE articulo = ? OR nombre = ?", (producto, producto))
                            res_itbis = cur_db.fetchone()
                            if res_itbis and res_itbis[0] is not None:
                                tasa_itbis = float(res_itbis[0])
                            conn_db.close()
                    except Exception:
                        pass

                    factor = tasa_itbis / 100.0
                    if factor > 0:
                        neto_unitario = precio / (1 + factor)
                        itb_unitario = neto_unitario * factor
                    else:
                        neto_unitario = precio
                        itb_unitario = 0.0

                    neto_linea = neto_unitario * cantidad
                    itb_linea = itb_unitario * cantidad
                    total_linea = precio * cantidad

                    subtotal_general += neto_linea
                    itbis_general += itb_linea

                    c.drawString(5, y, str(producto)[:14])
                    c.drawString(98, y, str(cantidad))
                    c.drawString(115, y, f"{neto_linea:.1f}")
                    c.drawString(142, y, f"{itb_linea:.1f}")
                    c.drawString(170, y, f"{total_linea:.1f}")
                    y -= 10

                y -= 5
                c.line(5, y, ancho_termico - 5, y)
                y -= 10
                c.setFont("Helvetica", 7)
                c.drawString(5, y, f"Subtotal: ${subtotal_general:,.2f}")
                y -= 9
                c.drawString(5, y, f"ITBIS Total: ${itbis_general:,.2f}")
                y -= 11
                c.setFont("Helvetica-Bold", 8)
                total_con_impuesto = subtotal_general + itbis_general
                c.drawString(5, y, f"TOTAL: ${total_con_impuesto:,.2f}")

                y -= 18
                c.setFont("Helvetica", 7)
                c.drawCentredString(ancho_termico / 2, y, "¡Gracias por su compra!")

            else:
                # FORMATO CARTA TRADICIONAL (8.5 x 11 pulgadas)
                c = canvas.Canvas(factura_path, pagesize=letter)

                c.setFont("Helvetica-Bold", 18)
                c.setFillColor(colors.darkblue)
                c.drawCentredString(300, 750, "FACTURA DE VENTA")

                c.setFillColor(colors.black)
                c.setFont("Helvetica-Bold", 12)
                c.drawString(50, 710, f"{empresa_nombre}")

                c.setFont("Helvetica", 10)
                c.drawString(50, 690, f"Direccion: {empresa_direccion}")
                c.drawString(50, 675, f"Telefono: {empresa_telefono}")
                c.drawString(50, 660, f"Email: {empresa_email}")

                c.setLineWidth(0.5)
                c.setStrokeColor(colors.gray)
                c.line(50, 650, 550, 650)

                c.setFont("Helvetica", 10)
                c.drawString(50, 630, f"Numero de factura: {self.numero_factura}")
                c.drawString(50, 615, f"Fecha: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                c.drawString(350, 615, f"Atendido por: {self.usuario_actual}")

                c.line(50, 600, 550, 600)
                c.drawString(50, 580, f"Cliente: {cliente}")

                y_offset = 550
                c.setFont("Helvetica-Bold", 10)
                c.drawString(50, y_offset, "Producto")
                c.drawString(240, y_offset, "Cantidad")
                c.drawString(310, y_offset, "P. Neto")
                c.drawString(390, y_offset, "ITBIS")
                c.drawString(470, y_offset, "Total")

                c.line(50, y_offset - 5, 550, y_offset - 5)
                y_offset -= 20
                c.setFont("Helvetica", 10)

                subtotal_general = 0
                itbis_general = 0

                for item in self.productos_seleccionados:
                    factura, cliente_item, producto, precio, cantidad, total, costo = item
                    tasa_itbis = 18.0
                    try:
                        conn_db = self.conectar_db()
                        if conn_db:
                            cur_db = conn_db.cursor()
                            cur_db.execute("SELECT itbis FROM articulos WHERE articulo = ? OR nombre = ?", (producto, producto))
                            res_itbis = cur_db.fetchone()
                            if res_itbis and res_itbis[0] is not None:
                                tasa_itbis = float(res_itbis[0])
                            conn_db.close()
                    except Exception:
                        pass

                    factor = tasa_itbis / 100.0
                    if factor > 0:
                        neto_unitario = precio / (1 + factor)
                        itb_unitario = neto_unitario * factor
                    else:
                        neto_unitario = precio
                        itb_unitario = 0.0

                    neto_linea = neto_unitario * cantidad
                    itb_linea = itb_unitario * cantidad
                    total_linea = precio * cantidad

                    subtotal_general += neto_linea
                    itbis_general += itb_linea

                    c.drawString(50, y_offset, str(producto))
                    c.drawString(240, y_offset, str(cantidad))
                    c.drawString(310, y_offset, f"${neto_linea:,.2f}")
                    texto_itbis = f"${itb_linea:,.2f} ({int(tasa_itbis)}%)" if itb_linea > 0 else "$0.00 (0%)"
                    c.drawString(390, y_offset, texto_itbis)
                    c.drawString(470, y_offset, f"${total_linea:,.2f}")
                    y_offset -= 18

                y_offset -= 10
                c.line(50, y_offset, 550, y_offset)
                y_offset -= 20

                c.setFont("Helvetica", 11)
                c.drawString(350, y_offset, f"Subtotal: ${subtotal_general:,.2f}")
                y_offset -= 16
                c.drawString(350, y_offset, f"Total ITBIS: ${itbis_general:,.2f}")
                y_offset -= 20

                c.setFont("Helvetica-Bold", 12)
                c.setFillColor(colors.darkblue)
                total_con_impuesto = subtotal_general + itbis_general
                c.drawString(350, y_offset, f"TOTAL A PAGAR: ${total_con_impuesto:,.2f}")

                c.setFillColor(colors.black)
                y_offset -= 35
                c.line(50, y_offset, 550, y_offset)

                c.setFont("Helvetica-Bold", 13)
                c.drawString(150, y_offset - 25, "Gracias por su Compra, Vuelva Pronto!")

            c.save()

            # 1. ENVIAR A IMPRIMIR DIRECTO Y ABRIR CAJA SI ESTÁ ACTIVO
            if imprimir_directo:
                self.abrir_cajon_dinero(impresora_configurada)
                if WIN32_DISPONIBLE:
                    win32api.ShellExecute(0, "print", os.path.abspath(factura_path), None, ".", 0)

            # 2. MOSTRAR EL PDF SI CORRESPONDE
            if mostrar_automatico:
                messagebox.showinfo(
                    "Factura generada",
                    f"Venta completada y factura guardada en:\n{factura_path}",
                )
                os.startfile(os.path.abspath(factura_path))

        except Exception as e:
            messagebox.showerror("Error", f"No se pudo generar la factura: {e}")

    def set_usuario(self, usuario):
        if usuario:
            self.usuario_actual = usuario
    
    def widgets(self):
        LabelFrame_ventas = tk.LabelFrame(self, font="sans 12 bold", bg="#C6D9E3")
        LabelFrame_ventas.pack(side=tk.TOP, fill=tk.X, padx=25, pady=20)
        LabelFrame_ventas.config(height=180)
        LabelFrame_ventas.pack_propagate(False)

        label_cliente = tk.Label(LabelFrame_ventas, text="Cliente:", font="sans 14 bold", bg="#C6D9E3")
        label_cliente.place(x=10, y=11)
        self.entry_cliente = ttk.Combobox(LabelFrame_ventas, font="sans 14 bold")
        self.entry_cliente.place(x=120, y=8, width=260, height=40)
        self.entry_cliente.bind('<KeyRelease>', self._filtrar_clientes)

        label_producto = tk.Label(LabelFrame_ventas, text="Producto:", font="sans 14 bold", bg="#C6D9E3")
        label_producto.place(x=10, y=70)
        self.entry_producto = ttk.Combobox(LabelFrame_ventas, font="sans 14 bold")
        self.entry_producto.place(x=120, y=64, width=260, height=40)
        self.entry_producto.bind('<KeyRelease>', self.filtrar_productos)
        self.entry_producto.bind("<Return>", self.procesar_codigo_escaner_o_pagar)
        self.entry_producto.bind('<<ComboboxSelected>>', self.actualizar_stock)

        label_cantidad = tk.Label(LabelFrame_ventas, text="Cantidad:", font="sans 14 bold", bg="#C6D9E3")
        label_cantidad.place(x=500, y=11)
        self.entry_cantidad = ttk.Entry(LabelFrame_ventas, font="sans 14 bold")
        self.entry_cantidad.place(x=610, y=8, width=100, height=40)

        self.label_stock = tk.Label(LabelFrame_ventas, text="Stock:", font="sans 14 bold", bg="#C6D9E3")
        self.label_stock.place(x=500, y=70)

        label_factura = tk.Label(LabelFrame_ventas, text="No. de Factura:", font="sans 14 bold", bg="#C6D9E3")
        label_factura.place(x=750, y=11)
        self.lebel_numero_factura = tk.Label(LabelFrame_ventas, text=f"{self.numero_factura}", font="sans 14 bold", bg="#C6D9E3")
        self.lebel_numero_factura.place(x=950, y=11)

        boton_agregar = tk.Button(LabelFrame_ventas, text="Agregar Articulo", font="sans 14 bold", command=self.agregar_articulo)
        boton_agregar.place(x=90, y=120, width=200, height=40)

        boton_eliminar = tk.Button(LabelFrame_ventas, text="Eliminar Articulo", font="sans 14 bold", command=self.eliminar_articulo)
        boton_eliminar.place(x=310, y=120, width=200, height=40)

        boton_editar = tk.Button(LabelFrame_ventas, text="Editar Articulo", font="sans 14 bold", command=self.editar_articulo)
        boton_editar.place(x=530, y=120, width=200, height=40)

        boton_limpiar = tk.Button(LabelFrame_ventas, text="Limpiar Lista", font="sans 14 bold", command=self.limpiar_lista)
        boton_limpiar.place(x=750, y=120, width=200, height=40)

        treFrame = tk.Frame(self, bg="white")
        treFrame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=70, pady=10)

        scrol_y = ttk.Scrollbar(treFrame)
        scrol_y.pack(side=RIGHT, fill=Y)

        scrol_x = ttk.Scrollbar(treFrame, orient=HORIZONTAL)
        scrol_x.pack(side=BOTTOM, fill=X)

        self.tre = ttk.Treeview(treFrame, yscrollcommand=scrol_y.set, xscrollcommand=scrol_x.set, columns=("Factura", "Cliente", "Producto", "Precio", "Cantidad", "Total"), show="headings")
        self.tre.pack(expand=True, fill=BOTH)

        scrol_y.config(command=self.tre.yview)
        scrol_x.config(command=self.tre.xview)

        self.tre.heading("Factura", text="Factura")
        self.tre.heading("Cliente", text="Cliente")
        self.tre.heading("Producto", text="Producto")
        self.tre.heading("Precio", text="Precio")
        self.tre.heading("Cantidad", text="Cantidad")
        self.tre.heading("Total", text="Total")

        self.tre.column("Factura", width=80, anchor="center")
        self.tre.column("Cliente", width=180, anchor="center")
        self.tre.column("Producto", width=220, anchor="w")
        self.tre.column("Precio", width=100, anchor="center")
        self.tre.column("Cantidad", width=90, anchor="center")
        self.tre.column("Total", width=120, anchor="center")

        bottom_frame = tk.Frame(self, bg="#C6D9E3")
        bottom_frame.pack(side=tk.TOP, fill=tk.X, padx=70, pady=15)

        boton_pagar = tk.Button(bottom_frame, text="Pagar", font="sans 14 bold", command=self.realizar_pago)
        boton_pagar.pack(side=tk.LEFT, ipadx=25, ipady=2)

        boton_ver_ventas = tk.Button(bottom_frame, text="Ver Ventas Realizadas", font="sans 14 bold", command=self.ver_venta_realizada)
        boton_ver_ventas.pack(side=tk.LEFT, padx=20, ipadx=15, ipady=2)

        self.label_precio_total = tk.Label(bottom_frame, text="Precio a Pagar: $ 0", font="sans 18 bold", bg="#C6D9E3")
        self.label_precio_total.pack(side=tk.RIGHT, padx=10)

    def abrir_reporte_ventas(self):
        """Ventana independiente para Reporte de Ventas filtrado por Usuario y Fecha con Total Acumulado e Impresión PDF."""
        ventana_reporte = tk.Toplevel(self)
        ventana_reporte.title("Reporte General de Ventas")
        ventana_reporte.geometry("950x620+150+40")
        ventana_reporte.configure(bg="#C6D9E3")
        ventana_reporte.resizable(False, False)
        ventana_reporte.transient(self.master)
        ventana_reporte.grab_set()
        ventana_reporte.focus_set()
        ventana_reporte.lift()

        tk.Label(ventana_reporte, text="Reporte de Ventas por Usuario y Fecha", font=("Arial", 18, "bold"), bg="#C6D9E3", fg="#003366").place(x=30, y=20)

        # Filtros
        tk.Label(ventana_reporte, text="Filtrar por Vendedor:", font=("Arial", 11, "bold"), bg="#C6D9E3").place(x=30, y=75)
        combo_usuarios = ttk.Combobox(ventana_reporte, font=("Arial", 11), state="readonly")
        combo_usuarios.place(x=30, y=100, width=220, height=30)

        # Llenar combobox con usuarios de la base de datos SQLite de forma segura
        try:
            conn = self.conectar_db()
            if conn:
                c = conn.cursor()
                c.execute("PRAGMA table_info(usuarios)")
                cols_u = [col[1] for col in c.fetchall()]
                col_nombre_u = "username" if "username" in cols_u else ("usuario" if "usuario" in cols_u else None)

                if col_nombre_u:
                    c.execute(f"SELECT {col_nombre_u} FROM usuarios UNION SELECT DISTINCT usuario FROM ventas")
                else:
                    c.execute("SELECT DISTINCT usuario FROM ventas")

                usuarios_db = [row[0] for row in c.fetchall() if row[0]]
                conn.close()
                combo_usuarios['values'] = ["TODOS"] + usuarios_db
                combo_usuarios.current(0)
            else:
                combo_usuarios['values'] = ["TODOS"]
                combo_usuarios.current(0)
        except Exception:
            combo_usuarios['values'] = ["TODOS"]
            combo_usuarios.current(0)

        tk.Label(ventana_reporte, text="Fecha (YYYY-MM-DD):", font=("Arial", 11, "bold"), bg="#C6D9E3").place(x=270, y=75)
        entry_fecha_rep = ttk.Entry(ventana_reporte, font=("Arial", 11))
        entry_fecha_rep.place(x=270, y=100, width=180, height=30)
        entry_fecha_rep.insert(0, datetime.datetime.now().strftime("%Y-%m-%d"))

        # Tabla del reporte
        tree_frame_rep = tk.Frame(ventana_reporte)
        tree_frame_rep.place(x=30, y=150, width=890, height=340)

        scrol_y_rep = ttk.Scrollbar(tree_frame_rep)
        scrol_y_rep.pack(side=RIGHT, fill=Y)

        tree_rep = ttk.Treeview(tree_frame_rep, yscrollcommand=scrol_y_rep.set, columns=("Factura", "Cliente", "Producto", "Total", "Fecha", "Vendedor"), show="headings")
        tree_rep.pack(expand=True, fill=BOTH)
        scrol_y_rep.config(command=tree_rep.yview)

        tree_rep.heading("Factura", text="Factura")
        tree_rep.heading("Cliente", text="Cliente")
        tree_rep.heading("Producto", text="Producto")
        tree_rep.heading("Total", text="Total ($)")
        tree_rep.heading("Fecha", text="Fecha y Hora")
        tree_rep.heading("Vendedor", text="Realizado por (Usuario)")

        tree_rep.column("Factura", width=70, anchor="center")
        tree_rep.column("Cliente", width=170, anchor="center")
        tree_rep.column("Producto", width=190, anchor="center")
        tree_rep.column("Total", width=100, anchor="e")
        tree_rep.column("Fecha", width=150, anchor="center")
        tree_rep.column("Vendedor", width=140, anchor="center")

        lbl_total_acumulado = tk.Label(ventana_reporte, text="Total Acumulado: $0", font=("Arial", 14, "bold"), bg="#C6D9E3", fg="#003366")
        lbl_total_acumulado.place(x=30, y=515)

        def ejecutar_filtrado():
            for item in tree_rep.get_children():
                tree_rep.delete(item)

            sel_usuario = combo_usuarios.get()
            sel_fecha = entry_fecha_rep.get().strip()

            query = "SELECT factura, cliente, articulo, total, fecha, hora, usuario FROM ventas WHERE 1=1"
            params = []

            if sel_usuario and sel_usuario != "TODOS":
                query += " AND usuario = ?"
                params.append(sel_usuario)

            if sel_fecha:
                query += " AND fecha LIKE ?"
                params.append(f"%{sel_fecha}%")

            try:
                conn = self.conectar_db()
                if conn:
                    c = conn.cursor()
                    c.execute(query, params)
                    resultados = c.fetchall()
                    conn.close()

                    suma_acumulada = 0.0
                    for row in resultados:
                        factura, cliente, producto, total_val, fecha, hora, vend = row
                        fecha_hora = f"{fecha} {hora}"
                        tree_rep.insert("", "end", values=(factura, cliente, producto, f"{total_val:,.0f}", fecha_hora, vend))
                        suma_acumulada += float(total_val) if total_val else 0.0

                    lbl_total_acumulado.config(text=f"Total Acumulado: ${suma_acumulada:,.0f}")
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo filtrar el reporte en SQLite: {e}")

        def limpiar_filtros_rep():
            combo_usuarios.current(0)
            entry_fecha_rep.delete(0, tk.END)
            entry_fecha_rep.insert(0, datetime.datetime.now().strftime("%Y-%m-%d"))
            ejecutar_filtrado()

        def imprimir_pdf_reporte():
            sel_usuario = combo_usuarios.get()
            sel_fecha = entry_fecha_rep.get().strip()

            filas_visibles = [tree_rep.item(item)['values'] for item in tree_rep.get_children()]
            
            if not filas_visibles:
                messagebox.showwarning("Aviso", "No hay datos en la tabla para imprimir.")
                return

            try:
                os.makedirs("facturas", exist_ok=True)
                pdf_path = f"facturas/Reporte_Ventas_{sel_usuario}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
                
                c = canvas.Canvas(pdf_path, pagesize=letter)
                
                c.setFont("Helvetica-Bold", 16)
                c.setFillColor(colors.darkblue)
                c.drawCentredString(300, 750, "REPORTE GENERAL DE VENTAS")

                c.setFont("Helvetica", 11)
                c.setFillColor(colors.black)
                c.drawString(50, 715, f"Vendedor Filtrado: {sel_usuario}")
                c.drawString(50, 695, f"Fecha de Filtro: {sel_fecha if sel_fecha else 'Todas'}")
                c.drawString(350, 695, f"Generado el: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

                c.setLineWidth(0.5)
                c.setStrokeColor(colors.gray)
                c.line(50, 680, 550, 680)

                y_offset = 655
                c.setFont("Helvetica-Bold", 10)
                c.drawString(50, y_offset, "Factura")
                c.drawString(110, y_offset, "Cliente")
                c.drawString(250, y_offset, "Producto")
                c.drawString(380, y_offset, "Total ($)")
                c.drawString(450, y_offset, "Fecha y Hora")

                c.line(50, y_offset - 5, 550, y_offset - 5)
                y_offset -= 25
                c.setFont("Helvetica", 10)

                suma_pdf = 0.0
                for fila in filas_visibles:
                    factura, cliente, producto, total_str, fecha_hora, vendedor = fila
                    
                    if y_offset < 80:  
                        c.showPage()
                        y_offset = 750

                    c.drawString(50, y_offset, str(factura))
                    c.drawString(110, y_offset, str(cliente)[:20])
                    c.drawString(250, y_offset, str(producto)[:22])
                    c.drawString(380, y_offset, f"${total_str}")
                    c.drawString(450, y_offset, str(fecha_hora))

                    val_limpio = float(str(total_str).replace(",", ""))
                    suma_pdf += val_limpio
                    y_offset -= 20

                c.line(50, y_offset, 550, y_offset)
                y_offset -= 25

                c.setFont("Helvetica-Bold", 12)
                c.setFillColor(colors.darkblue)
                c.drawString(50, y_offset, f"Total Acumulado del Reporte: ${suma_pdf:,.0f}")

                c.save()

                messagebox.showinfo("Éxito", f"Reporte PDF generado correctamente en:\n{pdf_path}")
                os.startfile(os.path.abspath(pdf_path))

            except Exception as e:
                messagebox.showerror("Error", f"No se pudo generar el PDF del reporte: {e}")

        # Botones de Acción
        btn_filtrar_rep = tk.Button(ventana_reporte, text="Filtrar", font=("Arial", 11, "bold"), bg="#4CAF50", fg="white", command=ejecutar_filtrado)
        btn_filtrar_rep.place(x=470, y=98, width=90, height=34)

        btn_limpiar_rep = tk.Button(ventana_reporte, text="Ver Todos", font=("Arial", 11, "bold"), bg="#607D8B", fg="white", command=limpiar_filtros_rep)
        btn_limpiar_rep.place(x=570, y=98, width=100, height=34)

        btn_imprimir = tk.Button(ventana_reporte, text="Imprimir PDF", font=("Arial", 11, "bold"), bg="#FF9800", fg="white", command=imprimir_pdf_reporte)
        btn_imprimir.place(x=680, y=98, width=120, height=34)

        # Cargar datos por defecto al abrir
        ejecutar_filtrado()

    def procesar_codigo_escaner(self, event=None):
        """Busca el artículo mediante el código de barras escaneado y lo agrega automáticamente a la venta."""
        codigo_o_texto = self.entry_producto.get().strip()
        if not codigo_o_texto:
            return

        try:
            conn = self.conectar_db()
            if not conn:
                messagebox.showerror("Error", "No se pudo conectar a la base de datos.")
                return

            c = conn.cursor()
            # Búsqueda flexible por código exacto o nombre/artículo exacto en SQLite
            c.execute("""
                SELECT COALESCE(NULLIF(articulo, ''), nombre), precio, COALESCE(costo, 0), COALESCE(stock, 0)
                FROM articulos 
                WHERE TRIM(COALESCE(codigo, '')) = ? OR articulo = ? OR nombre = ?
            """, (codigo_o_texto, codigo_o_texto, codigo_o_texto))
            resultado = c.fetchone()

            if resultado is None:
                # Búsqueda aproximada con LIKE usando ? y pasando los comodines en la tupla
                c.execute("""
                    SELECT COALESCE(NULLIF(articulo, ''), nombre), precio, COALESCE(costo, 0), COALESCE(stock, 0)
                    FROM articulos 
                    WHERE codigo LIKE ? OR articulo LIKE ? OR nombre LIKE ?
                """, (f"%{codigo_o_texto}%", f"%{codigo_o_texto}%", f"%{codigo_o_texto}%"))
                resultado = c.fetchone()

            conn.close()

            if resultado is None:
                messagebox.showerror("Error", f"No se encontró ningún producto con el código o nombre: '{codigo_o_texto}'")
                return

            producto, precio, costo, stock = resultado

            if stock <= 0:
                messagebox.showerror("Stock Agotado", f"El producto '{producto}' no tiene stock disponible.")
                return

            cliente = self.entry_cliente.get().strip()
            if not cliente:
                cliente = "Cliente General"

            cantidad = 1
            total = precio * cantidad

            # Verificar si el producto ya está en la lista visual para sumarle cantidad o insertarlo
            encontrado = False
            for item in self.tre.get_children():
                valores = self.tre.item(item)["values"]
                if valores[2] == producto:
                    cantidad_actual = int(valores[4])
                    nueva_cantidad = cantidad_actual + 1
                    if nueva_cantidad > stock:
                        messagebox.showerror("Error", f"Stock insuficiente. Solo hay {stock} unidades disponibles.")
                        return

                    nuevo_total = precio * nueva_cantidad
                    self.tre.item(item, values=(self.numero_factura, cliente, producto, f"{precio:,.0f}", nueva_cantidad, f"{nuevo_total:,.0f}"))

                    # Actualizar lista interna
                    for idx, prod_sel in enumerate(self.productos_seleccionados):
                        if prod_sel[2] == producto:
                            self.productos_seleccionados[idx] = (self.numero_factura, cliente, producto, precio, nueva_cantidad, f"{nuevo_total:,.0f}", costo)
                            break
                    encontrado = True
                    break

            if not encontrado:
                self.tre.insert("", "end", values=(self.numero_factura, cliente, producto, f"{precio:,.0f}", cantidad, f"{total:,.0f}"))
                self.productos_seleccionados.append((self.numero_factura, cliente, producto, precio, cantidad, f"{total:,.0f}", costo))

            self.entry_producto.set('')
            self.calcular_precio_total()
            self.actualizar_stock()
            self.entry_producto.focus_set()

        except Error as e:
            print("Error al procesar el escaneo en SQLite:", e)

    def procesar_codigo_escaner_o_pagar(self, event=None):
        """Método auxiliar para que al presionar Enter en el producto se procese el código de barras o escaneo automáticamente."""
        self.procesar_codigo_escaner()

    def finalizar_ciclo_venta(self):
        self.numero_factura += 1
        if hasattr(self, 'lebel_numero_factura'):
            self.lebel_numero_factura.config(text=str(self.numero_factura))
        self.productos_seleccionados = []
        self.limpiar_campos()

    def ver_modulo_ventas(self):
        # Actualizamos productos, clientes y número de factura al entrar al módulo
        self.cargar_productos()
        self.cargar_clientes()
        self.numero_factura = self.obtener_numero_factura_actual()
        if hasattr(self, 'lebel_numero_factura'):
            self.lebel_numero_factura.config(text=str(self.numero_factura))

    