"""
race_choreography.py - Disputa por la primera posicion (Blender 5.2 o posterior)

DOS FORMAS DE USARLO
  Sin Blender (solo calcula, comprueba y escribe las marcas de reinicio):
    python3 race_choreography.py
  Dentro de la escena abierta "Carrera Sprint.blend":
    Scripting > Open > race_choreography.py > Run Script
    MODO = "APLICAR" pone la coreografia; MODO = "REVERTIR" devuelve la original.

COMO FUNCIONA
  La recta mide unos 280 m, muy poco para 30 s a velocidad de carrera. Por eso
  la intro se divide en tomas y cada toma vuelve a usar la recta. GUION guarda
  la distancia entre autos y no se corta nunca: el orden es continuo aunque la
  posicion en la pista se reinicie en cada corte.

QUE CAMBIA
  Asigna una accion nueva a los cinco autos y a las dos camaras. Las acciones
  originales quedan intactas y guardadas para REVERTIR. Activa el desenfoque de
  movimiento y agrega marcadores REINICIO_n.
  No guarda el .blend, no renderiza y no toca ruedas, alerones ni pista.

ORDEN DE APLICACION
  1. race_choreography.py   2. wheel_spin.py   3. mclaren_air_brake.py
  Las ruedas dependen de la trayectoria: hay que recalcularlas despues.
"""

import json
import math
import sys
import traceback
from bisect import bisect_right
from pathlib import Path

try:
    import bpy
except ImportError:
    bpy = None

MODO = "APLICAR"            # "APLICAR" o "REVERTIR"
DESENFOQUE = True           # desenfoque de movimiento en el render

FPS = 24
INICIO, FIN = 1, 720
META_X = -45.0
RECTA = (-158.0, 122.0)     # tramo recto de la pista
MEDIO_ANCHO = 8.0           # asfalto a cada lado del eje
MURO = 12.0

# Contorno prudente de un auto desde su morro, con retrovisores (m).
MORRO, COLA, MEDIO_AUTO = -0.10, 4.95, 1.12
HOLGURA_LARGO, HOLGURA_LADO = 0.60, 0.20

MUSTANG = "Mustang"
P720, P750 = "McLaren 720S", "McLaren 750S"
F458, F488 = "Ferrari 458", "Ferrari 488"
AUTOS = (MUSTANG, F458, F488, P720, P750)
GANADOR = P750

# ---------------------------------------------------------------------------
# Guion
# ---------------------------------------------------------------------------

# (primer cuadro, ultimo cuadro, X inicial de la referencia, [(cuadro, m/s)])
TOMAS = [
    (1, 96, 0.0, [(1, 0), (20, 0), (34, 7), (96, 33)]),
    (97, 170, 103.0, [(97, 40), (170, 48)]),
    (171, 245, 103.0, [(171, 47), (245, 48)]),
    (246, 320, 101.0, [(246, 46), (320, 47)]),
    (321, 399, 101.0, [(321, 43), (399, 45)]),
    (400, 470, 14.5, [(400, 58), (406, 58), (412, 56.5), (448, 41), (456, 39), (470, 39)]),
    (471, 545, 100.0, [(471, 40), (545, 50)]),
    (546, 620, 103.0, [(546, 47), (620, 48)]),
    (621, 672, 30.0, [(621, 55), (672, 58)]),
    (673, 720, -58.0, [(673, 19), (720, 6)]),
]

# (cuadro, metros respecto a la referencia, Y). Mas metros = mas adelante.
# Entre 399 y 471 los McLaren repiten la formacion de la toma trasera original.
GUION = {
    MUSTANG: [(1, 0, 0), (30, 0, 0), (96, 0, 0), (170, -3.0, 0), (245, -6.5, 0),
              (320, -7.0, 0), (372, 0, 0), (399, 0, 0), (435, -3.5, 0), (471, -3.5, 0),
              (520, 0, 0), (620, 0, 0), (652, -0.2, 0), (720, -1.5, 0)],
    F458: [(1, -5, -3), (30, -5, -3), (96, -2, -3), (170, 0, -3.2), (245, 0, -3.4),
           (320, -2.5, -3.6), (399, -7, -3.8), (435, -9, -3.8), (471, -10, -4.0),
           (510, -11, -4.6), (545, -13.4, -4.6), (585, -13.6, -1.7), (605, -13.4, -1.7),
           (655, -9.5, -5.3), (672, -8.8, -5.6), (720, -7.6, -5.8)],
    F488: [(1, -3, 3), (30, -3, 3), (96, -4.5, 3), (170, -6, 3), (245, -3.5, 3.4),
           (320, 0, 3.8), (399, -4, 4.4), (435, -7, 4.6), (471, -8, 5.1), (510, -9.8, 5.1),
           (545, -12.3, 4.6), (585, -12.3, 1.7), (605, -12.0, 1.7), (655, -7.6, 5.3),
           (672, -6.8, 5.6), (720, -5.6, 5.8)],
    P720: [(1, -8, 0), (30, -8, 0), (96, -9, 0), (170, -12, 0), (245, -13, 0),
           (320, -14, 0), (399, -14, 0), (471, -14, 0), (508, -9.6, -1.4), (545, -6.6, -1.5),
           (572, -6.1, -3.2), (620, -1.0, -3.2), (652, -1.0, -3.2), (720, -3.0, -3.0)],
    P750: [(1, -9, 3), (30, -9, 3), (96, -11, 3), (170, -13, 3), (245, -14.5, 3),
           (320, -15, 3), (399, -15, 3), (471, -15, 3), (508, -9.9, 1.5), (545, -6.4, 1.6),
           (572, -5.5, 3.2), (620, -0.5, 3.2), (652, 1.4, 3.2), (720, 3.5, 2.9)],
}

# Camara "Camera" en cada toma, salvo la trasera de los McLaren.
# (cuadro, posicion, punto al que mira, lente). X se mide desde la referencia
# (negativo = delante); con FIJA=True la posicion es del mundo.
CAMARAS = {
    # Salida: frontal, los autos arrancan hacia la camara.
    1: (False, [(1, (-7.5, -5.6, 2.3), (4.5, 0.3, 0.4), 32),
                (96, (-6.5, -6.4, 1.5), (4.5, -0.6, 0.4), 32)]),
    # Lateral alta: el 458 pasa al Mustang.
    97: (False, [(97, (7.0, -8.2, 3.3), (5.0, -0.6, 0.3), 26),
                 (170, (-5.0, -7.6, 2.8), (4.5, -0.6, 0.3), 28)]),
    # Persecucion: el 488 gana el segundo puesto.
    171: (False, [(171, (26.0, 0.8, 3.8), (4.0, 0.6, 0.4), 34),
                  (245, (25.0, 1.4, 3.6), (4.0, 0.8, 0.4), 38)]),
    # Frontal a ras de suelo: los dos Ferrari lado a lado.
    246: (False, [(246, (-9.5, 0.9, 0.7), (4.0, 0.2, 0.9), 32),
                  (320, (-8.5, -0.9, 0.6), (4.0, 0.1, 0.9), 32)]),
    # Fija junto a la pista: el Mustang pasa a los dos y cruzan ante la camara.
    321: (True, [(321, (8.0, 8.9, 2.4), (7.0, 0.4, 0.7), 110),
                 (348, (8.0, 8.9, 2.4), (7.0, 0.4, 0.7), 60),
                 (368, (8.0, 8.9, 2.4), (7.0, 0.4, 0.7), 24),
                 (399, (8.0, 8.9, 2.4), (7.0, 0.4, 0.9), 70)]),
    # Frontal que cruza de lado: los McLaren adelantan por el centro.
    471: (False, [(471, (-8.5, -5.5, 3.4), (7.5, 0.2, 0.2), 32),
                  (545, (-8.0, 4.5, 2.6), (6.5, 0.1, 0.2), 32)]),
    # Aerea: tres en paralelo camino de la meta.
    546: (False, [(546, (19.0, -3.5, 9.5), (4.5, 0.0, 0.0), 34),
                  (620, (13.5, 3.5, 7.6), (3.5, 0.2, 0.0), 32)]),
    # Fija tras la meta: el cruce.
    621: (True, [(621, (-76.0, 9.6, 3.2), (5.0, 0.4, 1.6), 50),
                 (652, (-76.0, 9.6, 3.2), (5.0, 0.4, 2.2), 36),
                 (672, (-76.0, 9.6, 3.2), (5.0, 0.4, 1.0), 26)]),
    # Final: el ganador al frente, los cinco autos y el portico detras.
    673: (False, [(673, (-20.0, 3.0, 3.0), (18.0, 0.3, 1.6), 50),
                  (720, (-19.0, 1.2, 3.8), (18.0, 0.1, 1.1), 50)]),
}
TEMBLOR = 0.0022            # vibracion de la camara en movimiento (rad)

CAMARA, CAMARA_TRASERA = "Camera", "Cámara"
TOMA_TRASERA = 400
TOMA_META = 621

# ---------------------------------------------------------------------------
# Calculo (sin Blender)
# ---------------------------------------------------------------------------


def suave(puntos):
    """Interpolacion cubica monotona: pasa por los puntos y no se excede."""
    xs, ys = zip(*puntos)
    n = len(xs)
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [0.0] * n
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            a, b = xs[i] - xs[i - 1], xs[i + 1] - xs[i]
            m[i] = 3 * (a + b) / ((2 * b + a) / d[i - 1] + (b + 2 * a) / d[i])

    def f(x):
        x = min(max(x, xs[0]), xs[-1])
        i = min(bisect_right(xs, x) - 1, n - 2)
        h = xs[i + 1] - xs[i]
        t = (x - xs[i]) / h
        return (ys[i] * (1 + 2 * t) * (1 - t) ** 2 + m[i] * h * t * (1 - t) ** 2
                + ys[i + 1] * t * t * (3 - 2 * t) - m[i + 1] * h * t * t * (1 - t))
    return f


def lineal(puntos):
    def f(x):
        for (xa, ya), (xb, yb) in zip(puntos, puntos[1:]):
            if x <= xb:
                return ya + (yb - ya) * max(0.0, x - xa) / (xb - xa)
        return puntos[-1][1]
    return f


def calcular():
    """Posicion de cada auto en cada cuadro: {auto: {cuadro: (x, y)}}."""
    referencia = {}
    for primero, ultimo, x, velocidades in TOMAS:
        v = lineal(velocidades)
        referencia[primero] = x
        for f in range(primero + 1, ultimo + 1):
            x -= (v(f - 1) + v(f)) / 2 / FPS
            referencia[f] = x
    autos = {}
    for auto, claves in GUION.items():
        g = suave([(f, a) for f, a, _ in claves])
        y = suave([(f, b) for f, _, b in claves])
        autos[auto] = {f: (referencia[f] - g(f), y(f)) for f in referencia}
    return referencia, autos


def reinicios():
    return [t[0] for t in TOMAS[1:]]


def saltos(autos):
    """Metros que salta cada auto en cada corte, sin contar su avance real."""
    lista = []
    for f in reinicios():
        fila = {}
        for auto, pos in autos.items():
            avance = ((pos[f - 1][0] - pos[f - 2][0]) + (pos[f + 1][0] - pos[f][0])) / 2
            fila[auto] = round(pos[f][0] - pos[f - 1][0] - avance, 6)
        lista.append({"fotograma": f, "salto_en": f - 0.5, "salto_x": fila})
    return lista


def mirar(origen, destino):
    dx, dy, dz = (b - a for a, b in zip(origen, destino))
    return math.atan2(math.hypot(dx, dy), -dz), math.atan2(dy, dx) - math.pi / 2


def calcular_camara(referencia):
    """{cuadro: (posicion, giro, lente)} de la camara principal."""
    salida = {}
    for primero, ultimo, _, _ in TOMAS:
        if primero == TOMA_TRASERA:
            continue
        fija, claves = CAMARAS[primero]
        pos = [suave([(k[0], k[1][i]) for k in claves]) for i in range(3)]
        obj = [suave([(k[0], k[2][i]) for k in claves]) for i in range(3)]
        lente = suave([(k[0], k[3]) for k in claves])
        previo = None
        for f in range(primero, ultimo + 1):
            xr = referencia[f]
            p = [c(f) for c in pos]
            o = [c(f) for c in obj]
            o[0] += xr
            if not fija:
                p[0] += xr
            rx, rz = mirar(p, o)
            if previo is not None:
                rz += math.tau * round((previo - rz) / math.tau)
            previo = rz
            k = 0.0 if primero == 1 and f < 20 else TEMBLOR
            rx += k * (math.sin(f * 1.9) + 0.6 * math.sin(f * 3.1 + 1))
            rz += k * (math.sin(f * 1.5 + 2) + 0.6 * math.sin(f * 2.7))
            salida[f] = (tuple(p), (rx, 0.0, rz), lente(f))
    return salida


def orden(autos, f):
    return sorted(autos, key=lambda a: autos[a][f][0])


def cruces_meta(autos):
    """Cuadro (con decimales) en que cada morro cruza la meta en la toma final."""
    primero, ultimo = next(t[:2] for t in TOMAS if t[0] == TOMA_META)
    salida = {}
    for auto, pos in autos.items():
        for f in range(primero, ultimo):
            a, b = pos[f][0], pos[f + 1][0]
            if a > META_X >= b:
                salida[auto] = f + (a - META_X) / (a - b)
    return salida


def comprobar_calculo(referencia, autos, camara):
    """Devuelve (errores, informe)."""
    errores, informe = [], []
    minimo = (9e9, "")
    corte = set(reinicios())
    for f in range(INICIO, FIN + 1):
        for i, a in enumerate(AUTOS):
            x, y = autos[a][f]
            if abs(y) + MEDIO_AUTO > MEDIO_ANCHO - 0.3:
                errores.append(f"{f}: {a} pisa el borde de la pista (Y={y:.2f})")
            if x + MORRO < RECTA[0] or x + COLA > RECTA[1]:
                errores.append(f"{f}: {a} sale de la recta (X={x:.1f})")
            if f > INICIO and f not in corte and x - autos[a][f - 1][0] > 1e-6:
                errores.append(f"{f}: {a} retrocede")
            for b in AUTOS[i + 1:]:
                bx, by = autos[b][f]
                largo = abs(x - bx) - (COLA - MORRO)
                lado = abs(y - by) - 2 * MEDIO_AUTO
                if largo < HOLGURA_LARGO and lado < HOLGURA_LADO:
                    errores.append(f"{f}: {a} y {b} demasiado cerca "
                                   f"(largo {largo:.2f}, lado {lado:.2f})")
                minimo = min(minimo, (max(largo, lado), f"{a} / {b} en {f}"))
        if f in camara:
            (cx, cy, cz), _, _ = camara[f]
            if abs(cy) > MURO - 0.5 or cz < 0.4:
                errores.append(f"{f}: la camara se sale del recinto")
            for a in AUTOS:
                x, y = autos[a][f]
                if (x + MORRO - 0.5 < cx < x + COLA + 0.5
                        and abs(cy - y) < MEDIO_AUTO + 0.5 and cz < 1.8):
                    errores.append(f"{f}: la camara toca a {a}")
    informe.append(f"separacion minima entre contornos: {minimo[0]:.2f} m ({minimo[1]})")

    for a in AUTOS:
        v = {f: (autos[a][f - 1][0] - autos[a][f][0]) * FPS
             for f in range(2, FIN + 1) if f not in corte}
        acel = max((abs(v[f] - v[f - 1]) * FPS, f) for f in v if f - 1 in v)
        lateral = max((abs(autos[a][f + 1][1] - 2 * autos[a][f][1] + autos[a][f - 1][1])
                       * FPS ** 2, f) for f in range(2, FIN))
        informe.append(f"{a}: maxima {max(v.values()) * 3.6:.0f} km/h, aceleracion "
                       f"{acel[0]:.1f} m/s2 en {acel[1]}, lateral {lateral[0]:.1f} en {lateral[1]}")
        if acel[0] > 16 or lateral[0] > 12:
            errores.append(f"{a}: movimiento demasiado brusco ({acel}, {lateral})")

    previo = orden(autos, INICIO)
    informe.append("salida: " + " > ".join(previo))
    for f in range(INICIO + 1, FIN + 1):
        actual = orden(autos, f)
        if actual != previo:
            for a in actual:
                if actual.index(a) < previo.index(a):
                    pasados = [b for b in previo[:previo.index(a)]
                               if actual.index(b) > actual.index(a)]
                    if pasados:
                        informe.append(f"cuadro {f}: {a} pasa a {', '.join(pasados)} "
                                       f"y queda {actual.index(a) + 1}o")
            if f in corte:
                errores.append(f"{f}: el orden cambia justo en un corte")
            previo = actual

    for salto in saltos(autos):
        f = salto["fotograma"]
        distintos = {round(v, 3) for v in salto["salto_x"].values()}
        if max(distintos) - min(distintos) > 0.05:
            errores.append(f"{f}: los autos no saltan lo mismo en el corte {distintos}")

    meta = cruces_meta(autos)
    llegada = sorted(meta, key=meta.get)
    informe.append("meta: " + ", ".join(f"{a} {meta[a]:.1f}" for a in llegada))
    if len(meta) != 5 or llegada[0] != GANADOR:
        errores.append(f"la meta no se resuelve como se esperaba: {meta}")
    return errores, informe


def datos_reinicio(autos):
    """Marcas para recalcular las ruedas por tramos."""
    return {
        "fps": FPS,
        "tramos": [[t[0], t[1]] for t in TOMAS],
        "reinicios": saltos(autos),
        "uso": "avance(f) = x(f) - x(1) - suma de salto_x con fotograma <= f; "
               "giro = avance / radio. El salto ocurre en salto_en, entre dos cuadros.",
    }


# ---------------------------------------------------------------------------
# Blender
# ---------------------------------------------------------------------------

MARCA = "coreografia_carrera"
GUARDADO = "coreografia_original"
COLECCIONES_MUSTANG = ("Body", "Glazing and roof", "Front -Y", "Front +Y", "Rear -Y",
                       "Rear +Y", "Trim", "Front fascia", "Rear body")
PROPIEDADES_RENDER = ("use_motion_blur", "motion_blur_shutter", "motion_blur_position")


class NoAplicable(Exception):
    pass


def decir(texto):
    print(f"[coreografia] {texto}")


def curva_original(datos, ruta, indice):
    from bpy_extras import anim_utils
    ad = datos.animation_data
    if ad is None or ad.action is None or ad.action_slot is None:
        return None
    bolsa = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    return bolsa.fcurves.find(ruta, index=indice) if bolsa else None


def con_cortes(valores):
    """Claves por cuadro. Al borde de cada tramo el movimiento se prolonga 0.49
    cuadros, asi el salto queda entre dos cuadros, fuera del obturador centrado."""
    corte = set(reinicios())
    claves = []
    for f in sorted(valores):
        v = valores[f]
        if f > INICIO and (f in corte or f - 1 not in valores):
            claves.append((f - 0.49, v - 0.49 * (valores[f + 1] - v)))
        claves.append((f, v))
        if f < FIN and (f + 1 in corte or f + 1 not in valores):
            claves.append((f + 0.49, v + 0.49 * (v - valores[f - 1])))
    return claves


def escribir(bolsa, ruta, indice, claves):
    fc = bolsa.fcurves.new(ruta, index=indice)
    fc.keyframe_points.add(len(claves))
    fc.keyframe_points.foreach_set("co", [v for clave in claves for v in clave])
    for punto in fc.keyframe_points:
        punto.interpolation = 'LINEAR'
    fc.update()


def asignar(datos, accion, ranura):
    """Cambia la accion y guarda la original dentro del propio objeto."""
    ad = datos.animation_data
    datos[GUARDADO] = ad.action
    datos[GUARDADO + "_ranura"] = ad.action_slot.handle
    ad.action = accion
    ad.action_slot = ranura


def con_original():
    return [d for grupo in (bpy.data.objects, bpy.data.cameras) for d in grupo
            if GUARDADO in d]


def revertir(escena):
    datos = con_original()
    for d in datos:
        accion, handle = d[GUARDADO], d[GUARDADO + "_ranura"]
        ad = d.animation_data
        ad.action = accion
        ad.action_slot = next(s for s in accion.slots if s.handle == handle)
        del d[GUARDADO], d[GUARDADO + "_ranura"]
    if MARCA in escena:
        previo = json.loads(escena[MARCA])
        for nombre, valor in previo["render"].items():
            setattr(escena.render, nombre, valor)
        bpy.data.objects[CAMARA].data.shift_x = previo["shift_x"]
        del escena[MARCA]
    if "coreografia_reinicios" in escena:
        del escena["coreografia_reinicios"]
    for m in [m for m in escena.timeline_markers if m.name.startswith("REINICIO_")]:
        escena.timeline_markers.remove(m)
    for accion in [a for a in bpy.data.actions if MARCA in a]:
        bpy.data.actions.remove(accion)
    escena.frame_set(escena.frame_current)
    return len(datos)


def piezas_mustang():
    piezas = {}
    for nombre in COLECCIONES_MUSTANG:
        col = bpy.data.collections.get(nombre)
        if col is None:
            raise NoAplicable(f"falta la coleccion {nombre} del Mustang")
        for o in col.objects:
            # "Cámara" esta enlazada en Body; las camaras se animan aparte.
            if "giro_llantas" in o or o.type == 'CAMERA':
                continue
            curvas = [curva_original(o, "location", i) for i in range(3)]
            if None in curvas:
                if o.type in {'MESH', 'CURVE'}:
                    raise NoAplicable(f"{o.name} no tiene claves de posicion")
                continue
            if abs(curvas[0].evaluate(FIN) - curvas[0].evaluate(INICIO) + 60) > 0.01:
                raise NoAplicable(f"{o.name} no avanza como el resto del Mustang")
            piezas[o] = tuple(round(c.evaluate(INICIO), 6) for c in curvas)
    return piezas


def revisar_escena(escena):
    if bpy.app.version < (5, 0, 0):
        raise NoAplicable("hace falta Blender 5.0 o posterior")
    if bpy.app.is_job_running('RENDER'):
        raise NoAplicable("este Blender esta renderizando; espera a que termine")
    if bpy.context.mode != 'OBJECT':
        raise NoAplicable("cambia a Object Mode")
    faltan = [n for n in (*AUTOS[1:], CAMARA, CAMARA_TRASERA, "Linea_de_meta")
              if escena.objects.get(n) is None]
    if faltan:
        raise NoAplicable(f"la escena {escena.name} no contiene {faltan}; elige 'Scene'")
    if (escena.render.fps, escena.frame_start, escena.frame_end) != (FPS, INICIO, FIN):
        raise NoAplicable(f"se esperaban {FPS} fps y los cuadros {INICIO}-{FIN}")
    linea = escena.objects["Linea_de_meta"]
    xs = [(linea.matrix_world @ v.co).x for v in linea.data.vertices]
    if abs((min(xs) + max(xs)) / 2 - META_X) > 0.05:
        raise NoAplicable("la meta no esta donde se esperaba")
    camaras = {}
    for m in sorted((m for m in escena.timeline_markers if m.camera), key=lambda m: m.frame):
        camaras[m.frame] = m.camera.name
    if camaras != {1: CAMARA, 400: CAMARA_TRASERA, 471: CAMARA}:
        raise NoAplicable(f"los marcadores de camara cambiaron: {camaras}")


def encuadre_trasero(escena):
    """Donde caen los McLaren en la imagen durante la toma conservada."""
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    datos = []
    for f in (400, 420, 435, 450, 470):
        escena.frame_set(f)
        for n in (P720, P750):
            m = escena.objects[n].matrix_world
            for p in ((0, -1, 0), (4.5, 1, 1)):
                datos.extend(world_to_camera_view(
                    escena, escena.objects[CAMARA_TRASERA], m @ Vector(p)))
    return datos


def aplicar(escena):
    from bpy_extras import anim_utils
    revisar_escena(escena)
    if con_original():
        decir("ya estaba aplicada: se restaura la original y se vuelve a aplicar")
        revertir(escena)

    referencia, autos = calcular()
    camara = calcular_camara(referencia)
    errores, informe = comprobar_calculo(referencia, autos, camara)
    for linea in informe:
        decir(linea)
    if errores:
        raise NoAplicable("; ".join(errores[:5]))

    # Todo lo que se lee de la animacion original, antes de tocar nada.
    piezas = piezas_mustang()
    cam, trasera = escena.objects[CAMARA], escena.objects[CAMARA_TRASERA]
    original_720 = curva_original(escena.objects[P720], "location", 0)
    tras = {(r, i): curva_original(trasera, r, i)
            for r in ("location", "rotation_euler") for i in range(3)}
    if None in tras.values() or curva_original(cam.data, "lens", 0) is None:
        raise NoAplicable("las camaras no tienen las claves esperadas")
    t0, t1 = next(t[:2] for t in TOMAS if t[0] == TOMA_TRASERA)
    conservada = {}
    for (ruta, i), fc in tras.items():
        conservada[ruta, i] = {f: fc.evaluate(f) for f in range(t0, t1 + 1)}
    for f in range(t0, t1 + 1):
        conservada["location", 0][f] += autos[P720][f][0] - original_720.evaluate(f)
    encuadre = encuadre_trasero(escena)

    escena[MARCA] = json.dumps({
        "render": {n: getattr(escena.render, n) for n in PROPIEDADES_RENDER},
        "shift_x": cam.data.shift_x})
    try:
        accion = bpy.data.actions.new("Coreografia carrera")
        accion[MARCA] = True

        def ranura(nombre, tipo='OBJECT'):
            r = accion.slots.new(id_type=tipo, name=nombre)
            return r, anim_utils.action_ensure_channelbag_for_slot(accion, r)

        def recorrido(nombre, auto, base=(0.0, 0.0, 0.0)):
            r, bolsa = ranura(nombre)
            for i in (0, 1):
                escribir(bolsa, "location", i, con_cortes(
                    {f: p[i] + base[i] for f, p in autos[auto].items()}))
            escribir(bolsa, "location", 2, [(INICIO, base[2]), (FIN, base[2])])
            return r

        for nombre in AUTOS[1:]:
            asignar(escena.objects[nombre], accion, recorrido(nombre, nombre))
        ranuras = {}
        for pieza, base in piezas.items():
            if base not in ranuras:
                ranuras[base] = recorrido(f"Mustang {len(ranuras)}", MUSTANG, base)
            asignar(pieza, accion, ranuras[base])

        r, bolsa = ranura(CAMARA)
        for i in range(3):
            escribir(bolsa, "location", i, con_cortes({f: c[0][i] for f, c in camara.items()}))
            escribir(bolsa, "rotation_euler", i,
                     con_cortes({f: c[1][i] for f, c in camara.items()}))
        asignar(cam, accion, r)
        r, bolsa = ranura("Camera lente", 'CAMERA')
        escribir(bolsa, "lens", 0, con_cortes({f: c[2] for f, c in camara.items()}))
        asignar(cam.data, accion, r)
        cam.data.shift_x = 0.0

        r, bolsa = ranura(CAMARA_TRASERA)
        for (ruta, i), valores in conservada.items():
            escribir(bolsa, ruta, i, con_cortes(valores))
        asignar(trasera, accion, r)

        if DESENFOQUE:
            escena.render.use_motion_blur = True
            escena.render.motion_blur_shutter = 0.5
            escena.render.motion_blur_position = 'CENTER'
        for f in reinicios():
            escena.timeline_markers.new(f"REINICIO_{f}", frame=f)
        marcas = json.dumps(datos_reinicio(autos), ensure_ascii=False, indent=1)
        escena["coreografia_reinicios"] = marcas

        comprobar_escena(escena, autos, piezas, camara, encuadre)
    except Exception:
        revertir(escena)
        decir("se restauro la animacion original")
        raise
    decir(f"LISTO: {len(piezas)} piezas del Mustang, 4 autos y 2 camaras. No se ha guardado.")
    decir("Falta ejecutar wheel_spin.py: el giro anterior ya no corresponde.")


def comprobar_escena(escena, autos, piezas, camara, encuadre):
    peor = 0.0
    muestras = sorted({f + d for f in reinicios() for d in (-1, 0)} | {1, 60, 435, 660, 720})
    libres = [(p, b) for p, b in piezas.items() if p.parent is None]
    for f in muestras:
        escena.frame_set(f)
        for n in AUTOS[1:]:
            t = escena.objects[n].matrix_world.translation
            peor = max(peor, abs(t.x - autos[n][f][0]), abs(t.y - autos[n][f][1]), abs(t.z))
        for p, b in libres:
            t = p.matrix_world.translation
            peor = max(peor, abs(t.x - b[0] - autos[MUSTANG][f][0]),
                       abs(t.y - b[1] - autos[MUSTANG][f][1]), abs(t.z - b[2]))
        esperada = CAMARA_TRASERA if 400 <= f <= 470 else CAMARA
        if escena.camera.name != esperada:
            raise NoAplicable(f"en {f} la camara activa es {escena.camera.name}")
    if peor > 0.001:
        raise NoAplicable(f"los autos no siguen la coreografia (error {peor:.4f} m)")
    decir(f"posiciones comprobadas en {len(muestras)} cuadros, error {peor * 1000:.3f} mm")

    # El obturador no debe ver el salto: a +-0.25 cuadros el avance es normal.
    for f in reinicios():
        for n in AUTOS[1:]:
            fc = curva_original(escena.objects[n], "location", 0)
            for g in (f - 1, f):
                if abs(fc.evaluate(g + 0.25) - fc.evaluate(g - 0.25)) > 2.0:
                    raise NoAplicable(f"el salto de {f} entra en el obturador")
    diferencia = max(abs(a - b) for a, b in zip(encuadre, encuadre_trasero(escena)))
    if diferencia > 0.001:
        raise NoAplicable(f"cambio el encuadre de la toma 400-470 ({diferencia:.5f})")
    decir(f"toma 400-470 con el mismo encuadre de los McLaren (diferencia {diferencia:.6f})")


def carpeta():
    if bpy and bpy.data.filepath:
        return Path(bpy.data.filepath).parent
    return Path(__file__).resolve().parent


def main_blender():
    escena = bpy.context.scene
    cuadro = escena.frame_current
    try:
        bpy.ops.ed.undo_push(message="Antes de coreografia_carrera")
    except RuntimeError:
        pass
    resultado = ""
    try:
        if MODO == "REVERTIR":
            resultado = f"Restaurada la animacion original de {revertir(escena)} elementos"
        else:
            aplicar(escena)
            resultado = "Coreografia aplicada. Falta recalcular las ruedas"
    except NoAplicable as motivo:
        resultado = f"NO SE PUDO: {motivo}"
    except Exception:
        resultado = "ERROR: " + traceback.format_exc()
    finally:
        escena.frame_set(cuadro)
    decir(resultado)
    try:
        bpy.ops.ed.undo_push(message="Coreografia de la carrera")
    except RuntimeError:
        pass
    (carpeta() / "coreografia_registro.txt").write_text(resultado + "\n", encoding="utf-8")
    if not bpy.app.background:
        bpy.context.window_manager.popup_menu(
            lambda menu, _: menu.layout.label(text=resultado.splitlines()[-1][:160]),
            title="Coreografia", icon='INFO')


def main_calculo():
    referencia, autos = calcular()
    errores, informe = comprobar_calculo(referencia, autos, calcular_camara(referencia))
    print("\n".join(informe))
    print("\n".join(["ERRORES:", *errores[:20]]) if errores else "SIN ERRORES")
    if errores:
        sys.exit(1)
    ruta = carpeta() / "coreografia_reinicios.json"
    ruta.write_text(json.dumps(datos_reinicio(autos), ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")
    print("marcas:", ruta)


if __name__ == "__main__":
    if bpy:
        main_blender()
    else:
        main_calculo()
