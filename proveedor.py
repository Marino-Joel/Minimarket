import sqlite3
import tkinter as tk
from tkinter import *
from tkinter import ttk, messagebox
from conexion import conectar_db as conectar_db_global

class Proveedor(tk.Frame):
    def __init__(self, padre):
        super().__init__(padre)
        self.configure(bg="#C6D9E3")
        self.widgets()
        self.cargar_registros()

    def conectar_db(self):
        """Conecta a la base de datos centralizada para gestionar proveedores."""
        try:
            conexion = conectar_db_global()
            return conexion
        except Exception as e:
            print(f"Error de conexión a SQLite en Proveedores: {e}")
            return None

    def widgets(self):
        # 1. Contenedor del formulario (Panel Izquierdo fijo usando pack con side=LEFT)
        self.labelframe = tk.LabelFrame(self, text=" Gestión de Proveedores ", font="sans 14 bold", bg="#C6D9E3")
        self.labelframe.pack(side=LEFT, fill=Y, padx=20, pady=20)
        self.labelframe.config(width=320)
        self.labelframe.pack_propagate(False)  # Mantiene el ancho fijo del panel izquierdo

        # Nombre Proveedor
        lbl_nombre = tk.Label(self.labelframe, text="Nombre Proveedor:", font="sans 11 bold", bg="#C6D9E3")
        lbl_nombre.place(x=15, y=10)
        self.nombre_proveedor = tk.Entry(self.labelframe, font="sans 11 bold", bg="white")
        self.nombre_proveedor.place(x=15, y=35, width=280, height=30)

        # Nombre Empresa
        lbl_empresa = tk.Label(self.labelframe, text="Nombre Empresa:", font="sans 11 bold", bg="#C6D9E3")
        lbl_empresa.place(x=15, y=70)
        self.nombre_empresa = tk.Entry(self.labelframe, font="sans 11 bold", bg="white")
        self.nombre_empresa.place(x=15, y=95, width=280, height=30)

        # Cédula / RNC
        lbl_documento = tk.Label(self.labelframe, text="Cédula / RNC:", font="sans 11 bold", bg="#C6D9E3")
        lbl_documento.place(x=15, y=130)
        self.documento = tk.Entry(self.labelframe, font="sans 11 bold", bg="white")
        self.documento.place(x=15, y=155, width=280, height=30)

        # Teléfono
        lbl_telefono = tk.Label(self.labelframe, text="Teléfono:", font="sans 11 bold", bg="#C6D9E3")
        lbl_telefono.place(x=15, y=190)
        self.telefono = tk.Entry(self.labelframe, font="sans 11 bold", bg="white")
        self.telefono.place(x=15, y=215, width=280, height=30)

        # Dirección
        lbl_direccion = tk.Label(self.labelframe, text="Dirección:", font="sans 11 bold", bg="#C6D9E3")
        lbl_direccion.place(x=15, y=250)
        self.direccion = tk.Entry(self.labelframe, font="sans 11 bold", bg="white")
        self.direccion.place(x=15, y=275, width=280, height=30)

        # Correo
        lbl_correo = tk.Label(self.labelframe, text="Correo:", font="sans 11 bold", bg="#C6D9E3")
        lbl_correo.place(x=15, y=310)
        self.correo = tk.Entry(self.labelframe, font="sans 11 bold", bg="white")
        self.correo.place(x=15, y=335, width=280, height=30)

        # Botones de acción
        btn_registrar = Button(self.labelframe, text="Registrar", font="sans 12 bold", bg="#4CAF50", fg="white", command=self.registrar_proveedor)
        btn_registrar.place(x=15, y=390, width=280, height=38)

        btn_modificar = Button(self.labelframe, text="Modificar", font="sans 12 bold", bg="#FF9800", fg="white", command=self.modificar_proveedor)
        btn_modificar.place(x=15, y=440, width=280, height=38)

        btn_eliminar = Button(self.labelframe, text="Eliminar", font="sans 12 bold", bg="#F44336", fg="white", command=self.eliminar_proveedor)
        btn_eliminar.place(x=15, y=490, width=280, height=38)

        # 2. Contenedor para la Tabla (Panel Derecho que se expande automáticamente al maximizar)
        treFrame = Frame(self, bg="white")
        treFrame.pack(side=RIGHT, fill=BOTH, expand=True, padx=(0, 20), pady=20)

        scrol_y = ttk.Scrollbar(treFrame)
        scrol_y.pack(side=RIGHT, fill=Y)

        scrol_x = ttk.Scrollbar(treFrame, orient=HORIZONTAL)
        scrol_x.pack(side=BOTTOM, fill=X)

        self.tre = ttk.Treeview(treFrame, yscrollcommand=scrol_y.set, xscrollcommand=scrol_x.set, 
                                columns=("id", "nombre proveedor", "nombre-empresa", "dedula/RNC", "telefono", "direccion", "correo"), show="headings")
        self.tre.pack(expand=True, fill=BOTH)

        scrol_y.config(command=self.tre.yview)
        scrol_x.config(command=self.tre.xview)

        # Definir encabezados de la tabla con los nombres solicitados
        self.tre.heading("id", text="ID")
        self.tre.heading("nombre proveedor", text="Nombre Proveedor")
        self.tre.heading("nombre-empresa", text="Empresa")
        self.tre.heading("dedula/RNC", text="Cédula/RNC")
        self.tre.heading("telefono", text="Teléfono")
        self.tre.heading("direccion", text="Dirección")
        self.tre.heading("correo", text="Correo")

        # Ancho de columnas
        self.tre.column("id", width=40, anchor="center")
        self.tre.column("nombre proveedor", width=120, anchor="center")
        self.tre.column("nombre-empresa", width=110, anchor="center")
        self.tre.column("dedula/RNC", width=90, anchor="center")
        self.tre.column("telefono", width=80, anchor="center")
        self.tre.column("direccion", width=120, anchor="center")
        self.tre.column("correo", width=130, anchor="center")

    def validar_campos(self):
        if not self.nombre_proveedor.get() or not self.nombre_empresa.get() or not self.documento.get() or not self.telefono.get() or not self.direccion.get() or not self.correo.get():
            messagebox.showerror("Error", "Todos los campos son obligatorios.")
            return False
        return True

    def registrar_proveedor(self):
        if not self.validar_campos():
            return

        n_prov = self.nombre_proveedor.get()
        n_emp = self.nombre_empresa.get()
        doc = self.documento.get()
        tel = self.telefono.get()
        dir_val = self.direccion.get()
        cor = self.correo.get()

        try:
            conn = self.conectar_db()
            if conn:
                c = conn.cursor()
                # En SQLite se usa '?' en lugar de '%s'
                c.execute("""
                    INSERT INTO proveedores (`nombre proveedor`, `nombre-empresa`, `dedula/RNC`, `telefono`, `direccion`, `correo`) 
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (n_prov, n_emp, doc, tel, dir_val, cor))
                conn.commit()
                conn.close()

            messagebox.showinfo("Éxito", "Proveedor registrado correctamente.")
            self.limpiar_campos()
            self.cargar_registros()
        except sqlite3.Error as e:
            messagebox.showerror("Error", f"No se pudo registrar el proveedor en SQLite: {e}")

    def cargar_registros(self):
        for item in self.tre.get_children():
            self.tre.delete(item)
        try:
            conn = self.conectar_db()
            if conn:
                c = conn.cursor()
                c.execute("SELECT * FROM proveedores")
                for row in c.fetchall():
                    self.tre.insert("", "end", values=row)
                conn.close()
        except sqlite3.Error as e:
            messagebox.showerror("Error", f"No se pudieron cargar los registros desde SQLite: {e}")

    def modificar_proveedor(self):
        seleccion = self.tre.selection()
        if not seleccion:
            messagebox.showerror("Error", "Por favor seleccione un proveedor para modificar.")
            return

        item = seleccion[0]
        valores = self.tre.item(item, "values")
        id_prov = valores[0]

        top_mod = Toplevel(self)
        top_mod.title("Modificar Proveedor")
        top_mod.geometry("350x520+450+80")
        top_mod.config(bg="#C6D9E3")
        top_mod.resizable(False, False)
        top_mod.transient(self.master)
        top_mod.grab_set()

        tk.Label(top_mod, text="Nombre Proveedor:", font="sans 11 bold", bg="#C6D9E3").place(x=20, y=15)
        e_prov = tk.Entry(top_mod, font="sans 11")
        e_prov.insert(0, valores[1])
        e_prov.place(x=20, y=40, width=300, height=30)

        tk.Label(top_mod, text="Nombre Empresa:", font="sans 11 bold", bg="#C6D9E3").place(x=20, y=80)
        e_emp = tk.Entry(top_mod, font="sans 11")
        e_emp.insert(0, valores[2])
        e_emp.place(x=20, y=105, width=300, height=30)

        tk.Label(top_mod, text="Cédula / RNC:", font="sans 11 bold", bg="#C6D9E3").place(x=20, y=145)
        e_doc = tk.Entry(top_mod, font="sans 11")
        e_doc.insert(0, valores[3])
        e_doc.place(x=20, y=170, width=300, height=30)

        tk.Label(top_mod, text="Teléfono:", font="sans 11 bold", bg="#C6D9E3").place(x=20, y=210)
        e_tel = tk.Entry(top_mod, font="sans 11")
        e_tel.insert(0, valores[4])
        e_tel.place(x=20, y=235, width=300, height=30)

        tk.Label(top_mod, text="Dirección:", font="sans 11 bold", bg="#C6D9E3").place(x=20, y=275)
        e_dir = tk.Entry(top_mod, font="sans 11")
        e_dir.insert(0, valores[5])
        e_dir.place(x=20, y=300, width=300, height=30)

        tk.Label(top_mod, text="Correo:", font="sans 11 bold", bg="#C6D9E3").place(x=20, y=340)
        e_cor = tk.Entry(top_mod, font="sans 11")
        e_cor.insert(0, valores[6])
        e_cor.place(x=20, y=365, width=300, height=30)

        def guardar_cambios():
            try:
                conn = self.conectar_db()
                if conn:
                    c = conn.cursor()
                    c.execute("""
                        UPDATE proveedores 
                        SET `nombre proveedor` = ?, `nombre-empresa` = ?, `dedula/RNC` = ?, `telefono` = ?, `direccion` = ?, `correo` = ? 
                        WHERE id = ?
                    """, (e_prov.get(), e_emp.get(), e_doc.get(), e_tel.get(), e_dir.get(), e_cor.get(), id_prov))
                    conn.commit()
                    conn.close()

                messagebox.showinfo("Éxito", "Proveedor modificado correctamente.")
                top_mod.destroy()
                self.cargar_registros()
            except sqlite3.Error as e:
                messagebox.showerror("Error", f"No se pudo actualizar en SQLite: {e}")

        btn_guardar = Button(top_mod, text="Guardar Cambios", font="sans 12 bold", bg="#4CAF50", fg="white", command=guardar_cambios)
        btn_guardar.place(x=20, y=430, width=300, height=40)

    def eliminar_proveedor(self):
        seleccion = self.tre.selection()
        if not seleccion:
            messagebox.showerror("Error", "Por favor seleccione un proveedor para eliminar.")
            return

        id_prov = self.tre.item(seleccion[0], "values")[0]

        if messagebox.askyesno("Confirmar", "¿Está seguro de eliminar este proveedor?"):
            try:
                conn = self.conectar_db()
                if conn:
                    c = conn.cursor()
                    c.execute("DELETE FROM proveedores WHERE id = ?", (id_prov,))
                    conn.commit()
                    conn.close()

                messagebox.showinfo("Éxito", "Proveedor eliminado correctamente.")
                self.cargar_registros()
            except sqlite3.Error as e:
                messagebox.showerror("Error", f"No se pudo eliminar en SQLite: {e}")

    def limpiar_campos(self):
        self.nombre_proveedor.delete(0, END)
        self.nombre_empresa.delete(0, END)
        self.documento.delete(0, END)
        self.telefono.delete(0, END)
        self.direccion.delete(0, END)
        self.correo.delete(0, END)