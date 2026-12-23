"""
f1_track.py - Circuito estilo Formula 1 con aspecto de videojuego (Blender 5.2)

Crea una escena nueva con la coleccion "Pista_F1" y la guarda como
"Pista_F1.blend" en la misma carpeta que este script, o en la ruta que se
indique tras "--". No usa descargas ni
paquetes externos: toda la geometria y los materiales son procedurales.

COMO EJECUTARLO
  Terminal (recomendado):
    /Applications/Blender.app/Contents/MacOS/Blender --background \
        --factory-startup --python-exit-code 1 --python f1_track.py

  Desde Blender: Scripting > Open > f1_track.py > Run Script.
    En ese caso la pista se genera en un segundo Blender en segundo plano,
    asi que el archivo que tengas abierto no se toca.

COMO USARLO EN LA ANIMACION
  File > Append > Pista_F1.blend > Collection > Pista_F1

SISTEMA DE COORDENADAS (metros)
  Asfalto en Z=0, recta principal en Y de -8 a 8, avance hacia X negativo.
  La recta cubre X de -75 a 15 y se prolonga por ambos lados para que la
  camara no vea el final; despues el circuito se cierra por el lado +Y.
"""

import math
import random
import subprocess
import sys
from pathlib import Path

import bpy
from mathutils import Vector

# ---------------------------------------------------------------------------
# Configuracion
# ---------------------------------------------------------------------------

NOMBRE = "Pista_F1"
SEMILLA = 7

# Tramo que la recta principal debe cubrir obligatoriamente.
RECTA_X_MIN, RECTA_X_MAX = -75.0, 15.0
MEDIO_ANCHO = 8.0

META_X = -45.0       # linea de meta (cuadros) y portico
SALIDA_X = -1.45     # linea de salida, delante de la parrilla
SEMAFORO_X = -4.0    # portico del semaforo

# Morro de cada auto en la parrilla: (X, Y).
PARRILLA = [(0.0, 0.0), (5.0, -3.0), (3.0, 3.0), (8.0, 0.0), (9.0, 3.0)]

# Vertices del circuito en sentido de marcha: (X, Y, radio de la curva).
# El lado entre los dos primeros es la recta principal y debe tener Y=0.
VERTICES = [
    (150, 0, 40), (-190, 0, 40), (-215, 100, 38), (-125, 160, 40),
    (-65, 88, 38), (45, 88, 38), (100, 150, 38), (190, 105, 38),
]

# Distancias laterales desde el eje de la pista.
BORDILLO_EXT = 9.2
MURO = 12.0
VALLA = 12.7

# Alturas. Las marcas van unos milimetros sobre el asfalto para que no
# parpadeen por coincidir con su superficie.
Z_LINEA = 0.005
Z_MARCA = 0.008
Z_ESCAPE = -0.02
Z_SUELO = -0.06

ESTACIONES_PANEL = 8  # longitud de cada panel del muro (1 estacion = ~1 m)


# ---------------------------------------------------------------------------
# Trazado: rectas y arcos tangentes que forman un circuito cerrado
# ---------------------------------------------------------------------------

class Trazado:
    """Eje de la pista. `d` es el desvio lateral: positivo a la derecha del
    sentido de marcha, que en la recta principal equivale a +Y."""

    def __init__(self, vertices):
        n = len(vertices)
        rumbos = []
        for i in range(n):
            (xa, ya, _), (xb, yb, _) = vertices[i], vertices[(i + 1) % n]
            rumbos.append(math.atan2(yb - ya, xb - xa))

        giros, tangentes = [], []
        for i in range(n):
            giro = (rumbos[i] - rumbos[i - 1] + math.pi) % math.tau - math.pi
            giros.append(giro)
            tangentes.append(vertices[i][2] * math.tan(abs(giro) / 2))

        self.tramos = []   # (s_inicial, longitud, x, y, rumbo, curvatura)
        self.curvas = []   # (s_inicial, s_final, signo del giro)
        s = 0.0
        for i in range(n):
            j = (i + 1) % n
            (xa, ya, _), (xb, yb, radio) = vertices[i], vertices[j]
            rumbo = rumbos[i]
            dx, dy = math.cos(rumbo), math.sin(rumbo)
            largo = math.hypot(xb - xa, yb - ya) - tangentes[i] - tangentes[j]
            if largo <= 0:
                raise ValueError(f"Los radios no caben entre los vertices {i} y {j}")
            self.tramos.append(
                (s, largo, xa + dx * tangentes[i], ya + dy * tangentes[i], rumbo, 0.0))
            s += largo

            signo = math.copysign(1.0, giros[j])
            arco = radio * abs(giros[j])
            self.tramos.append(
                (s, arco, xb - dx * tangentes[j], yb - dy * tangentes[j],
                 rumbo, signo / radio))
            self.curvas.append((s, s + arco, signo))
            s += arco

        self.longitud = s
        # Multiplo de 4 paneles para que los colores cierren sin saltos.
        ciclo = ESTACIONES_PANEL * 4
        self.n = ciclo * round(s / ciclo)
        self.paso = s / self.n

    def evaluar(self, s):
        """Devuelve (x, y, tx, ty): posicion y direccion de avance."""
        s %= self.longitud
        for s0, largo, x, y, rumbo, k in self.tramos:
            if s <= s0 + largo:
                break
        u = s - s0
        if k == 0.0:
            return (x + u * math.cos(rumbo), y + u * math.sin(rumbo),
                    math.cos(rumbo), math.sin(rumbo))
        a = rumbo + k * u
        return (x + (math.sin(a) - math.sin(rumbo)) / k,
                y - (math.cos(a) - math.cos(rumbo)) / k,
                math.cos(a), math.sin(a))

    def punto(self, s, d):
        x, y, tx, ty = self.evaluar(s)
        return x + ty * d, y - tx * d

    def comprobar_recta(self):
        _, largo, x, y, _, _ = self.tramos[0]
        fin = x - largo
        if abs(y) > 1e-6 or x < RECTA_X_MAX or fin > RECTA_X_MIN:
            raise ValueError(
                f"La recta va de X={x:.1f} a X={fin:.1f} con Y={y:.2f}; debe cubrir "
                f"de X={RECTA_X_MIN} a X={RECTA_X_MAX} con Y=0")


# ---------------------------------------------------------------------------
# Constructor de mallas
# ---------------------------------------------------------------------------

class Malla:
    """Acumula caras con material y UV, y las convierte en un solo objeto."""

    def __init__(self, nombre):
        self.nombre = nombre
        self.vertices, self.caras = [], []
        self.indices, self.uvs = [], []
        self.materiales = []
        self.con_uv = False

    def _indice(self, mat):
        if mat not in self.materiales:
            self.materiales.append(mat)
        return self.materiales.index(mat)

    def _cara(self, indices, mat, uv=None):
        self.caras.append(tuple(indices))
        self.indices.append(self._indice(mat))
        if uv is None:
            uv = [(0.0, 0.0)] * len(indices)
        else:
            self.con_uv = True
        self.uvs.extend(uv)

    def poligono(self, puntos, mat):
        base = len(self.vertices)
        self.vertices.extend(puntos)
        self._cara(range(base, base + len(puntos)), mat)

    def rectangulo(self, x0, x1, y0, y1, z, mat):
        """Rectangulo horizontal mirando hacia arriba."""
        self.poligono([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], mat)

    def bloque(self, x0, x1, y0, y1, z0, z1, mat):
        """Caja alineada a los ejes; admite limites en cualquier orden."""
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        b = len(self.vertices)
        for z in (z0, z1):
            self.vertices.extend([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)])
        for c in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                  (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            self._cara([b + i for i in c], mat)

    def cilindro(self, x, y, z, r0, r1, alto, lados, mat):
        """Cilindro vertical, o cono si r1 es 0."""
        b = len(self.vertices)
        angulos = [math.tau * i / lados for i in range(lados)]
        self.vertices.extend(
            (x + r0 * math.cos(a), y + r0 * math.sin(a), z) for a in angulos)
        if r1 == 0:
            self.vertices.append((x, y, z + alto))
            for i in range(lados):
                self._cara((b + i, b + (i + 1) % lados, b + lados), mat)
            return
        self.vertices.extend(
            (x + r1 * math.cos(a), y + r1 * math.sin(a), z + alto) for a in angulos)
        for i in range(lados):
            j = (i + 1) % lados
            self._cara((b + i, b + j, b + lados + j, b + lados + i), mat)
        self._cara(range(b + lados, b + 2 * lados), mat)

    def barrido(self, trazado, perfil, mat):
        """Extiende un perfil [(d, z), ...] a lo largo de todo el circuito.

        `mat` es un material o una funcion (estacion, segmento) -> material.
        Con `d` creciente las caras miran hacia arriba. El UV guarda metros:
        U = distancia al eje, V = distancia recorrida."""
        elegir = mat if callable(mat) else (lambda i, j: mat)
        b, n, p = len(self.vertices), trazado.n, len(perfil)
        for i in range(n):
            x, y, tx, ty = trazado.evaluar(i * trazado.paso)
            self.vertices.extend((x + ty * d, y - tx * d, z) for d, z in perfil)
        for i in range(n):
            a0, b0 = b + i * p, b + ((i + 1) % n) * p
            v0, v1 = i * trazado.paso, (i + 1) * trazado.paso
            for j in range(p - 1):
                u0, u1 = perfil[j][0], perfil[j + 1][0]
                self._cara((a0 + j, a0 + j + 1, b0 + j + 1, b0 + j), elegir(i, j),
                           [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])

    def crear(self, coleccion):
        me = bpy.data.meshes.new(self.nombre)
        me.from_pydata(self.vertices, [], self.caras)
        for mat in self.materiales:
            me.materials.append(mat)
        me.polygons.foreach_set("material_index", self.indices)
        if self.con_uv:
            capa = me.uv_layers.new(name="UVMap")
            capa.data.foreach_set("uv", [c for uv in self.uvs for c in uv])
        me.update()
        obj = bpy.data.objects.new(self.nombre, me)
        coleccion.objects.link(obj)
        return obj


def espejo(perfil):
    """El mismo perfil en el lado opuesto, conservando `d` creciente."""
    return [(-d, z) for d, z in reversed(perfil)]


# ---------------------------------------------------------------------------
# Materiales
# ---------------------------------------------------------------------------

def color(hexadecimal):
    """'#RRGGBB' (sRGB) a RGBA lineal."""
    canales = [int(hexadecimal[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
                 for c in canales) + (1.0,)


def principled(mat):
    return next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


def material(nombre, tono, rugosidad=0.6, metal=0.0, emision=0.0):
    mat = bpy.data.materials.new(f"F1_{nombre}")
    rgba = color(tono)
    mat.diffuse_color = rgba
    bsdf = principled(mat)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rugosidad
    bsdf.inputs["Metallic"].default_value = metal
    if emision:
        bsdf.inputs["Emission Color"].default_value = rgba
        bsdf.inputs["Emission Strength"].default_value = emision
    return mat


class Nodos:
    """Atajos para montar materiales procedurales."""

    def __init__(self, arbol):
        self.arbol = arbol

    def nuevo(self, tipo, **propiedades):
        nodo = self.arbol.nodes.new(tipo)
        for clave, valor in propiedades.items():
            setattr(nodo, clave, valor)
        return nodo

    def unir(self, salida, entrada):
        self.arbol.links.new(salida, entrada)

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

    def mezcla(self, factor, a, b):
        """Mezcla de color; `a` y `b` son un RGBA o la salida de otro nodo."""
        nodo = self.nuevo("ShaderNodeMix", data_type='RGBA')
        self.unir(factor, nodo.inputs[0])
        for indice, valor in ((6, a), (7, b)):
            if isinstance(valor, tuple):
                nodo.inputs[indice].default_value = valor
            else:
                self.unir(valor, nodo.inputs[indice])
        return nodo.outputs[2]


def material_asfalto():
    """Asfalto con grano, parches y goma acumulada en la trazada."""
    mat = material("Asfalto", "#3C3F47", 0.85)
    n, bsdf = Nodos(mat.node_tree), principled(mat)
    uv = n.nuevo("ShaderNodeUVMap", uv_map="UVMap").outputs[0]

    ejes = n.nuevo("ShaderNodeSeparateXYZ")
    n.unir(uv, ejes.inputs[0])
    lateral = n.nuevo("ShaderNodeMath", operation='ABSOLUTE')
    n.unir(ejes.outputs[0], lateral.inputs[0])

    # Vetas estiradas en el sentido de marcha, mas densas hacia el centro.
    estirado = n.nuevo("ShaderNodeMapping")
    n.unir(uv, estirado.inputs[0])
    estirado.inputs[3].default_value = (2.2, 0.03, 1.0)
    vetas = n.rango(n.ruido(estirado.outputs[0], 1.0, 3.0), 0.35, 0.65, 0.1, 0.8)
    goma = n.nuevo("ShaderNodeMath", operation='MULTIPLY')
    n.unir(vetas, goma.inputs[0])
    n.unir(n.rango(lateral.outputs[0], 2.5, 6.5, 1.0, 0.0), goma.inputs[1])

    parches = n.rango(n.ruido(uv, 0.18), 0.4, 0.6, 0.0, 1.0)
    base = n.mezcla(parches, color("#3C3F47"), color("#4B4F59"))
    n.unir(n.mezcla(goma.outputs[0], base, color("#1B1C20")), bsdf.inputs["Base Color"])

    relieve = n.nuevo("ShaderNodeBump")
    relieve.inputs["Strength"].default_value = 0.25
    relieve.inputs["Distance"].default_value = 0.01
    n.unir(n.ruido(uv, 45.0), relieve.inputs["Height"])
    n.unir(relieve.outputs[0], bsdf.inputs["Normal"])
    return mat


def material_cesped():
    """Cesped de dos tonos con manchas marcadas."""
    mat = material("Cesped", "#3FA33A", 0.95)
    n = Nodos(mat.node_tree)
    objeto = n.nuevo("ShaderNodeTexCoord").outputs["Object"]
    manchas = n.rango(n.ruido(objeto, 0.12), 0.46, 0.54, 0.0, 1.0)
    n.unir(n.mezcla(manchas, color("#2F8F35"), color("#58B947")),
           principled(mat).inputs["Base Color"])
    return mat


def crear_materiales():
    return {
        "asfalto": material_asfalto(),
        "cesped": material_cesped(),
        "blanco": material("Blanco", "#F4F6F8", 0.45),
        "negro": material("Negro", "#101216", 0.5),
        "rojo": material("Rojo", "#E3172A", 0.4),
        "azul": material("Azul", "#1457E0", 0.4),
        "amarillo": material("Amarillo", "#FFC400", 0.45),
        "naranja": material("Naranja", "#FF6A13", 0.45),
        "turquesa": material("Turquesa", "#12BFC4", 0.45),
        "escape_a": material("Escape_A", "#1B4FA8", 0.8),
        "escape_b": material("Escape_B", "#2A6BD0", 0.8),
        "hormigon": material("Hormigon", "#AEB4BD", 0.85),
        "metal": material("Metal", "#8D96A3", 0.35, metal=0.9),
        "caucho": material("Caucho", "#17181B", 0.9),
        "vidrio": material("Vidrio", "#123A5E", 0.1, metal=0.3),
        "tronco": material("Tronco", "#6B4428", 0.9),
        "hoja_a": material("Hoja_A", "#1F7A3A", 0.9),
        "hoja_b": material("Hoja_B", "#38A04A", 0.9),
        "colina": material("Colina", "#4E8F6E", 1.0),
        "piel_a": material("Piel_A", "#E8B48C", 0.8),
        "piel_b": material("Piel_B", "#8A5638", 0.8),
        "luz_roja": material("Luz_Roja", "#FF1420", 0.4, emision=6.0),
        "luz_cian": material("Luz_Cian", "#19E3FF", 0.4, emision=4.0),
    }


# ---------------------------------------------------------------------------
# Elementos de la pista
# ---------------------------------------------------------------------------

# Giro en Z para que un texto vertical mire hacia cada direccion.
MIRA_MENOS_Y, MIRA_MAS_X, MIRA_MAS_Y, MIRA_MENOS_X = 0.0, 90.0, 180.0, -90.0


def texto(coleccion, cuerpo, tam, posicion, giro, mat):
    """Texto vertical con la fuente integrada de Blender."""
    clave = f"F1_{cuerpo}_{mat.name}"
    curva = bpy.data.curves.get(clave)
    if curva is None:
        curva = bpy.data.curves.new(clave, "FONT")
        curva.body = cuerpo
        curva.size = tam
        curva.align_x = 'CENTER'
        curva.align_y = 'CENTER'
        curva.extrude = 0.01
        curva.materials.append(mat)
    obj = bpy.data.objects.new(f"Texto_{cuerpo}", curva)
    obj.location = posicion
    obj.rotation_euler = (math.radians(90), 0.0, math.radians(giro))
    coleccion.objects.link(obj)
    return obj


def crear_superficie(col, tr, m):
    asfalto = Malla("Asfalto")
    asfalto.barrido(tr, [(-MEDIO_ANCHO, 0.0), (MEDIO_ANCHO, 0.0)], m["asfalto"])
    asfalto.crear(col)

    escape = Malla("Escapatorias")
    perfil = [(BORDILLO_EXT, Z_ESCAPE), (MURO, Z_ESCAPE)]
    for lado in (perfil, espejo(perfil)):
        escape.barrido(tr, lado,
                       lambda i, j: m["escape_a"] if i // 4 % 2 else m["escape_b"])
    escape.crear(col)


def crear_marcas(col, tr, m):
    lineas = Malla("Lineas_de_borde")
    perfil = [(MEDIO_ANCHO - 0.3, Z_LINEA), (MEDIO_ANCHO - 0.1, Z_LINEA)]
    for lado in (perfil, espejo(perfil)):
        lineas.barrido(tr, lado, m["blanco"])
    lineas.crear(col)

    parrilla = Malla("Parrilla_de_salida")
    parrilla.rectangulo(SALIDA_X - 0.15, SALIDA_X + 0.15,
                        -MEDIO_ANCHO + 0.3, MEDIO_ANCHO - 0.3, Z_MARCA, m["blanco"])
    for x, y in PARRILLA:
        frente = x - 0.35
        parrilla.rectangulo(frente, frente + 0.15, y - 1.15, y + 1.15,
                            Z_MARCA, m["blanco"])
        for a, b in ((-1.15, -1.0), (1.0, 1.15)):
            parrilla.rectangulo(frente + 0.15, frente + 1.3, y + a, y + b,
                                Z_MARCA, m["blanco"])
    parrilla.crear(col)

    # Flechas estilo arcade que apuntan hacia X negativo.
    flechas = Malla("Flechas_de_direccion")
    for x in (-14, -17, -20, -66, -69, -72):
        for lado in (1, -1):
            puntos = [(x, 0, Z_LINEA), (x + 0.9, 0, Z_LINEA),
                      (x + 2.7, lado * 2.2, Z_LINEA), (x + 1.8, lado * 2.2, Z_LINEA)]
            flechas.poligono(puntos if lado > 0 else puntos[::-1], m["amarillo"])
    flechas.crear(col)


def crear_bordillos(col, tr, m):
    bordillos = Malla("Bordillos")
    perfil = [(MEDIO_ANCHO, 0.0), (8.15, 0.02), (8.9, 0.06), (BORDILLO_EXT, Z_ESCAPE)]
    for lado in (perfil, espejo(perfil)):
        bordillos.barrido(tr, lado, lambda i, j: m["rojo"] if i % 2 else m["blanco"])
    bordillos.crear(col)


def crear_barreras(col, tr, m):
    # Cada panel del muro: color del fondo, lema y color de las letras.
    paneles = [("azul", "TURBO", "blanco"), ("blanco", "APEX", "negro"),
               ("rojo", "NITRO", "blanco"), ("amarillo", "SPRINT", "negro")]

    muro = Malla("Muros")
    perfil = [(MURO, Z_SUELO), (MURO, 0.25), (MURO, 1.05),
              (MURO + 0.35, 1.05), (MURO + 0.35, Z_SUELO)]

    def material_muro(segmento_panel):
        def elegir(i, j):
            if j == segmento_panel:
                return m[paneles[i // ESTACIONES_PANEL % 4][0]]
            return m["hormigon"]
        return elegir

    muro.barrido(tr, perfil, material_muro(1))
    muro.barrido(tr, espejo(perfil), material_muro(2))
    muro.crear(col)

    # Lemas solo en la recta principal, donde pasa la camara.
    largo_recta = tr.tramos[0][1]
    for k in range(tr.n // ESTACIONES_PANEL):
        s = (k + 0.5) * ESTACIONES_PANEL * tr.paso
        if s > largo_recta - 5:
            break
        _, lema, letras = paneles[k % 4]
        for d, giro in ((MURO - 0.01, MIRA_MENOS_Y), (-MURO + 0.01, MIRA_MAS_Y)):
            x, y = tr.punto(s, d)
            texto(col, lema, 0.72, (x, y, 0.65), giro, m[letras])

    valla = Malla("Valla_de_seguridad")
    for signo in (1, -1):
        for i in range(0, tr.n, 4):
            x, y = tr.punto(i * tr.paso, signo * VALLA)
            valla.bloque(x - 0.05, x + 0.05, y - 0.05, y + 0.05, Z_SUELO, 3.4, m["metal"])
        for z in (1.3, 1.7, 2.1, 2.5, 2.9, 3.3):
            valla.barrido(tr, [(signo * VALLA, z), (signo * VALLA, z + 0.025)], m["metal"])
    valla.crear(col)

    # Pilas de neumaticos por fuera de cada curva.
    neumaticos = Malla("Neumaticos")
    for s0, s1, signo in tr.curvas:
        for k in range(int((s1 - s0) / 0.7)):
            x, y = tr.punto(s0 + k * 0.7, signo * (MURO - 0.4))
            for piso in range(3):
                claro = piso == 1 and k // 3 % 2
                neumaticos.cilindro(x, y, Z_ESCAPE + piso * 0.27, 0.33, 0.33, 0.25, 10,
                                    m["blanco"] if claro else m["caucho"])
    neumaticos.crear(col)


def crear_meta(col, m):
    linea = Malla("Linea_de_meta")
    lado = 0.5
    for i in range(4):
        for j in range(round(2 * MEDIO_ANCHO / lado)):
            x, y = META_X - 1 + i * lado, -MEDIO_ANCHO + j * lado
            linea.rectangulo(x, x + lado, y, y + lado, Z_MARCA,
                             m["negro"] if (i + j) % 2 else m["blanco"])
    linea.crear(col)

    portico = Malla("Portico_de_meta")
    for y in (-10.6, 10.6):
        portico.bloque(META_X - 0.3, META_X + 0.3, y - 0.3, y + 0.3, Z_SUELO, 6.0, m["rojo"])
    portico.bloque(META_X - 0.4, META_X + 0.4, -10.9, 10.9, 6.0, 7.6, m["azul"])
    portico.bloque(META_X - 0.45, META_X + 0.45, -10.9, 10.9, 7.6, 7.72, m["luz_cian"])
    cuadro = 21.8 / 62
    for fila in range(2):
        for j in range(62):
            y = -10.9 + j * cuadro
            z = 5.3 + fila * cuadro
            portico.bloque(META_X - 0.4, META_X + 0.4, y, y + cuadro, z, z + cuadro,
                           m["negro"] if (fila + j) % 2 else m["blanco"])
    portico.crear(col)
    texto(col, "META", 1.3, (META_X + 0.41, 0, 6.8), MIRA_MAS_X, m["blanco"])
    texto(col, "META", 1.3, (META_X - 0.41, 0, 6.8), MIRA_MENOS_X, m["blanco"])

    semaforo = Malla("Semaforo_de_salida")
    x = SEMAFORO_X
    for y in (-10.6, 10.6):
        semaforo.bloque(x - 0.2, x + 0.2, y - 0.2, y + 0.2, Z_SUELO, 6.2, m["metal"])
    semaforo.bloque(x - 0.2, x + 0.2, -10.8, 10.8, 6.2, 6.6, m["metal"])
    for k in range(5):
        y = (k - 2) * 1.1
        semaforo.bloque(x - 0.15, x + 0.15, y - 0.42, y + 0.42, 4.7, 6.2, m["negro"])
        for z in (4.85, 5.55):
            semaforo.bloque(x + 0.15, x + 0.2, y - 0.25, y + 0.25, z, z + 0.5, m["luz_roja"])
    semaforo.crear(col)


# ---------------------------------------------------------------------------
# Escenario
# ---------------------------------------------------------------------------

def tribuna(malla, x0, x1, lado, m, filas=10):
    """Grada cubierta con publico. `lado` es +1 (+Y) o -1 (-Y)."""
    frente, fondo, desnivel = 15.0, 0.8, 0.45
    asientos = [m["rojo"], m["blanco"], m["azul"], m["amarillo"]]
    ropa = [m[c] for c in ("rojo", "blanco", "azul", "amarillo",
                           "naranja", "turquesa", "negro")]
    piel = [m["piel_a"], m["piel_b"]]
    secciones = max(1, round((x1 - x0) / 10))
    ancho = (x1 - x0) / secciones

    for f in range(filas):
        y = frente + f * fondo
        z = 1.2 + f * desnivel
        malla.bloque(x0, x1, lado * y, lado * (y + fondo), Z_SUELO, z, m["hormigon"])
        for k in range(secciones):
            a, b = x0 + k * ancho + 0.5, x0 + (k + 1) * ancho - 0.5
            malla.bloque(a, b, lado * (y + 0.5), lado * (y + 0.75), z, z + 0.42,
                         asientos[k % 4])
            for p in range(int((b - a) / 0.62)):
                if random.random() > 0.78:
                    continue
                x = a + 0.31 + p * 0.62 + random.uniform(-0.06, 0.06)
                alto = z + random.uniform(0.75, 1.0)
                malla.bloque(x - 0.2, x + 0.2, lado * (y + 0.2), lado * (y + 0.45),
                             z, alto, random.choice(ropa))
                malla.bloque(x - 0.1, x + 0.1, lado * (y + 0.22), lado * (y + 0.43),
                             alto, alto + 0.23, random.choice(piel))

    atras = frente + filas * fondo
    techo = 1.2 + filas * desnivel + 3.2
    malla.bloque(x0, x1, lado * atras, lado * (atras + 0.3), Z_SUELO, techo, m["azul"])
    malla.bloque(x0, x1, lado * (frente + 1.5), lado * (atras + 0.6),
                 techo, techo + 0.25, m["blanco"])
    malla.bloque(x0, x1, lado * (frente + 1.4), lado * (frente + 1.5),
                 techo - 0.15, techo + 0.4, m["rojo"])
    for k in range(secciones + 1):
        x = x0 + k * ancho
        malla.bloque(x - 0.05, x + 0.05, lado * (atras + 0.4), lado * (atras + 0.5),
                     Z_SUELO, techo + 3.0, m["metal"])
        malla.bloque(x + 0.05, x + 1.7, lado * (atras + 0.44), lado * (atras + 0.46),
                     techo + 2.0, techo + 3.0, ropa[k % 6])


def boxes(malla, x0, x1, m):
    """Edificio de boxes en el lado +Y."""
    y0, y1 = 16.0, 28.0
    colores = [m[c] for c in ("rojo", "turquesa", "naranja", "azul", "amarillo")]
    malla.bloque(x0, x1, y0, y1, Z_SUELO, 7.0, m["blanco"])
    malla.bloque(x0 + 0.5, x1 - 0.5, y0 - 0.08, y0, 4.9, 6.4, m["vidrio"])
    malla.bloque(x0 - 0.6, x1 + 0.6, y0 - 1.8, y1 + 0.6, 7.0, 7.35, m["negro"])
    malla.bloque(x0 - 0.6, x1 + 0.6, y0 - 1.86, y0 - 1.8, 7.05, 7.3, m["luz_cian"])
    cantidad = round((x1 - x0) / 6.5)
    ancho = (x1 - x0) / cantidad
    for k in range(cantidad):
        a, b = x0 + k * ancho + 0.5, x0 + (k + 1) * ancho - 0.5
        tono = colores[k % len(colores)]
        malla.bloque(a, b, y0 - 0.06, y0, Z_SUELO, 3.2, m["negro"])
        malla.bloque(a - 0.2, b + 0.2, y0 - 0.15, y0, 3.2, 4.1, tono)
        malla.bloque(a - 0.2, a, y0 - 0.15, y0, Z_SUELO, 3.2, tono)
        malla.bloque(b, b + 0.2, y0 - 0.15, y0, Z_SUELO, 3.2, tono)


def crear_escenario(col, tr, m):
    centro_x, centro_y, radio = -15.0, 70.0, 450.0

    suelo = Malla("Cesped")
    suelo.poligono([(centro_x + radio * math.cos(math.tau * i / 64),
                     centro_y + radio * math.sin(math.tau * i / 64), Z_SUELO)
                    for i in range(64)], m["cesped"])
    suelo.crear(col)

    colinas = Malla("Colinas")
    n = 72
    alturas = [random.uniform(14, 48) for _ in range(n)]

    def punto_colina(i, r, z):
        a = math.tau * (i % n) / n
        return centro_x + r * math.cos(a), centro_y + r * math.sin(a), z

    for i in range(n):
        colinas.poligono([punto_colina(i + 1, radio - 50, Z_SUELO - 0.1),
                          punto_colina(i, radio - 50, Z_SUELO - 0.1),
                          punto_colina(i, radio, alturas[i]),
                          punto_colina(i + 1, radio, alturas[(i + 1) % n])], m["colina"])
    colinas.crear(col)

    # El lado +Y es el fondo de la toma: va lleno a lo largo de la recta.
    for nombre, x0, x1, lado in (
            ("Tribuna_principal", -86, -16, 1), ("Tribuna_salida", 46, 106, 1),
            ("Tribuna_opuesta_A", -70, -10, -1), ("Tribuna_opuesta_B", 4, 54, -1)):
        grada = Malla(nombre)
        tribuna(grada, x0, x1, lado, m)
        grada.crear(col)

    edificio = Malla("Boxes")
    boxes(edificio, -12, 40, m)
    edificio.crear(col)

    # Carteles de frenada antes de la primera curva.
    carteles = Malla("Carteles_de_frenada")
    for metros in (150, 100, 50):
        x, y = tr.punto(tr.curvas[0][0] - metros, -11.0)
        carteles.bloque(x - 0.04, x + 0.04, y - 0.04, y + 0.04, Z_ESCAPE, 1.3, m["metal"])
        carteles.bloque(x - 0.05, x + 0.05, y - 0.65, y + 0.65, 1.3, 2.2, m["blanco"])
        texto(col, str(metros), 0.7, (x + 0.06, y, 1.75), MIRA_MAS_X, m["negro"])
    carteles.crear(col)

    # Arboles fuera de la pista y de los edificios de la recta.
    eje = [tr.evaluar(i * tr.paso)[:2] for i in range(0, tr.n, 5)]
    arboles = Malla("Arboles")
    plantados = 0
    for _ in range(3000):
        if plantados == 220:
            break
        x, y = random.uniform(-290, 260), random.uniform(-110, 240)
        if -96 < x < 116 and -34 < y < 38:
            continue
        if min(math.hypot(x - ex, y - ey) for ex, ey in eje) < 21:
            continue
        e = random.uniform(0.8, 1.5)
        hoja = m["hoja_a"] if random.random() < 0.5 else m["hoja_b"]
        arboles.cilindro(x, y, Z_SUELO, 0.3 * e, 0.22 * e, 1.8 * e, 6, m["tronco"])
        arboles.cilindro(x, y, 1.5 * e, 2.1 * e, 0, 3.4 * e, 7, hoja)
        arboles.cilindro(x, y, 3.3 * e, 1.5 * e, 0, 2.9 * e, 7, hoja)
        plantados += 1
    arboles.crear(col)


# ---------------------------------------------------------------------------
# Vista previa: queda fuera de Pista_F1 para no alterar la animacion
# ---------------------------------------------------------------------------

def crear_vista_previa(escena):
    col = bpy.data.collections.new("Vista_previa")
    escena.collection.children.link(col)

    sol = bpy.data.lights.new("Sol", 'SUN')
    sol.energy = 4.0
    sol.angle = math.radians(1.5)
    sol.color = (1.0, 0.95, 0.86)
    obj_sol = bpy.data.objects.new("Sol", sol)
    obj_sol.rotation_euler = (math.radians(48), 0.0, math.radians(-35))
    col.objects.link(obj_sol)

    datos = bpy.data.cameras.new("Camara_previa")
    datos.lens = 28
    datos.clip_end = 2000
    camara = bpy.data.objects.new("Camara_previa", datos)
    camara.location = (-74.0, -7.0, 3.6)
    objetivo = Vector((-30.0, 2.5, 2.2))
    camara.rotation_euler = (objetivo - camara.location).to_track_quat('-Z', 'Y').to_euler()
    col.objects.link(camara)
    escena.camera = camara

    mundo = bpy.data.worlds.new("Cielo_F1")
    n = Nodos(mundo.node_tree)
    ejes = n.nuevo("ShaderNodeSeparateXYZ")
    n.unir(n.nuevo("ShaderNodeTexCoord").outputs["Generated"], ejes.inputs[0])
    cielo = n.mezcla(n.rango(ejes.outputs[2], 0.0, 0.5, 0.0, 1.0),
                     color("#BFE6FF"), color("#2F86E8"))
    fondo = next(x for x in mundo.node_tree.nodes if x.type == 'BACKGROUND')
    n.unir(cielo, fondo.inputs[0])
    escena.world = mundo


# ---------------------------------------------------------------------------
# Ejecucion
# ---------------------------------------------------------------------------

def ruta_del_script():
    """Ruta en disco de este archivo, tambien desde el editor de texto."""
    candidatas = []
    editor = getattr(bpy.context, "space_data", None)
    abierto = getattr(editor, "text", None)
    if abierto is not None and abierto.filepath:
        candidatas.append(Path(bpy.path.abspath(abierto.filepath)))
    if "__file__" in globals():
        candidatas.append(Path(__file__))
    for ruta in candidatas:
        if ruta.is_file():
            return ruta.resolve()
    raise RuntimeError("Guarda f1_track.py en disco y abrelo con Text > Open "
                       "antes de ejecutarlo.")


def generar(destino):
    """Construye la pista en una sesion vacia y la guarda en `destino`."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(SEMILLA)

    anteriores = list(bpy.data.scenes)
    escena = bpy.data.scenes.new(NOMBRE)
    if bpy.context.window:
        bpy.context.window.scene = escena
    for vieja in anteriores:
        bpy.data.scenes.remove(vieja)
    escena.unit_settings.system = 'METRIC'
    escena.render.engine = 'BLENDER_EEVEE'
    escena.render.fps = 24

    pista = bpy.data.collections.new(NOMBRE)
    escena.collection.children.link(pista)

    def grupo(nombre):
        col = bpy.data.collections.new(f"F1_{nombre}")
        pista.children.link(col)
        return col

    trazado = Trazado(VERTICES)
    trazado.comprobar_recta()
    m = crear_materiales()

    crear_superficie(grupo("Superficie"), trazado, m)
    crear_marcas(grupo("Marcas"), trazado, m)
    crear_bordillos(grupo("Bordillos"), trazado, m)
    crear_barreras(grupo("Barreras"), trazado, m)
    crear_meta(grupo("Meta"), m)
    crear_escenario(grupo("Escenario"), trazado, m)
    crear_vista_previa(escena)

    bpy.ops.wm.save_as_mainfile(filepath=str(destino), check_existing=False, compress=True)
    print(f"[Pista_F1] Circuito de {trazado.longitud:.0f} m, "
          f"{len(pista.all_objects)} objetos. Guardado en: {destino}")


def main():
    script = ruta_del_script()
    destino = script.with_name(f"{NOMBRE}.blend")

    if bpy.app.background:
        if "--" in sys.argv:             # ruta de salida opcional
            destino = Path(sys.argv[-1]).resolve()
        generar(destino)
        return

    # Con interfaz: delega en otro Blender para no tocar el archivo abierto.
    subprocess.run([bpy.app.binary_path, "--background", "--factory-startup",
                    "--python-exit-code", "1", "--python", str(script)], check=True)

    def aviso(menu, _contexto):
        menu.layout.label(text=str(destino))

    bpy.context.window_manager.popup_menu(aviso, title="Pista_F1 guardada", icon='CHECKMARK')


if __name__ == "__main__":
    main()
