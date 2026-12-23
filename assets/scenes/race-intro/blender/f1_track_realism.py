"""
f1_track_realism.py - Mejora de materiales y gradas de Pista_F1 (Blender 5.2)

Se ejecuta en la escena abierta que ya tiene anexada la coleccion Pista_F1:
    Scripting > Open > f1_track_realism.py > Run Script

  ACCION = "APLICAR"    cambia materiales y gradas
  ACCION = "REVERTIR"   devuelve la pista exactamente a como estaba

Solo cambia la apariencia de los objetos de Pista_F1. Los materiales y las
mallas originales no se editan: quedan guardados para poder revertir. No toca
el trazado, los autos, las camaras, las luces ni la animacion, no guarda el
.blend y no renderiza.
"""

import math
import random
import re
import traceback
from datetime import datetime
from pathlib import Path

import bpy

# ---------------------------------------------------------------------------
# Configuracion
# ---------------------------------------------------------------------------

ACCION = "APLICAR"          # "APLICAR" o "REVERTIR"
OCUPACION = 0.82            # proporcion media de asientos ocupados
SEMILLA = 21

COLECCION = "Pista_F1"
MARCA = "pista_realista"
MALLA_ORIGINAL = "pista_realista_malla"
REGISTRO = "pista_realista_registro.txt"

# Nombre: (X inicial, X final, lado). Mismas medidas que f1_track.py.
TRIBUNAS = {
    "Tribuna_principal": (-86, -16, 1),
    "Tribuna_salida": (46, 106, 1),
    "Tribuna_opuesta_A": (-70, -10, -1),
    "Tribuna_opuesta_B": (4, 54, -1),
}
FILAS, FRENTE, FONDO, DESNIVEL, BASE = 10, 15.0, 0.8, 0.45, 1.2
SUELO = -0.06
PLAZA = 0.58                # ancho de cada asiento
PASILLO = 1.1

ROPA = {
    "Marino": "#232C3D", "Gris": "#6B6E70", "Grafito": "#35373A", "Hueso": "#C9C4B8",
    "Negro": "#1B1C1E", "Oliva": "#54573F", "Vaquero": "#4A5C70", "Arena": "#A08F74",
    "Granate": "#5E2A2C", "Celeste": "#8497A6", "Rojo": "#8C2F2B", "Mostaza": "#9A7A35",
}
PESOS_ROPA = (12, 12, 11, 13, 12, 5, 10, 7, 5, 7, 4, 2)
PANTALON = {"Vaquero": "#38465A", "Oscuro": "#232427", "Caqui": "#7A6D58"}
PIEL = {"Clara": "#C99A7C", "Media": "#A3734F", "Oscura": "#5F3E2C"}
PELO = {"Negro": "#17130F", "Castano": "#3B281B", "Rubio": "#86683F", "Cano": "#8D8A85"}


# ---------------------------------------------------------------------------
# Materiales
# ---------------------------------------------------------------------------

def color(hexadecimal):
    canales = [int(hexadecimal[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
                 for c in canales) + (1.0,)


def material(nombre, tono, rugosidad=0.8, metal=0.0):
    mat = bpy.data.materials.new(f"F1R_{nombre}")
    mat[MARCA] = True
    mat.diffuse_color = color(tono)
    bsdf = principled(mat)
    bsdf.inputs["Base Color"].default_value = color(tono)
    bsdf.inputs["Roughness"].default_value = rugosidad
    bsdf.inputs["Metallic"].default_value = metal
    return mat


def principled(mat):
    return next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


class Nodos:
    def __init__(self, mat):
        self.arbol = mat.node_tree

    def nuevo(self, tipo, **propiedades):
        nodo = self.arbol.nodes.new(tipo)
        for clave, valor in propiedades.items():
            setattr(nodo, clave, valor)
        return nodo

    def unir(self, salida, entrada):
        self.arbol.links.new(salida, entrada)

    def objeto(self):
        return self.nuevo("ShaderNodeTexCoord").outputs["Object"]

    def ruido(self, vector, escala, detalle=2.0):
        nodo = self.nuevo("ShaderNodeTexNoise")
        self.unir(vector, nodo.inputs["Vector"])
        nodo.inputs["Scale"].default_value = escala
        nodo.inputs["Detail"].default_value = detalle
        return nodo.outputs[0]

    def rango(self, valor, de_min, de_max, a_min, a_max):
        nodo = self.nuevo("ShaderNodeMapRange", interpolation_type='SMOOTHSTEP')
        self.unir(valor, nodo.inputs[0])
        for i, v in enumerate((de_min, de_max, a_min, a_max), start=1):
            nodo.inputs[i].default_value = v
        return nodo.outputs[0]

    def producto(self, a, b):
        nodo = self.nuevo("ShaderNodeMath", operation='MULTIPLY')
        self.unir(a, nodo.inputs[0])
        self.unir(b, nodo.inputs[1])
        return nodo.outputs[0]

    def mezcla(self, factor, a, b):
        nodo = self.nuevo("ShaderNodeMix", data_type='RGBA')
        self.unir(factor, nodo.inputs[0])
        for indice, valor in ((6, a), (7, b)):
            if isinstance(valor, tuple):
                nodo.inputs[indice].default_value = valor
            else:
                self.unir(valor, nodo.inputs[indice])
        return nodo.outputs[2]


def gastado(nombre, tono, suciedad, fuerza=0.55, escala=0.7, rugosidad=0.7, metal=0.0):
    """Color base con manchas amplias, grano fino y brillo irregular."""
    mat = material(nombre, tono, rugosidad, metal)
    n, bsdf = Nodos(mat), principled(mat)
    posicion = n.objeto()
    manchas = n.rango(n.ruido(posicion, escala, 5.0), 0.38, 0.72, 0.0, fuerza)
    grano = n.rango(n.ruido(posicion, escala * 22, 3.0), 0.42, 0.68, 0.0, fuerza * 0.5)
    sucio = n.mezcla(manchas, color(tono), color(suciedad))
    n.unir(n.mezcla(grano, sucio, color(suciedad)), bsdf.inputs["Base Color"])
    n.unir(n.rango(manchas, 0.0, 1.0, rugosidad, min(1.0, rugosidad + 0.3)),
           bsdf.inputs["Roughness"])
    return mat


def asfalto_real():
    """Asfalto neutro con arido, parches suaves y goma en la zona de paso."""
    mat = material("Asfalto", "#37383A", 0.85)
    n, bsdf = Nodos(mat), principled(mat)
    uv = n.nuevo("ShaderNodeUVMap", uv_map="UVMap").outputs[0]   # metros
    ejes = n.nuevo("ShaderNodeSeparateXYZ")
    n.unir(uv, ejes.inputs[0])
    lateral = n.nuevo("ShaderNodeMath", operation='ABSOLUTE')
    n.unir(ejes.outputs[0], lateral.inputs[0])
    estirado = n.nuevo("ShaderNodeMapping")
    n.unir(uv, estirado.inputs[0])
    estirado.inputs[3].default_value = (1.6, 0.02, 1.0)

    parches = n.rango(n.ruido(uv, 0.09, 4.0), 0.35, 0.65, 0.0, 1.0)
    base = n.mezcla(parches, color("#323335"), color("#424344"))
    arido = n.rango(n.ruido(uv, 70.0, 2.0), 0.45, 0.75, 0.0, 0.4)
    base = n.mezcla(arido, base, color("#6E6C68"))
    vetas = n.rango(n.ruido(estirado.outputs[0], 1.0, 4.0), 0.3, 0.7, 0.15, 0.65)
    goma = n.producto(vetas, n.rango(lateral.outputs[0], 2.0, 7.0, 1.0, 0.0))
    n.unir(n.mezcla(goma, base, color("#1D1D1E")), bsdf.inputs["Base Color"])
    n.unir(n.rango(goma, 0.0, 0.7, 0.9, 0.62), bsdf.inputs["Roughness"])

    relieve = n.nuevo("ShaderNodeBump")
    relieve.inputs["Strength"].default_value = 0.2
    relieve.inputs["Distance"].default_value = 0.006
    n.unir(n.ruido(uv, 60.0), relieve.inputs["Height"])
    n.unir(relieve.outputs[0], bsdf.inputs["Normal"])
    return mat


def cesped_real():
    mat = material("Cesped", "#4C5F30", 0.95)
    n = Nodos(mat)
    posicion = n.objeto()
    zonas = n.rango(n.ruido(posicion, 0.035, 5.0), 0.3, 0.7, 0.0, 1.0)
    base = n.mezcla(zonas, color("#3F542A"), color("#69713F"))
    briznas = n.rango(n.ruido(posicion, 7.0, 4.0), 0.35, 0.7, 0.0, 0.5)
    n.unir(n.mezcla(briznas, base, color("#2C3B1E")), principled(mat).inputs["Base Color"])
    return mat


def materiales_pista():
    """Sustitutos de los materiales de f1_track.py, por su nombre original."""
    goma, tierra = "#2A2A2A", "#4A4238"
    return {
        "F1_Asfalto": asfalto_real(),
        "F1_Cesped": cesped_real(),
        "F1_Blanco": gastado("Pintura_blanca", "#C9C8C2", goma, 0.45),
        "F1_Rojo": gastado("Pintura_roja", "#96281F", goma, 0.5),
        "F1_Azul": gastado("Pintura_azul", "#24406B", goma, 0.4),
        "F1_Amarillo": gastado("Pintura_amarilla", "#B58E2E", goma, 0.55),
        "F1_Naranja": gastado("Pintura_naranja", "#A8552A", goma, 0.4),
        "F1_Turquesa": gastado("Pintura_turquesa", "#3B7476", goma, 0.4),
        "F1_Negro": gastado("Negro", "#1A1B1D", "#3A3835", 0.35),
        # La escapatoria pasa de franjas azules a asfalto claro.
        "F1_Escape_A": gastado("Escapatoria_A", "#55585B", goma, 0.45, 0.25, 0.9),
        "F1_Escape_B": gastado("Escapatoria_B", "#5A5D60", goma, 0.45, 0.25, 0.9),
        "F1_Hormigon": gastado("Hormigon", "#8F8D87", tierra, 0.5, 0.6, 0.9),
        "F1_Metal": gastado("Metal", "#7C8084", "#4B4641", 0.4, 1.5, 0.45, 0.8),
        "F1_Caucho": gastado("Caucho", "#1C1C1D", tierra, 0.4, 2.0, 0.9),
        "F1_Hoja_A": gastado("Hoja_A", "#2F4526", "#1B2915", 0.7, 1.2, 0.95),
        "F1_Hoja_B": gastado("Hoja_B", "#46592F", "#26351B", 0.7, 1.2, 0.95),
        "F1_Colina": gastado("Colina", "#5F6F5C", "#46573F", 0.8, 0.02, 1.0),
    }


def materiales_grada():
    m = {
        "hormigon": gastado("Grada_hormigon", "#85837D", "#4A443B", 0.5, 0.5, 0.92),
        "asiento": material("Asiento", "#3B4653", 0.6),
        "acero": material("Acero", "#6F7478", 0.45, 0.8),
        "chapa": gastado("Chapa", "#70757A", "#4A4844", 0.35, 0.4, 0.6),
        "cubierta": gastado("Cubierta", "#A5A7A6", "#66645F", 0.35, 0.3, 0.7),
    }
    for grupo, tonos in (("ropa", ROPA), ("pantalon", PANTALON), ("piel", PIEL), ("pelo", PELO)):
        m[grupo] = [material(f"{grupo.capitalize()}_{k}", v, 0.9) for k, v in tonos.items()]
    return m


# ---------------------------------------------------------------------------
# Geometria
# ---------------------------------------------------------------------------

class Malla:
    def __init__(self):
        self.vertices, self.caras, self.indices, self.suaves = [], [], [], []
        self.materiales, self.ranura = [], {}

    def cara(self, indices, mat, suave=False):
        if mat.name not in self.ranura:
            self.ranura[mat.name] = len(self.materiales)
            self.materiales.append(mat)
        self.caras.append(tuple(indices))
        self.indices.append(self.ranura[mat.name])
        self.suaves.append(suave)

    def bloque(self, x0, x1, y0, y1, z0, z1, mat):
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        b = len(self.vertices)
        for z in (z0, z1):
            self.vertices.extend([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)])
        for c in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                  (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            self.cara([b + i for i in c], mat)

    def anillos(self, lista, mats, tapa=True):
        """Une anillos de puntos; `mats` tiene un material por tramo."""
        b, n = len(self.vertices), len(lista[0])
        for anillo in lista:
            self.vertices.extend(anillo)
        for k, mat in enumerate(mats):
            a0, a1 = b + k * n, b + (k + 1) * n
            for i in range(n):
                j = (i + 1) % n
                self.cara((a0 + i, a0 + j, a1 + j, a1 + i), mat, True)
        if tapa:
            fin = b + (len(lista) - 1) * n
            self.cara(range(fin, fin + n), mats[-1], True)

    def crear(self, nombre):
        me = bpy.data.meshes.new(nombre)
        me[MARCA] = True
        me.from_pydata(self.vertices, [], self.caras)
        for mat in self.materiales:
            me.materials.append(mat)
        me.polygons.foreach_set("material_index", self.indices)
        me.polygons.foreach_set("use_smooth", self.suaves)
        me.update()
        return me


class Persona:
    """Espectador sentado o de pie. Coordenadas locales: derecha, frente, arriba."""

    def __init__(self, malla, x, y, z, lado, giro, escala):
        self.malla, self.origen, self.lado, self.escala = malla, (x, y, z), lado, escala
        self.cos, self.sen = math.cos(giro), math.sin(giro)

    def mundo(self, p):
        a = (p[0] * self.cos - p[1] * self.sen) * self.escala
        b = (p[0] * self.sen + p[1] * self.cos) * self.escala
        x, y, z = self.origen
        return x - self.lado * a, y - self.lado * b, z + p[2] * self.escala

    def elipse(self, centro, rx, ry, n):
        return [self.mundo((centro[0] + rx * math.cos(math.tau * i / n),
                            centro[1] + ry * math.sin(math.tau * i / n), centro[2]))
                for i in range(n)]

    def tubo(self, puntos, radios, mat, n=4):
        """Extremidad que pasa por varios puntos."""
        lista = []
        for k, p in enumerate(puntos):
            a, b = puntos[max(0, k - 1)], puntos[min(len(puntos) - 1, k + 1)]
            d = [b[i] - a[i] for i in range(3)]
            largo = math.sqrt(sum(c * c for c in d))
            d = [c / largo for c in d]
            ref = (1.0, 0.0, 0.0) if abs(d[0]) < 0.8 else (0.0, 1.0, 0.0)
            v = cruz(d, ref)
            largo = math.sqrt(sum(c * c for c in v))
            v = [c / largo for c in v]
            u = cruz(v, d)
            lista.append([self.mundo([p[i] + radios[k] * (
                u[i] * math.cos(math.tau * j / n) + v[i] * math.sin(math.tau * j / n))
                for i in range(3)]) for j in range(n)])
        self.malla.anillos(lista, [mat] * (len(puntos) - 1))


def cruz(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def espectador(malla, x, y, z, lado, m):
    ropa = random.choices(m["ropa"], PESOS_ROPA)[0]
    pantalon = random.choice(m["pantalon"])
    piel = random.choices(m["piel"], (5, 4, 2))[0]
    pelo = random.choices(m["pelo"], (5, 6, 2, 2))[0]
    if random.random() < 0.14:
        pelo = random.choice(m["ropa"])          # gorra
    p = Persona(malla, x, y, z, lado, random.gauss(0, 0.2), random.uniform(0.9, 1.06))
    de_pie = random.random() < 0.07
    cadera = 0.88 if de_pie else 0.46
    lean = random.uniform(-0.03, 0.14)

    torso = [((0, lean * t, cadera + h), rx, ry) for t, h, rx, ry in (
        (0.0, 0.0, 0.17, 0.13), (0.4, 0.24, 0.165, 0.115),
        (0.9, 0.46, 0.205, 0.11), (1.0, 0.55, 0.07, 0.065))]
    malla.anillos([p.elipse(c, rx, ry, 6) for c, rx, ry in torso], [ropa] * (len(torso) - 1))

    ladeo, asome = random.uniform(-0.03, 0.03), lean + random.uniform(0.0, 0.05)
    niveles = [(0.55, 0.05, 0.05), (0.62, 0.075, 0.09), (0.70, 0.08, 0.1),
               (0.77, 0.07, 0.088), (0.81, 0.035, 0.045)]
    malla.anillos([p.elipse((ladeo, asome, cadera + h), rx, ry, 6) for h, rx, ry in niveles],
                  [piel, piel, pelo, pelo])

    hombro, brazos = cadera + 0.44, random.random()
    for s in (-1, 1):
        pie = (s * 0.1, 0.02 if de_pie else 0.42, 0.04)
        rodilla = (s * 0.1, 0.05, 0.46) if de_pie else (s * random.uniform(0.08, 0.15), 0.42, 0.48)
        p.tubo([(s * 0.09, 0, cadera + 0.02), rodilla, pie], (0.085, 0.065, 0.05), pantalon)
        inicio = (s * 0.2, lean, hombro)
        if brazos < 0.07:                         # animando
            medio, mano = (s * 0.3, lean + 0.08, hombro + 0.2), (s * 0.24, lean + 0.1, hombro + 0.48)
        elif brazos < 0.3:                        # aplaudiendo o con el movil
            medio, mano = (s * 0.25, lean + 0.12, hombro - 0.2), (s * 0.04, lean + 0.32, hombro - 0.08)
        else:                                     # manos en el regazo
            medio, mano = (s * 0.26, lean + 0.04, hombro - 0.25), (s * 0.1, 0.27, cadera + 0.12)
        p.tubo([inicio, medio], (0.055, 0.045), ropa)
        p.tubo([medio, mano], (0.042, 0.035), ropa if random.random() < 0.5 else piel)


def tribuna(x0, x1, lado, m):
    malla = Malla()
    secciones = max(1, round((x1 - x0) / 10))
    ancho = (x1 - x0) / secciones
    # Algunas zonas quedan mas vacias que otras.
    llenado = [min(0.96, max(0.45, random.gauss(OCUPACION, 0.1))) for _ in range(secciones)]

    for f in range(FILAS):
        y, z = FRENTE + f * FONDO, BASE + f * DESNIVEL
        malla.bloque(x0, x1, lado * y, lado * (y + FONDO), SUELO, z, m["hormigon"])
        for k in range(secciones):
            a = x0 + k * ancho + PASILLO / 2
            b = x0 + (k + 1) * ancho - PASILLO / 2
            if f:                                 # peldano intermedio del pasillo
                malla.bloque(b, min(b + PASILLO, x1), lado * (y - 0.3), lado * y,
                             z - DESNIVEL, z - DESNIVEL / 2, m["hormigon"])
            plazas = int((b - a) / PLAZA)
            margen = (b - a - plazas * PLAZA) / 2
            for p in range(plazas):
                x = a + margen + (p + 0.5) * PLAZA
                malla.bloque(x - 0.23, x + 0.23, lado * (y + 0.36), lado * (y + 0.7),
                             z + 0.36, z + 0.41, m["asiento"])
                malla.bloque(x - 0.23, x + 0.23, lado * (y + 0.7), lado * (y + 0.74),
                             z + 0.41, z + 0.78, m["asiento"])
                if random.random() < llenado[k]:
                    espectador(malla, x + random.uniform(-0.04, 0.04), lado * (y + 0.55), z,
                               lado, m)

    atras = FRENTE + FILAS * FONDO
    techo = BASE + FILAS * DESNIVEL + 3.2
    malla.bloque(x0, x1, lado * atras, lado * (atras + 0.3), SUELO, techo, m["chapa"])
    malla.bloque(x0, x1, lado * (FRENTE + 1.5), lado * (atras + 0.6), techo, techo + 0.2, m["cubierta"])
    malla.bloque(x0, x1, lado * (FRENTE + 1.4), lado * (FRENTE + 1.5), techo - 0.2, techo + 0.3, m["acero"])
    for k in range(secciones + 1):
        x = x0 + k * ancho
        malla.bloque(x - 0.12, x + 0.12, lado * (atras - 0.25), lado * atras, SUELO, techo, m["acero"])
        malla.bloque(x - 0.07, x + 0.07, lado * (FRENTE + 1.5), lado * atras,
                     techo - 0.35, techo, m["acero"])
    # Barandilla delantera.
    for z in (BASE + 0.5, BASE + 0.95):
        malla.bloque(x0, x1, lado * (FRENTE + 0.03), lado * (FRENTE + 0.07), z, z + 0.04, m["acero"])
    postes = round((x1 - x0) / 2.5)
    for k in range(postes + 1):
        x = x0 + (x1 - x0) * k / postes
        malla.bloque(x - 0.025, x + 0.025, lado * (FRENTE + 0.03), lado * (FRENTE + 0.07),
                     BASE, BASE + 0.99, m["acero"])
    return malla


# ---------------------------------------------------------------------------
# Aplicar y revertir
# ---------------------------------------------------------------------------

def nombre_base(nombre):
    return re.sub(r"\.\d+$", "", nombre)


def revertir(pista, lineas):
    mallas = ranuras = 0
    for obj in pista.all_objects:
        if MALLA_ORIGINAL in obj:
            obj.data = obj[MALLA_ORIGINAL]
            del obj[MALLA_ORIGINAL]
            mallas += 1
        if MARCA in obj:
            for i in obj[MARCA]:
                ranura = obj.material_slots[i]
                ranura.material = None
                ranura.link = 'DATA'
                ranuras += 1
            del obj[MARCA]
    # Las mallas van antes: son las que usan los materiales de las gradas.
    for datos in (bpy.data.meshes, bpy.data.materials):
        for dato in [d for d in datos if MARCA in d and d.users == 0]:
            datos.remove(dato)
    if mallas or ranuras:
        lineas.append(f"[REVERTIDO] {mallas} gradas y {ranuras} asignaciones de material")
    return mallas + ranuras


def aplicar(pista, lineas):
    random.seed(SEMILLA)
    # Primero se construye todo; si algo falla, la escena aun no ha cambiado.
    gradas = {}
    m = materiales_grada()
    for obj in pista.all_objects:
        medidas = TRIBUNAS.get(nombre_base(obj.name))
        if medidas and obj.type == 'MESH':
            gradas[obj] = tribuna(*medidas, m).crear(f"{obj.name} realista")
    sustitutos = materiales_pista()

    for nombre in TRIBUNAS:
        if nombre not in {nombre_base(o.name) for o in gradas}:
            lineas.append(f"[NO SE PUDO] {nombre}: no esta en {COLECCION}")
    for obj, malla in gradas.items():
        antes = len(obj.data.polygons)
        obj[MALLA_ORIGINAL] = obj.data
        obj.data = malla
        lineas.append(f"[HECHO] {obj.name}: {antes} -> {len(malla.polygons)} caras")

    objetos = total = 0
    for obj in pista.all_objects:
        if obj.type != 'MESH' or obj in gradas:
            continue
        cambiadas = []
        for i, ranura in enumerate(obj.material_slots):
            nuevo = sustitutos.get(nombre_base(ranura.material.name)) if ranura.material else None
            if nuevo and ranura.link == 'DATA':
                # Material asignado al objeto: la malla conserva el original.
                ranura.link = 'OBJECT'
                ranura.material = nuevo
                cambiadas.append(i)
        if cambiadas:
            obj[MARCA] = cambiadas
            objetos += 1
            total += len(cambiadas)
    lineas.append(f"[HECHO] {total} materiales sustituidos en {objetos} objetos")


def ejecutar(lineas):
    if bpy.app.is_job_running('RENDER'):
        lineas.append("[NO SE PUDO] este Blender esta renderizando; espera a que termine")
        return
    if bpy.context.mode != 'OBJECT':
        lineas.append("[NO SE PUDO] cambia a Object Mode")
        return
    pista = bpy.data.collections.get(COLECCION)
    if pista is None:
        lineas.append(f"[NO SE PUDO] no existe la coleccion {COLECCION}")
        return
    if ACCION not in ("APLICAR", "REVERTIR"):
        lineas.append(f"[NO SE PUDO] ACCION no valida: {ACCION}")
        return
    bpy.ops.ed.undo_push(message="Antes de pista realista")
    posiciones = {o: o.matrix_world.copy() for o in bpy.context.scene.objects}
    habia = revertir(pista, lineas)
    if ACCION == "APLICAR":
        try:
            aplicar(pista, lineas)
        except Exception:
            lineas.append(f"[ERROR] se deshace el cambio\n{traceback.format_exc()}")
            revertir(pista, lineas)
    elif not habia:
        lineas.append("[AVISO] no habia nada que revertir")
    bpy.context.view_layer.update()
    movidos = [o.name for o, matriz in posiciones.items() if o.matrix_world != matriz]
    lineas.append(f"[ERROR] cambiaron de sitio: {movidos[:5]}" if movidos else
                  f"[VERIFICADO] {len(posiciones)} objetos de la escena en su sitio")
    bpy.ops.ed.undo_push(message="Pista realista")


def main():
    lineas = []
    try:
        ejecutar(lineas)
    except Exception:
        lineas.append(f"[ERROR] ejecucion interrumpida\n{traceback.format_exc()}")
    carpeta = Path(bpy.data.filepath).parent if bpy.data.filepath else Path.home()
    ruta = carpeta / REGISTRO
    with open(ruta, "a", encoding="utf-8") as archivo:
        archivo.write("\n".join([f"===== {datetime.now():%Y-%m-%d %H:%M:%S} | {ACCION}",
                                 *lineas, "", ""]))
    print("\n".join(lineas))

    def aviso(menu, _contexto):
        for linea in lineas:
            menu.layout.label(text=linea.splitlines()[0])
        menu.layout.label(text="El .blend no se ha guardado.")

    if not bpy.app.background:
        bpy.context.window_manager.popup_menu(aviso, title="Pista realista", icon='INFO')


if __name__ == "__main__":
    main()
