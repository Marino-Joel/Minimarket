import mysql.connector
from mysql.connector import Error
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import os
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from conexion import conectar_db as conectar_db_global

class ReporteDeVentas(tk.Frame):
    def __init__(self, padre, controlador):
        super().__init__(padre)
        self.grid(row=0, column=0, sticky="nsew")
        self.controlador = controlador
        self.configure(bg="#C6D9E3")
        
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        self.widgets()
        self.cargar_reporte()

    def conectar_db(self):
        """Conecta a la base de datos centralizada para consultar los reportes de ventas."""
        try:
            conexion = conectar_db_global()
            return conexion
        except Exception as e:
            print(f"Error de conexión a SQLite en Reporte de Ventas: {e}")
            return None

    def widgets(self):
        # Marco principal contenedor
        frame_principal = tk.Frame(self, bg="#FFFFFF", highlightbackground="#000000", highlightthickness=1)
        frame_principal.place(relx=0.5, rely=0.5, width=880, height=550, anchor="center")

        # Título
        tk.Label(frame_principal, text="Reporte General de Ventas", font=("Arial", 16, "bold"), bg="#FFFFFF", fg="#003366").place(x=30, y=20)

        # --- SECCIÓN DE FILTROS ---
        tk.Label(frame_principal, text="Filtrar por Usuario:", font=("Arial", 11, "bold"), bg="#FFFFFF").place(x=30, y=70)
        
        self.combo_usuarios = ttk.Combobox(frame_principal, font=("Arial", 11), state="readonly")
        self.combo_usuarios.place(x=30, y=95, width=170, height=30)
        self.llenar_combo_usuarios()

        tk.Label(frame_principal, text="Fecha (YYYY-MM-DD):", font=("Arial", 11, "bold"), bg="#FFFFFF").place(x=215, y=70)
        self.entry_fecha = ttk.Entry(frame_principal, font=("Arial", 11))
        self.entry_fecha.place(x=215, y=95, width=150, height=30)
        self.entry_fecha.insert(0, datetime.now().strftime("%Y-%m-%d"))

        # Botones de Filtro e Impresión
        btn_filtrar = tk.Button(frame_principal, text="Filtrar", font=("Arial", 10, "bold"), bg="#4CAF50", fg="white", command=self.cargar_reporte)
        btn_filtrar.place(x=380, y=94, width=80, height=32)

        btn_todos = tk.Button(frame_principal, text="Ver Todos", font=("Arial", 10, "bold"), bg="#607D8B", fg="white", command=self.limpiar_filtros)
        btn_todos.place(x=470, y=94, width=90, height=32)

        # Botón Imprimir PDF enlazado al modal de confirmación
        btn_imprimir_pdf = tk.Button(frame_principal, text="Imprimir PDF", font=("Arial", 10, "bold"), bg="#FF9800", fg="white", command=self.generar_e_imprimir_pdf)
        btn_imprimir_pdf.place(x=570, y=94, width=115, height=32)
        # --- TABLA (TREEVIEW) PARA MOSTRAR LAS VENTAS ---
        self.tabla = ttk.Treeview(frame_principal, columns=("ID", "Usuario", "Fecha", "Total"), show="headings", height=14)
        self.tabla.heading("ID", text="ID Venta")
        self.tabla.heading("Usuario", text="Usuario (Atendido por)")
        self.tabla.heading("Fecha", text="Fecha y Hora")
        self.tabla.heading("Total", text="Total Venta ($)")

        self.tabla.column("ID", width=80, anchor=tk.CENTER)
        self.tabla.column("Usuario", width=220, anchor=tk.W)
        self.tabla.column("Fecha", width=220, anchor=tk.CENTER)
        self.tabla.column("Total", width=150, anchor=tk.E)

        self.tabla.place(x=30, y=145, width=810, height=300)

        # --- ETIQUETA DE TOTAL ACUMULADO ---
        self.lbl_total_general = tk.Label(frame_principal, text="Total Acumulado: $0.00", font=("Arial", 13, "bold"), bg="#FFFFFF", fg="#003366")
        self.lbl_total_general.place(x=30, y=470)

    def llenar_combo_usuarios(self):
        try:
            conn = self.conectar_db()
            if conn:
                cursor = conn.cursor()
                cursor.execute("SELECT username FROM usuarios")
                usuarios = [row[0] for row in cursor.fetchall()]
                conn.close()
                self.combo_usuarios['values'] = ["TODOS"] + usuarios
                self.combo_usuarios.current(0)
        except Error as e:
            print("Error cargando usuarios en el combo desde MySQL:", e)

    def cargar_reporte(self):
        for row in self.tabla.get_children():
            self.tabla.delete(row)

        usuario_filtro = self.combo_usuarios.get()
        fecha_filtro = self.entry_fecha.get().strip()

        query = "SELECT factura, usuario, CONCAT(fecha, ' ', hora), total FROM ventas WHERE 1=1"
        params = []

        if usuario_filtro and usuario_filtro != "TODOS":
            query += " AND usuario = %s"
            params.append(usuario_filtro)

        if fecha_filtro:
            query += " AND fecha LIKE %s"
            params.append(f"%{fecha_filtro}%")

        try:
            conn = self.conectar_db()
            if conn:
                cursor = conn.cursor()
                cursor.execute(query, params)
                resultados = cursor.fetchall()
                conn.close()

                suma_total = 0.0
                for row in resultados:
                    self.tabla.insert("", tk.END, values=row)
                    suma_total += float(row[3]) if row[3] else 0.0

                self.lbl_total_general.config(text=f"Total Acumulado: ${suma_total:,.2f}")
        except Error as e:
            messagebox.showerror("Error", f"No se pudo cargar el reporte de ventas desde MySQL: {e}")

    def limpiar_filtros(self):
        self.combo_usuarios.current(0)
        self.entry_fecha.delete(0, tk.END)
        self.entry_fecha.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.cargar_reporte()

    def generar_e_imprimir_pdf(self):
      """Genera el PDF y muestra directamente el modal personalizado con opción de Imprimir o Cancelar"""
      try:
        os.makedirs("reportes", exist_ok=True)
        reporte_path = os.path.abspath("reportes/Reporte_Ventas.pdf")

        # Construcción del PDF con ReportLab
        c = canvas.Canvas(reporte_path, pagesize=letter)
        c.setFont("Helvetica-Bold", 16)
        c.setFillColor(colors.darkblue)
        c.drawString(50, 750, "Reporte General de Ventas - Mini Market")

        c.setFont("Helvetica", 10)
        c.setFillColor(colors.black)
        c.drawString(
            50,
            730,
            f"Fecha de emisión: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        )

        c.setLineWidth(0.5)
        c.line(50, 720, 560, 720)

        y = 690
        c.setFont("Helvetica-Bold", 10)
        c.drawString(50, y, "ID Factura")
        c.drawString(140, y, "Usuario")
        c.drawString(320, y, "Fecha y Hora")
        c.drawString(470, y, "Total ($)")

        y -= 15
        c.line(50, y, 560, y)
        y -= 20

        c.setFont("Helvetica", 9)
        suma_pdf = 0.0

        for item in self.tabla.get_children():
          val = self.tabla.item(item, "values")
          if y < 50:
            c.showPage()
            y = 750

          c.drawString(50, y, str(val[0]))
          c.drawString(140, y, str(val[1]))
          c.drawString(320, y, str(val[2]))
          c.drawRightString(540, y, f"${float(val[3]):,.2f}")

          suma_pdf += float(val[3]) if val[3] else 0.0
          y -= 18

        y -= 10
        c.line(50, y, 560, y)
        y -= 25

        c.setFont("Helvetica-Bold", 12)
        c.setFillColor(colors.darkblue)
        c.drawString(
            50, y, f"Total Acumulado del Reporte: ${suma_pdf:,.2f}"
        )

        c.save()

        # --- VENTANA MODAL PERSONALIZADA (Comienza aquí de una vez, sin messagebox previo) ---
        modal_reporte = tk.Toplevel(self)
        modal_reporte.title("Imprimir Reporte")
        modal_reporte.geometry("380x180+480+280")
        modal_reporte.config(bg="#C6D9E3")
        modal_reporte.resizable(False, False)
        modal_reporte.transient(self.master)
        modal_reporte.grab_set()
        modal_reporte.focus_set()
        modal_reporte.lift()

        tk.Label(
            modal_reporte,
            text="¡Reporte Generado con Éxito!",
            font=("Arial", 12, "bold"),
            bg="#C6D9E3",
            fg="#2E7D32",
        ).pack(pady=15)
        tk.Label(
            modal_reporte,
            text="¿Desea enviar este reporte a la impresora?",
            font=("Arial", 10, "bold"),
            bg="#C6D9E3",
        ).pack(pady=5)

        def accion_imprimir(event=None):
          modal_reporte.destroy()
          try:
            if os.name == "nt":  # Windows
              os.startfile(reporte_path, "print")
            else:
              import subprocess

              subprocess.run(["lpr", reporte_path])
          except Exception as ex:
            messagebox.showwarning(
                "Aviso",
                f"El reporte se guardó, pero hubo un problema al enviar a la"
                f" impresora: {ex}",
            )
          # Si le da a imprimir, envía a la impresora y NO abre el visor por pantalla.

        def accion_cancelar(event=None):
          modal_reporte.destroy()
          # Si le da a cancelar (No imprimir), NO imprime y abre el PDF en pantalla para que lo veas.
          os.startfile(reporte_path)

        frame_botones = tk.Frame(modal_reporte, bg="#C6D9E3")
        frame_botones.pack(pady=15)

        btn_imprimir = tk.Button(
            frame_botones,
            text="Imprimir",
            font=("Arial", 10, "bold"),
            bg="#4CAF50",
            fg="white",
            width=10,
            command=accion_imprimir,
        )
        btn_imprimir.pack(side=tk.LEFT, padx=10)

        btn_cancelar = tk.Button(
            frame_botones,
            text="Cancelar",
            font=("Arial", 10, "bold"),
            bg="#E53935",
            fg="white",
            width=10,
            command=accion_cancelar,
        )
        btn_cancelar.pack(side=tk.LEFT, padx=10)

        # Atajos: Enter para imprimir, Escape para cancelar
        modal_reporte.bind("<Return>", accion_imprimir)
        modal_reporte.bind("<Escape>", accion_cancelar)
        btn_imprimir.focus_set()

      except Exception as e:
        messagebox.showerror(
            "Error", f"No se pudo generar el reporte PDF: {e}"
        )