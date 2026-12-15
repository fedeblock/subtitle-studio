# Subtitle Studio v0.2.0 — versión preliminar

Subtitle Studio es un editor de subtítulos para macOS con Apple Silicon. Abre los vídeos desde su ubicación original, permite transcribir y traducir, y ayuda a revisar y sincronizar las entradas antes de guardarlas. Esta versión es un MVP preliminar: revisa los resultados antes de distribuirlos.

## What's new · Novedades

- **Exportación más clara:** elige el original, la traducción o ambos; revisa sus idiomas, nombres y carpeta antes de guardar. La aplicación confirma la ruta real de cada archivo, no sobrescribe archivos existentes y conserva la opción bilingüe. Advierte si faltan traducciones o hay entradas pendientes de revisión.
- **Traducción:** el idioma y el modelo se seleccionan juntos; se recuerdan las preferencias del navegador. Se reforzaron el formato de respuesta y la recuperación de lotes que el modelo devuelve casi literalmente en el idioma de origen. Los lotes ya guardados se conservan al reintentar.
- **Proveedores opcionales:** descubre y selecciona modelos de OpenAI y OpenRouter para texto y voz, y modelos Scribe de ElevenLabs para voz. Las claves permanecen en el gateway nativo; la consulta del catálogo no envía el contenido del proyecto. Los proveedores externos pueden tener costes y enviar audio o texto por Internet.
- **Transcripción:** el proceso continúa cuando una lectura de 30 segundos contiene ligeramente menos muestras; si un intento falla sin segmentos, se puede reintentar o volver a elegir el modelo y el idioma. Los segmentos completados siguen visibles durante el procesamiento.
- **Trabajo con medios locales:** abre vídeos sin duplicarlos, selecciona la pista de audio y usa subtítulos cercanos, en carpetas de subtítulos o incrustados. Los AVI utilizan una vista previa convertida por fragmentos bajo demanda.
- **Edición y sincronización:** corrige texto y tiempos, compara modelos, usa desplazamiento global o conversión de FPS y revisa propuestas de sincronización con audio. La biblioteca, los lotes y los controles de progreso, pausa y cancelación mantienen el trabajo guardado.

## Instalación

Se necesitan macOS con Apple Silicon, Docker Desktop, Python 3.12, FFmpeg y, para modelos locales de Ollama, Ollama. Consulta la instalación y configuración en el [README](https://github.com/fedeblock/subtitle-studio/blob/main/README.md). La transcripción local predeterminada usa `frozenlab/qwen3-asr:1.7b`; también se pueden elegir otros modelos compatibles de Ollama o las variantes MLX disponibles. La publicación de GitHub no actualiza el paquete de npm.

## Validación y límites

- Hay pruebas automatizadas del backend, la interfaz, el gateway y los adaptadores. Se probaron con material autorizado la transcripción de ElevenLabs, la traducción mediante OpenRouter y la consulta de catálogos externos; esto no garantiza la calidad ni la compatibilidad de todos los modelos.
- El reconocimiento de voz, los tiempos estimados y las traducciones requieren revisión. Los filtros detectan algunos fallos, pero no garantizan la fidelidad del texto ni detectan todos los segmentos mal alineados.
- La sincronización con audio es una propuesta para revisar. Un cambio de FPS solo es apropiado si las versiones realmente difieren en duración; los cortes pueden requerir corrección por tramos.
- La disponibilidad, las capacidades y el precio de los modelos externos dependen del proveedor y de la cuenta. ElevenLabs puede omitir Scribe en su catálogo, por lo que la aplicación muestra modelos para audio grabado identificados como procedentes de su documentación.
- El gateway se ejecuta en macOS bajo demanda; Docker ejecuta la interfaz, la API, el worker, PostgreSQL y Redis. Conserva `.env`, los volúmenes y el directorio de datos al actualizar.
