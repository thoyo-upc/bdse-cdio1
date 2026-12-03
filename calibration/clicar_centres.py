import csv
import tkinter as tk
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import rasterio
from pyproj import Transformer

LAT, LON = 17.034261, 78.183078
ARREL = Path(__file__).resolve().parent  # carpeta on hi ha aquest script
BANDES = ["red", "green", "blue", "nir"]

# finestra per triar quines imatges vols clicar
NIVELL = ""


def triar_l1c():
    global NIVELL
    NIVELL = "L1C"
    finestra.destroy()


def triar_l2a():
    global NIVELL
    NIVELL = "L2A"
    finestra.destroy()


finestra = tk.Tk()
finestra.title("Clicar centres")
tk.Label(finestra, text="Quines imatges vols clicar?", font=("Arial", 12)).pack(padx=30, pady=10)
tk.Button(finestra, text="L1C", width=15, command=triar_l1c).pack(pady=5)
tk.Button(finestra, text="L2A", width=15, command=triar_l2a).pack(pady=5)
finestra.mainloop()

if NIVELL == "":
    print("No has triat res")
    exit()

print("Has triat", NIVELL)

if NIVELL == "L2A":
    DESCARREGUES = ARREL / "dades" / "l2a"
    FITXER = ARREL / "resultats" / "centres.csv"
else:
    DESCARREGUES = ARREL / "dades" / "l1c"
    FITXER = ARREL / "resultats" / "centres_l1c.csv"

# ground truth en UTM (metres)
x0, y0 = Transformer.from_crs("EPSG:4326", "EPSG:32644", always_xy=True).transform(LON, LAT)

resultats = []
for carpeta in sorted(DESCARREGUES.glob("imatge_*")):
    data = carpeta.name.replace("imatge_", "")

    # una finestra per data amb les 4 bandes; cliques una vegada a cada banda
    fig, eixos = plt.subplots(2, 2, figsize=(10, 10))
    fig.suptitle(f"{data}: clica el centre del tauler a cada banda")
    clics = {}

    for ax, banda in zip(eixos.ravel(), BANDES):
        ax.imshow(rasterio.open(carpeta / f"{banda}_{data}.tif").read(1), cmap="gray")
        ax.set_title(banda)

    def onclick(event):
        if event.inaxes is None:
            return
        banda = event.inaxes.get_title()
        # no arrodonim: es guarda on has clicat, encara que sigui al mig d'un píxel
        clics[banda] = (event.xdata, event.ydata)
        event.inaxes.plot(event.xdata, event.ydata, "r+", markersize=15)
        fig.canvas.draw()
        if len(clics) == len(BANDES):
            plt.close(fig)

    fig.canvas.mpl_connect("button_press_event", onclick)
    plt.show()

    for banda, (col, fila) in clics.items():
        with rasterio.open(carpeta / f"{banda}_{data}.tif") as src:
            # +0.5 perquè a la pantalla el centre del píxel 0 és a 0, però a la transformada és a 0.5
            x, y = src.transform * (col + 0.5, fila + 0.5)
        dx, dy = x - x0, y - y0
        print(f"{data} {banda}: dx={dx:.1f} m  dy={dy:.1f} m  error={np.hypot(dx, dy):.1f} m")
        resultats.append([data, banda, x, y, dx, dy])

with open(FITXER, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["data", "banda", "x", "y", "dx", "dy"])
    w.writerows(resultats)
print("\nGuardat a", FITXER)
