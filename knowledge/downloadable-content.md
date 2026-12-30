# Contenido descargable en la app

**Estado: publicado en la versión 1.2.0. Todavía no hay ninguna temporada.** Pedido por el usuario el 2026-12-29. Cómo se usa y se publica está en [Temporadas](../tools/unity/README.md#temporadas); aquí queda el porqué.

## Decisiones técnicas

- **Sin Addressables ni AssetBundles.** Sirven para prefabs y materiales de Unity, y Sprint no los usa: autos y pistas son `.bytes` propios y los datos son JSON. Así no hay que rehacer los paquetes al cambiar de versión de Unity.
- **Los archivos se guardan por su `sha256`.** Una temporada baja solo lo que cambió, nunca toca la que está en uso y se activa cambiando un solo archivo.
- **La misma carpeta `Resources` alimenta al APK y a las temporadas.** La herramienta publica lo que difiere del último APK, y el siguiente ya lo trae incluido.
- **El color es el nombre de la pintura.** Las salas ya mandan un color: el vinilo llega a los amigos sin cambiar la base, y quien no lo tenga ve el color liso.
- **Vinilos sin UV.** Se proyectan por posición y normal. En el taller se dibujan con la cámara de `tools/blender/garage.py` y tiñen la mezcla de las fotos negra y blanca.

## Falta

1. Decidir la primera temporada.
2. Probar en un celular real una descarga con datos móviles y otra cortada a la mitad.
3. Escenario para pistas nuevas de tierra: el generador de la web solo sabe hacerlo en pistas con vuelo.

## Salas

Una app 1.1.0 en la misma sala abre otra pista si no conoce la elegida. La 1.2.0 sale de la sala y avisa. Conviene publicar pistas nuevas cuando la mayoría ya haya actualizado.

## Reglas

- La dirección de `season.json` queda fija en el APK: debe ser una que no cambie.
- Los archivos publicados son públicos. No llevan llaves ni datos personales.
- La versión nueva se firma con la misma llave de siempre, o Android no la instala encima.
