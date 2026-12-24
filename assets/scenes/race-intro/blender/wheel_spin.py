"""
wheel_spin.py - Giro de las llantas de los cinco autos (Blender 5.2)

Se ejecuta DENTRO de la escena abierta de "Carrera Sprint.blend":
    Scripting > Open > wheel_spin.py > Run Script

Que hace
  - Mide en la malla el centro, el eje y el radio de cada rueda.
  - Ferrari 458/488 y McLaren 720S/750S: cada rueda cuelga de un pivote
    situado en su centro. Los pivotes que ya existen se reutilizan.
  - Mustang: sus piezas estan sueltas y cada una tiene sus claves. Se agrupan
    bajo dos empties por rueda sin tocar esas claves (ver animar_mustang).
  - El giro sale de la trayectoria vigente del propio auto: angulo = metros
    rodados / radio, con una clave lineal por fotograma.
  - En los cortes de race_choreography.py los autos vuelven atras en la pista.
    Ese salto no cuenta como avance y lleva claves propias a ambos lados, entre
    dos fotogramas, para que no entre en el desenfoque de movimiento.
  - Las pinzas de freno se separan para que avancen sin girar.
  - Comprueba el resultado y escribe "giro_llantas_registro.txt" junto al .blend.

Que NO hace
  No guarda el .blend, no renderiza y no modifica claves existentes.

Orden con la coreografia
  1. race_choreography.py    2. wheel_spin.py
  Cada vez que se aplique, cambie o revierta la coreografia hay que ejecutar
  este script otra vez: lee las curvas y los cortes vigentes en la escena,
  reutiliza los pivotes y reemplaza sus propias claves.
"""

import hashlib
import json
import math
import re
import traceback
from datetime import datetime
from pathlib import Path

import bpy
import numpy as np
from bpy_extras import anim_utils
from mathutils import Matrix, Vector

# ---------------------------------------------------------------------------
# Configuracion
# ---------------------------------------------------------------------------

SOLO_ANALIZAR = False       # True: mide y registra, sin cambiar nada
CORREGIR_PIVOTES = True     # compensa los pivotes previos con rotacion delta
SEPARAR_PINZAS = True       # False: la pinza gira con la rueda

INICIO, FIN = 1, 720
FOTOGRAMAS_PRUEBA = (1, 60, 120, 180, 240, 311, 360, 420, 480, 540, 600, 660, 720)
FOTOGRAMAS_CURVA = range(INICIO, FIN + 1, 20)   # comparacion entre curvas

# Cortes que race_choreography.py deja anotados en la escena al aplicarse.
REINICIOS = "coreografia_reinicios"
JUNTO_AL_CORTE = (-0.5, -0.25, -0.05, 0.05, 0.25, 0.5)   # comprobaciones, en cuadros
AVANCE_MAXIMO = 5.0         # m por fotograma (430 km/h); mas es un salto

# Etiqueta -> empty que mueve el auto.
AUTOS_INSTANCIADOS = {
    "458": "Ferrari 458",
    "488": "Ferrari 488",
    "720S": "McLaren 720S",
    "750S": "McLaren 750S",
}
# El Mustang no tiene empty: una coleccion por rueda. Avanza hacia -X,
# asi que su izquierda es -Y.
RUEDAS_MUSTANG = {"FL": "Front -Y", "FR": "Front +Y", "RL": "Rear -Y", "RR": "Rear +Y"}

POSICIONES = {("Front", "left"): "FL", ("Front", "right"): "FR",
              ("Rear", "left"): "RL", ("Rear", "right"): "RR"}
PATRON_RUEDA = re.compile(r"^(Front|Rear) (left|right)(\.\d+)?( \| giro)?$")

LLANTA, BUJE = "Barrel", "Hub"
NEUMATICO = ("Tyre", "Track rubber")
PINZA = ("Caliper", "Brake caliper")

MARCA = "giro_llantas"      # propiedad que identifica lo creado por el script
REGISTRO = "giro_llantas_registro.txt"

TOL_POSICION = 0.0005       # m
TOL_ANGULO = 0.002          # rad
TOL_EJE = math.radians(0.5)


class NoAplicable(Exception):
    """Motivo por el que una rueda no se puede animar."""


# ---------------------------------------------------------------------------
# Registro
# ---------------------------------------------------------------------------

class Registro:
    def __init__(self):
        self.lineas = []
        self.cuenta = {}

    def anotar(self, tipo, texto):
        self.cuenta[tipo] = self.cuenta.get(tipo, 0) + 1
        self.lineas.append(f"[{tipo}] {texto}")
        print(self.lineas[-1])

    def guardar(self):
        carpeta = Path(bpy.data.filepath).parent if bpy.data.filepath else Path.home()
        ruta = carpeta / REGISTRO
        resumen = ", ".join(f"{k}: {v}" for k, v in sorted(self.cuenta.items()))
        cabecera = (f"===== {datetime.now():%Y-%m-%d %H:%M:%S} | "
                    f"{bpy.data.filepath or 'sin guardar'} | Blender {bpy.app.version_string}")
        with open(ruta, "a", encoding="utf-8") as f:
            f.write("\n".join([cabecera, *self.lineas, f"RESUMEN {resumen}", "", ""]))
        return ruta, resumen


# ---------------------------------------------------------------------------
# Medicion de la rueda
# ---------------------------------------------------------------------------

def nombre_base(obj):
    return re.sub(r"\.\d+$", "", obj.name)


def es_pinza(obj):
    return nombre_base(obj) in PINZA


def matriz_local(obj):
    """Matriz respecto al padre (o al mundo si no tiene)."""
    return obj.matrix_parent_inverse @ obj.matrix_basis if obj.parent else obj.matrix_basis.copy()


def matriz_respecto(obj, raiz):
    """Matriz de `obj` en el espacio de `raiz` (None = mundo)."""
    m = Matrix.Identity(4)
    while obj is not None and obj != raiz:
        m = matriz_local(obj) @ m
        obj = obj.parent
    return m


def vertices(obj, matriz):
    datos = obj.data.vertices
    co = np.empty(len(datos) * 3, dtype=np.float32)
    datos.foreach_get("co", co)
    m = np.array([list(fila) for fila in matriz], dtype=float)
    return co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]


def medir_rueda(objetos, matriz_de):
    """Centro, eje y radio a partir de la geometria de la rueda."""
    piezas = {}
    for obj in objetos:
        if obj.type == 'MESH':
            piezas.setdefault(nombre_base(obj), obj)
    llanta, buje = piezas.get(LLANTA), piezas.get(BUJE)
    neumatico = next((piezas[n] for n in NEUMATICO if n in piezas), None)
    if not (llanta and buje and neumatico):
        raise NoAplicable("faltan la llanta, el buje o el neumatico para medir")

    v_llanta = vertices(llanta, matriz_de(llanta))
    v_buje = vertices(buje, matriz_de(buje))
    v_goma = vertices(neumatico, matriz_de(neumatico))

    # Un solido de revolucion tiene dos varianzas iguales; la distinta es el eje.
    valores, ejes = np.linalg.eigh(np.cov((v_llanta - v_llanta.mean(axis=0)).T))
    i = 0 if abs(valores[1] - valores[2]) < abs(valores[0] - valores[1]) else 2
    desvio = math.acos(min(1.0, abs(ejes[1, i])))
    if desvio > TOL_EJE:
        raise NoAplicable(f"el eje se desvia {math.degrees(desvio):.2f} grados de Y")

    centro = (v_llanta.min(axis=0) + v_llanta.max(axis=0)) / 2
    centro_buje = (v_buje.min(axis=0) + v_buje.max(axis=0)) / 2
    descentrado = math.hypot(centro[0] - centro_buje[0], centro[2] - centro_buje[2])
    if descentrado > 0.002:
        raise NoAplicable(f"llanta y buje no comparten centro ({descentrado * 1000:.1f} mm)")

    radio = float(np.hypot(v_goma[:, 0] - centro[0], v_goma[:, 2] - centro[2]).max())
    # A lo largo del eje cualquier punto vale; se usa el buje.
    return Vector((float(centro[0]), float(centro_buje[1]), float(centro[2]))), radio, desvio


# ---------------------------------------------------------------------------
# Curvas de animacion (acciones por capas de Blender 5)
# ---------------------------------------------------------------------------

def curva(obj, ruta, indice):
    ad = obj.animation_data
    if ad is None or ad.action is None or ad.action_slot is None:
        return None
    bolsa = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    return bolsa.fcurves.find(ruta, index=indice) if bolsa else None


def curva_avance(obj, indice):
    fc = curva(obj, "location", indice)
    if fc is None or len(fc.keyframe_points) == 0:
        raise NoAplicable(f"{obj.name} no tiene claves de posicion en el eje {'XYZ'[indice]}")
    if len(fc.modifiers):
        raise NoAplicable(f"la posicion de {obj.name} usa modificadores de curva")
    return fc


def escribir_claves(fc, tiempos, valores):
    """Una clave lineal por instante. No se toca ninguna otra propiedad de la
    curva entre crear las claves y darles su fotograma."""
    fc.keyframe_points.add(len(valores))
    for punto, t, valor in zip(fc.keyframe_points, tiempos, valores):
        punto.interpolation = 'LINEAR'
        punto.co = (t, valor)
    fc.update()
    if len(fc.keyframe_points) != len(valores):
        raise RuntimeError(f"{fc.data_path}: quedaron {len(fc.keyframe_points)} claves "
                           f"de {len(valores)}")


def limpiar_animacion(obj):
    """Quita la animacion de un empty creado por este script."""
    if MARCA not in obj:
        raise NoAplicable(f"{obj.name} no lo creo este script; no se toca su animacion")
    accion = obj.animation_data.action if obj.animation_data else None
    obj.animation_data_clear()
    if accion is not None and MARCA in accion and accion.users == 0:
        bpy.data.actions.remove(accion)


def animar(obj, tiempos, canales):
    """Claves nuevas para un empty del script. `canales`: (ruta, indice, valores).

    La accion se completa antes de asignarla, como hacen los importadores
    incluidos en Blender."""
    limpiar_animacion(obj)
    accion = bpy.data.actions.new(f"{obj.name} giro")
    accion[MARCA] = True
    hueco = accion.slots.new(obj.id_type, obj.name)
    bolsa = anim_utils.action_ensure_channelbag_for_slot(accion, hueco)
    for ruta, indice, valores in canales:
        escribir_claves(bolsa.fcurves.new(ruta, index=indice), tiempos, valores)
    ad = obj.animation_data_create()
    ad.action = accion
    ad.action_slot = hueco


# ---------------------------------------------------------------------------
# Trayectoria vigente
# ---------------------------------------------------------------------------

def leer_cortes(escena):
    """[(instante del salto, {auto: metros})] de la coreografia aplicada."""
    texto = escena.get(REINICIOS)
    if not texto:
        return []
    return [(r["salto_en"], r["salto_x"]) for r in json.loads(texto)["reinicios"]]


def muestrear(fc, tiempos):
    return [fc.evaluate(t) for t in tiempos]


def varia(fc):
    return fc is not None and any(
        abs(fc.evaluate(f) - fc.evaluate(INICIO)) > 1e-4 for f in FOTOGRAMAS_CURVA)


def leer_avance(obj, nombre, cortes, reg, etiqueta):
    """Curvas de posicion, instantes de las claves y metros rodados en cada uno.

    Los instantes son todos los fotogramas y ademas las claves que el auto tenga
    entre dos fotogramas, que es donde la coreografia pone los saltos.
    La rueda solo rueda con el avance a lo largo del auto: un desplazamiento
    lateral no la hace girar. Si el auto cambia de direccion, se suma el avance
    de cada instante en la direccion que tiene en ese momento."""
    curvas = [curva_avance(obj, i) for i in range(3)]
    claves = {p.co[0] for fc in curvas for p in fc.keyframe_points}
    if min(claves) < INICIO or max(claves) > FIN:
        reg.anotar("AVISO", f"{etiqueta}: hay claves de posicion fuera de {INICIO}-{FIN}; "
                            "ajusta INICIO y FIN")
    tiempos = sorted({float(f) for f in range(INICIO, FIN + 1)}
                     | {t for t in claves if INICIO < t < FIN})

    saltos = {}
    for instante, metros in cortes:
        k = next(k for k, t in enumerate(tiempos) if t > instante)
        if tiempos[k] - tiempos[k - 1] > 0.1:
            raise NoAplicable(f"{obj.name} no tiene claves a ambos lados del corte {instante}")
        saltos[k] = metros[nombre]

    x, y = muestrear(curvas[0], tiempos), muestrear(curvas[1], tiempos)
    fc_rumbo = curva(obj, "rotation_euler", 2)
    rumbo = muestrear(fc_rumbo, tiempos) if fc_rumbo else [obj.rotation_euler[2]] * len(x)
    rodado = [0.0]
    for k in range(1, len(x)):
        a = (rumbo[k] + rumbo[k - 1]) / 2
        paso = ((x[k] - x[k - 1] - saltos.get(k, 0.0)) * math.cos(a)
                + (y[k] - y[k - 1]) * math.sin(a))
        if abs(paso) > AVANCE_MAXIMO * (tiempos[k] - tiempos[k - 1]):
            raise NoAplicable(
                f"{obj.name} salta {x[k] - x[k - 1]:.2f} m cerca del fotograma {tiempos[k]:.2f} "
                "y no coincide con los cortes anotados; vuelve a aplicar la coreografia")
        rodado.append(rodado[-1] + paso)
    return curvas, tiempos, rodado


def canal_giro(rodado, radio):
    """Rodadura sin deslizar: al avanzar hacia -X, el giro en Y es negativo."""
    return "rotation_euler", 1, [s / radio for s in rodado]


def compensar_giro(pivote, tiempos, rodado, radio):
    """Suma en la rotacion delta lo que le falta al giro ya animado.

    Devuelve el mayor desfase, en metros, que tenian las claves originales."""
    fc_giro = curva(pivote, "rotation_euler", 1)
    if fc_giro is None:
        raise NoAplicable(f"{pivote.name} no tiene claves de giro en Y")
    faltan = [s / radio - fc_giro.evaluate(t) for t, s in zip(tiempos, rodado)]
    if CORREGIR_PIVOTES:
        ad = pivote.animation_data
        bolsa = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
        previa = bolsa.fcurves.find("delta_rotation_euler", index=1)
        if previa is not None:
            bolsa.fcurves.remove(previa)
        escribir_claves(bolsa.fcurves.new("delta_rotation_euler", index=1), tiempos, faltan)
    return max(abs(v) for v in faltan) * radio


def huella_claves():
    """Resumen de todas las claves ajenas al script, para comprobar que no cambian."""
    def resumen(puntos):
        partes = []
        for campo, tipo, tam in (("co", np.float32, 2), ("handle_left", np.float32, 2),
                                 ("handle_right", np.float32, 2), ("interpolation", np.int32, 1)):
            datos = np.empty(len(puntos) * tam, dtype=tipo)
            puntos.foreach_get(campo, datos)
            partes.append(datos.tobytes())
        return hashlib.sha1(b"".join(partes)).digest()

    huella = {}
    for accion in bpy.data.actions:
        if MARCA in accion:
            continue
        for capa in accion.layers:
            for tira in capa.strips:
                for bolsa in tira.channelbags:
                    for fc in bolsa.fcurves:
                        if fc.data_path == "delta_rotation_euler":
                            continue
                        clave = (accion.name, bolsa.slot_handle, fc.data_path, fc.array_index)
                        huella[clave] = resumen(fc.keyframe_points)
    return huella


# ---------------------------------------------------------------------------
# Montaje
# ---------------------------------------------------------------------------

def crear_empty(nombre, coleccion, padre=None, tipo='ARROWS', tam=0.25):
    obj = bpy.data.objects.new(nombre, None)
    obj[MARCA] = True
    obj.rotation_mode = 'XYZ'
    obj.empty_display_type = tipo
    obj.empty_display_size = tam
    coleccion.objects.link(obj)
    if padre is not None:
        obj.parent = padre
        obj.matrix_parent_inverse = Matrix.Identity(4)
    return obj


def separar_pinza(rueda, auto, etiqueta, m_rueda, reg):
    """Instancia la pinza aparte. No duplica mallas ni altera la coleccion
    original: solo enlaza los mismos objetos en dos colecciones nuevas."""
    original = rueda.instance_collection
    if MARCA in original:
        return
    objetos = list(original.all_objects)
    pinzas = [o for o in objetos if es_pinza(o)]
    if not pinzas:
        reg.anotar("AVISO", f"{etiqueta}: no se encontro la pinza; no se separa")
        return
    nuevas = {}
    for sufijo, grupo in (("giro", [o for o in objetos if not es_pinza(o)]),
                          ("pinza", pinzas)):
        col = bpy.data.collections.new(f"{original.name} | {sufijo}")
        col[MARCA] = True
        col.instance_offset = original.instance_offset
        for obj in grupo:
            col.objects.link(obj)
        nuevas[sufijo] = col

    fija = crear_empty(f"Pinza {etiqueta}", auto.users_collection[0], auto, 'PLAIN_AXES', 0.1)
    fija.matrix_parent_inverse = m_rueda
    fija.instance_type = 'COLLECTION'
    fija.instance_collection = nuevas["pinza"]
    rueda.instance_collection = nuevas["giro"]
    reg.anotar("HECHO", f"{etiqueta}: pinza de freno separada; avanza sin girar")


def animar_instanciada(auto, rueda, etiqueta, cortes, reg):
    """Rueda de un auto formado por empties que instancian colecciones."""
    col = rueda.instance_collection
    m_rueda = matriz_respecto(rueda, auto)
    m_col = m_rueda @ Matrix.Translation(-Vector(col.instance_offset))
    centro, radio, desvio = medir_rueda(
        col.all_objects, lambda o: m_col @ matriz_respecto(o, None))
    _, tiempos, rodado = leer_avance(auto, auto.name, cortes, reg, etiqueta)
    reg.anotar("MEDIDA", f"{etiqueta}: centro ({centro.x:.4f}, {centro.y:.4f}, {centro.z:.4f}), "
                         f"radio {radio:.4f} m, desvio del eje {math.degrees(desvio):.3f} grados")

    pivote = rueda.parent
    if pivote == auto:
        pivote = None
    elif pivote is None or pivote.type != 'EMPTY' or pivote.parent != auto:
        raise NoAplicable("la rueda cuelga de un objeto que no es un pivote del auto")
    ajeno = pivote is not None and MARCA not in pivote
    if ajeno:
        if pivote.rotation_mode != 'XYZ' or max(abs(a) for a in pivote.rotation_euler) > 1e-4:
            raise NoAplicable(f"{pivote.name} no esta en reposo en el fotograma {INICIO}")
        if any(curva(pivote, "location", i) for i in range(3)):
            raise NoAplicable(f"{pivote.name} tiene claves de posicion; no se recoloca")
    if SOLO_ANALIZAR:
        reg.anotar("ANALISIS", f"{etiqueta}: " + (
            f"se reutilizaria {pivote.name}" if pivote else "se crearia un pivote"))
        return None

    if pivote is None:
        pivote = crear_empty(f"Pivote {etiqueta}", auto.users_collection[0], auto)
        pivote.location = centro
        reg.anotar("HECHO", f"{etiqueta}: creado {pivote.name}")
    else:
        error = math.hypot(pivote.location.x - centro.x, pivote.location.z - centro.z)
        pivote.location = (centro.x, pivote.location.y, centro.z)
        reg.anotar("HECHO", f"{etiqueta}: reutilizado {pivote.name}; centro ajustado "
                            f"{error * 1000:.1f} mm")

    # La rueda conserva su sitio: el inverso absorbe la posicion del pivote.
    m_basis = rueda.matrix_basis.copy()
    rueda.parent = pivote
    rueda.matrix_parent_inverse = (
        matriz_local(pivote).inverted() @ m_rueda @ m_basis.inverted())

    if ajeno:
        desfase = compensar_giro(pivote, tiempos, rodado, radio)
        if CORREGIR_PIVOTES:
            reg.anotar("HECHO", f"{etiqueta}: claves originales intactas; se compenso en la "
                                f"rotacion delta un desfase de hasta {desfase:.2f} m")
        else:
            reg.anotar("AVISO", f"{etiqueta}: giro original sin corregir; se desfasa hasta "
                                f"{desfase:.2f} m del avance")
    else:
        animar(pivote, tiempos, [canal_giro(rodado, radio)])
        reg.anotar("HECHO", f"{etiqueta}: claves de giro creadas, "
                            f"{rodado[-1] / radio / math.tau:.2f} vueltas")

    if SEPARAR_PINZAS:
        separar_pinza(rueda, auto, etiqueta, m_rueda, reg)
    return {"etiqueta": etiqueta, "objeto": rueda, "centro": centro, "radio": radio,
            "local": m_rueda.inverted() @ centro, "tiempos": tiempos, "rodado": rodado,
            "auto": auto, "pivote": pivote, "verificar_giro": not ajeno or CORREGIR_PIVOTES}


def animar_mustang(posicion, coleccion, cortes, reg):
    """Rueda del Mustang, formada por piezas sueltas con claves propias.

    Las claves de cada pieza ya la trasladan con el auto, asi que un pivote
    normal duplicaria el avance. Se usan dos empties:
        Pivote       en el centro de la rueda; avanza con el auto y gira
        Compensador  hijo del pivote, con el desplazamiento opuesto
    El conjunto equivale a girar alrededor de un centro que se mueve, y las
    piezas conservan sus claves tal como estan."""
    etiqueta = f"Mustang {posicion}"
    todas = [o for o in coleccion.objects if o.type in {'MESH', 'CURVE'}]
    ref = next((o for o in todas if nombre_base(o) == BUJE), None)
    if ref is None:
        raise NoAplicable("no se encontro el buje")
    curvas, tiempos, rodado = leer_avance(ref, "Mustang", cortes, reg, etiqueta)
    if any(varia(curva(ref, "rotation_euler", i)) for i in range(3)):
        raise NoAplicable("sus piezas tienen rotacion animada; el Mustang solo admite traslacion")
    centro, radio, desvio = medir_rueda(todas, lambda o: o.matrix_basis)
    reg.anotar("MEDIDA", f"{etiqueta}: centro ({centro.x:.4f}, {centro.y:.4f}, {centro.z:.4f}), "
                         f"radio {radio:.4f} m, desvio del eje {math.degrees(desvio):.3f} grados")

    compensador = ref.parent
    if compensador is not None and MARCA not in compensador:
        raise NoAplicable(f"el buje ya cuelga de {compensador.name}")

    muestras = [*FOTOGRAMAS_CURVA, *(t for t in tiempos if t != int(t))]

    def recorrido(fc):
        return [fc.evaluate(t) - fc.evaluate(INICIO) for t in muestras]

    esperado = [recorrido(fc) for fc in curvas]
    giran = []
    for obj in todas:
        if es_pinza(obj) and SEPARAR_PINZAS:
            continue
        motivo = None
        if obj.parent is not None and obj.parent != compensador:
            motivo = f"ya cuelga de {obj.parent.name}"
        elif len(obj.constraints):
            motivo = "tiene restricciones"
        else:
            propias = [curva(obj, "location", i) for i in range(3)]
            if None in propias:
                motivo = "no tiene claves de posicion"
            elif any(abs(a - b) > 1e-4 for fc, camino in zip(propias, esperado)
                     for a, b in zip(recorrido(fc), camino)):
                motivo = "no avanza igual que el buje"
        if motivo:
            reg.anotar("OMITIDO", f"{etiqueta}: {obj.name} {motivo}")
        else:
            giran.append(obj)
    if ref not in giran:
        raise NoAplicable("el buje no se puede animar")
    if SOLO_ANALIZAR:
        reg.anotar("ANALISIS", f"{etiqueta}: girarian {len(giran)} piezas")
        return None

    if compensador is None:
        pivote = crear_empty(f"Pivote {etiqueta}", coleccion)
        compensador = crear_empty(f"Compensador {etiqueta}", coleccion, pivote, 'PLAIN_AXES', 0.05)
        reg.anotar("HECHO", f"{etiqueta}: creados {pivote.name} y {compensador.name}")
    else:
        pivote = compensador.parent
        reg.anotar("HECHO", f"{etiqueta}: reutilizados {pivote.name} y {compensador.name}")
    ida = []
    for i, fc in enumerate(curvas):
        desfase = centro[i] - fc.evaluate(INICIO)
        ida.append(("location", i, [p + desfase for p in muestrear(fc, tiempos)]))
    animar(pivote, tiempos, [*ida, canal_giro(rodado, radio)])
    animar(compensador, tiempos, [(ruta, i, [-v for v in valores]) for ruta, i, valores in ida])
    for obj in giran:
        obj.parent = compensador
        obj.matrix_parent_inverse = Matrix.Identity(4)
    reg.anotar("HECHO", f"{etiqueta}: giran {len(giran)} piezas, "
                        f"{rodado[-1] / radio / math.tau:.2f} vueltas; "
                        f"{len(todas) - len(giran)} sin girar (pinza u omitidas)")
    return {"etiqueta": etiqueta, "objeto": ref, "centro": centro, "radio": radio,
            "local": ref.matrix_basis.inverted() @ centro, "tiempos": tiempos, "rodado": rodado,
            "auto": None, "camino": ida, "pivote": pivote, "verificar_giro": True}


# ---------------------------------------------------------------------------
# Comprobacion
# ---------------------------------------------------------------------------

def objetos_vigilados():
    """Ruedas y piezas cuyo sitio en el fotograma inicial no debe cambiar."""
    vigilados = []
    for nombre in AUTOS_INSTANCIADOS.values():
        auto = bpy.data.objects.get(nombre)
        if auto:
            vigilados += [auto] + [o for o in auto.children_recursive
                                   if o.instance_type == 'COLLECTION' and MARCA not in o]
    for nombre in RUEDAS_MUSTANG.values():
        col = bpy.data.collections.get(nombre)
        if col:
            vigilados += [o for o in col.objects if MARCA not in o]
    return vigilados


def mayor_diferencia(a, b):
    return max(abs(a[i][j] - b[i][j]) for i in range(4) for j in range(4))


def medir_errores(escena, ruedas, cortes):
    """Mayor error de cada rueda: (centro en m, pivote en m, giro en rad).

    Junto a cada corte mide tambien entre fotogramas, como el desenfoque."""
    errores = {r["etiqueta"]: [0.0, 0.0, 0.0] for r in ruedas}
    instantes = sorted({*FOTOGRAMAS_PRUEBA,
                        *(corte + d for corte, _ in cortes for d in JUNTO_AL_CORTE)})
    for t in instantes:
        escena.frame_set(int(t), subframe=t - int(t))
        for r in ruedas:
            # Todo se mide respecto al auto; el Mustang no tiene empty propio.
            m = r["objeto"].matrix_world
            pivote = r["pivote"].matrix_world
            esperado = r["centro"]
            if r["auto"] is not None:
                al_auto = r["auto"].matrix_world.inverted()
                m, pivote = al_auto @ m, al_auto @ pivote
            else:
                esperado = Vector([np.interp(t, r["tiempos"], v) for _, _, v in r["camino"]])
            e = errores[r["etiqueta"]]
            e[0] = max(e[0], (m @ r["local"] - esperado).length)
            # El centro del Mustang quedaria bien aunque sus empties no se
            # movieran, asi que tambien se mide el pivote.
            p = pivote.translation
            e[1] = max(e[1], math.hypot(p.x - esperado.x, p.z - esperado.z))
            if r["verificar_giro"]:
                giro = math.atan2(m[0][2], m[0][0])
                previsto = np.interp(t, r["tiempos"], r["rodado"]) / r["radio"]
                resto = (giro - previsto + math.pi) % math.tau - math.pi
                e[2] = max(e[2], abs(resto))
    return errores


def correcta(error):
    return max(error[:2]) <= TOL_POSICION and error[2] <= TOL_ANGULO


def diagnostico(escena, rueda):
    """Datos para saber en que paso se pierde el movimiento."""
    f = 120
    escena.frame_set(f)
    partes = []
    for obj in (rueda["pivote"], rueda["objeto"].parent):
        ad = obj.animation_data
        for ruta in ("location", "rotation_euler", "delta_rotation_euler"):
            for i in range(3):
                fc = curva(obj, ruta, i)
                if fc is not None:
                    partes.append(f"{obj.name} {ruta}[{i}]: {len(fc.keyframe_points)} claves, "
                                  f"curva {fc.evaluate(f):.4f}, "
                                  f"propiedad {getattr(obj, ruta)[i]:.4f}")
        partes.append(f"{obj.name}: modo {obj.rotation_mode}, "
                      f"accion {ad.action.name if ad and ad.action else None}")
    return f"fotograma {f}: " + " | ".join(partes)


def inventario(escena, reg):
    """Cuenta lo creado por el script para detectar duplicados."""
    creados = {}
    for obj in escena.objects:
        if MARCA in obj:
            creados.setdefault(obj.name.split()[0], []).append(obj)
    repetidos = [o.name for grupo in creados.values() for o in grupo
                 if re.search(r"\.\d+$", o.name)]
    texto = ", ".join(f"{k}: {len(v)}" for k, v in sorted(creados.items()))
    reg.anotar("ERROR" if repetidos else "INVENTARIO",
               f"empties creados por el script: {texto}"
               + (f"; posibles duplicados: {repetidos}" if repetidos else "; sin duplicados"))


def comprobar(escena, ruedas, cortes, reposo, claves, reg):
    """Escribe las comprobaciones y devuelve cuantas ruedas estan bien."""
    errores = medir_errores(escena, ruedas, cortes)
    escena.frame_set(INICIO)
    movidos = [(mayor_diferencia(o.matrix_world, m), o.name) for o, m in reposo.items()]
    peor, nombre = max(movidos)
    reg.anotar("VERIFICADO" if peor <= TOL_POSICION else "ERROR",
               f"fotograma {INICIO}: {len(movidos)} objetos comparados con su sitio original; "
               f"mayor diferencia {peor:.6f} ({nombre})")
    for etiqueta, e in errores.items():
        reg.anotar("VERIFICADO" if correcta(e) else "ERROR",
                   f"{etiqueta}: error maximo del centro {e[0] * 1000:.3f} mm, "
                   f"del pivote {e[1] * 1000:.3f} mm, del giro {math.degrees(e[2]):.4f} grados")

    for r in ruedas:
        if not correcta(errores[r["etiqueta"]]):
            reg.anotar("DIAGNOSTICO", f"{r['etiqueta']}: {diagnostico(escena, r)}")

    actuales = huella_claves()
    cambiadas = [k for k, v in claves.items() if actuales.get(k) != v]
    if cambiadas:
        reg.anotar("ERROR", f"cambiaron {len(cambiadas)} curvas previas: {cambiadas[:5]}")
    else:
        reg.anotar("VERIFICADO", f"{len(claves)} curvas previas sin cambios (incluye camaras)")
    return sum(correcta(e) for e in errores.values())


# ---------------------------------------------------------------------------
# Ejecucion
# ---------------------------------------------------------------------------

def intentar(etiqueta, reg, funcion, *argumentos):
    try:
        return funcion(*argumentos)
    except NoAplicable as motivo:
        reg.anotar("NO SE PUDO", f"{etiqueta}: {motivo}")
    except Exception:
        reg.anotar("ERROR", f"{etiqueta}: fallo inesperado\n{traceback.format_exc()}")
    return None


def punto_deshacer(mensaje, reg):
    try:
        bpy.ops.ed.undo_push(message=mensaje)
    except RuntimeError as motivo:
        reg.anotar("AVISO", f"sin punto de deshacer: {motivo}")


def requisitos(escena):
    if bpy.app.version < (5, 0, 0):
        return "hace falta Blender 5.0 o posterior"
    if bpy.app.is_job_running('RENDER'):
        return "este Blender esta renderizando; espera a que termine"
    if bpy.context.mode != 'OBJECT':
        return "cambia a Object Mode"
    presentes = [n for n in AUTOS_INSTANCIADOS.values() if escena.objects.get(n)]
    if not presentes:
        return f"la escena activa ({escena.name}) no contiene los autos; elige 'Scene'"
    return None


def anotar_cortes(escena, cortes, reg):
    if not cortes:
        reg.anotar("CORTES", "la escena no tiene cortes anotados; trayectoria continua")
        return
    reg.anotar("CORTES", f"{len(cortes)} saltos de la coreografia descontados del giro, en "
                         + ", ".join(f"{t:g}" for t, _ in cortes))
    render = escena.render
    alcance = render.motion_blur_shutter / (2 if render.motion_blur_position == 'CENTER' else 1)
    if render.use_motion_blur and alcance > 0.49:
        reg.anotar("AVISO", "el obturador del desenfoque llega al corte; usa CENTER y como "
                            "maximo 0.98")


def procesar(escena, reg):
    escena.frame_set(INICIO)
    cortes = leer_cortes(escena)
    anotar_cortes(escena, cortes, reg)
    vigilados = objetos_vigilados()
    reposo = {o: o.matrix_world.copy() for o in vigilados}
    claves = huella_claves()
    ruedas = []

    for etiqueta_auto, nombre in AUTOS_INSTANCIADOS.items():
        auto = escena.objects.get(nombre)
        if auto is None:
            reg.anotar("NO SE PUDO", f"{nombre}: no esta en la escena")
            continue
        if any(varia(curva(auto, "rotation_euler", i)) for i in (0, 1)):
            reg.anotar("AVISO", f"{nombre}: cabecea o alabea; el giro no lo tiene en cuenta")
        encontradas = {}
        for obj in auto.children_recursive:
            col = obj.instance_collection
            coincide = PATRON_RUEDA.match(col.name) if col else None
            if coincide:
                encontradas[POSICIONES[coincide.group(1), coincide.group(2)]] = obj
        for posicion in ("FL", "FR", "RL", "RR"):
            etiqueta = f"{etiqueta_auto} {posicion}"
            if posicion not in encontradas:
                reg.anotar("NO SE PUDO", f"{etiqueta}: no se encontro la rueda")
                continue
            ruedas.append(intentar(etiqueta, reg, animar_instanciada,
                                   auto, encontradas[posicion], etiqueta, cortes, reg))

    for posicion, nombre in RUEDAS_MUSTANG.items():
        col = bpy.data.collections.get(nombre)
        if col is None:
            reg.anotar("NO SE PUDO", f"Mustang {posicion}: falta la coleccion {nombre}")
            continue
        ruedas.append(intentar(f"Mustang {posicion}", reg, animar_mustang, posicion, col,
                               cortes, reg))

    ruedas = [r for r in ruedas if r]
    if SOLO_ANALIZAR:
        return
    buenas = 0
    if ruedas:
        bpy.context.view_layer.update()
        buenas = comprobar(escena, ruedas, cortes, reposo, claves, reg)
        inventario(escena, reg)
    reg.anotar("TOTAL", f"{buenas} de 20 ruedas giran y estan verificadas")


def main():
    reg = Registro()
    escena = bpy.context.scene
    impedimento = requisitos(escena)
    if impedimento:
        reg.anotar("NO SE PUDO", impedimento)
    else:
        cuadro = escena.frame_current
        punto_deshacer("Antes de giro_llantas", reg)
        try:
            procesar(escena, reg)
        except Exception:
            reg.anotar("ERROR", f"ejecucion interrumpida\n{traceback.format_exc()}")
        finally:
            escena.frame_set(cuadro)
        punto_deshacer("Giro de llantas", reg)
    ruta, resumen = reg.guardar()

    def aviso(menu, _contexto):
        menu.layout.label(text=resumen)
        menu.layout.label(text=f"Registro: {ruta}")
        menu.layout.label(text="El .blend no se ha guardado.")

    if not bpy.app.background:
        bpy.context.window_manager.popup_menu(aviso, title="Giro de llantas", icon='INFO')


if __name__ == "__main__":
    main()
