import sqlite3
import tkinter as tk
from tkinter import *
from tkinter import ttk, messagebox
from conexion import conectar_db as conectar_db_global

class Clientes(tk.Frame):
    def __init__(self, padre):
        super().__init__(padre)
        self.configure(bg="#C6D9E3") # Fondo del Frame principal
        
        self.widgets()
        self.cargar_registro()

    def conectar_db(self):
        """Conecta a la base de datos centralizada para gestionar clientes."""
        try:
            conexion = conectar_db_global()
            return conexion
        except Exception as e:
            print(f"Error de conexión a SQLite en Clientes: {e}")
            return None

    def widgets(self):
        # 1. Panel izquierdo fijo para el formulario (usando pack en lugar de grid)
        self.labelframe = tk.LabelFrame(self, text=" Clientes", font="sans 20 bold", bg="#C6D9E3")
        self.labelframe.pack(side=LEFT, fill=Y, padx=20, pady=20)
        self.labelframe.config(width=280)
        self.labelframe.pack_propagate(False) # Mantiene el ancho fijo del panel izquierdo

        # Elementos hijos colocados dentro de 'self.labelframe' con .place()
        lblnombre = tk.Label(self.labelframe, text="Nombre:", font="sans 12 bold", bg="#C6D9E3")
        lblnombre.place(x=15, y=10)
        self.nombre = tk.Entry(self.labelframe, font="sans 11 bold", bg="white")
        self.nombre.place(x=15, y=35, width=240, height=30)

        lblcedula = tk.Label(self.labelframe, text="Cedula:", font="sans 12 bold", bg="#C6D9E3")
        lblcedula.place(x=15, y=75)
        self.cedula = tk.Entry(self.labelframe, font="sans 11 bold", bg="white")
        self.cedula.place(x=15, y=100, width=240, height=30)

        lblcelular = tk.Label(self.labelframe, text="Celular:", font="sans 12 bold", bg="#C6D9E3")
        lblcelular.place(x=15, y=140)
        self.celular = tk.Entry(self.labelframe, font="sans 11 bold", bg="white")
        self.celular.place(x=15, y=165, width=240, height=30)

        lbldireccion = tk.Label(self.labelframe, text="Direccion:", font="sans 12 bold", bg="#C6D9E3")
        lbldireccion.place(x=15, y=205)
        self.direccion = tk.Entry(self.labelframe, font="sans 11 bold", bg="white")
        self.direccion.place(x=15, y=230, width=240, height=30)

        lblcorreo = tk.Label(self.labelframe, text="Correo:", font="sans 12 bold", bg="#C6D9E3")
        lblcorreo.place(x=15, y=270)
        self.correo = tk.Entry(self.labelframe, font="sans 11 bold", bg="white")
        self.correo.place(x=15, y=295, width=240, height=30)

        # Botones de acción
        btn1 = Button(self.labelframe, text="Ingresar", font="sans 14 bold", bg="#4CAF50", fg="white", command=self.registrar)
        btn1.place(x=15, y=345, width=240, height=38)

        btn2 = Button(self.labelframe, text="Modificar", font="sans 14 bold", bg="#FF9800", fg="black", command=self.modificar)
        btn2.place(x=15, y=395, width=240, height=38)

        btn3 = Button(self.labelframe, text="Eliminar", font="sans 14 bold", bg="#F44336", fg="white", command=self.eliminar)
        btn3.place(x=15, y=445, width=240, height=38)

        # 2. Contenedor para la tabla de clientes (Se expande automáticamente al maximizar con pack)
        treFrame = Frame(self, bg="white")
        treFrame.pack(side=RIGHT, fill=BOTH, expand=True, padx=(0, 20), pady=20)

        scrol_y = ttk.Scrollbar(treFrame)
        scrol_y.pack(side=RIGHT, fill=Y)

        scrol_x = ttk.Scrollbar(treFrame, orient=HORIZONTAL)
        scrol_x.pack(side=BOTTOM, fill=X)

        self.tre = ttk.Treeview(treFrame, yscrollcommand=scrol_y.set, xscrollcommand=scrol_x.set, height=40,
                                columns=("ID", "Nombre", "Cedula", "Celular", "Direccion", "Correo"), show="headings")
        self.tre.pack(expand=True, fill=BOTH)

        scrol_y.config(command=self.tre.yview)
        scrol_x.config(command=self.tre.xview)

        self.tre.heading("ID", text="ID")
        self.tre.heading("Nombre", text="Nombre")
        self.tre.heading("Cedula", text="Cedula")
        self.tre.heading("Celular", text="Celular")
        self.tre.heading("Direccion", text="Direccion")
        self.tre.heading("Correo", text="Correo")

        self.tre.column("ID", width=50, anchor="center")
        self.tre.column("Nombre", width=140, anchor="center")
        self.tre.column("Cedula", width=110, anchor="center")
        self.tre.column("Celular", width=110, anchor="center")
        self.tre.column("Direccion", width=160, anchor="center")
        self.tre.column("Correo", width=160, anchor="center")

    def validar_campos(self):
        if not self.nombre.get() or not self.cedula.get() or not self.celular.get() or not self.direccion.get() or not self.correo.get():
            messagebox.showerror("Error", "Todos los campos son requeridos.")
            return False
        return True

    def verificar_y_crear_tabla_clientes(self):
        """Crea la tabla de clientes en SQLite si todavía no existe"""
        try:
            conn = self.conectar_db()
            if conn:
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS clientes (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        nombre TEXT NOT NULL,
                        cedula TEXT,
                        celular TEXT,
                        direccion TEXT,
                        correo TEXT
                    )
                """)
                conn.commit()
                conn.close()
        except sqlite3.Error as e:
            print("Error al crear tabla clientes:", e)

    def registrar(self):
        if not self.validar_campos():
            return

        nombre = self.nombre.get()
        cedula = self.cedula.get()
        celular = self.celular.get()
        direccion = self.direccion.get()
        correo = self.correo.get()

        try:
            conn = self.conectar_db()
            if conn:
                cursor = conn.cursor()
                # En SQLite se usa '?' en lugar de '%s'
                cursor.execute("INSERT INTO clientes(nombre, cedula, celular, direccion, correo) VALUES (?, ?, ?, ?, ?)",
                               (nombre, cedula, celular, direccion, correo))
                conn.commit()
                conn.close()
                messagebox.showinfo("Éxito", "Cliente registrado correctamente.")
                self.limpiar_treeview()
                self.limpiar_campos()
                self.cargar_registro()
        except sqlite3.Error as e:
            messagebox.showerror("Error", f"No se pudo registrar el cliente en SQLite: {e}")

    def cargar_registro(self):
        for item in self.tre.get_children():
            self.tre.delete(item)
        try:
            conn = self.conectar_db()
            if conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM clientes")
                rows = cursor.fetchall()
                for row in rows:
                    self.tre.insert("", "end", values=row)
                conn.close()
        except sqlite3.Error as e:
            messagebox.showerror("Error", f"No se pudieron cargar los registros desde SQLite: {e}")

    def limpiar_treeview(self):
        for item in self.tre.get_children():
            self.tre.delete(item)

    def limpiar_campos(self):
        self.nombre.delete(0, END)
        self.cedula.delete(0, END)
        self.celular.delete(0, END)
        self.direccion.delete(0, END)
        self.correo.delete(0, END)

    def eliminar(self):
        seleccion = self.tre.selection()
        if not seleccion:
            messagebox.showerror("Error", "Por favor seleccione un cliente para eliminar.")
            return

        item = seleccion[0]
        id_cliente = self.tre.item(item, "values")[0]
        nombre_cliente = self.tre.item(item, "values")[1]

        if messagebox.askyesno("Confirmar", f"¿Está seguro de eliminar al cliente '{nombre_cliente}'?"):
            try:
                conn = self.conectar_db()
                if conn:
                    cursor = conn.cursor()
                    
                    cursor.execute("DELETE FROM clientes WHERE id = ?", (id_cliente,))
                    
                    # En SQLite no es necesario reiniciar el auto_increment manualmente, pero se puede conservar la lógica o simplificar
                    conn.commit()
                    conn.close()

                    messagebox.showinfo("Éxito", "Cliente eliminado correctamente.")
                    self.cargar_registro()
            except sqlite3.Error as e:
                messagebox.showerror("Error", f"No se pudo eliminar el cliente en SQLite: {e}")

    def modificar(self):
        if not self.tre.selection():
            messagebox.showerror("Error", "Por favor seleccione un cliente para modificar.")
            return
        
        item = self.tre.selection()[0]
        id_cliente = self.tre.item(item, "values")[0]

        nombre_actual = self.tre.item(item, "values")[1]
        cedula_actual = self.tre.item(item, "values")[2]
        celular_actual = self.tre.item(item, "values")[3]
        direccion_actual = self.tre.item(item, "values")[4]
        correo_actual = self.tre.item(item, "values")[5]

        top_modificar = Toplevel(self)
        top_modificar.title("Modificar cliente")
        top_modificar.geometry("400x400+400+50")
        top_modificar.config(bg="#C6D9E3")
        top_modificar.resizable(False, False)
        top_modificar.transient(self.master)
        top_modificar.grab_set()
        top_modificar.focus_set()
        top_modificar.lift()

        # Se añadió un padding superior mayor en la primera fila para bajar todo el bloque
        tk.Label(top_modificar, text="Nombre:", font="sans 12 bold", bg="#C6D9E3").grid(row=0, column=0, padx=10, pady=(20, 8), sticky="w")
        nombre_nuevo = tk.Entry(top_modificar, font="sans 12")
        nombre_nuevo.insert(0, nombre_actual)
        nombre_nuevo.grid(row=0, column=1, padx=10, pady=(20, 8))

        tk.Label(top_modificar, text="Cedula:", font="sans 12 bold", bg="#C6D9E3").grid(row=1, column=0, padx=10, pady=8, sticky="w")
        cedula_nuevo = tk.Entry(top_modificar, font="sans 12")
        cedula_nuevo.insert(0, cedula_actual)
        cedula_nuevo.grid(row=1, column=1, padx=10, pady=8)

        tk.Label(top_modificar, text="Celular:", font="sans 12 bold", bg="#C6D9E3").grid(row=2, column=0, padx=10, pady=8, sticky="w")
        celular_nuevo = tk.Entry(top_modificar, font="sans 12")
        celular_nuevo.insert(0, celular_actual)
        celular_nuevo.grid(row=2, column=1, padx=10, pady=8)

        tk.Label(top_modificar, text="Direccion:", font="sans 12 bold", bg="#C6D9E3").grid(row=3, column=0, padx=10, pady=8, sticky="w")
        direccion_nuevo = tk.Entry(top_modificar, font="sans 12")
        direccion_nuevo.insert(0, direccion_actual)
        direccion_nuevo.grid(row=3, column=1, padx=10, pady=8)

        tk.Label(top_modificar, text="Correo:", font="sans 12 bold", bg="#C6D9E3").grid(row=4, column=0, padx=10, pady=8, sticky="w")
        correo_nuevo = tk.Entry(top_modificar, font="sans 12")
        correo_nuevo.insert(0, correo_actual)
        correo_nuevo.grid(row=4, column=1, padx=10, pady=8)

        def guardar_modificaciones():
            nuevo_nombre = nombre_nuevo.get()
            nueva_cedula = cedula_nuevo.get()
            nuevo_celular = celular_nuevo.get()
            nueva_direccion = direccion_nuevo.get()
            nuevo_correo  = correo_nuevo.get()

            try:
                conn = self.conectar_db()
                if conn:
                    cursor = conn.cursor()
                    cursor.execute("""UPDATE clientes SET nombre = ?, cedula = ?, celular = ?, direccion = ?, correo = ? WHERE id = ?""",
                                   (nuevo_nombre, nueva_cedula, nuevo_celular, nueva_direccion, nuevo_correo, id_cliente))

                    conn.commit()
                    conn.close()
                    messagebox.showinfo("Éxito", "Cliente modificado correctamente.")
                    self.cargar_registro()
                    top_modificar.destroy()
            except sqlite3.Error as e:
                messagebox.showerror("Error", f"No se pudo modificar el cliente en SQLite: {e}")

        # Se ajustó la posición 'y' del botón ligeramente para acompañar el desplazamiento de los campos
        btn_guardar = tk.Button(top_modificar, text="Guardar cambios", command=guardar_modificaciones, font="sans 12 bold", bg="#4CAF50", fg="white")
        btn_guardar.place(x=110, y=320, width=180, height=40)

        