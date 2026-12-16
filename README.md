# Carrera antes y después de 5 km: análisis biomecánico en OpenSim

Comparación de la cinemática, la fuerza de reacción del suelo y los momentos articulares de la carrera antes y después de correr 5 km, con un modelo musculoesquelético en OpenSim 4.6.

Trabajo práctico de **Biomecánica Computacional y Mecánica de los Fluidos** · Ingeniería Biomédica · Universidad Austral · 2026 · Docente: Wilber Rosales

![Modelo durante el apoyo](imagenes/fig0_modelo_IK_secuencia.png)

## Datos

- 1 sujeto (66,7 kg), trote moderado a unos 3 m/s.
- 4 apoyos del pie derecho sobre la plataforma de fuerza: 2 antes y 2 después de la carrera.
- 37 marcadores a 200 Hz y plataforma de fuerza a 1000 Hz.

Los registros originales (.c3d) fueron provistos por la cátedra y no se incluyen en este repositorio.

## Pipeline

1. **Conversión de C3D a OpenSim:** trayectorias de marcadores (.trc) con Mokka y fuerzas (.mot) con la API de OpenSim, rotación de ejes del laboratorio al sistema de OpenSim y limpieza de marcadores espurios. Detalle en `programas/nota_conversion_c3d.txt`.
2. **Escalado** del modelo gait2392 (12 cuerpos, 23 grados de libertad, 92 músculos), con marcadores reubicados en cada sesión.
3. **Cinemática inversa:** error RMS medio de marcadores de 14 mm (referencia: menor a 20 mm).
4. **Dinámica inversa** con coordenadas filtradas a 12 Hz, que redujo 6 veces las oscilaciones del momento de cadera.
5. **Algoritmo de reducción de residuos (RRA)** para evaluar la consistencia dinámica.
6. **Comparación PRE vs. POST:** cada apoyo normalizado al 0–100 % y promediado por condición.

## Resultados después de 5 km

| Variable | Cambio |
| --- | --- |
| Pico de impacto | +45 % |
| Momento flexor plantar del tobillo | +28 % |
| Flexión de rodilla | +3° a +8° |
| Aducción de cadera | +5,6° |

La fatiga traslada la carga hacia el tobillo y reduce el control de la cadera en el plano frontal.

![Fuerza de reacción del suelo antes y después](imagenes/fig1_GRF.png)

![Momentos articulares antes y después](imagenes/fig4_momentos.png)

## Archivos

- `Informe_TP2_OpenSim.pdf` y `Presentacion_TP2_OpenSim.pdf`: informe técnico y presentación oral.
- `programas/tp2_opensim_v4.py`: dinámica inversa filtrada y verificación del escalado, desde la consola de scripts de OpenSim.
- `programas/graficos_tp2.py`: gráficos comparativos y tablas a partir de las salidas de OpenSim.
- `configuracion_opensim/`: archivos de configuración de escalado, dinámica inversa, cargas externas y RRA.
- `imagenes/` y `tablas/`: figuras y tablas de resultados (picos, errores de marcadores, factores de escala y residuos).

## Cómo generar los gráficos

```
pip install numpy matplotlib
python programas/graficos_tp2.py <carpeta TP2_Entrega> <carpeta de salida>
```

## Equipo

Brenda Bonaventura · Florencia Donlo · Felicitas Soto · Amiel Poletti
