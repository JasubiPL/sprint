"""
race_lighting.py - Luz de atardecer para toda la pista (Blender 5.2)

Se ejecuta en la escena abierta de la carrera. Los focos de estudio de la base
solo iluminaban la parrilla: el resto de la recta quedaba casi negro. Este script
los apaga en el render y los sustituye por un cielo y un sol iguales en todas las
tomas. Tambien fija la calidad del render. Se puede ejecutar de nuevo.
No guarda el .blend, no renderiza y no toca la animacion.
"""

import math

import bpy
from mathutils import Vector

# Hacia donde esta el sol: delante de los autos (-X) y del lado de la camara (-Y).
# Con esta altura la sombra de las gradas no llega al centro de la pista.
SOL_AZIMUT = math.radians(222)
SOL_ALTURA = math.radians(30)
SOL_COLOR = (1.0, 0.81, 0.60)
SOL_FUERZA = 7.0
SOL_TAMANO = math.radians(0.9)

# Cielo: (altura del rayo, color lineal). 0.5 es el horizonte.
CIELO = (
    (0.00, (0.10, 0.10, 0.11)),
    (0.49, (0.24, 0.20, 0.18)),
    (0.505, (1.00, 0.52, 0.24)),
    (0.56, (0.62, 0.44, 0.42)),
    (0.66, (0.20, 0.32, 0.56)),
    (1.00, (0.05, 0.13, 0.34)),
)
CIELO_FUERZA = 0.8
NUBES = (1.35, 0.92, 0.70)              # color de las nubes, para los reflejos
RESPLANDOR = ((1.0, 0.62, 0.36), 1.8)   # color y fuerza alrededor del sol
EXPOSICION = -0.2
CONTRASTE = "AgX - High Contrast"
BRILLO_LUCES = 0.35                      # resplandor de faros y pilotos; 0 lo quita

MUESTRAS = 32
PASOS_DESENFOQUE = 4                     # las ruedas giran mas de media vuelta
MUNDO = "Cielo atardecer"


def direccion_sol():
    return Vector((math.cos(SOL_ALTURA) * math.cos(SOL_AZIMUT),
                   math.cos(SOL_ALTURA) * math.sin(SOL_AZIMUT), math.sin(SOL_ALTURA)))


def crear_cielo():
    previo = bpy.data.worlds.get(MUNDO)
    if previo is not None:
        bpy.data.worlds.remove(previo)
    mundo = bpy.data.worlds.new(MUNDO)
    arbol = mundo.node_tree
    arbol.nodes.clear()

    def nodo(tipo, **propiedades):
        n = arbol.nodes.new(tipo)
        for clave, valor in propiedades.items():
            setattr(n, clave, valor)
        return n

    unir = arbol.links.new
    vista = nodo("ShaderNodeTexCoord").outputs["Generated"]
    ejes = nodo("ShaderNodeSeparateXYZ")
    unir(vista, ejes.inputs[0])
    altura = nodo("ShaderNodeMapRange")
    for i, v in enumerate((-1.0, 1.0, 0.0, 1.0), start=1):
        altura.inputs[i].default_value = v
    unir(ejes.outputs[2], altura.inputs[0])
    rampa = nodo("ShaderNodeValToRGB")
    puntos = rampa.color_ramp.elements
    while len(puntos) < len(CIELO):
        puntos.new(0.5)
    for punto, (posicion, tono) in zip(puntos, CIELO):
        punto.position, punto.color = posicion, (*tono, 1.0)
    unir(altura.outputs[0], rampa.inputs[0])

    # Resplandor calido hacia el sol: da reflejos con direccion en la pintura.
    hacia = nodo("ShaderNodeVectorMath", operation='DOT_PRODUCT')
    unir(vista, hacia.inputs[0])
    hacia.inputs[1].default_value = direccion_sol()
    positivo = nodo("ShaderNodeMath", operation='MAXIMUM')
    unir(hacia.outputs["Value"], positivo.inputs[0])
    positivo.inputs[1].default_value = 0.0
    halo = nodo("ShaderNodeMath", operation='POWER')
    unir(positivo.outputs[0], halo.inputs[0])
    halo.inputs[1].default_value = 9.0

    # Nubes alargadas, solo por encima del horizonte.
    estirar = nodo("ShaderNodeMapping")
    unir(vista, estirar.inputs[0])
    estirar.inputs["Scale"].default_value = (1.3, 1.3, 6.5)
    ruido = nodo("ShaderNodeTexNoise")
    unir(estirar.outputs[0], ruido.inputs["Vector"])
    ruido.inputs["Scale"].default_value = 2.1
    ruido.inputs["Detail"].default_value = 6.0
    forma = nodo("ShaderNodeMapRange", interpolation_type='SMOOTHSTEP')
    unir(ruido.outputs[0], forma.inputs[0])
    for i, v in enumerate((0.48, 0.68, 0.0, 0.8), start=1):
        forma.inputs[i].default_value = v
    arriba = nodo("ShaderNodeMapRange", interpolation_type='SMOOTHSTEP')
    unir(ejes.outputs[2], arriba.inputs[0])
    for i, v in enumerate((0.02, 0.14, 0.0, 1.0), start=1):
        arriba.inputs[i].default_value = v
    cantidad = nodo("ShaderNodeMath", operation='MULTIPLY')
    unir(forma.outputs[0], cantidad.inputs[0])
    unir(arriba.outputs[0], cantidad.inputs[1])
    mezcla = nodo("ShaderNodeMix", data_type='RGBA')
    unir(cantidad.outputs[0], mezcla.inputs[0])
    unir(rampa.outputs[0], mezcla.inputs[6])
    mezcla.inputs[7].default_value = (*NUBES, 1.0)

    base = nodo("ShaderNodeBackground")
    unir(mezcla.outputs[2], base.inputs["Color"])
    base.inputs["Strength"].default_value = CIELO_FUERZA
    brillo = nodo("ShaderNodeBackground")
    brillo.inputs["Color"].default_value = (*RESPLANDOR[0], 1.0)
    fuerza = nodo("ShaderNodeMath", operation='MULTIPLY')
    unir(halo.outputs[0], fuerza.inputs[0])
    fuerza.inputs[1].default_value = RESPLANDOR[1]
    unir(fuerza.outputs[0], brillo.inputs["Strength"])
    suma = nodo("ShaderNodeAddShader")
    unir(base.outputs[0], suma.inputs[0])
    unir(brillo.outputs[0], suma.inputs[1])
    unir(suma.outputs[0], nodo("ShaderNodeOutputWorld").inputs["Surface"])
    return mundo


def crear_brillo(escena):
    """Resplandor en las luces, con el compositor de la escena."""
    nombre = "Brillo de luces"
    previo = bpy.data.node_groups.get(nombre)
    if previo is not None:
        bpy.data.node_groups.remove(previo)
    if not BRILLO_LUCES:
        return
    grupo = bpy.data.node_groups.new(nombre, "CompositorNodeTree")
    grupo.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    capas = grupo.nodes.new("CompositorNodeRLayers")
    capas.scene = escena
    brillo = grupo.nodes.new("CompositorNodeGlare")
    brillo.inputs["Type"].default_value = "Bloom"
    brillo.inputs["Threshold"].default_value = 2.5
    brillo.inputs["Strength"].default_value = BRILLO_LUCES
    brillo.inputs["Size"].default_value = 0.35
    grupo.links.new(capas.outputs["Image"], brillo.inputs["Image"])
    grupo.links.new(brillo.outputs["Image"], grupo.nodes.new("NodeGroupOutput").inputs[0])
    escena.compositing_node_group = grupo
    escena.render.use_compositing = True


def main():
    escena = bpy.data.scenes["Scene"]
    escena.world = crear_cielo()
    focos = [o for o in escena.objects if o.type == 'LIGHT' and o.name.startswith("Softbox")]
    for foco in focos:
        foco.hide_render = foco.hide_viewport = True
    sol = escena.objects["Sol"]
    sol.rotation_mode = 'XYZ'
    sol.rotation_euler = direccion_sol().to_track_quat('Z', 'Y').to_euler()
    sol.data.color, sol.data.energy, sol.data.angle = SOL_COLOR, SOL_FUERZA, SOL_TAMANO

    crear_brillo(escena)
    escena.view_settings.look = CONTRASTE
    escena.view_settings.exposure = EXPOSICION
    escena.eevee.taa_render_samples = MUESTRAS
    escena.eevee.motion_blur_steps = PASOS_DESENFOQUE
    escena.eevee.shadow_pool_size = '1024'
    escena.render.use_persistent_data = True
    print(f"[LUZ] sol y cielo aplicados; {len(focos)} focos de estudio apagados")


if __name__ == "__main__":
    main()
