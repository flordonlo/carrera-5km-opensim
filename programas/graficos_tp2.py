"""
TP2 Biomecánica Computacional - Gráficos comparativos PRE vs POST (carrera, apoyo pie derecho)

Lee las salidas de OpenSim (IK .mot, ID .sto, GRF .mot, RRA .sto), normaliza cada ensayo
al 0-100 % del apoyo (contacto = Fy > 20 N), promedia los 2 ensayos por condición y genera:
  fig1_GRF.png            Fuerza de reacción del suelo (en peso corporal)
  fig2_cinematica_sagital.png   Pelvis, cadera, rodilla, tobillo (plano sagital)
  fig3_cinematica_frontal_transversal.png
  fig4_momentos.png       Momentos articulares netos (N·m/kg)
  fig5_RRA_residuos.png   Residuos de pelvis: ID sin filtrar, ID filtrada 12 Hz y RRA (PreRunR_01)
  fig6_errores_marcadores_IK.png  Error RMS y máximo de marcadores de la IK por cuadro
  tabla_picos.csv         Valores pico por ensayo, media PRE, media POST y diferencia
  tabla_errores_IK.csv    Errores de marcadores de la IK por ensayo
  tabla_escalado.csv      Factores de escala por segmento
  tabla_RRA_residuos.csv  Residuos de pelvis (media, máximo, RMS) en ID original, ID filtrada y RRA

Uso:  python graficos_tp2.py <carpeta TP2_Entrega> <carpeta de salida>
"""
import sys, os, glob, csv
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAIZ = sys.argv[1] if len(sys.argv) > 1 else "TP2_Entrega"
SALIDA = sys.argv[2] if len(sys.argv) > 2 else "graficos"
os.makedirs(SALIDA, exist_ok=True)

MASA = 66.7            # kg (subject01_Setup_Scale.xml)
PESO = MASA * 9.81     # N
UMBRAL_CONTACTO = 20.0 # N
N = 101                # puntos 0..100 % del apoyo

C_PRE, C_POST = "#6A5A9C", "#D6402E"
TXT, TXT2, GRID = "#0b0b0b", "#52514e", "#e6e5e0"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": TXT2,
    "axes.labelcolor": TXT, "xtick.color": TXT2, "ytick.color": TXT2,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.titlesize": 11, "axes.titleweight": "bold", "figure.dpi": 150,
    "savefig.bbox": "tight", "legend.frameon": False,
})


def leer(f):
    """Lee .mot/.sto de OpenSim -> dict columna: np.array"""
    L = open(f).read().splitlines()
    i = [k for k, l in enumerate(L) if l.strip().lower() == "endheader"][0]
    cols = L[i + 1].split("\t")
    datos = np.array([list(map(float, l.split())) for l in L[i + 2:] if l.strip()])
    return {c.strip(): datos[:, j] for j, c in enumerate(cols)}


def normalizar(t, y, t0, t1):
    tn = np.linspace(t0, t1, N)
    return np.interp(tn, t, y)


# ---------- carga de ensayos ----------
ENSAYOS = {"PRE": ["PreRunR_01", "PreRunR_02"], "POST": ["PostRunR_01", "PostRunR_02"]}
d = {}
for cond, lista in ENSAYOS.items():
    for e in lista:
        carp = os.path.join(RAIZ, "02_Simulacion03_Ensayos", e)
        grf = leer(glob.glob(os.path.join(carp, "*_fuerzas.mot"))[0])
        ik = leer(glob.glob(os.path.join(carp, "*_ik.mot"))[0])
        idd = leer(glob.glob(os.path.join(carp, "inverse_dynamics_*_filtrado.sto"))[0])
        id0 = leer(glob.glob(os.path.join(carp, "inverse_dynamics_*_corregido.sto"))[0])
        on = grf["time"][grf["ground_force_1_vy"] > UMBRAL_CONTACTO]
        t0, t1 = on[0], on[-1]
        d[e] = dict(cond=cond, grf=grf, ik=ik, id=idd, id0=id0, t0=t0, t1=t1, carp=carp)

pct = np.linspace(0, 100, N)


def serie(e, fuente, col, signo=1.0, escala=1.0):
    x = d[e][fuente]
    return signo * escala * normalizar(x["time"], x[col], d[e]["t0"], d[e]["t1"])


def panel(ax, fuente, col, titulo, ylabel, signo=1.0, escala=1.0):
    out = {}
    for cond, color, ls in (("PRE", C_PRE, "-"), ("POST", C_POST, "--")):
        Y = np.array([serie(e, fuente, col, signo, escala) for e in ENSAYOS[cond]])
        m = Y.mean(0)
        ax.fill_between(pct, Y.min(0), Y.max(0), color=color, alpha=0.18, lw=0)
        ax.plot(pct, m, color=color, lw=2, ls=ls, label=cond)
        out[cond] = Y
    ax.set_title(titulo, loc="left")
    ax.set_ylabel(ylabel)
    ax.set_xlim(0, 100)
    ax.axhline(0, color=TXT2, lw=0.8)
    return out


def figura(paneles, nombre, suptitulo, ncols=2):
    nrows = int(np.ceil(len(paneles) / ncols))
    fig, axs = plt.subplots(nrows, ncols, figsize=(5.2 * ncols, 3.4 * nrows), squeeze=False)
    res = {}
    for ax, p in zip(axs.flat, paneles):
        res[p[2]] = (p, panel(ax, *p))
    for ax in axs.flat[len(paneles):]:
        ax.set_visible(False)
    for ax in axs[-1]:
        ax.set_xlabel("Apoyo pie derecho (%)")
    h, l = axs.flat[0].get_legend_handles_labels()
    fig.legend(h, ["PRE (media, banda = rango de 2 ensayos)", "POST (media, banda = rango de 2 ensayos)"],
               loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.0))
    fig.suptitle(suptitulo, y=1.05, fontweight="bold", color=TXT)
    fig.tight_layout()
    fig.savefig(os.path.join(SALIDA, nombre))
    plt.close(fig)
    return res


# Convenciones (modelo gait2392): knee_angle < 0 = flexión -> se invierte para mostrar flexión +.
# Momento de tobillo < 0 = flexión plantar -> se invierte para mostrar flexor plantar +.
# Momento de rodilla > 0 = extensor (se deja). Momento de cadera > 0 = flexor (se deja).
todo = {}
todo.update(figura([
    ("grf", "ground_force_1_vx", "GRF anteroposterior", "F / peso corporal", 1, 1 / PESO),
    ("grf", "ground_force_1_vy", "GRF vertical", "F / peso corporal", 1, 1 / PESO),
    ("grf", "ground_force_1_vz", "GRF mediolateral", "F / peso corporal", 1, 1 / PESO),
], "fig1_GRF.png", "Fuerza de reacción del suelo - PRE vs POST 5 km"))

todo.update(figura([
    ("ik", "pelvis_tilt", "Inclinación pélvica (tilt)", "Ángulo (°)"),
    ("ik", "hip_flexion_r", "Flexión de cadera", "Ángulo (°)  + flexión"),
    ("ik", "knee_angle_r", "Flexión de rodilla", "Ángulo (°)  + flexión", -1),
    ("ik", "ankle_angle_r", "Tobillo", "Ángulo (°)  + dorsiflexión"),
], "fig2_cinematica_sagital.png", "Cinemática articular (plano sagital) - PRE vs POST"))

todo.update(figura([
    ("ik", "pelvis_list", "Oblicuidad pélvica (list)", "Ángulo (°)"),
    ("ik", "pelvis_rotation", "Rotación pélvica", "Ángulo (°)"),
    ("ik", "hip_adduction_r", "Aducción de cadera", "Ángulo (°)  + aducción"),
    ("ik", "hip_rotation_r", "Rotación de cadera", "Ángulo (°)  + interna"),
], "fig3_cinematica_frontal_transversal.png", "Cinemática articular (planos frontal y transversal) - PRE vs POST"))

todo.update(figura([
    ("id", "hip_flexion_r_moment", "Momento de cadera", "N·m/kg  + flexor", 1, 1 / MASA),
    ("id", "knee_angle_r_moment", "Momento de rodilla", "N·m/kg  + extensor", 1, 1 / MASA),
    ("id", "ankle_angle_r_moment", "Momento de tobillo", "N·m/kg  + flexor plantar", -1, 1 / MASA),
    ("id", "hip_adduction_r_moment", "Momento aductor de cadera", "N·m/kg  + aductor", 1, 1 / MASA),
], "fig4_momentos.png", "Momentos articulares netos (dinámica inversa, coordenadas filtradas 12 Hz) - PRE vs POST"))

# ---------- tabla de picos ----------
filas = []
for titulo, (p, out) in todo.items():
    for tipo, fn in (("máx", np.argmax), ("mín", np.argmin)):
        vals = {}
        for cond in ("PRE", "POST"):
            for e, y in zip(ENSAYOS[cond], out[cond]):
                k = fn(y)
                vals[e] = (y[k], pct[k])
        pre = np.mean([vals[e][0] for e in ENSAYOS["PRE"]])
        post = np.mean([vals[e][0] for e in ENSAYOS["POST"]])
        fila = {"variable": titulo, "unidad": p[3], "pico": tipo}
        for e, (v, k) in vals.items():
            fila[e] = round(v, 3)
            fila[e + "_%apoyo"] = int(k)
        fila.update(media_PRE=round(pre, 3), media_POST=round(post, 3), dif_POST_menos_PRE=round(post - pre, 3))
        filas.append(fila)
fila_t = {"variable": "Duración del apoyo", "unidad": "s", "pico": "-"}
for e in d:
    fila_t[e] = round(d[e]["t1"] - d[e]["t0"], 3)
pre = np.mean([fila_t[e] for e in ENSAYOS["PRE"]]); post = np.mean([fila_t[e] for e in ENSAYOS["POST"]])
fila_t.update(media_PRE=round(pre, 3), media_POST=round(post, 3), dif_POST_menos_PRE=round(post - pre, 3))
filas.append(fila_t)
campos = ["variable", "unidad", "pico"] + sum([[e, e + "_%apoyo"] for e in d], []) + ["media_PRE", "media_POST", "dif_POST_menos_PRE"]
with open(os.path.join(SALIDA, "tabla_picos.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=campos, delimiter=";")
    w.writeheader()
    w.writerows(filas)

# ---------- RRA: residuos ID vs RRA ----------
carp_rra = os.path.join(RAIZ, "02_Simulacion04_Opcional_RRA")
rra = leer(os.path.join(carp_rra, "S01_PreRunR_01_RRA_Actuation_force.sto"))
id0 = d["PreRunR_01"]["id0"]; idf = d["PreRunR_01"]["id"]
pares = [("pelvis_tx_force", "FX", "Fuerza residual FX (AP)", "N"),
         ("pelvis_ty_force", "FY", "Fuerza residual FY (vertical)", "N"),
         ("pelvis_tz_force", "FZ", "Fuerza residual FZ (ML)", "N"),
         ("pelvis_list_moment", "MX", "Momento residual MX", "N·m"),
         ("pelvis_rotation_moment", "MY", "Momento residual MY", "N·m"),
         ("pelvis_tilt_moment", "MZ", "Momento residual MZ", "N·m")]
C_GRIS = "#9a9890"
fig, axs = plt.subplots(2, 3, figsize=(15, 6.4))
resumen = []
for ax, (cid, crra, tit, u) in zip(axs.flat, pares):
    ax.plot(id0["time"], id0[cid], color=C_GRIS, lw=1.0, label="ID sin filtrar")
    ax.plot(idf["time"], idf[cid], color=C_PRE, lw=1.8, label="ID filtrada 12 Hz")
    ax.plot(rra["time"], rra[crra], color=C_POST, lw=2, ls="--", label="RRA")
    ax.axhline(0, color=TXT2, lw=0.8)
    ax.set_title(tit, loc="left"); ax.set_ylabel(u)
    fila = [crra, u]
    for y in (id0[cid], idf[cid], rra[crra]):
        fila += [np.mean(y), np.max(np.abs(y)), np.sqrt(np.mean(y ** 2))]
    resumen.append(fila)
for ax in axs[-1]:
    ax.set_xlabel("Tiempo (s)")
h, l = axs.flat[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.0))
fig.suptitle("Residuos de pelvis - PreRunR_01: dinámica inversa vs RRA", y=1.05, fontweight="bold")
fig.tight_layout(); fig.savefig(os.path.join(SALIDA, "fig5_RRA_residuos.png")); plt.close(fig)
with open(os.path.join(SALIDA, "tabla_RRA_residuos.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["residuo", "unidad"] + [p + "_" + q for p in ("ID_sin_filtrar", "ID_filtrada", "RRA") for q in ("media", "max_abs", "RMS")])
    for r in resumen:
        w.writerow(r[:2] + [round(x, 2) for x in r[2:]])

# ---------- Errores de marcadores de la IK ----------
def leer_trc(f):
    L = open(f).read().splitlines()
    nombres = [n for n in L[3].split("\t")[2:] if n.strip()]
    t, T = [], {m: [] for m in nombres}
    for l in L[5:]:
        p = l.split("\t")
        if len(p) < 2 or not p[1].strip():
            continue
        t.append(float(p[1]))
        for j, m in enumerate(nombres):
            xyz = p[2 + 3 * j:5 + 3 * j]
            T[m].append([float(x) if x.strip() else np.nan for x in xyz] if len(xyz) == 3 else [np.nan] * 3)
    return np.array(t), {m: np.array(v) / 1000.0 for m, v in T.items()}  # mm -> m

fig, axs = plt.subplots(1, 2, figsize=(10.4, 3.6))
filas_ik = []
estilos = {"PreRunR_01": (C_PRE, "-"), "PreRunR_02": (C_PRE, ":"), "PostRunR_01": (C_POST, "--"), "PostRunR_02": (C_POST, "-.")}
for e in d:
    carp = d[e]["carp"]
    t, T = leer_trc(glob.glob(os.path.join(carp, "S01_*.trc"))[0])
    R = list(csv.reader(open(glob.glob(os.path.join(carp, "*_marcadores_modelo.csv"))[0])))
    cab, A = R[0], np.array(R[1:], float)
    idx = [int(np.argmin(np.abs(t - x))) for x in A[:, 0]]
    E, nombres = [], []
    for m in T:
        if m + "_x" in cab:
            j = cab.index(m + "_x")
            E.append(np.linalg.norm(A[:, j:j + 3] - T[m][idx], axis=1)); nombres.append(m)
    E = np.array(E) * 1000.0  # mm
    rms = np.sqrt(np.nanmean(E ** 2, 0)); mx = np.nanmax(E, 0)
    pc = (A[:, 0] - d[e]["t0"]) / (d[e]["t1"] - d[e]["t0"]) * 100
    c, ls = estilos[e]
    axs[0].plot(pc, rms, color=c, ls=ls, lw=1.8, label=e)
    axs[1].plot(pc, mx, color=c, ls=ls, lw=1.8, label=e)
    peor = nombres[int(np.nanargmax(np.nanmean(E, 1)))]
    filas_ik.append([e, len(nombres), round(rms.mean(), 1), round(rms.max(), 1), round(mx.max(), 1), peor, round(np.nanmean(E, 1).max(), 1)])
for ax, tit, lim in ((axs[0], "Error RMS de marcadores", 20), (axs[1], "Error máximo de marcadores", 40)):
    ax.axhline(lim, color=TXT2, lw=1, ls=(0, (4, 3)))
    ax.text(99, lim * 1.02, "referencia %d mm" % lim, color=TXT2, fontsize=8, ha="right", va="bottom")
    ax.set_title(tit, loc="left"); ax.set_ylabel("mm"); ax.set_xlabel("Apoyo pie derecho (%)"); ax.set_xlim(0, 100); ax.set_ylim(0, lim * 1.15)
h, l = axs[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 1.03))
fig.suptitle("Cinemática inversa - errores de marcadores (37 marcadores, mismo peso)", y=1.1, fontweight="bold")
fig.tight_layout(); fig.savefig(os.path.join(SALIDA, "fig6_errores_marcadores_IK.png")); plt.close(fig)
with open(os.path.join(SALIDA, "tabla_errores_IK.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["ensayo", "n_marcadores", "RMS_medio_mm", "RMS_max_mm", "error_max_mm", "marcador_con_mayor_error", "error_medio_de_ese_marcador_mm"])
    w.writerows(filas_ik)

# ---------- Factores de escala ----------
import xml.etree.ElementTree as ET
arbol = ET.parse(os.path.join(RAIZ, "02_Simulacion02_Escalado", "subject01_scaleSet_applied.xml"))
with open(os.path.join(SALIDA, "tabla_escalado.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["segmento", "factor_x", "factor_y", "factor_z"])
    for sc in arbol.iter("Scale"):
        seg = sc.find("segment").text.strip()
        if seg.endswith("_offset") or seg == "ground":
            continue
        w.writerow([seg] + sc.find("scales").text.split())

print("Listo:", sorted(os.listdir(SALIDA)))
