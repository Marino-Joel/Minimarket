import os
import sys
import tkinter as tk
from tkinter import ttk
from container import DashboardContainer
from login import Login, Registro
from conexion import conectar_db


class Manager(tk.Tk):

  def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)
    self.title("Mini Market V1.0")
    self.geometry("1100x650+120+20")
    # ✅ Activamos la opción de maximizar permitiendo redimensionar la ventana
    self.resizable(True, True)

    # Contenedor principal para intercalar las pantallas
    container_main = tk.Frame(
        self
    )  # Cambiamos el nombre de la variable para evitar confusiones
    container_main.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
    container_main.configure(bg="#C6D9E3")
    container_main.grid_rowconfigure(0, weight=1)
    container_main.grid_columnconfigure(0, weight=1)

    self.frames = {}
    # Usamos DashboardContainer en lugar de Container
    for F in (Login, Registro, DashboardContainer):
      frame = F(container_main, self)
      self.frames[F] = frame
      # Superponer los frames en la misma posición (0,0)
      frame.grid(row=0, column=0, sticky="nsew")

    # Mostrar por defecto la pantalla de inicio (Login)
    self.show_frame(Login)

    self.style = ttk.Style()
    self.style.theme_use("clam")

  def conectar_db(self):
    """Función auxiliar global en el Manager conectada al gestor de AppData."""
    try:
      return conectar_db()
    except Exception as e:
      print(f"Error de conexión a SQLite en Manager: {e}")
      return None

  def show_frame(self, frame_class):
    # Usamos frame_class como parámetro para que no choque con nombres internos
    frame = self.frames[frame_class]
    frame.tkraise()


def main():
  app = Manager()
  app.mainloop()


if __name__ == "__main__":
  main()