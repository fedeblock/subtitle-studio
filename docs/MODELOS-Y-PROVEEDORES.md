# Modelos y proveedores

[← Volver al inicio](../README.md)

## Transcripción local

Al elegir transcribir se puede seleccionar **Qwen3-ASR 1.7B** o **Whisper large-v3**. Los modelos se descargan a la caché local de Hugging Face cuando se necesitan; Whisper ocupa aproximadamente 3,1 GB. En **Audio y modelos**, junto al reproductor, se pueden consultar el espacio y las rutas de los archivos detectados en el Mac, descargarlos o verificarlos y borrar el modelo elegido. Por defecto, la caché está en `~/.cache/huggingface/hub`; las variables de configuración de Hugging Face pueden cambiarla. La caché puede compartirse con otras aplicaciones: borrar un modelo también lo elimina para ellas, tras una confirmación. No se borran vídeos ni subtítulos. Por defecto, los LLM de traducción y mejora se gestionan mediante Ollama; también se pueden configurar proveedores externos en el gateway nativo.

Las nuevas transcripciones y recetas de lotes usan por defecto `frozenlab/qwen3-asr:1.7b` de Ollama. Instálalo previamente con `ollama pull frozenlab/qwen3-asr:1.7b`; si no está disponible, el selector lo indica y permite elegir otro modelo, sin sustituirlo automáticamente por MLX. **Buscar modelos en Ollama** actualiza la lista. Se muestran modelos instalados que anuncian entrada de audio y generación de texto; esas capacidades no garantizan que estén especializados en transcribir ni que funcionen bien en todos los idiomas. La opción solo admite un servidor Ollama en loopback y excluye modelos remotos. El audio se procesa localmente por tramos, con la pista y el idioma seleccionados; no se copia el vídeo. La API de Ollama ofrece tiempos por fragmento, no alineación por palabra: las entradas pueden abarcar hasta 30 segundos y quedan marcadas para revisión. Qwen y Whisper con MLX siguen disponibles para obtener tiempos más detallados y descargan sus pesos si se eligen y faltan. La aplicación no descarga ni elimina modelos de Ollama automáticamente.

Para **gaélico irlandés**, selecciona ese idioma y un modelo que lo admita, como ElevenLabs Scribe v3 o v2. La aplicación envía el código `ga`. Qwen3-ASR y Whisper estándar no enumeran el irlandés entre sus idiomas admitidos, por lo que la aplicación impide esa combinación explícita. ElevenLabs incluye el irlandés en Scribe, pero señala una precisión moderada en sus mediciones de Scribe v2; una película antigua puede ser más difícil y requiere revisión. Usar Scribe envía audio al proveedor y puede generar costes: prueba primero un fragmento y revisa las condiciones. Consulta las listas de [ElevenLabs](https://elevenlabs.io/docs/overview/capabilities/speech-to-text/) y [Qwen3-ASR](https://huggingface.co/Qwen/Qwen3-ASR-1.7B).

Si Ollama no puede inspeccionar un modelo concreto, se omite de la lista y se registra una advertencia en el log del gateway; los demás modelos válidos siguen disponibles. Si falla la consulta general, fallan todas las inspecciones o no se puede comprobar el modelo seleccionado para una tarea, el gateway devuelve un error temporal en vez de tratarlo como un modelo inexistente. Consulta `~/Library/Logs/subtitle-studio-gateway.err.log` para identificar los modelos omitidos.

La API de transcripción de Ollama no expone un ajuste de permanencia por petición; su propio ajuste `OLLAMA_KEEP_ALIVE` determina cuánto permanece el modelo en memoria. El límite de inactividad de diez minutos de Subtitle Studio sigue aplicándose a los modelos MLX.

## Elegir modelos para nuevas tareas

Abre un proyecto y pulsa **Audio y modelos** junto al reproductor. En **Modelos para tareas individuales**, elige el modelo de transcripción y el de traducción; las listas identifican Ollama, MLX y proveedores externos. **Actualizar modelos** consulta los modelos disponibles. Instala los de Ollama con `ollama pull` antes de seleccionarlos; la aplicación no los descarga. Los modelos externos añadidos desde el buscador de proveedores también aparecen aquí.

La selección se guarda en el navegador y se refleja en los formularios de nuevas operaciones, donde también puedes cambiarla. Si un modelo deja de estar disponible, se señala y debes elegir otro; no se sustituye automáticamente. Elegir un proveedor externo no envía contenido: se solicita confirmación al iniciar la operación. Las tareas en curso no cambian y los lotes se configuran mediante sus propias recetas. Los modelos elegidos para comparar son independientes de estos predeterminados.

## Comparar modelos de voz

En **Audio y modelos → Comparar transcripción y gestionar archivos MLX**, el comparador permite elegir dos modelos MLX u Ollama y ejecutar ambos sobre la misma pista y los 30 segundos siguientes a la posición del vídeo. Se muestran sus textos, tiempos y duración de ejecución sin modificar el proyecto. Si activas **Usar los subtítulos originales actuales como referencia**, se calcula la tasa de errores de palabras (WER: menor es mejor, puede superar el 100 %) y la coincidencia temporal entre intervalos de subtítulos (F1: mayor es mejor). La referencia debe estar revisada, en el idioma del audio y sincronizada; las entradas que crucen el límite del fragmento pueden alterar la tasa de palabras. La coincidencia temporal no es una medición de precisión por palabra. Cuando el modelo devuelve tiempos aproximados, no se presenta esa puntuación temporal. Las variantes MLX ausentes pueden descargarse al compararlas; los modelos de Ollama deben estar instalados antes.

Para comparar, sitúa el vídeo en un fragmento representativo, selecciona la pista de audio y, si lo deseas, el idioma; **Comparar 30 segundos** muestra las dos transcripciones y sus tiempos sin modificar el proyecto. La primera ejecución puede incluir la descarga y carga de los modelos, por lo que esos tiempos no son una medida aislada de velocidad. Compara también varios fragmentos y revisa manualmente el texto y los tiempos antes de elegir.

## Modelos bajo demanda y memoria

- Arrancar la web o el gateway no descarga ni carga pesos.
- Si se elige Qwen con MLX, la primera transcripción crea `Session` y `ForcedAligner` de `mlx-qwen3-asr==0.4.4`; descarga los pesos ausentes a la caché local de Hugging Face. La agrupación de palabras en subtítulos usa el formateador de esa versión.
- Carga, inferencia y liberación MLX ocurren en **un único hilo**. La sesión y el alineador se reutilizan. Tras **600 segundos desde el fin del último uso**, el barrido (cada segundo) elimina sus referencias, ejecuta GC y vacía la caché Metal. No interrumpe una inferencia en marcha. Los pesos siguen en disco.
- Ollama recibe `keep_alive: "10m"` en cada generación y gestiona su descarga de memoria. Debe tener el modelo descargado previamente; no se sustituye por un servicio Docker.
- El despliegue previsto tiene un worker RQ; el gateway serializa ASR. En modo launchd el gateway se activa al recibir una conexión y se apaga tras 10 minutos sin actividad; el puerto queda reservado por macOS. No activar múltiples procesos Uvicorn: duplicarían los modelos.

Referencias: [API de sesión MLX](https://github.com/moona3k/mlx-qwen3-asr/blob/v0.4.4/mlx_qwen3_asr/session.py), [agrupación SRT](https://github.com/moona3k/mlx-qwen3-asr/blob/v0.4.4/mlx_qwen3_asr/writers.py), [Ollama keep_alive](https://docs.ollama.com/api/generate).

## Proveedores externos opcionales

Ollama sigue siendo la opción predeterminada. Se pueden usar **OpenAI** y **OpenRouter** para traducción y mejora, y **OpenAI**, **OpenRouter** y **ElevenLabs** para transcripción. ElevenLabs se usa aquí para voz, no como modelo de traducción de texto.

Edita el `.env` ya existente en la raíz y añade solo las claves que necesites, sin comillas si no son necesarias:

```dotenv
OPENAI_API_KEY=tu_clave
OPENROUTER_API_KEY=tu_clave
ELEVENLABS_API_KEY=tu_clave
```

No compartas ni subas ese archivo: está excluido por `.gitignore`. Las claves se leen únicamente en el gateway nativo y no se devuelven al navegador ni se incorporan a las imágenes Docker. Tras cambiarlo, espera a que no haya tareas ni reproducción activas y reinicia el gateway nativo; con la instalación de launchd puedes ejecutar `launchctl kill SIGTERM gui/$(id -u)/com.subtitle-studio.gateway`. El socket lo volverá a iniciar bajo demanda. Si el gateway ya está detenido por inactividad, la próxima petición cargará el archivo.

Los selectores muestran los modelos correspondientes solo cuando hay una clave configurada. En la ventana de traducción o en el selector de transcripción, abre **Buscar modelos de proveedores**, elige el proveedor y pulsa **Buscar**. Puedes filtrar los resultados y añadir uno al selector. La búsqueda consulta únicamente metadatos: no envía audio ni subtítulos ni inicia una inferencia. Las claves permanecen en el gateway; los identificadores añadidos se guardan en `external-models.json`, dentro del directorio de datos de la aplicación, y sobreviven al reinicio. No se descargan modelos externos al Mac.

OpenRouter ofrece catálogos diferenciados de texto y [transcripción](https://openrouter.ai/blog/tutorials/transcription-on-openrouter/). OpenAI aporta información básica de modelos y el filtrado por función es orientativo. Como el catálogo de ElevenLabs puede omitir Scribe, se añaden los modelos para audio grabado que figuran en su [documentación](https://elevenlabs.io/docs/overview/models/), identificados como tales. La búsqueda no garantiza el acceso de la cuenta, la compatibilidad con JSON o con las opciones de transcripción de la aplicación, ni el precio. Comprueba esos datos en el proveedor antes de usar un modelo.

También puedes seguir configurando listas separadas por comas en `OPENAI_TEXT_MODELS`, `OPENROUTER_TEXT_MODELS`, `OPENAI_ASR_MODELS`, `OPENROUTER_ASR_MODELS` o `ELEVENLABS_ASR_MODELS`; consulta `.env.example`. Si no se indican, se proponen `gpt-4o-mini` para texto en OpenAI y OpenRouter, `gpt-transcribe` para voz en OpenAI, `openai/whisper-large-v3` para voz en OpenRouter y `scribe_v3` en ElevenLabs. El modelo de texto debe admitir chat y JSON. Las recetas de lotes siguen usando modelos locales.

En proyectos sin traducciones previas, el idioma de destino empieza en español o en el último idioma elegido en ese navegador. Se recuerda también el último modelo de traducción elegido; en su ausencia se prefiere uno local disponible. Si el modelo recordado no está disponible, hay que elegir otro. Si ya hay traducciones de idioma desconocido, selecciona y confirma su idioma antes de continuar. El idioma fijado por un proyecto con traducciones prevalece sobre la preferencia del navegador.

**Privacidad y coste:** al elegir un servicio externo y confirmar, se envían los fragmentos de audio necesarios para transcribir o los textos necesarios para traducir, mejorar o comparar. No se envía el archivo de vídeo completo. La operación puede tener coste y se rige por las condiciones del proveedor y su cuenta; OpenRouter puede encaminar la petición a terceros. Revisa las condiciones y precios antes de confirmar. Los reintentos tras un fallo de red podrían producir cargos adicionales si el proveedor procesó la petición.

Si un proveedor rechaza una petición por credenciales o permisos (HTTP 401 o 403), el gateway conserva ese estado y muestra un mensaje sin repetir automáticamente la operación. Revisa la clave y los permisos necesarios para la función elegida; tras editar `.env`, deja que el gateway se reinicie antes de volver a intentarlo. Los errores temporales y límites de frecuencia pueden reintentarse. Si un modelo devuelve una respuesta vacía, rechazada, incompleta o con un formato no válido, se informa el motivo disponible sin registrar el texto ni las claves. Cuando el formato sigue siendo inválido después de intentar el lote por separado, la operación se detiene sin repetir automáticamente todo el proceso; los segmentos ya traducidos permanecen guardados. Para OpenRouter se activa la reparación de respuestas JSON; Gemini 2.5 Flash Lite recibe además un esquema estricto con una clave por segmento. La aplicación comprueba de todos modos que el resultado contenga las claves y textos esperados.

El contexto anterior se proporciona solo como referencia, no como texto que deba traducirse. Si se indicó el idioma de la transcripción y es distinto del de destino, la aplicación también detecta lotes extensos que el modelo devuelve casi literalmente; los vuelve a pedir por separado y detiene el trabajo si el resultado sigue siendo sospechoso. Estos reintentos pueden generar cargos con proveedores externos. La comprobación no detecta todas las traducciones incorrectas ni se aplica cuando se desconoce el idioma original; conviene revisar el sentido y la correspondencia con cada entrada.

ElevenLabs puede devolver tiempos por palabra. OpenAI `gpt-transcribe` y la configuración predeterminada de OpenRouter pueden devolver solo texto: en ese caso se estiman los tiempos y se marcan para revisión, por lo que no se debe interpretar la sincronización como una alineación precisa. Los resultados dependen del modelo y necesitan revisión. No se han ejecutado llamadas de pago durante las pruebas automáticas.

La transcripción procesa intervalos de hasta 30 segundos y comprueba el intervalo siguiente antes de dar por terminado el audio; un intervalo corto o sin voz no termina por sí solo el trabajo. Si un intento falla sin producir segmentos, **Elegir transcripción** permite escoger de nuevo el modelo, la pista y el idioma; **Reintentar pendientes** reinicia un punto de control vacío que hubiera quedado marcado como terminado.

Referencias: [OpenAI: transcripción](https://developers.openai.com/api/docs/guides/speech-to-text), [OpenRouter: transcripción](https://openrouter.ai/blog/tutorials/transcription-on-openrouter/), [ElevenLabs: transcripción](https://elevenlabs.io/docs/api-reference/speech-to-text/convert).
