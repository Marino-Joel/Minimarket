import tkinter as tk
from tkinter import ttk


class Inicio(tk.Frame):

  def __init__(self, padre):
    super().__init__(padre)
    self.configure(bg="#C6D9E3")

    # Configuramos el grid principal para que el frame se adapte al contenedor
    self.rowconfigure(0, weight=1)
    self.columnconfigure(0, weight=1)

    self.widgets()

  def widgets(self):
    # Contenedor interno para centrar de forma perfecta los textos de bienvenida
    frame_centro = tk.Frame(self, bg="#C6D9E3")
    frame_centro.place(relx=0.5, rely=0.5, anchor="center")

    lbl_bienvenida = tk.Label(
        frame_centro,
        text="¡BIENVENIDO AL MINI MARKET V1.0!",
        font=("sans", 26, "bold"),
        bg="#C6D9E3",
        fg="#1b4f72",
    )
    lbl_bienvenida.pack(pady=15)

    lbl_sub = tk.Label(
        frame_centro,
        text=(
            "Sistema de Gestión y Control de Ventas, Inventario y Pedidos"
        ),
        font=("sans", 15),
        bg="#C6D9E3",
        fg="#2c3e50",
    )
    lbl_sub.pack(pady=10)

    lbl_info = tk.Label(
        frame_centro,
        text=(
            "Utilice el menú superior para navegar entre los diferentes"
            " módulos del sistema."
        ),
        font=("sans", 12, "italic"),
        bg="#C6D9E3",
        fg="#566573",
    )
    lbl_info.pack(pady=20)