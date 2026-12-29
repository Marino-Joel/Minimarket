import os
import sqlite3
import sys
import tkinter as tk
from tkinter import messagebox

from clientes import Clientes
from conexion import conectar_db
from configuracion import Configuracion
from inicio import Inicio
from inventario import Inventario
from pedidos import Pedidos
from proveedor import Proveedor
from ventas import Ventas


class DashboardContainer(tk.Frame):

  def __init__(self, padre, controlador):
    super().__init__(padre)
    self.controlador = controlador
    self.configure(bg="#C6D9E3")

    # 1. Crear la barra superior de botones
    self.widgets()

    # 2. Contenedor para las pantallas que se expandirá automáticamente al maximizar
    self.content_frame = tk.Frame(self, bg="#C6D9E3")
    self.content_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
    self.content_frame.grid_rowconfigure(0, weight=1)
    self.content_frame.grid_columnconfigure(0, weight=1)

    # 3. Inicializar las pantallas interactivas dentro del área flexible
    self.frames = {}
    for i in (
        Inicio,
        Ventas,
        Inventario,
        Clientes,
        Pedidos,
        Proveedor,
        Configuracion,
    ):
      frame = i(self.content_frame)
      self.frames[i] = frame
      frame.config(bg="#C6D9E3", highlightbackground="gray", highlightthickness=1)
      frame.grid(row=0, column=0, sticky="nsew")

    # 4. Mostrar la pantalla de INICIO por defecto al arrancar
    self.show_frames(Inicio)

  def show_frames(self, container_cls):
    frame = self.frames[container_cls]
    frame.tkraise()

  def inicio(self):
    self.show_frames(Inicio)

  def ventas(self):
    usuario_actual = getattr(self.winfo_toplevel(), "usuario_actual", "Admin")
    if Ventas in self.frames:
      self.frames[Ventas].usuario_actual = usuario_actual
      if hasattr(self.frames[Ventas], "ver_modulo_ventas"):
        self.frames[Ventas].ver_modulo_ventas()
    self.show_frames(Ventas)

  def inventario(self):
    usuario_actual = getattr(self.winfo_toplevel(), "usuario_actual", "Admin")
    if Inventario in self.frames:
      rol_usuario = "Administrador"
      try:
        conn = conectar_db()
        if conn:
          c = conn.cursor()
          c.execute(
              "SELECT rol FROM usuarios WHERE username = ?", (usuario_actual,)
          )
          res = c.fetchone()
          conn.close()
          if res and res[0]:
            rol_usuario = res[0]
      except Exception as e:
        print("Error al verificar rol para inventario:", e)

      if hasattr(self.frames[Inventario], "aplicar_restricciones_rol"):
        self.frames[Inventario].aplicar_restricciones_rol(rol_usuario)
      elif hasattr(self.frames[Inventario], "verificar_permisos_rol"):
        self.frames[Inventario].verificar_permisos_rol()

    self.show_frames(Inventario)

  def clientes(self):
    self.show_frames(Clientes)

  def pedidos(self):
    self.show_frames(Pedidos)

  def proveedor(self):
    self.show_frames(Proveedor)

  def configuracion(self):
    """Verifica el rol antes de permitir el acceso al módulo de configuración"""
    usuario_actual = getattr(self.winfo_toplevel(), "usuario_actual", "Admin")

    # Por defecto permitimos si es 'Admin'
    es_admin = str(usuario_actual).strip().lower() == "admin"

    # Si no es 'Admin', consultamos su rol real en la base de datos centralizada
    if not es_admin:
      try:
        conn = conectar_db()
        if conn:
          c = conn.cursor()
          c.execute(
              "SELECT rol FROM usuarios WHERE username = ?", (usuario_actual,)
          )
          res = c.fetchone()
          conn.close()
          if res and res[0]:
            rol_db = res[0].strip().lower()
            if rol_db in ("administrador", "admin"):
              es_admin = True
      except Exception as e:
        print("Error al verificar rol de administrador en container:", e)

    # Si NO es administrador (es Vendedor u otro rol), bloqueamos la entrada
    if not es_admin:
      messagebox.showerror(
          "Acceso Denegado",
          "Área restringida. Los usuarios con rol de Vendedor no tienen permiso para ingresar al módulo de configuración.",
      )
      return

    # Si SÍ es administrador, le permitimos entrar normalmente
    self.show_frames(Configuracion)

  def reporte_ventas(self):
    """Abre directamente la ventana emergente de reporte de ventas."""
    if Ventas in self.frames:
      self.frames[Ventas].abrir_reporte_ventas()

  def cerrar_sesion(self):
    if messagebox.askyesno(
        "Cerrar Sesión", "¿Está seguro de que desea cerrar sesión?"
    ):
      try:
        from login import Login

        if Login in self.controlador.frames:
          frame_login = self.controlador.frames[Login]
          frame_login.username.delete(0, tk.END)
          frame_login.password.delete(0, tk.END)
        self.controlador.show_frame(Login)
      except Exception as e:
        messagebox.showerror("Error", f"No se pudo cerrar sesión: {e}")

  def widgets(self):
    # Barra superior fija en altura (40px) pero expandible horizontalmente
    Frame2 = tk.Frame(self, bg="#C6D9E3", height=40)
    Frame2.pack(side=tk.TOP, fill=tk.X)
    Frame2.pack_propagate(False)

    btn_config = {"font": ("sans", 12, "bold"), "fg": "black"}

    self.btn_inicio = tk.Button(
        Frame2, text="Inicio", command=self.inicio, **btn_config
    )
    self.btn_inicio.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    self.btn_ventas = tk.Button(
        Frame2, text="Ventas", command=self.ventas, **btn_config
    )
    self.btn_ventas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    self.btn_inventario = tk.Button(
        Frame2, text="Inventario", command=self.inventario, **btn_config
    )
    self.btn_inventario.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    self.btn_clientes = tk.Button(
        Frame2, text="Clientes", command=self.clientes, **btn_config
    )
    self.btn_clientes.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    self.btn_pedidos = tk.Button(
        Frame2, text="Pedidos", command=self.pedidos, **btn_config
    )
    self.btn_pedidos.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    self.btn_proveedor = tk.Button(
        Frame2, text="Proveedor", command=self.proveedor, **btn_config
    )
    self.btn_proveedor.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    self.btn_configuracion = tk.Button(
        Frame2, text="Configuración", command=self.configuracion, **btn_config
    )
    self.btn_configuracion.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    self.btn_reporte = tk.Button(
        Frame2,
        text="Reporte Ventas",
        command=self.reporte_ventas,
        bg="#4CAF50",
        fg="white",
        font=("sans", 12, "bold"),
    )
    self.btn_reporte.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    self.btn_salir = tk.Button(
        Frame2,
        text="Cerrar Sesión",
        fg="white",
        bg="#D9534F",
        font=("sans", 11, "bold"),
        command=self.cerrar_sesion,
    )
    self.btn_salir.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)