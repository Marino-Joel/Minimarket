import sqlite3
import tkinter as tk
from tkinter import *
from tkinter import ttk, messagebox
from conexion import conectar_db as conectar_db_global
import datetime

class Pedidos(tk.Frame):
    def __init__(self, padre):
        super().__init__(padre)
        self.configure(bg="#C6D9E3")
        self.widgets()
        self.cargar_clientes_productos()
        self.cargar_pedidos()

    def conectar_db(self):
        """Conecta a la base de datos centralizada para gestionar pedidos."""
        try:
            conexion = conectar_db_global()
            return conexion
        except Exception as e:
            print(f"Error de conexión a SQLite en Pedidos: {e}")
            return None

    def widgets(self):
        # 1. Contenedor del formulario (Panel Izquierdo fijo usando pack con side=LEFT)
        self.labelframe = tk.LabelFrame(self, text=" Gestión de Pedidos ", font="sans 16 bold", bg="#C6D9E3")
        self.labelframe.pack(side=LEFT, fill=Y, padx=20, pady=20)
        self.labelframe.config(width=320)
        self.labelframe.pack_propagate(False) # Evita que los elementos internos alteren el ancho fijo

        # Cliente
        lbl_cliente = tk.Label(self.labelframe, text="Cliente:", font="sans 12 bold", bg="#C6D9E3")
        lbl_cliente.place(x=15, y=20)
        self.combo_cliente = ttk.Combobox(self.labelframe, font="sans 12")
        self.combo_cliente.place(x=15, y=50, width=280, height=35)

        # Producto
        lbl_producto = tk.Label(self.labelframe, text="Producto:", font="sans 12 bold", bg="#C6D9E3")
        lbl_producto.place(x=15, y=100)
        self.combo_producto = ttk.Combobox(self.labelframe, font="sans 12")
        self.combo_producto.place(x=15, y=130, width=280, height=35)

        # Cantidad
        lbl_cantidad = tk.Label(self.labelframe, text="Cantidad:", font="sans 12 bold", bg="#C6D9E3")
        lbl_cantidad.place(x=15, y=180)
        self.entry_cantidad = tk.Entry(self.labelframe, font="sans 12 bold", bg="white")
        self.entry_cantidad.place(x=15, y=210, width=280, height=35)

        # Estado del pedido
        lbl_estado = tk.Label(self.labelframe, text="Estado:", font="sans 12 bold", bg="#C6D9E3")
        lbl_estado.place(x=15, y=260)
        self.combo_estado = ttk.Combobox(self.labelframe, font="sans 12", values=["Pendiente", "Despachado", "Entregado"])
        self.combo_estado.place(x=15, y=290, width=280, height=35)
        self.combo_estado.set("Pendiente")  # Valor por defecto

        # Botones de acción
        btn_registrar = Button(self.labelframe, text="Registrar Pedido", font="sans 12 bold", bg="#4CAF50", fg="white", command=self.registrar_pedido)
        btn_registrar.place(x=15, y=350, width=280, height=40)

        btn_despachar = Button(self.labelframe, text="Marcar como Despachado", font="sans 12 bold", bg="#FF9800", fg="white", command=self.despachar_pedido)
        btn_despachar.place(x=15, y=410, width=280, height=40)

        btn_eliminar = Button(self.labelframe, text="Eliminar Pedido", font="sans 12 bold", bg="#F44336", fg="white", command=self.eliminar_pedido)
        btn_eliminar.place(x=15, y=470, width=280, height=40)

        # 2. Contenedor para la Tabla / Visualización (Panel Derecho que se expande automáticamente al maximizar)
        treFrame = Frame(self, bg="white")
        treFrame.pack(side=RIGHT, fill=BOTH, expand=True, padx=(0, 20), pady=20)

        scrol_y = ttk.Scrollbar(treFrame)
        scrol_y.pack(side=RIGHT, fill=Y)

        scrol_x = ttk.Scrollbar(treFrame, orient=HORIZONTAL)
        scrol_x.pack(side=BOTTOM, fill=X)

        self.tre = ttk.Treeview(treFrame, yscrollcommand=scrol_y.set, xscrollcommand=scrol_x.set, 
                                columns=("ID", "Cliente", "Producto", "Cantidad", "Fecha", "Estado"), show="headings")
        self.tre.pack(expand=True, fill=BOTH)

        scrol_y.config(command=self.tre.yview)
        scrol_x.config(command=self.tre.xview)

        # Definir encabezados de la tabla
        self.tre.heading("ID", text="ID")
        self.tre.heading("Cliente", text="Cliente")
        self.tre.heading("Producto", text="Producto")
        self.tre.heading("Cantidad", text="Cantidad")
        self.tre.heading("Fecha", text="Fecha")
        self.tre.heading("Estado", text="Estado")

        # Ancho de columnas
        self.tre.column("ID", width=40, anchor="center")
        self.tre.column("Cliente", width=150, anchor="center")
        self.tre.column("Producto", width=150, anchor="center")
        self.tre.column("Cantidad", width=70, anchor="center")
        self.tre.column("Fecha", width=120, anchor="center")
        self.tre.column("Estado", width=100, anchor="center")

    def cargar_clientes_productos(self):
        """Carga los nombres de clientes y productos existentes para los menús desplegables"""
        try:
            conn = self.conectar_db()
            if conn:
                c = conn.cursor()
                
                # Cargar clientes
                c.execute("SELECT nombre FROM clientes")
                self.combo_cliente['values'] = [row[0] for row in c.fetchall()]

                # Cargar productos
                c.execute("SELECT articulo FROM articulos")
                self.combo_producto['values'] = [row[0] for row in c.fetchall()]
                
                conn.close()
        except sqlite3.Error as e:
            print("Aviso al cargar listas auxiliares desde SQLite:", e)

    def registrar_pedido(self):
        cliente = self.combo_cliente.get()
        producto = self.combo_producto.get()
        cantidad = self.entry_cantidad.get()
        estado = self.combo_estado.get()
        fecha_actual = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

        if not cliente or not producto or not cantidad:
            messagebox.showerror("Error", "Por favor completa todos los campos obligatorios.")
            return

        if not cantidad.isdigit() or int(cantidad) <= 0:
            messagebox.showerror("Error", "Ingrese una cantidad válida.")
            return

        try:
            conn = self.conectar_db()
            if conn:
                c = conn.cursor()
                # Asegurar tabla de pedidos en SQLite
                c.execute("""
                    CREATE TABLE IF NOT EXISTS pedidos (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        cliente TEXT,
                        producto TEXT,
                        cantidad INTEGER,
                        fecha TEXT,
                        estado TEXT
                    )
                """)
                c.execute("INSERT INTO pedidos (cliente, producto, cantidad, fecha, estado) VALUES (?, ?, ?, ?, ?)",
                          (cliente, producto, int(cantidad), fecha_actual, estado))
                conn.commit()
                conn.close()

            messagebox.showinfo("Éxito", "Pedido registrado correctamente.")
            self.limpiar_campos()
            self.cargar_pedidos()
        except sqlite3.Error as e:
            messagebox.showerror("Error", f"No se pudo registrar el pedido en SQLite: {e}")

    def cargar_pedidos(self):
        """Muestra los pedidos guardados en la base de datos dentro de la tabla"""
        for item in self.tre.get_children():
            self.tre.delete(item)
        try:
            conn = self.conectar_db()
            if conn:
                c = conn.cursor()
                # Verificar si la tabla existe en SQLite usando sqlite_master
                c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='pedidos'")
                if c.fetchone():
                    c.execute("SELECT * FROM pedidos")
                    for row in c.fetchall():
                        self.tre.insert("", "end", values=row)
                conn.close()
        except sqlite3.Error as e:
            print("Aviso al cargar pedidos desde SQLite:", e)

    def despachar_pedido(self):
        """Cambia el estado del pedido seleccionado a 'Despachado'"""
        seleccion = self.tre.selection()
        if not seleccion:
            messagebox.showerror("Error", "Por favor selecciona un pedido de la tabla.")
            return

        item_id = self.tre.item(seleccion[0])["values"][0]

        try:
            conn = self.conectar_db()
            if conn:
                c = conn.cursor()
                c.execute("UPDATE pedidos SET estado = 'Despachado' WHERE id = ?", (item_id,))
                conn.commit()
                conn.close()

            messagebox.showinfo("Éxito", "El pedido ha sido marcado como Despachado.")
            self.cargar_pedidos()
        except sqlite3.Error as e:
            messagebox.showerror("Error", f"No se pudo actualizar el estado en SQLite: {e}")

    def eliminar_pedido(self):
        """Elimina el pedido seleccionado de la base de datos"""
        seleccion = self.tre.selection()
        if not seleccion:
            messagebox.showerror("Error", "Por favor selecciona un pedido para eliminar.")
            return

        item_id = self.tre.item(seleccion[0])["values"][0]

        if messagebox.askyesno("Confirmar", "¿Estás seguro de eliminar este pedido?"):
            try:
                conn = self.conectar_db()
                if conn:
                    c = conn.cursor()
                    c.execute("DELETE FROM pedidos WHERE id = ?", (item_id,))
                    conn.commit()
                    conn.close()

                messagebox.showinfo("Éxito", "Pedido eliminado correctamente.")
                self.cargar_pedidos()
            except sqlite3.Error as e:
                messagebox.showerror("Error", f"No se pudo eliminar el pedido en SQLite: {e}")

    def limpiar_campos(self):
        self.combo_cliente.set("")
        self.combo_producto.set("")
        self.entry_cantidad.delete(0, END)
        self.combo_estado.set("Pendiente")