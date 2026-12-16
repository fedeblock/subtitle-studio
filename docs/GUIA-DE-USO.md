# Guía de uso

[← Volver al inicio](../README.md)

## Abrir el vídeo y elegir subtítulos

Pulsa **Abrir archivos o carpeta** y selecciona el vídeo en el diálogo nativo de macOS. El vídeo se lee desde su ubicación original y no se duplica. Puedes elegir un archivo junto al vídeo, uno dentro de `Subs` o `Subtitles`, una pista de texto incrustada, o transcribir una pista de audio. Las fuentes se agrupan por procedencia y se pueden previsualizar antes de usarlas.

Selecciona la pista en **Audio del vídeo** y usa el reproductor para escucharla. FFmpeg genera el audio localmente al vuelo. La vista previa del vídeo depende de los códecs compatibles con el navegador.

Al seleccionar una pista o archivo de subtítulos, su vista previa aparece debajo de una lista de fuentes desplazable. Si el vídeo está pausado al principio y no hay subtítulo en ese instante, la aplicación va a la primera línea para mostrarla sobre la imagen sin reproducir automáticamente. Si ya estabas viendo otro momento, conserva esa posición; al seleccionar cualquier línea de la tabla, el vídeo salta a su marca de entrada.

Para cambiar de pista después de abrir la primera, usa el selector junto a **sub original**, en la cabecera de la tabla. Cada pista conserva sus tiempos, textos, traducciones y estado de revisión. La primera vez se lee la pista seleccionada; al volver a ella se recuperan sus ediciones. El proyecto aparece una sola vez en la biblioteca y el vídeo no se copia. Las pistas disponibles reflejan la inspección realizada al abrir el vídeo: si el archivo o sus pistas han cambiado, vuelve a abrirlo para detectarlas de nuevo. La transcripción también aparece en el selector cuando es la fuente original del proyecto.

La aplicación inspecciona los metadatos de las pistas con FFprobe y extrae a memoria la pista de texto elegida con FFmpeg para mostrarla o importarla. No extrae todas las pistas ni crea archivos de subtítulos junto al vídeo. La lectura puede requerir recorrer el contenedor y su duración depende del archivo y del almacenamiento. Los subtítulos de imagen, como PGS, necesitan OCR y no se pueden previsualizar como texto en este flujo.

## Transcribir y controlar las tareas

La transcripción de archivos locales se procesa en tramos de hasta 30 segundos. Cada tramo terminado y su punto de reanudación se guardan juntos; durante ASR los segmentos ya disponibles se pueden revisar y editar. Si se interrumpe, **Reintentar pendientes** continúa desde el último tramo guardado. Al transcribir se puede elegir un idioma hablado, o dejar la detección automática para contenido multilingüe. Qwen3-ASR admite rumano, pero Qwen3-ForcedAligner no lo incluye en su lista oficial de idiomas, por lo que conviene revisar los tiempos; los cortes entre tramos también pueden requerir revisión.

Durante una tarea, el panel de progreso muestra el audio ya procesado y, si el reproductor conoce la duración, su porcentaje; la traducción muestra los segmentos guardados sobre el total y la mejora, el porcentaje confirmado y el tiempo desde el último resultado recibido. Los indicadores se actualizan mientras la página está abierta. Las operaciones en cola o sin datos suficientes muestran actividad sin un porcentaje estimado.

El panel permite **Pausar**, **Reanudar** y **Cancelar tarea**. La pausa y la cancelación se hacen efectivas después de guardar el tramo o lote en curso; mientras tanto se muestra que la solicitud está pendiente y una llamada al modelo puede tardar en terminar. Al reanudar, solo se procesan los tramos o segmentos pendientes. Cancelar conserva los resultados guardados y el vídeo; una mejora parcial conserva también su copia para **Revertir última mejora**. Las tareas en cola se detienen inmediatamente.

Si el modelo produce texto pero no puede alinearlo, se conserva como un segmento con la duración aproximada del tramo y se muestra un aviso con su posición. Revisa tanto el texto como los tiempos: en tramos sin voz el modelo también puede producir texto inventado.

Si Whisper devuelve marcas que exceden la duración del audio decodificado, se ajustan al tramo y se señala su posición para revisión. El punto de reanudación y los subtítulos se confirman juntos, de modo que un error posterior no vuelve a transcribir ni sobrescribe los tramos ya guardados.

Ante un error temporal de conexión o una respuesta temporal del servicio, el worker reintenta hasta tres veces la misma petición, esperando 2, 4 y 8 segundos entre intentos. Esto se aplica a la transcripción, la traducción y la mejora; los datos ya guardados se conservan. Los errores de configuración o solicitudes inválidas se muestran sin reintentos. Si se agotan, el proyecto queda en estado fallido y **Reintentar pendientes** permite continuarlo desde el último punto guardado.

En un proyecto terminado o fallido, **Volver a transcribir** abre un proyecto nuevo que apunta al mismo vídeo y permite elegir de nuevo la pista de audio, el idioma y el modelo. Conserva el idioma y propone el modelo de transcripción elegido en **Audio y modelos**; si no hay una preferencia guardada, utiliza el modelo propuesto para el nuevo proyecto. La transcripción, las ediciones y la traducción anteriores quedan en el proyecto original; el vídeo no se duplica. Las recetas ya guardadas conservan el modelo seleccionado al crearlas.

La transcripción procesa intervalos de hasta 30 segundos y comprueba el intervalo siguiente antes de dar por terminado el audio; un intervalo corto o sin voz no termina por sí solo el trabajo. Si un intento falla sin producir segmentos, **Elegir transcripción** permite escoger de nuevo el modelo, la pista y el idioma; **Reintentar pendientes** reinicia un punto de control vacío que hubiera quedado marcado como terminado.

## Editar junto al vídeo

Selecciona una fila para abrir su editor bajo el reproductor. La banda azul representa la duración del subtítulo y la línea blanca la posición del vídeo; pulsar la banda mueve el vídeo sin cambiar las marcas. Los botones **Fijar** usan la posición actual del vídeo para establecer la entrada o la salida. Permite editar original o transcripción, traducción, entrada y salida; los cambios se guardan al salir del campo y se pueden deshacer durante la sesión. Los botones mueven la reproducción, usan su posición como marca y pasan a la entrada anterior o siguiente. La búsqueda filtra ambos textos sin modificarlos.

«Añadir» crea una entrada después de la selección y «Eliminar» solicita confirmación. La última operación puede deshacerse mientras las entradas afectadas no hayan cambiado; esto evita sobrescribir ediciones posteriores. Para sincronizar manualmente, fija el punto A en una entrada y en su posición correcta del vídeo. Un punto propone un desplazamiento global; dos puntos proponen un ajuste lineal global. Revisa la propuesta antes de aplicarla. Los montajes con escenas añadidas o eliminadas necesitan ajustes por tramos; estos controles todavía no los calculan automáticamente. La navegación por fotogramas y la incorporación de subtítulos dentro del vídeo aún no están implementadas.

El espacio de edición ajusta el tamaño del vídeo para mantener visibles la entrada seleccionada y los controles en una ventana de escritorio. La lista de subtítulos se desplaza dentro de su panel. La configuración de traducción se abre en una ventana modal; la sincronización manual usa un menú junto al editor.

La acción opcional **Mejorar transcripción** permite elegir entre los modelos instalados en Ollama y pide al modelo corregir mayúsculas y puntuación del texto original sin cambiar los tiempos. El modelo elegido se usa en todos los lotes. Conserva una instantánea previa y ofrece **Revertir última mejora**; rechaza la reversión si sobrescribiría una edición posterior. Revisa las propuestas: un modelo puede cambiar palabras o sentido. Las traducciones existentes no se actualizan automáticamente. La operación puede usar un modelo local o uno externo elegido explícitamente.

## Traducir

Elige una pista existente y pulsa **Abrir y revisar**, o transcribe el audio. Elige el idioma de destino junto al encabezado **traducción** y, en la etapa **Traducir**, selecciona un modelo disponible; después pulsa **Traducir pendientes**. Se conservan las traducciones existentes y solo se procesan entradas con texto original aún no traducidas. Puedes revisar y editar los resultados o traducir una línea desde su menú. En **Audio y modelos**, junto al reproductor, puedes elegir los modelos predeterminados para transcribir y traducir. También puedes cambiarlos al iniciar cada operación; la elección se recuerda en este navegador. Las recetas de lotes tienen su propia configuración.

La flecha **→** entre los textos traduce ese segmento al idioma elegido en el encabezado de la columna. El botón **⋮**, o el botón derecho sobre la flecha, abre las opciones avanzadas, incluida la traducción inversa. El menú se cierra al hacer clic fuera o al desplazar la lista. Se puede usar durante la transcripción y en el editor; los cambios se guardan y se pueden deshacer durante la sesión. Si el campo de destino ya contiene texto, se pide confirmación antes de reemplazarlo. **Traducir pendientes** procesa en lote los segmentos sin traducción en el idioma elegido para el proyecto.

En ese mismo menú, **Comparar modelos** permite elegir dos modelos disponibles y comparar sus traducciones del mismo segmento, dirección e idioma. Se ejecutan uno después del otro y los tiempos incluyen la carga. Los resultados no modifican el proyecto hasta pulsar **Usar este resultado**; esa elección se puede deshacer. La comparación no descarga modelos de Ollama.

Para comparar un rango, abre **⋮** en una entrada y elige **Comparar traducción en este rango**. Se incluyen esa entrada, la anterior si existe y las siguientes, hasta ocho en total. Los dos modelos instalados traducen los mismos originales secuencialmente; el indicador muestra el tiempo transcurrido, que incluye la carga y la generación, sin estimar el tiempo restante. Revisa el original, las propuestas y la traducción actual, y selecciona las opciones que quieras aplicar. No se modifica nada hasta pulsar **Aplicar**.

El idioma elegido se guarda con el proyecto y determina la etiqueta de exportación. Si hay traducciones y el proyecto ya tiene un idioma registrado, la traducción automática de pendientes conserva ese idioma. Si son traducciones antiguas sin idioma registrado, indica su idioma antes de continuar. La columna admite un idioma de destino por proyecto; crear versiones independientes para varios idiomas sigue pendiente.

## Sincronizar subtítulos

En **Herramientas de subtítulos → Ajustar tiempos globalmente**, puedes introducir un desplazamiento en segundos: positivo para retrasar los subtítulos y negativo para adelantarlos. Opcionalmente indica los FPS para los que se preparó el subtítulo y los de la versión del vídeo; se aplica la relación `FPS de subtítulos / FPS de vídeo` y después el desplazamiento. Los valores habituales 23.976, 29.97 y 59.94 se calculan como tasas fraccionarias exactas. Cambiar FPS del contenedor no siempre cambia la duración: usa la conversión solo cuando las versiones realmente difieren en velocidad. Para cortes o escenas añadidas en mitad de la película puede ser necesario ajustar por tramos o usar puntos de referencia.

La propuesta aparece junto al vídeo y permite alternar entre los tiempos actuales y los propuestos, saltar a una entrada, descartar o aplicar. Los tiempos negativos o inválidos se rechazan sin modificar los subtítulos. Tras aplicar, **Deshacer sincronización** recupera los tiempos durante la sesión si nadie los ha cambiado; los archivos originales no se sobrescriben.

En un proyecto local con subtítulos ya incorporados, elige la pista en «Pista de audio» y pulsa «Sincronizar con audio». ffsubsync analiza localmente cuándo hay voz y propone tiempos nuevos; no necesita transcribir ni descargar un modelo de voz. Compara los tiempos y previsualiza la propuesta sobre el vídeo antes de aplicarla. «Descartar» conserva los tiempos actuales; después de aplicar, «Deshacer sincronización» permite revertirlos durante la sesión, siempre que los tiempos no hayan cambiado. Exporta el resultado por separado: el archivo original no se sobrescribe.

La sincronización es aproximada y puede fallar con música, silencios, doblajes o montajes distintos. Si el resultado pierde o cambia segmentos, la aplicación lo rechaza. No estima todavía una confianza por segmento ni ofrece pausa o cancelación durante el análisis; muestra actividad indeterminada. La ejecución no modifica el vídeo, aunque utiliza archivos temporales de subtítulos que elimina al terminar. Requiere ffsubsync en el entorno nativo, instalado por `scripts/setup.sh`.

## Guardar subtítulos

Abre **Exportar** y marca **Original o transcripción**, **Traducción** o ambas. Revisa los idiomas: si no se conoce el original, puedes elegirlo o conservar la etiqueta `.original`; si no se conoce el de la traducción, debes indicarlo. La aplicación muestra la carpeta del vídeo y los nombres previstos, por ejemplo `película.en.srt` y `película.es.srt`. Las entradas pendientes se indican y se omiten de la traducción exportada. En **Más opciones** también puedes guardar o descargar una versión bilingüe.

**Guardar seleccionados junto al vídeo** informa por separado el nombre y la ruta reales de cada archivo. No sobrescribe nombres existentes: añade un número si hace falta. Si solo se guarda una pista, la otra queda seleccionada para reintentarla y se conserva la confirmación de la primera. Si los subtítulos cambiaron en otra pestaña, vuelve a abrir **Exportar** antes de guardar. Los proyectos sin ruta original conservada ofrecen las descargas individuales del navegador.
