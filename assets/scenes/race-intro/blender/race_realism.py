"""
race_realism.py - Acabado fotografico de la carrera para Cycles (Blender 5.2)

Se ejecuta en la escena abierta de la carrera, en memoria: no guarda el .blend, no
renderiza y no toca la animacion ni las camaras. Lleva a la pista lo que ya usaban los
renders por auto (tools/blender/render_sides.py): pintura con escamas y barniz pulido,
cielo HDRI y asfalto escaneado. Ademas cambia colinas y conos por horizonte y arboles
reales, y abre los boxes.

Recursos CC0 de Poly Haven en $SPRINT_HEAVY/polyhaven (o _out/polyhaven):
    zwartkops_start_sunset_8k.hdr
    asphalt_track_{diff,rough,disp}_4k.jpg
    jacaranda_tree/jacaranda_tree_1k.blend, con sus texturas
"""

import math
import os
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

RAIZ = Path(__file__).resolve().parents[4]
RECURSOS = Path(os.getenv("SPRINT_HEAVY", RAIZ / "_out")).resolve() / "polyhaven"

# Sol del lado de la camara: un costado claro y otro en sombra, y libra la tribuna -Y.
SOL_AZIMUT = math.radians(float(os.getenv("SUN_AZ", 250)))
SOL_ALTURA = math.radians(float(os.getenv("SUN_EL", 30)))
SOL_COLOR = (1.0, 0.76, 0.52)
SOL_FUERZA = float(os.getenv("SUN", 10.0))
CIELO_FUERZA = float(os.getenv("SKY", 1.0))
EXPOSICION = float(os.getenv("EXPOSURE", 0.25))
APERTURA = 4.0
PASOS_RUEDA = 5
# El Mustang son piezas sueltas: lo representa el eje de su rueda delantera.
AUTOS = ("Pivote Mustang FL", "Ferrari 458", "Ferrari 488", "McLaren 720S", "McLaren 750S")


def principled(mat):
    return next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


class Nodos:
    """Atajos para crear nodos en un arbol."""

    def __init__(self, arbol):
        self.arbol = arbol

    def nuevo(self, tipo, entradas=None, **propiedades):
        nodo = self.arbol.nodes.new(tipo)
        for clave, valor in propiedades.items():
            setattr(nodo, clave, valor)
        for clave, valor in (entradas or {}).items():
            self.poner(nodo.inputs[clave], valor)
        return nodo

    def poner(self, entrada, valor):
        if isinstance(valor, bpy.types.NodeSocket):
            self.arbol.links.new(valor, entrada)
        else:
            entrada.default_value = valor

    def ruido(self, vector, escala, detalle=2.0):
        return self.nuevo("ShaderNodeTexNoise", {
            "Vector": vector, "Scale": escala, "Detail": detalle}).outputs[0]

    def rango(self, valor, a, b, c, d):
        return self.nuevo("ShaderNodeMapRange", {0: valor, 1: a, 2: b, 3: c, 4: d},
                          interpolation_type='SMOOTHSTEP').outputs[0]

    def mate(self, operacion, a, b):
        return self.nuevo("ShaderNodeMath", {0: a, 1: b}, operation=operacion).outputs[0]

    def mezcla(self, factor, a, b, modo='MIX'):
        return self.nuevo("ShaderNodeMix", {0: factor, 6: a, 7: b},
                          data_type='RGBA', blend_type=modo).outputs[2]

    def relieve(self, altura, distancia, fuerza=1.0, normal=None):
        nodo = self.nuevo("ShaderNodeBump", {
            "Height": altura, "Distance": distancia, "Strength": fuerza})
        if normal is not None:
            self.poner(nodo.inputs["Normal"], normal)
        return nodo.outputs[0]


# ---------------------------------------------------------------------------
# Autos: mismos valores que render_sides.py, para los cinco a la vez
# ---------------------------------------------------------------------------

def materiales_autos():
    total = 0
    for mat in bpy.data.materials:
        if mat.node_tree is None or mat.library:
            continue
        nombre = mat.name.rsplit(".", 1)[0] if mat.name[-3:].isdigit() else mat.name
        n = Nodos(mat.node_tree)
        if nombre.endswith("| clear coat"):
            bsdf = principled(mat)
            for clave, valor in (("Metallic", 0.72), ("Roughness", 0.34), ("Coat Weight", 1.0),
                                 ("Coat Roughness", 0.018), ("Coat IOR", 1.52)):
                bsdf.inputs[clave].default_value = valor
            objeto = n.nuevo("ShaderNodeTexCoord").outputs["Object"]
            escamas = n.nuevo("ShaderNodeTexVoronoi", {"Vector": objeto, "Scale": 1500.0})
            n.poner(bsdf.inputs["Normal"], n.relieve(escamas.outputs["Color"], 0.00006, 0.35))
            n.poner(bsdf.inputs["Coat Normal"], n.relieve(n.ruido(objeto, 170.0), 0.00002, 0.5))
        elif nombre in ("Privacy glass | opaque", "Piano black"):
            bsdf = principled(mat)
            vidrio = nombre.startswith("Privacy")
            bsdf.inputs["Roughness"].default_value = 0.02 if vidrio else 0.06
            bsdf.inputs["Coat Weight"].default_value = 0.0 if vidrio else 0.6
            bsdf.inputs["Coat Roughness"].default_value = 0.02
            bsdf.inputs["Metallic"].default_value = 0.0
        elif nombre == "Soft compound":
            bsdf = principled(mat)
            bsdf.inputs["Base Color"].default_value = (0.016, 0.016, 0.0165, 1)
            objeto = n.nuevo("ShaderNodeTexCoord").outputs["Object"]
            n.poner(bsdf.inputs["Normal"], n.relieve(n.ruido(objeto, 420.0, 5.0), 0.0003, 0.5))
            n.poner(bsdf.inputs["Roughness"], n.rango(n.ruido(objeto, 9.0, 6.0), 0, 1, 0.62, 0.9))
        elif nombre == "Graphite aero":
            bsdf = principled(mat)
            bsdf.inputs["Metallic"].default_value = 0.05
            bsdf.inputs["Roughness"].default_value = 0.42
            objeto = n.nuevo("ShaderNodeTexCoord").outputs["Object"]
            n.poner(bsdf.inputs["Normal"], n.relieve(n.ruido(objeto, 900.0, 3.0), 0.00008, 0.4))
        else:
            continue
        total += 1
    return total


# ---------------------------------------------------------------------------
# Luz
# ---------------------------------------------------------------------------

def cielo(escena):
    imagen = bpy.data.images.load(str(RECURSOS / "zwartkops_start_sunset_8k.hdr"),
                                  check_existing=True)
    ancho, alto = imagen.size
    puntos = np.empty(ancho * alto * 4, dtype=np.float32)
    imagen.pixels.foreach_get(puntos)
    brillo = puntos.reshape(alto, ancho, 4)[..., :3].sum(axis=2)
    _, columna = np.unravel_index(brillo.argmax(), brillo.shape)
    azimut = (0.5 - (columna + 0.5) / ancho) * math.tau

    mundo = bpy.data.worlds.new("Zwartkops | CC0")
    escena.world = mundo
    n = Nodos(mundo.node_tree)
    mundo.node_tree.nodes.clear()
    vista = n.nuevo("ShaderNodeTexCoord").outputs["Generated"]
    giro = n.nuevo("ShaderNodeMapping", {"Vector": vista})
    # Girar el vector al reves equivale a llevar el sol de la foto al azimut pedido.
    giro.inputs["Rotation"].default_value[2] = azimut - SOL_AZIMUT
    foto = n.nuevo("ShaderNodeTexEnvironment", {"Vector": giro.outputs[0]}, image=imagen)
    # El sol lo pone la lampara: se recorta el de la foto para no tener dos sombras.
    suave = n.mezcla(1.0, foto.outputs[0], (6.0, 6.0, 6.0, 1.0), 'DARKEN')
    fondo = n.nuevo("ShaderNodeBackground", {"Color": suave, "Strength": CIELO_FUERZA})
    n.nuevo("ShaderNodeOutputWorld", {"Surface": fondo.outputs[0]})
    mundo.cycles.sampling_method = 'MANUAL'
    mundo.cycles.sample_map_resolution = 1024

    for obj in escena.objects:
        if obj.type == 'LIGHT' and obj.name.startswith("Softbox"):
            obj.hide_render = True
    hacia = Vector((math.cos(SOL_ALTURA) * math.cos(SOL_AZIMUT),
                    math.cos(SOL_ALTURA) * math.sin(SOL_AZIMUT), math.sin(SOL_ALTURA)))
    sol = escena.objects["Sol"]
    sol.rotation_mode = 'XYZ'
    sol.rotation_euler = hacia.to_track_quat('Z', 'Y').to_euler()
    sol.data.color, sol.data.energy, sol.data.angle = SOL_COLOR, SOL_FUERZA, math.radians(0.6)


# ---------------------------------------------------------------------------
# Suelo
# ---------------------------------------------------------------------------

def escaneo(n, uv, tipo):
    """Dos copias giradas del escaneo, mezcladas por zonas para esconder la repeticion."""
    imagen = bpy.data.images.load(str(RECURSOS / f"asphalt_track_{tipo}_4k.jpg"),
                                  check_existing=True)
    imagen.colorspace_settings.name = 'sRGB' if tipo == "diff" else 'Non-Color'
    capas = []
    for angulo, escala, corrimiento in ((0.0, 0.5, 0.0), (1.13, 0.47, 0.31)):
        mapa = n.nuevo("ShaderNodeMapping", {"Vector": uv})
        mapa.inputs["Rotation"].default_value[2] = angulo
        mapa.inputs["Scale"].default_value = (escala,) * 3
        mapa.inputs["Location"].default_value = (corrimiento, corrimiento * 0.37, 0)
        capas.append(n.nuevo("ShaderNodeTexImage", {"Vector": mapa.outputs[0]},
                             image=imagen).outputs[0])
    return n.mezcla(n.rango(n.ruido(uv, 0.55, 3.0), 0.42, 0.58, 0.0, 1.0), *capas)


def asfalto(mat, tono, goma):
    """`tono` aclara el escaneo; `goma` oscurece y pule la zona de paso."""
    arbol = mat.node_tree
    arbol.nodes.clear()
    n = Nodos(arbol)
    bsdf = n.nuevo("ShaderNodeBsdfPrincipled")
    n.nuevo("ShaderNodeOutputMaterial", {"Surface": bsdf.outputs[0]})
    objeto = n.nuevo("ShaderNodeTexCoord").outputs["Object"]
    manchas = n.rango(n.ruido(objeto, 0.23, 7.0), 0.3, 0.7, tono * 0.8, tono * 1.2)
    color = n.mezcla(1.0, escaneo(n, objeto, "diff"), manchas, 'MULTIPLY')
    color = n.nuevo("ShaderNodeHueSaturation", {"Saturation": 0.35, "Color": color}).outputs[0]
    rugosidad = escaneo(n, objeto, "rough")
    if goma:
        uv = n.nuevo("ShaderNodeUVMap", uv_map="UVMap").outputs[0]     # metros
        ejes = n.nuevo("ShaderNodeSeparateXYZ", {0: uv})
        lateral = n.mate('ABSOLUTE', ejes.outputs[0], 0.0)
        estirado = n.nuevo("ShaderNodeMapping", {"Vector": uv})
        estirado.inputs["Scale"].default_value = (6.5, 0.012, 1.0)
        vetas = n.rango(n.ruido(estirado.outputs[0], 1.0, 5.0), 0.42, 0.68, 0.0, goma)
        vetas = n.mate('MULTIPLY', vetas, n.rango(lateral, 3.0, 7.5, 1.0, 0.0))
        color = n.mezcla(vetas, color, (0.018, 0.018, 0.019, 1.0))
        rugosidad = n.mate('MULTIPLY', rugosidad, n.rango(vetas, 0.0, 1.0, 1.0, 0.7))
    n.poner(bsdf.inputs["Base Color"], color)
    n.poner(bsdf.inputs["Roughness"], rugosidad)
    n.poner(bsdf.inputs["Normal"], n.relieve(escaneo(n, objeto, "disp"), 0.012))


def suelo():
    asfalto(bpy.data.objects["Asfalto"].material_slots[0].material, 1.8, 0.5)
    for ranura in bpy.data.objects["Escapatorias"].material_slots:
        asfalto(ranura.material, 2.6, 0.0)

    # El cesped se disuelve en el campo fotografiado antes del horizonte.
    mat = bpy.data.objects["Cesped"].material_slots[0].material
    n, bsdf = Nodos(mat.node_tree), principled(mat)
    objeto = n.nuevo("ShaderNodeTexCoord").outputs["Object"]
    zonas = n.rango(n.ruido(objeto, 0.06, 6.0), 0.3, 0.7, 0.0, 1.0)
    briznas = n.rango(n.ruido(objeto, 14.0, 6.0), 0.35, 0.65, 0.0, 0.7)
    color = n.mezcla(zonas, (0.060, 0.082, 0.024, 1.0), (0.150, 0.130, 0.052, 1.0))
    n.poner(bsdf.inputs["Base Color"], n.mezcla(briznas, color, (0.026, 0.034, 0.012, 1.0)))
    n.poner(bsdf.inputs["Normal"], n.relieve(n.ruido(objeto, 22.0, 6.0), 0.06))
    lejos = n.nuevo("ShaderNodeVectorMath", {0: objeto}, operation='LENGTH').outputs["Value"]
    salida = next(x for x in mat.node_tree.nodes if x.type == 'OUTPUT_MATERIAL')
    n.poner(salida.inputs["Surface"], n.nuevo("ShaderNodeMixShader", {
        0: n.rango(lejos, 260.0, 420.0, 0.0, 1.0), 1: bsdf.outputs[0],
        2: n.nuevo("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0])


# ---------------------------------------------------------------------------
# Escenario
# ---------------------------------------------------------------------------

def arboles(escena):
    """Pone un arbol real donde habia un cono y quita las colinas."""
    conos = bpy.data.objects["Arboles"]
    puntos = np.empty(len(conos.data.vertices) * 3, dtype=np.float32)
    conos.data.vertices.foreach_get("co", puntos)
    sitios = puntos.reshape(220, -1, 3)          # f1_track.py planta 220 iguales
    conos.hide_render = conos.hide_viewport = True
    colinas = bpy.data.objects["Colinas"]
    colinas.hide_render = colinas.hide_viewport = True

    archivo = RECURSOS / "jacaranda_tree/jacaranda_tree_1k.blend"
    with bpy.data.libraries.load(str(archivo), link=False) as (origen, destino):
        destino.objects = ["jacaranda_tree_LOD1"]
    modelo = bpy.data.collections.new("Arbol real")
    destino.objects[0].location = (0, 0, 0)
    modelo.objects.link(destino.objects[0])
    azar = random.Random(11)
    for sitio in sitios:
        x, y, _ = sitio.mean(axis=0)
        arbol = bpy.data.objects.new("Arbol", None)
        arbol.instance_type, arbol.instance_collection = 'COLLECTION', modelo
        escala = azar.uniform(0.40, 0.75)      # el modelo mide 19 m
        arbol.matrix_world = (Matrix.Translation((x, y, -0.1))
                              @ Matrix.Rotation(azar.uniform(0, math.tau), 4, 'Z')
                              @ Matrix.Diagonal((escala, escala, escala * azar.uniform(0.85, 1.15), 1)))
        escena.collection.objects.link(arbol)


def material(nombre, color, rugosidad=0.6, metal=0.0, emision=0.0, mugre=0.0, bisel=0.012):
    """Color con escurrimientos verticales, brillo irregular y arista gastada."""
    mat = bpy.data.materials.new(f"Boxes | {nombre}")
    n = Nodos(mat.node_tree)
    mat.node_tree.nodes.clear()
    bsdf = n.nuevo("ShaderNodeBsdfPrincipled", {"Metallic": metal, "Roughness": rugosidad})
    n.nuevo("ShaderNodeOutputMaterial", {"Surface": bsdf.outputs[0]})
    tono = (*color, 1.0)
    bsdf.inputs["Base Color"].default_value = tono
    if emision:
        bsdf.inputs["Emission Color"].default_value = tono
        bsdf.inputs["Emission Strength"].default_value = emision
        return mat
    if bisel:
        n.poner(bsdf.inputs["Normal"], n.nuevo("ShaderNodeBevel", {"Radius": bisel}).outputs[0])
    if mugre:
        objeto = n.nuevo("ShaderNodeTexCoord").outputs["Object"]
        estirado = n.nuevo("ShaderNodeMapping", {"Vector": objeto})
        estirado.inputs["Scale"].default_value = (3.5, 3.5, 0.22)
        chorros = n.rango(n.ruido(estirado.outputs[0], 1.0, 6.0), 0.48, 0.78, 0.0, mugre)
        grano = n.rango(n.ruido(objeto, 9.0, 6.0), 0.35, 0.75, 0.0, mugre * 0.35)
        sucio = tuple(c * 0.45 for c in color) + (1.0,)
        n.poner(bsdf.inputs["Base Color"], n.mezcla(n.mate('MAXIMUM', chorros, grano), tono, sucio))
        n.poner(bsdf.inputs["Roughness"],
                n.rango(n.ruido(objeto, 3.0, 5.0), 0.3, 0.7, rugosidad * 0.8, min(1, rugosidad * 1.2)))
    return mat


class Malla:
    """Junta bloques y cilindros en un solo objeto."""

    def __init__(self):
        self.vertices, self.caras, self.indices, self.materiales = [], [], [], []

    def cara(self, indices, mat):
        if mat not in self.materiales:
            self.materiales.append(mat)
        self.caras.append(indices)
        self.indices.append(self.materiales.index(mat))

    def bloque(self, x0, x1, y0, y1, z0, z1, mat):
        b = len(self.vertices)
        for z in (z0, z1):
            self.vertices += [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
        for c in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            self.cara([b + i for i in c], mat)

    def cilindro(self, x, y, z0, z1, radio, mat, lados=20):
        b = len(self.vertices)
        for z in (z0, z1):
            self.vertices += [(x + radio * math.cos(math.tau * i / lados),
                               y + radio * math.sin(math.tau * i / lados), z) for i in range(lados)]
        for i in range(lados):
            j = (i + 1) % lados
            self.cara([b + i, b + j, b + lados + j, b + lados + i], mat)
        self.cara([b + lados + i for i in range(lados)], mat)

    def crear(self, nombre, coleccion):
        malla = bpy.data.meshes.new(nombre)
        malla.from_pydata(self.vertices, [], self.caras)
        for mat in self.materiales:
            malla.materials.append(mat)
        malla.polygons.foreach_set("material_index", self.indices)
        malla.update()
        coleccion.objects.link(bpy.data.objects.new(nombre, malla))


def boxes(escena):
    """Edificio de boxes con garajes abiertos, planta alta acristalada y barandal."""
    viejo = bpy.data.objects["Boxes"]
    viejo.hide_render = viejo.hide_viewport = True
    muro = material("muro", (0.60, 0.59, 0.56), 0.75, mugre=0.55)
    interior = material("interior", (0.24, 0.25, 0.26), 0.6, mugre=0.25)
    piso = material("piso", (0.20, 0.21, 0.22), 0.25, mugre=0.4)
    marco = material("aluminio", (0.30, 0.31, 0.32), 0.4, 0.8)
    oscuro = material("persiana", (0.16, 0.17, 0.18), 0.5, 0.4, mugre=0.3)
    vidrio = material("vidrio", (0.012, 0.016, 0.018), 0.03, bisel=0)
    tubo = material("tubo", (1.0, 0.93, 0.82), emision=9.0)
    rotulo = material("rotulo", (0.62, 0.61, 0.58), 0.6, bisel=0)
    goma = material("goma", (0.018, 0.018, 0.019), 0.85, bisel=0)
    equipos = [material(f"equipo {i}", c, 0.45, mugre=0.35) for i, c in enumerate((
        (0.30, 0.025, 0.02), (0.022, 0.075, 0.21), (0.46, 0.26, 0.03),
        (0.03, 0.19, 0.19), (0.38, 0.11, 0.02)))]
    azar = random.Random(5)
    x0, x1, y0, y1 = -12.0, 40.0, 16.0, 28.0
    m = Malla()
    m.bloque(x0, x1, y0 + 9, y1, -0.06, 7.0, muro)                       # fondo
    m.bloque(x0, x1, y0 + 8.95, y0 + 9, 0.0, 3.45, interior)
    m.bloque(x0, x1, y0, y0 + 9, -0.06, 0.012, piso)
    m.bloque(x0, x1, y0 + 0.25, y0 + 9, 3.45, 3.75, interior)            # entrepiso
    m.bloque(x0, x1, y0, y0 + 0.25, 3.15, 4.75, muro)
    m.bloque(x0, x1, y0 + 0.9, y0 + 9, 6.55, 7.0, muro)
    m.bloque(x0 - 0.6, x1 + 0.6, y0 - 1.8, y1 + 0.6, 7.0, 7.28, marco)   # alero
    m.bloque(x0, x1, y0 + 0.92, y0 + 0.96, 3.75, 6.55, vidrio)
    ancho = (x1 - x0) / 8
    for k in range(8):
        a, b, tono = x0 + k * ancho, x0 + (k + 1) * ancho, equipos[k % 5]
        for lado in (a, b - 0.35):
            m.bloque(lado, lado + 0.35, y0 - 0.12, y0 + 0.3, -0.06, 3.45, muro)
            m.bloque(lado, lado + 0.35, y0 + 0.3, y0 + 9, -0.06, 3.45, interior)
        m.bloque(a + 0.5, b - 0.5, y0 - 0.05, y0 + 0.02, 3.42, 4.28, tono)
        abierto = azar.choice((0.35, 0.5, 0.9, 1.3))                     # persiana enrollada
        z = 3.15 - abierto
        while z < 3.15:
            m.bloque(a + 0.35, b - 0.35, y0 + 0.12, y0 + 0.16, z, z + 0.088, oscuro)
            z += 0.1
        m.bloque(a + 0.35, b - 0.35, y0 + 8.9, y0 + 9, 1.25, 2.55, tono)
        for fila in (2.5, 5.5):
            m.bloque(a + 1.2, b - 1.2, y0 + fila, y0 + fila + 0.12, 3.36, 3.42, tubo)
        x = a + 0.7
        while x < b - 1.4:                                               # gabinetes
            largo = azar.uniform(0.6, 1.3)
            alto = azar.choice((1.05, 1.9, 2.15))
            m.bloque(x, x + largo, y0 + 8.2, y0 + 8.85, 0.05, alto, azar.choice((tono, oscuro, marco)))
            x += largo + azar.uniform(0.04, 0.5)
        for _ in range(azar.randint(2, 4)):                              # pilas de llantas
            px, py = azar.uniform(a + 0.9, b - 0.9), y0 + azar.uniform(1.0, 5.5)
            for piso_llanta in range(azar.randint(2, 4)):
                z = 0.02 + piso_llanta * 0.31
                m.cilindro(px + azar.uniform(-.02, .02), py, z, z + 0.29, 0.34, goma)
        for i in range(5):                                               # parteluces
            x = a + i * ancho / 5
            m.bloque(x - 0.03, x + 0.03, y0 + 0.84, y0 + 0.94, 3.75, 6.55, marco)
            m.bloque(x - 0.02, x + 0.02, y0 + 0.08, y0 + 0.12, 4.75, 5.75, marco)
        letra = bpy.data.curves.new(f"Box {k + 1}", 'FONT')
        letra.body, letra.size, letra.align_x, letra.align_y = f"{k + 1:02d}", 0.62, 'RIGHT', 'CENTER'
        letra.materials.append(rotulo)
        numero = bpy.data.objects.new(letra.name, letra)
        numero.location, numero.rotation_euler = (a + 1.6, y0 - 0.056, 3.85), (math.pi / 2, 0, 0)
        escena.collection.objects.link(numero)
    for z in (5.05, 5.4, 5.75):                                          # barandal
        m.bloque(x0, x1, y0 + 0.08, y0 + 0.12, z - 0.02, z + 0.02, marco)
    m.crear("Boxes reales", escena.collection)


def apagar_luces():
    """De dia los autos van con todas las luces apagadas (decision del usuario).

    Los haces leen el interruptor de la escena con la que llego cada auto. En los
    materiales el control guarda la entrada por numero y en este .blend apunta a
    "Thin Film IOR", no a la emision: ahi se quita y se apaga la emision por nombre.
    """
    for escena in bpy.data.scenes:
        for clave in [k for k in escena.keys() if k.startswith("light_")]:
            escena[clave] = 0.0
    for mat in bpy.data.materials:
        datos = mat.node_tree and mat.node_tree.animation_data
        curvas = [c for c in datos.drivers for v in c.driver.variables
                  if v.targets[0].data_path.startswith('["light_')] if datos else []
        for ruta in {c.data_path for c in curvas}:
            mat.node_tree.driver_remove(ruta)
        if curvas:
            principled(mat).inputs["Emission Strength"].default_value = 0.0


def camara(escena):
    """Desenfoque real de lente, con el foco en el auto mas cercano que se ve."""
    ojo = escena.camera
    mirada = ojo.matrix_world.inverted()
    distancias = []
    for nombre in AUTOS:
        x, _, z = mirada @ (escena.objects[nombre].matrix_world.translation + Vector((1.0, 0, 0.6)))
        if z < -2.0 and abs(x / z) < 0.6:
            distancias.append(-z)
    datos = ojo.data
    datos.dof.use_dof = bool(distancias)
    datos.dof.aperture_fstop = APERTURA
    if distancias:
        datos.dof.focus_distance = min(distancias)


def desenfoque_ruedas(escena):
    """Con un solo tramo recto por obturador, Cycles saca las ruedas de su sitio.

    Giran mas de media vuelta por cuadro: cada una necesita 2^(PASOS_RUEDA - 1) tramos.
    """
    ruedas = {o for o in escena.objects if o.name.startswith(("Pivote ", "Compensador "))}
    pendientes = list(ruedas)
    while pendientes:
        obj = pendientes.pop()
        nuevos = set(obj.children_recursive)
        if obj.instance_collection:
            nuevos |= set(obj.instance_collection.all_objects)
        pendientes += nuevos - ruedas
        ruedas |= nuevos
    for obj in ruedas:
        obj.cycles.use_motion_blur = True
        obj.cycles.use_deform_motion = False
        obj.cycles.motion_steps = PASOS_RUEDA
    return len(ruedas)


def ajustar_cycles(escena):
    preferencias = bpy.context.preferences.addons["cycles"].preferences
    preferencias.compute_device_type = 'METAL'
    preferencias.get_devices()
    for aparato in preferencias.devices:
        aparato.use = aparato.type == 'METAL'
    render, cycles = escena.render, escena.cycles
    render.engine, cycles.device = 'CYCLES', 'GPU'
    cycles.use_adaptive_sampling = True
    cycles.adaptive_threshold = 0.02
    cycles.use_denoising = True
    cycles.denoiser = 'OPENIMAGEDENOISE'
    cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    cycles.denoising_prefilter = 'ACCURATE'
    cycles.max_bounces, cycles.diffuse_bounces, cycles.glossy_bounces = 8, 3, 4
    cycles.transparent_max_bounces = 16
    cycles.sample_clamp_indirect = 6
    cycles.blur_glossy = 0.3
    render.use_persistent_data = True
    escena.view_settings.view_transform = 'AgX'
    escena.view_settings.look = 'AgX - Medium High Contrast'
    escena.view_settings.exposure = EXPOSICION


def main():
    escena = bpy.data.scenes["Scene"]
    print(f"[FOTO] {materiales_autos()} materiales de auto")
    cielo(escena)
    suelo()
    arboles(escena)
    boxes(escena)
    apagar_luces()
    camara(escena)
    print(f"[FOTO] {desenfoque_ruedas(escena)} piezas de rueda con giro por tramos")
    ajustar_cycles(escena)


if __name__ == "__main__":
    main()
