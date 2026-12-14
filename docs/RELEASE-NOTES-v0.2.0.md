# Subtitle Studio v0.2.0 — versión preliminar

Subtitle Studio es un MVP para trabajar con vídeos y subtítulos locales en macOS con Apple Silicon. Esta versión reúne el editor y las funciones de transcripción, traducción y sincronización; se recomienda revisar los resultados antes de exportarlos.

## Funciones principales

- Apertura de vídeos desde su ubicación original sin duplicarlos; detección de subtítulos cercanos, carpetas de subtítulos y pistas de texto incrustadas.
- Reproducción con selección de audio, vista previa de subtítulos y edición con guardado automático, deshacer y exportación SRT/VTT.
- Transcripción local por tramos, con selección de idioma y vista progresiva. Por defecto utiliza `frozenlab/qwen3-asr:1.7b` en Ollama; también permite elegir otros modelos de audio compatibles y las variantes MLX de Qwen y Whisper.
- Comparación de dos modelos de transcripción en un mismo fragmento, con referencia opcional para revisar texto y coincidencia temporal. Traducción y mejora con Ollama o, opcionalmente, proveedores externos configurados.
- Ajuste global de tiempos mediante desplazamiento y conversión entre frecuencias conocidas, además de sincronización con puntos de referencia o audio. Se puede revisar el resultado antes de aplicarlo.
- Biblioteca, lotes y recetas; controles de progreso, pausa, cancelación y recuperación para operaciones compatibles.

## Instalación

Se necesitan macOS con Apple Silicon, Docker Desktop, Python 3.12, FFmpeg y Ollama. Consulta los pasos completos en el [README](../README.md). Para el modelo predeterminado de transcripción, ejecuta `ollama pull frozenlab/qwen3-asr:1.7b`; la traducción local requiere un modelo de texto instalado en Ollama. Se pueden configurar proveedores externos en `.env`; consulte el README.

La distribución npm existente es anterior a esta versión; esta preparación de GitHub no publica ni actualiza ningún paquete en npm.

## Limitaciones conocidas

- Los tiempos de ASR en Ollama son aproximados por fragmento y deben revisarse. MLX puede proporcionar tiempos más detallados, pero descarga sus pesos al usarlo si faltan.
- Un cambio de frecuencia de fotogramas no siempre implica una diferencia real de duración; las ediciones con cortes pueden requerir corrección por tramos.
- La sincronización con audio es una propuesta que debe verificarse antes de aplicarse. Con *Sintel* y un desplazamiento artificial de 4 s, una prueba redujo la mediana del error a 0,33 s; otras películas y cortes pueden producir resultados distintos.
- La comparación de modelos depende de la calidad y sincronización de la referencia. Las capacidades de audio anunciadas por Ollama no garantizan la calidad del reconocimiento.
- La clasificación de modelos de Ollama depende de sus metadatos y no garantiza que todos sean adecuados para subtitulado.
- Los AVI se reproducen mediante conversión temporal de fragmentos bajo demanda. Se comprobó un salto y reproducción con el AVI de *Sintel*; otros códecs deben validarse.
- Los proveedores externos son opcionales, envían audio o texto al servicio elegido y pueden tener costes. Su integración tiene pruebas simuladas, pero aún no se ha validado con credenciales reales. Las pruebas con *Sintel* son limitadas y no sustituyen la revisión de otros idiomas, duraciones y materiales.
