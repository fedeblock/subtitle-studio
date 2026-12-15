> **Revisión del 22 de noviembre de 2026:** Las secciones siguientes conservan apuntes históricos; sus recuentos de pruebas, flujos y pendientes pueden haber cambiado. Para la preparación de GitHub consulta el [plan de publicación](superpowers/plans/2026-11-22-publicacion-github.md) y el [README](../README.md). El historial remoto existente se debe preservar.

> **Actualización para v0.2.0:** la exportación permite seleccionar original y traducción, revisar idiomas, nombres y destino, y confirmar el resultado de cada archivo sin sobrescribir. También conserva la opción bilingüe y rechaza una instantánea de edición obsoleta. La selección de idioma está disponible en la ventana de traducción; las preferencias del navegador conservan el idioma y el modelo elegidos. La búsqueda de modelos externos consulta OpenAI, OpenRouter y la documentación de Scribe, sin enviar contenidos para inferencia. Las claves permanecen en `.env` y los identificadores añadidos se guardan en el directorio de datos.
>
> Se corrigieron la salida JSON y lotes que repetían el idioma original, así como la detección prematura del final de audio. Se probaron transcripción y traducción externas con material autorizado, además de consultas reales de catálogos; los resultados de ASR y traducción siguen necesitando revisión humana. Los apuntes de las secciones históricas sobre falta de pruebas externas o publicación pendiente describen su fecha y no el estado actual. Las novedades y límites están en [las notas de v0.2.0](RELEASE-NOTES-v0.2.0.md).

> Actualización del 14 de diciembre de 2026: se han incorporado proveedores externos optativos en el gateway. `.env` admite claves OpenAI, OpenRouter y ElevenLabs; solo se exponen nombres de modelos configurados, nunca las claves. OpenAI/OpenRouter ofrecen texto y ASR; ElevenLabs, ASR. Los modelos externos requieren selección y confirmación de envío y pueden generar costes. Las listas son configurables, no comprueban acceso de cuenta. El ASR sin tiempos se marca como estimado. Las pruebas usan respuestas simuladas; falta validar con credenciales y una muestra autorizada.
>
> Pruebas: 193 de Python y 125 de frontend aprobadas; smoke Docker completo con datos sintéticos aprobado, incluidos cola, persistencia, recuperación y lote. La instancia aislada abrió el AVI de Sintel en su ruta original, mostró el subtítulo en 05:38.750 y reprodujo el vídeo en ese punto. En una prueba anterior de sincronización con Sintel y desplazamiento artificial de 4 s, la mediana del error bajó a 0,33 s; es una muestra, no una garantía. Ollama sin alineación fina produce tiempos estimados. Se corrigió el catálogo de modelos de texto para excluir categorías evidentes de ASR/embeddings, aunque la clasificación depende de los metadatos de Ollama.
>
> La instancia principal se reconstruyó tras esperar a que terminara una cancelación; PostgreSQL, Redis y los archivos se conservaron. Se verificaron salud y catálogos; no había claves externas configuradas. No se han publicado estos cambios ni el release. Las copias de documentación del diseño que ya estaban sin seguimiento se conservaron.


# Subtitle Studio — traspaso de desarrollo

## Situación: 11 de diciembre de 2026

- Validación real de v0.2.0: con un minuto temporal de *Sintel* y 12 subtítulos ingleses de referencia, funcionaron la importación y vista previa, ajuste global 24→25 FPS con desplazamiento, aplicación y deshacer, protección de tiempos negativos, exportación, transcripción y traducción completas, comparación ASR y propuestas de mejora. La pausa y la cancelación conservaron el primer tramo de una tarea de prueba; otra tarea pausada se reanudó y completó el segundo tramo. La transcripción de Ollama produjo dos segmentos de 30 s: reconocibles, pero demasiado largos para subtítulos finales. La comparación directa frente a la referencia produjo WER de 2,6 % y 7,7 % en el primer tramo para Qwen 1.7B y 0.6B, respectivamente, y 0 % para ambos en el segundo; son dos muestras breves, no una evaluación general. Una comparación desde la interfaz también presentó resultados y avisó de la precisión temporal limitada. La traducción sin contexto usó masculino para una protagonista femenina: exige revisión.
- Hallazgos pendientes: el selector no admite AVI; las listas de traducción y mejora incluyen modelos de embeddings y ASR; y `ffsubsync` empeoró la sincronización de *Sintel*. En el minuto de prueba retrasó casi 10 s un SRT ya alineado. En la película completa, tras añadir 4 s a la referencia, el error mediano pasó de 4 s a 72,875 s con los ajustes actuales. La propuesta se descartó; no se modificaron los originales. Investigar antes de publicar o presentar la sincronización automática como fiable.
- Las nuevas transcripciones y recetas de lotes seleccionan `frozenlab/qwen3-asr:1.7b` de Ollama. El comparador propone las variantes 1.7B y 0.6B de Ollama. Si una variante no está disponible, se informa y se requiere instalarla o seleccionar otro modelo; no se cambia a MLX automáticamente. Una nueva transcripción conserva el idioma y el modelo anterior si ya era de Ollama; las tareas existentes y las recetas guardadas conservan su configuración. Elegir MLX explícitamente puede descargar sus pesos ausentes.
- En la máquina se eliminaron, a petición del usuario, los pesos de Qwen3-ASR, su alineador y Whisper de la caché compartida de Hugging Face. Los dos repositorios FLUX restantes pertenecen a Comfy, según confirmó el usuario, y se conservaron junto con los modelos de Ollama. Los pesos compartidos de Ollama pueden hacer que el espacio realmente liberado difiera de los tamaños mostrados por `ollama list`.
- Pruebas del cambio de valores predeterminados: 176 pruebas de Python y 121 de frontend aprobadas; Python notificó una advertencia de depreciación de AnyIO/Starlette. Se reconstruyeron la API y el frontend sin tareas activas; en la aplicación se comprobó la selección de la variante 1.7B y la detección de ambas variantes. No se realizó una nueva inferencia real.
- El descubrimiento ASR de Ollama aísla los fallos al inspeccionar cada modelo y registra una advertencia con su nombre y el tipo de error. Una respuesta HTTP fallida, un timeout o unos metadatos inválidos de un modelo ajeno no ocultan los demás. Si falla la lista general, fallan todas las inspecciones o falla la del modelo requerido por una transcripción o comparación, se devuelve un error temporal; no se confunde con que el modelo no esté instalado. No se relajan las comprobaciones de servidor local, modelo remoto y capacidades.
- Verificación: 175 pruebas de Python y 117 de interfaz aprobadas. Cubren el descubrimiento parcial y los errores globales o del modelo seleccionado, además del flujo del gateway para transcripción y comparación. El gateway se reinició sin trabajos ni conexiones activas y la aplicación volvió a mostrar los modelos detectados. Python emitió una advertencia de depreciación de AnyIO/Starlette.

## Situación: 10 de diciembre de 2026

- La transcripción admite modelos locales de Ollama que anuncian entrada de audio y generación de texto, además de Qwen y Whisper con MLX. La selección de modelo, pista e idioma se conserva en el proyecto y en la reanudación; el gateway rechaza modelos remotos y valida la lista de modelos disponibles. La API y la interfaz se actualizaron en Docker y el gateway nativo se reinició sin transcripciones activas.
- En **Audio y modelos → Modelos de transcripción**, se pueden comparar dos modelos sobre los mismos 30 segundos y la misma pista. Opcionalmente, los subtítulos originales del proyecto sirven de referencia: WER de palabras y F1 de solapamiento temporal de sus intervalos. La referencia debe estar revisada, en el idioma del audio y sincronizada; las líneas que cruzan el límite afectan al WER. F1 no es precisión por palabra. No se asigna puntuación temporal a resultados con tiempos aproximados. La comparación no modifica el proyecto y conserva el resultado del otro modelo cuando uno falla.
- Se probó `frozenlab/qwen3-asr:0.6b` con una frase sintética en rumano: reconoció la frase con una palabra imprecisa. Se corrigió la aparición del marcador `<asr_text>`. También se instaló `frozenlab/qwen3-asr:1.7b` y se verificó que ambas variantes aparecen en el selector. **Pendiente:** ejecutar una comparación real de las dos variantes y evaluar texto y tiempos en fragmentos revisados; no se ejecutó porque otro proyecto tenía un modelo grande de Ollama en uso.
- Verificación antes del commit: 168 pruebas de Python y 117 de frontend aprobadas; Python notificó una advertencia de depreciación de AnyIO/Starlette. Se comprobó visualmente la selección de los modelos y la referencia; las métricas y el aislamiento de fallos tienen pruebas automatizadas.
- Los tiempos proporcionados por Ollama son aproximados por tramo; no borrar el alineador ni los modelos MLX hasta comprobar una alternativa suficiente. La permanencia en memoria de Ollama depende de `OLLAMA_KEEP_ALIVE`; su API de transcripción no ofrece un ajuste por petición. Los modelos locales pueden descargarse o eliminarse independientemente, y la caché MLX de Hugging Face puede estar compartida con otras aplicaciones.
- Los dos HTML autocontenidos y recursos de referencia del handoff de diseño siguen sin seguimiento y requieren revisión de procedencia y licencias antes de incluirlos. No se actualizaron ni publicaron npm o GitHub Pages.

## Situación: 23 de noviembre de 2026

- La sincronización global permite proponer un desplazamiento y una conversión entre FPS conocidos. La propuesta ocupa el panel de subtítulos junto al vídeo, puede descartarse o aplicarse, y el ajuste aplicado puede deshacerse durante la sesión si los tiempos no han cambiado. Se rechazan tiempos negativos; no se eliminan entradas ni se sobrescriben archivos originales. Revisar en distintos momentos: un cambio de FPS no implica por sí solo un cambio de duración y los montajes con cortes intermedios pueden necesitar ajustes por tramos.
- La API del gateway informa de las rutas de modelos presentes en la caché compartida de Hugging Face; **Audio y modelos** las muestra. Los modelos de traducción y mejora se consultan y gestionan por separado con Ollama. El frontend se reconstruyó y el gateway nativo se reinició bajo demanda sin tareas ni conexiones activas. En la UI se comprobó una propuesta de desplazamiento y se descartó, sin aplicar cambios al proyecto; se verificaron también las rutas reales de los modelos.
- La demo de línea de tiempo ajena al proyecto se retiró del árbol actual. GitHub Pages fue despublicado y su origen se configuró como `None`; se conservó el historial. Los dos HTML autocontenidos del handoff de diseño siguen sin seguimiento, pendientes de revisión de procedencia y licencias; no deben incluirse accidentalmente.
- El paquete npm `0.1.0` es una versión anterior a estos cambios; no se ha publicado una actualización de npm en esta sesión. Sus metadatos y los commits antiguos pueden contener direcciones de correo anteriores: cambiar la configuración Git no reescribe el historial ni modifica metadatos publicados.
- Pendiente de validación integral: probar en medios reales una conversión de FPS y un desplazamiento, con aplicación, reproducción y deshacer; comprobar comportamiento en montajes con cortes intermedios. No se ha realizado una prueba integral con inferencia real como parte de este cambio. La reversión de sincronización actual se conserva solo en la sesión. La revisión del rediseño general y demás pendientes históricos siguen requiriendo una auditoría actualizada; los recuentos y estados del apartado del 7 de noviembre no son el estado actual.

## Rediseño de flujo: trabajo en curso

### Avance del 7 de noviembre de 2026

La biblioteca inicial agrupa episodios por serie y temporada y ofrece búsqueda, filtros, papelera y ruta persistente. El espacio de trabajo incorpora navegación por etapas, filtros de líneas, selector del texto sobre el vídeo, un mapa de audio calculado a partir de la pista seleccionada y un menú de exportación con comprobaciones. En el navegador se verificaron la biblioteca, la apertura de un episodio, el salto desde el mapa, las comprobaciones de exportación y la apertura del comparador; no se lanzó inferencia ni se aplicaron cambios a los subtítulos de ese episodio.

La revisión individual y la comparación de traducción por rangos de hasta ocho segmentos están implementadas y cubiertas por pruebas aisladas. Aplicar una comparación guarda una instantánea recuperable y comprueba el estado anterior; también se conservan los segmentos eliminados desde la revisión para poder restaurarlos. La comparación de transcripción por rango todavía no está implementada. Los indicadores de baja energía y de confianza de Whisper se derivan de los datos de audio y del modelo; se etiquetan para revisión y no son una prueba de ausencia de voz. La interfaz de revisión y la última protección de borrado necesitan otra comprobación visual/de integración.

La versión desplegada durante esta sesión incluye biblioteca, etapas, mapa, exportación, revisión y comparador de traducción. Después se añadió en el árbol de trabajo la instantánea recuperable para los borrados desde revisión: requiere reconstruir API y frontend para estar activa. El gateway se reinició de forma controlada sin trabajos activos y el nuevo endpoint de comparación respondió con el error esperado al rechazar dos modelos inexistentes; no se ejecutó una comparación real. Las pruebas anteriores de esta sesión fueron 123 de Python y 78 de interfaz, antes de los cambios posteriores; repetirlas al continuar.

Siguen pendientes: lotes, selección múltiple y carpetas, recetas y cola; comparación de transcripción por rango; ajustes; completar la estructura y el comportamiento de todos los paneles de etapa; vista general de audio; actualización incremental de filas sin reconstrucción; diagnóstico de tiempos fuera de tramo y revisión con medios reales; verificación final en macOS y actualización del README. El prototipo local quedó inaccesible desde el navegador por una política de seguridad; se han consultado sus fuentes. La rama y los cambios sin confirmar deben conservarse.

El encargo de `docs/design_handoff_rediseno_flujo/README.md` **no está terminado**. El plan de trabajo está en `docs/superpowers/plans/2026-11-06-redisenyo-flujo.md`. Las notas de situación que siguen describen revisiones anteriores; comprobar de nuevo los servicios y proyectos antes de operar.

Avances implementados: metadatos de episodios y recuentos en la API; clasificación y recomendación de fuentes de subtítulos por episodio con vista previa automática; exportación bilingüe; mejoras nuevas guardadas como propuestas con aceptación y descarte explícitos; edición de texto de tramos terminados durante la transcripción; detección y revisión básica de repeticiones; y endpoints de envolvente calculada sobre audio real. La nueva tabla `cue_reviews` se crea de forma aditiva al iniciar la API. Las instantáneas de mejoras antiguas conservan su comportamiento de recuperación anterior.

Para el estado más reciente y las tareas pendientes, véase el apartado del 7 de noviembre. La clasificación de películas y las referencias antiguas necesitan más cobertura. No presentar esta versión como el rediseño terminado.

Antes de desplegar, revisar los cambios sin confirmar y comprobar que no haya tareas activas. El cambio de frontend/API requiere reconstruir las imágenes y el gateway nativo debe recargar sus archivos; no borrar volúmenes ni datos. Verificar también contra PostgreSQL real y el gateway en macOS: las pruebas automatizadas usan datos temporales y no sustituyen una prueba completa de la aplicación.

Fecha de revisión: 6 de noviembre de 2026. Este documento describe el estado del checkout y del entorno local en esa fecha; no sustituye al [README](../README.md).

## Situación al entregar

- Repositorio: `subtitle-studio`. Rama: `feature/mvp-setup`. `origin` apunta a `https://github.com/fedeblock/subtitle-studio.git`.
- `HEAD` y la referencia remota local `origin/feature/mvp-setup` apuntaban a `634c102`. Esa es la última referencia remota conocida localmente; esta revisión no hizo `fetch` ni verificó cambios posteriores en GitHub.
- **Hay cambios importantes sin confirmar**, incluidos archivos nuevos. No hacer `reset`, `clean`, checkout de archivos, `stash` destructivo ni push forzado. Revisar `git status --short` y `git diff`; tener en cuenta que `git diff` no muestra el contenido de los archivos nuevos sin seguimiento. El código que está funcionando incluye esos cambios, no solo `634c102`.
- Los contenedores `frontend`, `api`, `worker`, `db` y `redis` estaban en ejecución y sanos; la cola estaba vacía y no había trabajos activos. El gateway nativo estaba registrado en launchd y responde bajo demanda.
- Se detuvo a petición del usuario una mejora de **Ink.Wash**, tras quedar bloqueada al 2 %. En esta revisión el proyecto figura como `cancelled` y su instantánea de mejora no revertida contiene 24 entradas con resultados; pueden haberse realizado otras operaciones desde la detención original. La interfaz ofrece **Revertir última mejora**. Conservar esa instantánea y las ediciones hasta que el usuario decida qué hacer.

## Qué hace el MVP

La aplicación abre un vídeo local mediante el selector de macOS y conserva una referencia a su ruta. El original no se copia en el flujo nuevo; la inferencia es local por defecto y puede utilizar proveedores externos elegidos explícitamente. Detecta subtítulos junto al vídeo, en carpetas `Subs`/`Subtitles` y pistas de texto incrustadas; permite escoger y escuchar la pista de audio. Al seleccionar subtítulos se muestra la tabla de vista previa y, si el vídeo está pausado al comienzo, se busca la primera línea para mostrarla sobre la imagen sin reproducir automáticamente. Las pistas de subtítulos de imagen necesitan OCR y no se importan directamente.

El editor muestra tiempos, original y traducción; guarda al salir de cada campo, permite deshacer/rehacer en la sesión y salta al mark-in. Pueden traducirse entradas individuales en ambos sentidos y compararse dos modelos instalados en Ollama antes de aplicar una propuesta. La traducción por lotes de pendientes está orientada al español. La mejora de transcripción permite escoger un modelo instalado y mantiene una copia reversible; no modifica automáticamente las traducciones existentes.

**Volver a transcribir** crea otro proyecto que apunta al mismo vídeo y conserva el anterior. Los archivos SRT/VTT se pueden descargar o guardar junto al original sin sobrescribir uno existente. La biblioteca tiene papelera recuperable; no hay borrado definitivo de proyectos desde la UI.

La transcripción se procesa en tramos de 30 segundos y publica los segmentos guardados durante el trabajo. El panel muestra avance, y ofrece **Pausar**, **Reanudar** y **Cancelar tarea**. La pausa y la cancelación son cooperativas: se aplican al terminar el tramo o lote actual; una inferencia nativa bloqueada puede tardar en devolver el control. Las tareas en cola se detienen inmediatamente. Cancelar conserva el trabajo guardado; la mejora conserva además su instantánea para revertirla.

## Arquitectura y datos

| Componente | Ubicación y función |
| --- | --- |
| Frontend | `frontend/`, Nginx en Docker, publicado en `127.0.0.1:3000`. |
| API y worker | `backend/app/main.py` y `backend/app/worker.py`; FastAPI y un worker RQ en Docker. |
| Persistencia y cola | PostgreSQL (`pgdata`) y Redis AOF (`redisdata`) en Docker. `TaskControl` registra la operación pausada; `TranscriptionProgress` guarda el siguiente tramo. |
| Gateway local | `mac-worker/server.py`, Python nativo de macOS, autenticado con `X-Worker-Token`. launchd conserva el socket y arranca el proceso al recibir una petición; se apaga tras 10 minutos de inactividad. |
| ASR | `mac-worker/model_runtime.py`: Qwen3-ASR/ForcedAligner y Whisper large-v3 mediante MLX/Metal nativo. Se cargan bajo demanda y el trabajo ASR se serializa. |
| LLM | Ollama nativo en macOS; el modelo de traducción predeterminado es `qwen3:14b-q8_0`. Se envía `keep_alive: 10m`. |

Los nuevos proyectos referencian el original desde `data/<UUID>/source.json`. Las instantáneas de mejora también se guardan dentro del directorio del proyecto. Los proyectos antiguos pueden contener copias locales; la API de subida antigua sigue creando copias. `.env`, `data/`, las bases de datos, los entornos virtuales y las cachés de modelos contienen datos o configuración del usuario: no borrarlos ni publicarlos. `Base.metadata.create_all()` crea tablas ausentes, pero no es un sistema completo de migraciones.

Estado observado de modelos: Qwen3-ASR y su alineador en caché (~6,54 GB), Whisper large-v3 (~3,08 GB); Ollama devolvió `qwen3:14b-q8_0`, `nemotron-3.5-lightning:latest` y `qwen3.8:27b`. Son datos de este equipo y pueden cambiar. El borrado de modelos ASR actúa sobre la caché compartida de Hugging Face y solicita confirmación: puede afectar a otras aplicaciones.

## Recuperación y límites conocidos

- Sincronización local: el editor genera una propuesta con `ffsubsync==0.5.1` en el gateway nativo y la pista seleccionada; compara y aplica tiempos mediante comprobación optimista. Se rechazan resultados que pierden o alteran segmentos. El usuario puede descartar la propuesta o deshacerla durante la sesión. El análisis usa temporales de SRT, no sobrescribe el original y aún no tiene pausa/cancelación ni progreso porcentual. La calidad debe comprobarse con audio real; un resultado de VAD no garantiza una alineación correcta.
- Editor: selección con campos ampliados de ambos idiomas, búsqueda, navegación, marcas desde el reproductor y propuestas manuales globales de desplazamiento o escala con uno o dos puntos. Insertar/eliminar crea una instantánea reversible con control de cambios; deshacer no sobreescribe entradas modificadas después. La sincronización manual por escenas, el avance por fotograma y multiplexar la exportación aún están pendientes.

- El avance ASR y los segmentos del tramo se confirman juntos. Ante errores temporales de conexión o determinadas respuestas de servidor, el worker hace tres reintentos adicionales con pausas de 2, 4 y 8 segundos. No todos los errores son transitorios; al agotarlos se conserva lo ya guardado.
- Qwen puede devolver texto con alineación inválida. Se conserva con tiempos aproximados y un aviso; hay que revisar el texto porque puede incluir alucinaciones. Qwen3-ForcedAligner no incluye rumano en su lista oficial de idiomas. Whisper puede producir marcas fuera del tramo: se ajustan al audio disponible y se avisa.
- La mejora escribe una instantánea antes de aplicar cada lote. La reanudación revisa qué entradas ya se aplicaron y protege contra ediciones posteriores. No llamar directamente a `rq requeue`: usar los controles de la aplicación y revisar el estado y la copia antes de recuperar trabajos abandonados.
- Redis y PostgreSQL no forman una transacción conjunta: sigue existiendo una ventana entre guardar estado y encolar. No hay reconciliación automática completa tras una caída brusca. El límite de RQ es de cuatro horas; un cliente cancelado no cancela necesariamente una inferencia ya iniciada en Ollama/MLX.
- El porcentaje ASR depende de la duración que pueda obtener el reproductor; si no está disponible se muestra el tiempo procesado sin inventar porcentaje. La traducción usa el número de segmentos guardados y la mejora el porcentaje confirmado y la última respuesta registrada.
- Una mejora pausada/cancelada espera al final de la petición en curso; no es una interrupción inmediata del modelo. Las pruebas de pausa/cancelación cubren transcripción, traducción y mejora con servicios simulados; conviene validar también un ciclo completo con vídeo y modelos reales, incluidos fallos/reinicio durante una petición larga.
- La calidad de ASR, el idioma detectado, la sincronización y las traducciones requieren revisión humana. La compatibilidad de reproducción MKV depende del navegador/códecs. La comparación entre modelos sirve para revisar resultados; los tiempos de primera ejecución incluyen la carga y no son una medición aislada de velocidad.

## Puesta en marcha y comprobación

Consultar los requisitos y el procedimiento completo en el [README](../README.md). Con Docker Desktop abierto y la configuración ya instalada:

```bash
docker compose up -d --build --wait
```

Abrir `http://localhost:3000/`, no `frontend/index.html` como archivo. El gateway se activa bajo demanda si está instalado con `python3 scripts/install-mac-service.py`. Antes de reiniciar servicios comprobar si hay una tarea activa: una parada abrupta puede dejar una operación que necesite recuperación.

```bash
docker compose ps
docker compose logs --tail=100 api worker
curl http://localhost:3000/api/health
curl http://127.0.0.1:11434/api/tags
```

No ejecutar `docker compose down -v`, `docker volume prune` ni borrar `data/` como medida de diagnóstico. No imprimir ni compartir `.env` o tokens. Los registros del gateway se encuentran en `~/Library/Logs/subtitle-studio-gateway.err.log` y `subtitle-studio-gateway.out.log`.

## Pruebas y próximos pasos

Última verificación en este checkout, el 6 de noviembre de 2026: **106 pruebas de Python y 63 de frontend aprobadas**. La suite Python mostró una advertencia de deprecación de Starlette/AnyIO. Se ejecutaron `.venv/bin/pytest -q` y `npm test`; estas pruebas usan almacenamiento aislado y servicios simulados cuando corresponde. Se verificó además la vista previa con un vídeo sintético y, en la aplicación, el acceso a la reversión y el selector de modelos; esto no equivale a una prueba completa de todos los flujos con modelos y archivos reales.

1. Revisar los cambios sin confirmar y los archivos nuevos, contrastarlos con los planes en `docs/superpowers/` y decidir cómo dividirlos en commits. Preservar los historiales local y remoto; no forzar el push.
2. Con permiso y datos adecuados, validar un recorrido real de pausa, reanudación y cancelación en transcripción, traducción y mejora; comprobar que no se duplican segmentos, que la mejora conserva la reversión y que el vídeo original no se copia.
3. Revisar con el usuario la mejora parcial detenida de Ink.Wash antes de revertirla, volver a procesarla o eliminar cualquier dato.
4. Revisar las limitaciones de reconciliación de trabajos, la detención de inferencias largas y la calidad de marcas de tiempo para rumano; evitar presentar aproximaciones como marcas exactas.

Documentación complementaria: [archivos locales](LOCAL-FILES.md), [validación del MVP](MVP-VALIDATION.md), [diseño de interfaz](superpowers/specs/2026-11-05-ux-redesign-design.md) y [mockup](mockups/2026-11-05-ux-redesign.html).
