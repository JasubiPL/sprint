# Guía para agentes (Claude Code, Codex y otros)

**Sprint** es un juego de carreras en 3D con vehículos que se transforman en auto, lancha y avión según el tramo de la pista. Meta visual: realismo de simulador moderno, con pistas imposibles. Fase actual: modelos y renders en Blender. Motor de juego: **Unity**, con la [app para Android](tools/unity/README.md) como primera versión.

## Al empezar

1. Lee [`knowledge/progress.md`](knowledge/progress.md), [`knowledge/decisions.md`](knowledge/decisions.md) y la guía de tu tarea en [`knowledge/`](knowledge/README.md).
2. Reserva tu tarea en `progress.md` (agente, rama y archivos) y haz commit de la reserva.

## Al terminar o pausar

1. Actualiza `progress.md` y libera tus archivos.
2. Anota en [`knowledge/learnings.md`](knowledge/learnings.md) lo que funcionó y lo que no. Si cambia la forma de trabajar, corrige la guía.
3. Haz commit en tu rama y dile al usuario qué quedó listo.

## Reglas

1. **Idioma:** responde y documenta en español. Carpetas, archivos y código, en inglés.
2. **Todo es reproducible.** Los modelos salen de scripts por vehículo en `assets/vehicles/<marca>/<modelo-año>/blender/` y herramientas en `tools/`, que Blender ejecuta sin interfaz. Nada se edita a mano sin registro.
3. **Lo pesado va fuera del repo**, en la carpeta de la variable `SPRINT_HEAVY` (`.blend`, `.glb`, texturas, exportaciones y renders sueltos). Al repo suben scripts, notas y renders de revisión ligeros (WebP o JPG).
4. **Autos reales.** Para un modelo solicitado reproduce el exterior del año y versión indicados con geometría propia. Sigue [el catálogo](assets/vehicles/README.md) y [el método del Mustang](knowledge/vehicles.md). Cita las referencias y distingue medidas oficiales de estimaciones. Revisa los permisos antes de distribuir recursos de terceros o integrar marcas en el juego.
5. **Un cuadro fijo primero.** No se anima ni se hacen variantes hasta que el usuario apruebe una fija que pase por foto.
6. **Ninguna pieza se aprueba sin pasar las puertas obligatorias** de la skill `realism-iteration`. Nunca entregues el primer intento.
7. **Alcance.** Empieza por el exterior con cristales polarizados. Interior, animación y exportación son fases separadas. Diseña las tres formas juntas solo cuando la tarea incluya transformación.
8. **Ramas.** Crea una rama nueva desde `main` para cada tarea y bórrala al unirla, salvo instrucción expresa. Respeta las reservas y comprueba el último commit antes de publicar.
9. **Decisiones del usuario:** no cambies `decisions.md` sin preguntarle.
10. **Licencias:** solo recursos propios, CC0 o CC-BY compatibles. Anota fuente y autor en `learnings.md`.
11. **El repo es público.** Nunca subas contraseñas, llaves, contratos, datos personales ni fotos sin licencia libre.
12. **Tiempo honesto:** mide un cuadro antes de prometer un video y di el total estimado.

## Skills

| Skill | Para qué |
| --- | --- |
| `vehicle-modeling` | Modelar exteriores realistas y, cuando se pida, transformaciones |
| `track-modeling` | Crear tramos de tierra, agua y aire, portales y ambiente |
| `realism-iteration` | Ciclo de render, crítica y corrección. **Obligatoria** en todo lo visual |
| `knowledge-update` | Reservar tareas y mantener `knowledge/` |

Viven en `.agents/skills/`. `.claude/skills/` solo tiene accesos que apuntan ahí: edita siempre la versión de `.agents/skills/`.
