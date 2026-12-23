"""
mclaren_air_brake.py - Aleron activo de los dos McLaren (Blender 5.2 o posterior)

Se ejecuta DENTRO de la escena abierta de la carrera, despues de
race_choreography.py y wheel_spin.py:
    Scripting > Open > mclaren_air_brake.py > Run Script
    MODO = "APLICAR" anima los alerones; MODO = "VERIFICAR" solo mide.

Que hace
  - La carrera ya trae el mecanismo dentro de las colecciones "Deck end". Sus
    drivers leen la propiedad "wing" de otras escenas del archivo. El script
    crea un control por auto en la carrera y conecta ahi esos drivers.
  - Anima cada control: 0 reposo, 1 levantado, 2 freno de aire.
  - Mide la frenada de cada auto en su trayectoria y exige que el aleron vaya
    con ella. Si la coreografia cambia, avisa en vez de animar a destiempo.
  - Comprueba el resultado. Si algo falla, deja todo como estaba.

Que NO hace
  No guarda el .blend, no renderiza, no importa ni borra piezas y no cambia
  claves existentes, ruedas ni camaras.
  Se puede ejecutar de nuevo: vuelve a poner las CLAVES de abajo.
"""

import math
import traceback
from bisect import bisect_right
from datetime import datetime
from pathlib import Path

import bpy
from bpy_extras import anim_utils
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

MODO = "APLICAR"            # "APLICAR" o "VERIFICAR"

AUTOS = ("McLaren 720S", "McLaren 750S")

# (fotograma, posicion). La toma trasera va del 400 al 470, a 24 fps.
# La coreografia frena del 406 al 456, con fuerza del 412 al 448.
CLAVES = (
    (407, 0.0),     # reposo
    (411, 1.0),     # levantado
    (416, 2.0),     # freno de aire
    (448, 2.0),     # se mantiene
    (453, 1.0),     # baja
    (458, 0.0),     # reposo
)
TOMA = (400, 470)

# Subida (m) e inclinacion (rad) del mecanismo en cada posicion.
MECANISMO = {0.0: (0.0, 0.0), 1.0: (0.08, 0.23), 2.0: (0.17, 0.84)}
RUTA = '["wing"]'
MARCA = "aerofreno_mclaren"
REGISTRO = "aerofreno_registro.txt"
TOLERANCIA = 1e-4

FRENA, FRENA_FUERTE = 1.0, 8.0      # deceleracion (m/s2) que cuenta como frenada


class NoAplicable(Exception):
    """Motivo por el que no se puede aplicar."""


lineas = []


def anotar(tipo, texto):
    lineas.append(f"[{tipo}] {texto}")
    print(lineas[-1])


# ---------------------------------------------------------------------------
# Lectura
# ---------------------------------------------------------------------------

def objetivos_wing(obj):
    """Objetivos de driver de `obj` que leen la propiedad wing."""
    if obj.animation_data is None:
        return []
    return [objetivo for fc in obj.animation_data.drivers
            for var in fc.driver.variables
            for objetivo in var.targets if objetivo.data_path == RUTA]


def buscar_mecanismo(auto):
    """Instancia que contiene el aleron, su pivote, su ala y sus drivers."""
    hallados = []
    for hijo in auto.children_recursive:
        col = hijo.instance_collection
        if hijo.instance_type != 'COLLECTION' or col is None:
            continue
        objetos = list(col.all_objects)
        objetivos = [t for o in objetos for t in objetivos_wing(o)]
        if objetivos:
            hallados.append((hijo, objetos, objetivos))
    if len(hallados) != 1:
        raise NoAplicable(f"{auto.name}: se esperaba un aleron activo y hay {len(hallados)}")
    instancia, objetos, objetivos = hallados[0]
    base = {o.name.split(".")[0]: o for o in objetos}
    faltan = {"Wing lift", "Wing pivot", "Wing sleeve lift", "Wing top"} - set(base)
    if faltan or len(objetivos) != 3:
        raise NoAplicable(f"{auto.name}: mecanismo incompleto "
                          f"({len(objetivos)} drivers, faltan {sorted(faltan)})")
    return {"auto": auto, "instancia": instancia, "objetivos": objetivos,
            "ala": base["Wing top"], "elevador": base["Wing lift"]}


def curvas(accion):
    for capa in accion.layers:
        for tira in capa.strips:
            for bolsa in tira.channelbags:
                for fc in bolsa.fcurves:
                    yield bolsa.slot_handle, fc


def curva_de(obj, ruta, indice=0):
    ad = obj.animation_data
    if ad is None or ad.action is None or ad.action_slot is None:
        return None
    bolsa = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    return bolsa.fcurves.find(ruta, index=indice) if bolsa else None


def medir_frenada(auto, fps):
    """Fotogramas (inicio, inicio fuerte, fin fuerte, fin) de la frenada."""
    fc = curva_de(auto, "location", 0)
    if fc is None:
        raise NoAplicable(f"{auto.name} no tiene claves de avance")
    x = {f: fc.evaluate(f) for f in range(TOMA[0], TOMA[1] + 1)}
    # Los autos avanzan hacia -X.
    decel = {f: (x[f - 1] - 2 * x[f] + x[f + 1]) * fps ** 2
             for f in range(TOMA[0] + 1, TOMA[1])}
    frena = [f for f, a in decel.items() if a > FRENA]
    fuerte = [f for f, a in decel.items() if a > FRENA_FUERTE]
    if not fuerte:
        raise NoAplicable(f"{auto.name} no frena en la toma {TOMA[0]}-{TOMA[1]}; "
                          "aplica antes race_choreography.py")
    return frena[0], fuerte[0], fuerte[-1], frena[-1]


def posiciones_por_cuadro():
    """Posicion del aleron en cada fotograma: pasa por CLAVES sin excederse."""
    xs, ys = zip(*CLAVES)
    n = len(xs)
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [0.0] * n
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            a, b = xs[i] - xs[i - 1], xs[i + 1] - xs[i]
            m[i] = 3 * (a + b) / ((2 * b + a) / d[i - 1] + (b + 2 * a) / d[i])
    salida = []
    for f in range(xs[0], xs[-1] + 1):
        i = min(bisect_right(xs, f) - 1, n - 2)
        h = xs[i + 1] - xs[i]
        t = (f - xs[i]) / h
        salida.append((f, ys[i] * (1 + 2 * t) * (1 - t) ** 2 + m[i] * h * t * (1 - t) ** 2
                       + ys[i + 1] * t * t * (3 - 2 * t) - m[i + 1] * h * t * t * (1 - t)))
    return salida


def huella_claves():
    return {(a.name, hueco, fc.data_path, fc.array_index): tuple(
                (*p.co, *p.handle_left, *p.handle_right, p.interpolation)
                for p in fc.keyframe_points)
            for a in bpy.data.actions if MARCA not in a for hueco, fc in curvas(a)}


def huella_posiciones(escena, cuadros):
    """Posicion en el mundo de todos los objetos de la escena."""
    huella = {}
    for f in cuadros:
        escena.frame_set(f)
        for o in escena.objects:
            if MARCA not in o:
                huella[f, o.name] = [v for fila in o.matrix_world for v in fila]
    return huella


def medir_ala(datos):
    """Matriz del ala respecto a su auto, tal como se dibuja en la carrera."""
    grafo = bpy.context.evaluated_depsgraph_get()
    for inst in grafo.object_instances:
        if (inst.is_instance and inst.object.original == datos["ala"]
                and inst.parent and inst.parent.original == datos["instancia"]):
            mundo = inst.matrix_world.copy()
            return datos["auto"].evaluated_get(grafo).matrix_world.inverted() @ mundo
    raise NoAplicable(f"{datos['auto'].name}: el ala no aparece en la escena")


# ---------------------------------------------------------------------------
# Cambios
# ---------------------------------------------------------------------------

def crear_control(auto, deshacer):
    nombre = f"Aleron {auto.name}"
    control = bpy.data.objects.get(nombre)
    if control is not None:
        if MARCA not in control:
            raise NoAplicable(f"ya existe un objeto ajeno llamado {nombre}")
        return control
    control = bpy.data.objects.new(nombre, None)
    control[MARCA] = True
    control.empty_display_type = 'SINGLE_ARROW'
    control.empty_display_size = 0.4
    deshacer.append(lambda: bpy.data.objects.remove(control))
    auto.users_collection[0].objects.link(control)
    control.parent = auto
    control.location = (4.1, 0.0, 1.3)
    control["wing"] = 0.0
    control.id_properties_ui("wing").update(
        min=0.0, max=2.0, soft_min=0.0, soft_max=2.0,
        description="0 reposo, 1 levantado, 2 freno de aire")
    return control


def animar(control, deshacer):
    anterior = control.animation_data.action if control.animation_data else None
    if anterior is not None and MARCA not in anterior:
        raise NoAplicable(f"{control.name} tiene una accion ajena")
    accion = bpy.data.actions.new(f"{control.name} freno")
    accion[MARCA] = True
    hueco = accion.slots.new(id_type='OBJECT', name=control.name)
    ad = control.animation_data or control.animation_data_create()
    hueco_anterior = ad.action_slot if anterior else None

    def restaurar():
        ad.action = anterior
        if anterior:
            ad.action_slot = hueco_anterior
        bpy.data.actions.remove(accion)
    deshacer.append(restaurar)

    # Una clave lineal por fotograma y la accion completa antes de asignarla.
    fc = anim_utils.action_ensure_channelbag_for_slot(accion, hueco).fcurves.new(RUTA)
    valores = posiciones_por_cuadro()
    fc.keyframe_points.add(len(valores))
    for punto, clave in zip(fc.keyframe_points, valores):
        punto.interpolation = 'LINEAR'
        punto.co = clave
    fc.update()

    ad.action = accion
    ad.action_slot = hueco
    return fc, anterior


def conectar(objetivos, control, deshacer):
    for t in objetivos:
        if t.id == control:
            continue
        tipo, previo = t.id_type, t.id

        def restaurar(t=t, tipo=tipo, previo=previo):
            t.id_type = tipo
            t.id = previo
        deshacer.append(restaurar)
        t.id_type = 'OBJECT'
        t.id = control
        t.data_path = RUTA


# ---------------------------------------------------------------------------
# Comprobacion
# ---------------------------------------------------------------------------

def exigir(condicion, texto):
    if not condicion:
        raise NoAplicable(f"comprobacion fallida: {texto}")
    anotar("VERIFICADO", texto)


def comprobar_sincronia(escena, mecanismos):
    """El aleron debe subir, aguantar y bajar con la frenada de su auto."""
    inicio_ala, fin_ala = CLAVES[0][0], CLAVES[-1][0]
    pleno = [f for f, v in CLAVES if v == 2.0]
    fps = escena.render.fps / escena.render.fps_base
    for d in mecanismos:
        frena, fuerte, suelta, fin = medir_frenada(d["auto"], fps)
        exigir(frena <= inicio_ala <= frena + 4 and pleno[0] <= fuerte + 6
               and suelta <= pleno[-1] <= fin <= fin_ala <= fin + 6,
               f"{d['auto'].name}: frena {frena}-{fin} (fuerte {fuerte}-{suelta}); "
               f"aleron {inicio_ala}-{fin_ala}, freno de aire {pleno[0]}-{pleno[-1]}")


def comprobar_poses(escena, mecanismos):
    primero, ultimo = CLAVES[0][0], CLAVES[-1][0]
    for d in mecanismos:
        valores = {f: d["curva"].evaluate(f)
                   for f in range(escena.frame_start, escena.frame_end + 1)}
        exigir(all(-TOLERANCIA <= v <= 2 + TOLERANCIA for v in valores.values())
               and all(abs(v) < TOLERANCIA for f, v in valores.items()
                       if f <= primero or f >= ultimo),
               f"{d['auto'].name}: en reposo fuera de {primero}-{ultimo}")

    escena.frame_set(escena.frame_start)
    for d in mecanismos:
        d["reposo"] = medir_ala(d)
        d["eje"] = d["elevador"].matrix_basis.translation.copy()

    pruebas = dict(CLAVES)
    pruebas.update({TOMA[0]: 0.0, TOMA[1]: 0.0, escena.frame_end: 0.0})
    for f, posicion in sorted(pruebas.items()):
        escena.frame_set(f)
        for d in mecanismos:
            cambio = medir_ala(d) @ d["reposo"].inverted()
            subida = (cambio @ d["eje"] - d["eje"]).z
            giro = math.atan2(cambio[2][0], cambio[0][0])
            alto, angulo = MECANISMO[posicion]
            exigir(abs(subida - alto) < 0.001 and abs(giro - angulo) < 0.002,
                   f"{d['auto'].name}, fotograma {f}: sube {subida * 100:.1f} cm, "
                   f"inclina {math.degrees(giro):.1f} grados")
            if TOMA[0] <= f <= TOMA[1]:
                # Dos puntos cerca de las puntas del ala.
                vistos = [world_to_camera_view(
                    escena, escena.camera,
                    d["auto"].matrix_world @ (d["eje"] + Vector((0, y, subida))))
                    for y in (-0.7, 0.7)]
                if not all(0 < p.x < 1 and 0 < p.y < 1 and p.z > 0 for p in vistos):
                    anotar("AVISO", f"{d['auto'].name}: el ala sale de cuadro en {f} "
                                    f"con {escena.camera.name}")


def comprobar_resto(escena, claves, posiciones, cuadros):
    exigir(huella_claves() == claves, f"{len(claves)} curvas previas sin cambios")
    despues = huella_posiciones(escena, cuadros)
    mayor = max((abs(a - b) for k in posiciones
                 for a, b in zip(posiciones[k], despues[k])), default=0.0)
    exigir(set(despues) == set(posiciones) and mayor < TOLERANCIA,
           f"{len(posiciones) // len(cuadros)} objetos en su sitio en los "
           f"fotogramas {cuadros} (mayor diferencia {mayor:.6f})")


# ---------------------------------------------------------------------------
# Ejecucion
# ---------------------------------------------------------------------------

def preparar(escena):
    if bpy.app.version < (5, 0, 0):
        raise NoAplicable("hace falta Blender 5.0 o posterior")
    if bpy.app.is_job_running('RENDER'):
        raise NoAplicable("este Blender esta renderizando; espera a que termine")
    if bpy.context.mode != 'OBJECT':
        raise NoAplicable("cambia a Object Mode")
    faltan = [n for n in AUTOS if escena.objects.get(n) is None]
    if faltan:
        raise NoAplicable(f"la escena {escena.name} no contiene {faltan}; elige 'Scene'")

    # Se revisan los dos autos antes de tocar nada.
    mecanismos = [buscar_mecanismo(escena.objects[n]) for n in AUTOS]
    if mecanismos[0]["ala"] == mecanismos[1]["ala"]:
        raise NoAplicable("los dos autos comparten la misma coleccion del aleron")
    comprobar_sincronia(escena, mecanismos)
    return mecanismos


def verificar(escena):
    """Mide lo ya aplicado sin cambiar nada."""
    mecanismos = preparar(escena)
    for d in mecanismos:
        control = escena.objects.get(f"Aleron {d['auto'].name}")
        d["curva"] = curva_de(control, RUTA) if control else None
        if d["curva"] is None:
            raise NoAplicable(f"{d['auto'].name}: el aleron aun no esta animado")
        exigir(all(t.id == control for t in d["objetivos"]),
               f"{d['auto'].name}: sus 3 drivers leen {control.name}")
    comprobar_poses(escena, mecanismos)
    anotar("LISTO", "los dos alerones pasan la verificacion; no se cambio nada")


def aplicar(escena):
    mecanismos = preparar(escena)
    cuadros = sorted({escena.frame_start, *TOMA, 430, escena.frame_end})
    claves = huella_claves()
    posiciones = huella_posiciones(escena, cuadros)

    deshacer, reemplazadas = [], []
    try:
        for d in mecanismos:
            control = crear_control(d["auto"], deshacer)
            d["curva"], anterior = animar(control, deshacer)
            conectar(d["objetivos"], control, deshacer)
            if anterior:
                reemplazadas.append(anterior)
        bpy.context.view_layer.update()
        comprobar_poses(escena, mecanismos)
        comprobar_resto(escena, claves, posiciones, cuadros)
    except Exception:
        for paso in reversed(deshacer):
            paso()
        anotar("RESTAURADO", "se deshicieron todos los cambios del script")
        raise
    for accion in reemplazadas:
        bpy.data.actions.remove(accion)
    anotar("LISTO", "los dos alerones estan animados; el .blend no se ha guardado")


def main():
    escena = bpy.context.scene
    cuadro = escena.frame_current
    try:
        bpy.ops.ed.undo_push(message="Antes de aerofreno_mclaren")
    except RuntimeError:
        pass
    try:
        if MODO == "VERIFICAR":
            verificar(escena)
        elif MODO == "APLICAR":
            aplicar(escena)
        else:
            raise NoAplicable(f"MODO desconocido: {MODO}")
    except NoAplicable as motivo:
        anotar("NO SE PUDO", str(motivo))
    except Exception:
        anotar("ERROR", traceback.format_exc())
    finally:
        escena.frame_set(cuadro)
    try:
        bpy.ops.ed.undo_push(message="Aerofreno McLaren")
    except RuntimeError:
        pass

    carpeta = Path(bpy.data.filepath).parent if bpy.data.filepath else Path.home()
    with open(carpeta / REGISTRO, "a", encoding="utf-8") as f:
        f.write("\n".join([f"===== {datetime.now():%Y-%m-%d %H:%M:%S} | {MODO} | "
                           f"{Path(bpy.data.filepath).name or 'sin guardar'} | Blender "
                           f"{bpy.app.version_string}", *lineas, "", ""]))

    def aviso(menu, _contexto):
        menu.layout.label(text=lineas[-1].splitlines()[-1])
        menu.layout.label(text=f"Detalle en {REGISTRO}. El .blend no se ha guardado.")

    if not bpy.app.background:
        bpy.context.window_manager.popup_menu(aviso, title="Aerofreno McLaren", icon='INFO')


if __name__ == "__main__":
    main()
