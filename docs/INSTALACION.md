# Instalación y configuración

[← Volver al inicio](../README.md)

## Requisitos

Necesitas macOS con Apple Silicon, Docker Desktop en ejecución, Python 3.12 y FFmpeg. Ollama es necesario para los modelos locales de Ollama; los proveedores externos son opcionales. Se necesita espacio para los vídeos y para los modelos que elijas descargar. `scripts/setup.sh` puede instalar Python y FFmpeg con Homebrew si faltan.

## Obtener la aplicación

Con Node.js 18.17 o posterior, crea una copia nueva desde npm:

```bash
npx subtitle-studio init mi-subtitle-studio
cd mi-subtitle-studio
```

El comando crea archivos en un directorio nuevo. No sobrescribe otro directorio, instala servicios ni descarga modelos. También puedes obtener el código desde GitHub:

```bash
git clone https://github.com/fedeblock/subtitle-studio.git
cd subtitle-studio
```

## Preparar y arrancar

Desde el directorio del proyecto:

```bash
bash scripts/setup.sh
# Instala y abre Ollama si vas a usar sus modelos locales.
# Los siguientes comandos descargan los modelos a disco, no a memoria:
ollama pull qwen3:14b-q8_0
ollama pull frozenlab/qwen3-asr:1.7b

# Instala una vez el gateway nativo bajo demanda:
python3 scripts/install-mac-service.py

# Arranca frontend, API, worker, PostgreSQL y Redis:
docker compose up -d --build --wait
```

Abre [Subtitle Studio](http://localhost:3000). Para elegir otros modelos o configurar servicios externos consulta [Modelos y proveedores](MODELOS-Y-PROVEEDORES.md).

## Detener y volver a arrancar

Para detener los contenedores: `bash scripts/stop.sh`. El script usa `docker compose stop`: conserva contenedores, base de datos, cola y medios. El registro del gateway en launchd y Ollama son independientes. launchd conserva el puerto y arranca el gateway cuando recibe una petición; el proceso termina tras 10 minutos sin peticiones activas. Las transcripciones y reproducciones en curso no cuentan como inactividad. Para detener el servicio nativo hasta el próximo inicio de sesión, ejecuta `launchctl bootout gui/$(id -u)/com.subtitle-studio.gateway`; vuelve a iniciarlo con `python3 scripts/install-mac-service.py`. Sus registros están en `~/Library/Logs/subtitle-studio-gateway.err.log` y `subtitle-studio-gateway.out.log`. Evita detener mientras se procesa un trabajo; un proceso terminado abruptamente puede requerir revisar el estado en BD/RQ antes de recuperarlo.

## Configuración

`setup.sh` crea `.env` con secretos aleatorios y permisos `0600` **solo si no existe**. No cambia contraseñas existentes. Si se copió `.env.example` manualmente, sustituye ambos `CHANGE_…` antes de arrancar. Usa una contraseña de BD alfanumérica/URL-safe; si contiene caracteres reservados de URL hay que codificarlos en la URL de conexión. No cambies la contraseña de un volumen PostgreSQL ya inicializado sin planificar su rotación.

| Variable | Predeterminado / uso |
| --- | --- |
| `DB_PASSWORD` | Secreto generado; PostgreSQL y API/worker |
| `MAC_TOKEN` | Secreto generado; autenticación `X-Worker-Token` |
| `TRANSLATION_MODEL` | `qwen3:14b-q8_0`; preparar con `ollama pull` |
| `ASR_MODEL` | `Qwen/Qwen3-ASR-1.7B` |
| `ALIGNER_MODEL` | `Qwen/Qwen3-ForcedAligner-0.6B` |
| `FRONTEND_PORT` | `3000`; publicación solo en `127.0.0.1` |
| `MAC_PORT` | `8765`; gateway y URL usada desde Docker |
| `MAC_URL` | Override opcional de `http://host.docker.internal:${MAC_PORT}` |
| `STUDIO_DATA_DIR` | `./data`; misma carpeta en gateway y contenedores |
| `OLLAMA_URL` | `http://127.0.0.1:11434`; solo lo consume el gateway nativo |
| `MAC_BIND_HOST` | `0.0.0.0` para permitir acceso desde Docker Desktop |

El gateway lee `.env` como datos mediante python-dotenv, sin ejecutarlo como shell. Variables exportadas en la terminal prevalecen; usa los mismos valores en ambas terminales. Un cambio en frontend/API requiere `docker compose up -d --build`.
