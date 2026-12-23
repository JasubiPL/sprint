"""
compose_scene.py - Arma la escena base de la carrera (Blender 5.2)

    blender -b --python-exit-code 1 --python compose_scene.py -- \
        MUSTANG.blend 458.blend 488.blend 720S.blend 750S.blend PISTA.blend SALIDA.blend

Parte del .blend del Mustang, anexa los otros cuatro autos y la pista, y pone la
parrilla, las dos camaras y la animacion inicial que espera race_choreography.py.
Los .blend de entrada los crean los generadores de assets/vehicles y f1_track.py.
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix

INICIO, FIN, FPS = 1, 720, 24
RECORRIDO = 60.0            # metros que avanza cada auto en la animacion inicial

# Auto -> posicion del morro en la parrilla. El Mustang esta en el origen.
PARRILLA = {
    "Ferrari 458": (5.0, -3.0),
    "Ferrari 488": (3.0, 3.0),
    "McLaren 720S": (8.0, 0.0),
    "McLaren 750S": (9.0, 3.0),
}
# Camara principal: cuadro -> posicion, giro y lente. La coreografia la sustituye.
CAMARA = {
    1: ((-5.79, -6.78, 3.5), (1.309, 0.0, -0.8665), 28.0),
    720: ((-65.79, -6.78, 1.41), (1.5021, 0.0, -0.4363), 18.0),
}
# Camara trasera de los McLaren. Su distancia al 720S es la que se conserva.
CAMARA_TRASERA = {400: (-15.0, -3.8741, 4.0), 470: (-23.0, -3.8741, 4.0)}
GIRO_TRASERO = (math.radians(75), 0.0, math.radians(60))
MARCADORES = {1: "Camera", 400: "Cámara", 471: "Camera"}


def clave(datos, ruta, cuadro, valor):
    setattr(datos, ruta, valor)
    datos.keyframe_insert(ruta, frame=cuadro)


def avanzar(obj):
    x, y, z = obj.location
    clave(obj, "location", INICIO, (x, y, z))
    clave(obj, "location", FIN, (x - RECORRIDO, y, z))
    obj.location = (x, y, z)


def anexar_auto(escena, ruta, nombre, sitio):
    """Anexa la escena del auto y la instancia por colecciones en la carrera."""
    with bpy.data.libraries.load(str(ruta), link=False) as (origen, destino):
        if len(origen.scenes) != 1:
            raise RuntimeError(f"{ruta}: se esperaba una escena y hay {len(origen.scenes)}")
        destino.scenes = list(origen.scenes)
    colecciones = list(destino.scenes[0].collection.children)
    carroceria = next(c for c in colecciones if c.name.split(".")[0] == "Body")

    def instancia(coleccion, etiqueta, padre=None):
        obj = bpy.data.objects.new(etiqueta, None)
        obj.instance_type, obj.instance_collection = 'COLLECTION', coleccion
        escena.collection.objects.link(obj)
        if padre is not None:
            obj.parent = padre
            obj.matrix_parent_inverse = Matrix.Identity(4)
        return obj

    auto = instancia(carroceria, nombre)
    auto.location = (*sitio, 0.0)
    for coleccion in colecciones:
        if coleccion != carroceria:
            instancia(coleccion, coleccion.name, auto)
    avanzar(auto)


def anexar_pista(escena, ruta):
    with bpy.data.libraries.load(str(ruta), link=False) as (_, destino):
        destino.collections = ["Pista_F1"]
    escena.collection.children.link(destino.collections[0])


def poner_camaras(escena):
    camara = escena.objects["Camera"]
    camara.rotation_mode = 'XYZ'
    for cuadro, (sitio, giro, lente) in CAMARA.items():
        clave(camara, "location", cuadro, sitio)
        clave(camara, "rotation_euler", cuadro, giro)
        clave(camara.data, "lens", cuadro, lente)
    camara.data.clip_end = 1000.0

    trasera = bpy.data.objects.new("Cámara", bpy.data.cameras.new("Cámara"))
    trasera.data.lens, trasera.data.clip_end = 50.0, 1000.0
    escena.collection.objects.link(trasera)
    for cuadro, sitio in CAMARA_TRASERA.items():
        clave(trasera, "location", cuadro, sitio)
        clave(trasera, "rotation_euler", cuadro, GIRO_TRASERO)
    for cuadro, nombre in MARCADORES.items():
        escena.timeline_markers.new(f"F_{cuadro:02d}", frame=cuadro).camera = \
            escena.objects[nombre]


def ajustar_render(escena):
    render = escena.render
    render.engine = 'BLENDER_EEVEE'
    render.resolution_x, render.resolution_y, render.resolution_percentage = 1920, 1080, 100
    render.fps, render.fps_base = FPS, 1.0
    escena.frame_start, escena.frame_end = INICIO, FIN
    escena.eevee.taa_render_samples = 64
    escena.view_settings.view_transform = 'AgX'
    escena.view_settings.look = 'AgX - Medium High Contrast'


def main():
    rutas = [Path(p).resolve() for p in sys.argv[sys.argv.index("--") + 1:]]
    if len(rutas) != 7:
        raise SystemExit("hacen falta seis .blend de entrada y uno de salida")
    mustang, *autos, pista, salida = rutas
    bpy.ops.wm.open_mainfile(filepath=str(mustang))
    escena = bpy.context.scene
    escena.name = "Scene"
    # El fondo curvo del estudio atravesaria la pista.
    escena.objects["Cyclorama"].hide_render = True
    escena.objects["Cyclorama"].hide_viewport = True

    for coleccion in escena.collection.children:
        for obj in coleccion.objects:
            avanzar(obj)
    for (nombre, sitio), ruta in zip(PARRILLA.items(), autos):
        anexar_auto(escena, ruta, nombre, sitio)
    anexar_pista(escena, pista)

    sol = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", 'SUN'))
    escena.collection.objects.link(sol)
    poner_camaras(escena)
    ajustar_render(escena)
    escena.frame_set(INICIO)
    bpy.ops.wm.save_as_mainfile(filepath=str(salida))
    print(f"[BASE] {len(escena.objects)} objetos. Guardada en {salida}")


if __name__ == "__main__":
    main()
