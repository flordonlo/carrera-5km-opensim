# -*- coding: utf-8 -*-
# TP2 Biomecanica Computacional - correr desde OpenSim 4.6 (Scripts > Run...)
# 1) Dinamica inversa de los 4 ensayos con coordenadas filtradas a 12 Hz
# 2) Posicion de los marcadores del modelo segun la IK ya calculada (para los errores de marcadores)
# 3) Repeticion del escalado PRE y de la colocacion de marcadores POST (para los errores del escalado)
# No sobrescribe archivos originales: todo sale con nombres nuevos.
import org.opensim.modeling as osim
import sys, os, traceback

B = "RUTA/A/LA/CARPETA"  # cambiar por la carpeta que contiene TP2_Entrega
E = B + "/TP2_Entrega/TP2_Entrega"
P = E + "/05_Programas"
ENS = E + "/02_Simulacion03_Ensayos"

estado = open(P + "/estado_script_v4.txt", "w")
def nota(t):
    print(t)
    estado.write(t + "\n")
    estado.flush()

def seguro(etiqueta, fn):
    nota("== " + etiqueta)
    try:
        r = fn()
        nota("   ok: " + str(r))
    except:
        nota("   ERROR: " + str(sys.exc_info()[0]) + " " + str(sys.exc_info()[1]))

TR = {"PreRunR_01": ("subject01_simbody.osim", "Pre01", "PreRun01", 0.255),
      "PreRunR_02": ("subject01_simbody.osim", "Pre02", "PreRun02", 0.275),
      "PostRunR_01": ("subject01_simbody_POST.osim", "Post01", "PostRun01", 0.27),
      "PostRunR_02": ("subject01_simbody_POST.osim", "Post02", "PostRun02", 0.28)}
ORDEN = ["PreRunR_01", "PreRunR_02", "PostRunR_01", "PostRunR_02"]

# ---------- 1) Dinamica inversa filtrada ----------
def correr_id(tr):
    mod, c, o, t1 = TR[tr]
    carp = ENS + "/" + tr
    # copia de las cargas externas con la ruta completa del .mot (el original no se toca)
    txt = open(carp + "/cargas_externas_" + c + "_corregido.xml").read()
    dato = "S01_" + tr + "_fuerzas.mot"
    txt = txt.replace("<datafile>" + dato + "</datafile>", "<datafile>" + carp + "/" + dato + "</datafile>")
    cargas = carp + "/cargas_externas_" + c + "_abs.xml"
    f = open(cargas, "w"); f.write(txt); f.close()
    idt = osim.InverseDynamicsTool()
    idt.setName("ID_" + tr + "_filtrado")
    idt.setModel(osim.Model(carp + "/" + mod))
    idt.setCoordinatesFileName(carp + "/S01_" + tr + "_ik.mot")
    idt.setLowpassCutoffFrequency(12.0)
    idt.setExternalLoadsFileName(cargas)
    idt.setStartTime(0.0)
    idt.setEndTime(t1)
    ex = osim.ArrayStr()
    ex.append("Muscles")
    idt.setExcludedForces(ex)
    idt.setResultsDir(carp)
    idt.setOutputGenForceFileName("inverse_dynamics_" + o + "_filtrado.sto")
    return idt.run()

for tr in ORDEN:
    seguro("ID filtrada " + tr, lambda tr=tr: correr_id(tr))

# ---------- 2) Marcadores del modelo segun la IK ----------
def marcadores(tr):
    carp = ENS + "/" + tr
    model = osim.Model(carp + "/" + TR[tr][0])
    s = model.initSystem()
    sto = osim.Storage(carp + "/S01_" + tr + "_ik.mot")
    if sto.isInDegrees():
        model.getSimbodyEngine().convertDegreesToRadians(sto)
    labels = sto.getColumnLabels()
    cs = model.getCoordinateSet()
    ms = model.getMarkerSet()
    idx = [labels.findIndex(cs.get(j).getName()) - 1 for j in range(cs.getSize())]
    out = open(carp + "/S01_" + tr + "_marcadores_modelo.csv", "w")
    cab = ["time"]
    for k in range(ms.getSize()):
        n = ms.get(k).getName()
        cab += [n + "_x", n + "_y", n + "_z"]
    out.write(",".join(cab) + "\n")
    for i in range(sto.getSize()):
        sv = sto.getStateVector(i)
        d = sv.getData()
        for j in range(cs.getSize()):
            if idx[j] >= 0:
                cs.get(j).setValue(s, d.get(idx[j]), False)
        model.realizePosition(s)
        fila = ["%.5f" % sv.getTime()]
        for k in range(ms.getSize()):
            p = ms.get(k).getLocationInGround(s)
            fila += ["%.6f" % p.get(0), "%.6f" % p.get(1), "%.6f" % p.get(2)]
        out.write(",".join(fila) + "\n")
    out.close()
    return sto.getSize()

for tr in ORDEN:
    seguro("Marcadores modelo " + tr, lambda tr=tr: marcadores(tr))

# ---------- 3) Escalado ----------
V = E + "/02_Simulacion02_Escalado/verificacion"
if not os.path.isdir(V):
    os.makedirs(V)
for st_file in ["setup_scale_PRE_v3.xml", "setup_scale_POST_v3.xml"]:
    seguro("Escalado " + st_file, lambda st_file=st_file: osim.ScaleTool(P + "/" + st_file).run())

nota("FIN")
estado.close()
