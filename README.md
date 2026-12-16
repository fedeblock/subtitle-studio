# Subtitle Studio

[![npm](https://img.shields.io/npm/v/subtitle-studio?logo=npm&label=npm)](https://www.npmjs.com/package/subtitle-studio) [![Licencia MIT](https://img.shields.io/badge/licencia-MIT-blue)](LICENSE) ![Estado: MVP](https://img.shields.io/badge/estado-MVP-orange)

Subtitle Studio te ayuda a **transcribir, traducir, editar y sincronizar subtítulos** mientras ves el vídeo. Trabaja con archivos locales en macOS con Apple Silicon y exporta SRT o VTT.

Abre el vídeo desde su ubicación original sin duplicarlo. Puedes utilizar subtítulos cercanos, pistas de texto incrustadas o generar una transcripción a partir de la pista de audio que elijas. Después puedes revisar el texto y sus tiempos, traducirlo y guardar el original y la traducción por separado.

## Empezar

Necesitas **macOS con Apple Silicon**, Docker Desktop, Python 3.12 y FFmpeg. Para los modelos locales se usa Ollama; los proveedores externos son opcionales. Consulta los [requisitos y pasos completos](docs/INSTALACION.md).

Con Node.js 18.17 o posterior, crea una copia nueva:

```bash
npx subtitle-studio init mi-subtitle-studio
cd mi-subtitle-studio
bash scripts/setup.sh
```

Si vas a usar Ollama, ábrelo y descarga los modelos que necesites. Después instala el gateway nativo y arranca los servicios:

```bash
ollama pull frozenlab/qwen3-asr:1.7b
ollama pull qwen3:14b-q8_0
python3 scripts/install-mac-service.py
docker compose up -d --build --wait
```

Abre [localhost:3000](http://localhost:3000), selecciona un vídeo y elige una fuente de subtítulos. En **Audio y modelos** puedes seleccionar los modelos para transcribir y traducir. La [guía de uso](docs/GUIA-DE-USO.md) explica cómo transcribir, revisar, traducir, sincronizar y exportar.

## Cómo funciona

- **Tu vídeo permanece en su carpeta.** Los proyectos y los cambios se guardan en la aplicación; al exportar puedes guardar el original y la traducción junto al vídeo sin sobrescribir archivos existentes.
- **Procesamiento local por defecto.** Docker ejecuta la interfaz, la API, el worker y las bases de datos. Ollama y los modelos MLX se ejecutan en macOS; el gateway se activa bajo demanda.
- **Proveedores externos opcionales.** Si eliges OpenAI, OpenRouter o ElevenLabs y confirmas la operación, se envía al proveedor el texto o audio necesario. Puede tener coste. La [guía de modelos y proveedores](docs/MODELOS-Y-PROVEEDORES.md) explica cómo configurarlos.
- **Revisión necesaria.** Las transcripciones, los tiempos, las traducciones y la sincronización automática pueden contener errores. Revísalos antes de distribuir el resultado.

## Documentación

| Guía | Contenido |
| --- | --- |
| [Instalación y configuración](docs/INSTALACION.md) | Requisitos, arranque, parada y variables de entorno. |
| [Guía de uso](docs/GUIA-DE-USO.md) | Fuentes, edición, transcripción, traducción, sincronización y exportación. |
| [Modelos y proveedores](docs/MODELOS-Y-PROVEEDORES.md) | Ollama, MLX, comparación, memoria y servicios externos. |
| [Datos, diagnóstico y desarrollo](docs/DATOS-Y-DESARROLLO.md) | Persistencia, límites, pruebas y contribución. |
| [Validación del MVP](docs/MVP-VALIDATION.md) | Pruebas realizadas y limitaciones conocidas. |
| [Novedades de v0.2.1](docs/RELEASE-NOTES-v0.2.1.md) | Cambios de esta versión preliminar. |

## Licencia

El código se distribuye bajo la [licencia MIT](LICENSE). Los modelos y archivos de terceros tienen sus propias licencias. Para las demostraciones se propone *Sintel*, de Blender Foundation; consulta [licencia y demostraciones](docs/LICENCIA-Y-DEMOS.md).
