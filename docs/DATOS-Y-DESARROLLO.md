# Datos, diagnóstico y desarrollo

[← Volver al inicio](../README.md)

## Datos y límites

- Los nuevos proyectos guardan solo una referencia `data/<UUID>/source.json`; el vídeo original debe permanecer accesible en su ubicación. Las copias de proyectos anteriores se conservan en `data/<UUID>/`; PostgreSQL en `pgdata`; Redis con AOF en `redisdata`. Un fallo de cola tras persistir el proyecto conserva el medio y registra un error recuperable. Cada lote traducido se guarda por separado.
- **Quitar de biblioteca** y **Vaciar biblioteca** mueven los proyectos a la papelera recuperable; los trabajos activos se mantienen visibles. Se conservan las entradas, originales, datos y copias. **Papelera** permite restaurar uno o todos. No hay migraciones destructivas ni borrado definitivo de proyectos desde la UI. `create_all` inicializa tablas sin sustituir datos. No ejecutar `docker compose down -v`, `docker volume prune` ni borrar `data/` para resolver fallos.
- UI/API son locales, sin autenticación de usuarios. No exponerlas a Internet. El gateway escucha en todas las interfaces por compatibilidad con Docker: protege el puerto mediante firewall/red de confianza y conserva el token en secreto. Ollama puede permanecer en loopback.
- Abrir un original por referencia no tiene el límite de subida de 2 GiB. La API de subida anterior sigue disponible para compatibilidad, conserva ese límite y sí crea una copia local. RQ limita el trabajo a cuatro horas; cada lote de traducción tiene un timeout de 900 s. La cancelación del cliente/RQ no cancela necesariamente una inferencia nativa ya iniciada.
- Durante traducción y mejora, los segmentos permanecen visibles y la edición se bloquea para evitar sobrescrituras; durante la transcripción se pueden editar los tramos ya guardados. Al entrar en una fila de subtítulo el vídeo salta a su mark-in sin comenzar a reproducirse. Cada campo se guarda al salir de él; Deshacer/Rehacer conserva el historial durante la sesión del proyecto. La UI protege selección, exportación y cierre con cambios pendientes y permite reintentar si falla el guardado. Si una fila ha cambiado en otra pestaña, se rechaza el guardado y se conserva el texto editado para que puedas copiarlo y revisar el conflicto; no hay fusión automática.
- El mapa de audio muestra una envolvente local por tramos; no es un editor de forma de onda detallada. No incluye diarización, división/unión, historial persistente de edición, reglas editoriales CPS/CPL ni quemado de subtítulos en vídeo. Se importan pistas incrustadas de texto; PGS/VobSub y otras pistas de imagen necesitan OCR, aún no implementado. La compatibilidad de reproducción depende de los códecs del navegador, aunque FFmpeg pueda transcribir el archivo.
- Redis AOF `everysec` tolera reinicios normales, pero no equivale a una cola transaccional con PostgreSQL: queda una ventana entre commit y enqueue ante una caída abrupta. No hay reconciliación automática de trabajos abandonados. Conserva y revisa BD, cola y logs antes de recuperar manualmente un proyecto atascado.

## Diagnóstico y pruebas

Los errores de las tareas quedan en el estado del proyecto y en la salida del worker de Docker. El worker guarda además diagnósticos de aviso y error en `data/logs/worker.log` (o en `logs/worker.log` dentro de `STUDIO_DATA_DIR` si se cambió la ubicación de datos), que se conserva al recrear contenedores. El gateway nativo escribe en `~/Library/Logs/subtitle-studio-gateway.err.log` y `~/Library/Logs/subtitle-studio-gateway.out.log`. Para un fallo de transcripción, busca el identificador del proyecto en los registros; los mensajes del worker indican la fase y, si falta el indicador de fin de audio, el modelo y el inicio del tramo. El registro persistente del worker omite trazas y texto de subtítulos. La salida completa de Docker y los registros del gateway pueden contener rutas, nombres o detalles devueltos por proveedores: revísalos antes de compartirlos y no compartas `.env`, claves ni tokens. La salida de Docker pertenece al contenedor y puede perderse al recrearlo; la aplicación no configura rotación automática de los archivos de registro.

```bash
docker compose ps
docker compose logs -f api worker
tail -n 100 data/logs/worker.log # Ajusta la ruta si usas STUDIO_DATA_DIR
tail -n 100 ~/Library/Logs/subtitle-studio-gateway.err.log
curl http://localhost:3000/api/health
mac-worker/.venv/bin/mlx-qwen3-asr --doctor
curl http://127.0.0.1:11434/api/tags
curl http://127.0.0.1:11434/api/ps

# Tests sin modelos ni Docker; SQLite/archivos temporales aislados
python3.12 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
npm install # Si existe package-lock.json, puedes usar npm ci
bash scripts/test.sh

# Integración con Docker real e inferencia simulada; requiere 13000/18765 libres
.venv/bin/python scripts/smoke.py
```

`/api/health` comprueba BD y Redis; no carga modelos ni implica que Ollama esté disponible. `/health` del gateway requiere el token y tampoco precarga modelos. La prueba smoke crea un proyecto Compose único, verifica fallo/reintento, procesamiento, edición, exportación, rangos de medios y reinicio de BD/Redis. Al terminar guarda los registros en la carpeta temporal que imprime, retira sus contenedores y red y **conserva** los volúmenes y los datos. Con `STUDIO_SMOKE_KEEP_RUNNING=1` mantiene los contenedores para inspección.

Flujo de originales y subtítulos asociados: [archivos locales](LOCAL-FILES.md).

Resultados y límites de validación: [informe del MVP](MVP-VALIDATION.md).

## Colaboración y Git

`origin`: [fedeblock/subtitle-studio](https://github.com/fedeblock/subtitle-studio). Trabajar en ramas `feature/*` o `fix/*` y revisar mediante pull requests antes de integrar en `main`. El trabajo de esta revisión está en `feature/mvp-setup`. Los historiales iniciales local y remoto se integraron con un merge que conserva ambas raíces; no se reescribió ni se forzó un push. Credenciales, medios, datos, entornos virtuales y cachés de modelos están excluidos de Git.
