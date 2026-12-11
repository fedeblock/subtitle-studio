# Transcripción con Ollama

Objetivo: permitir elegir un modelo local de audio instalado en Ollama, conservando Qwen y Whisper con MLX y la recuperación por tramos.

- El gateway consulta los modelos instalados y su capacidad `audio`; excluye referencias a modelos remotos y servidores Ollama que no estén en loopback.
- La selección se guarda con el proyecto y se transmite al worker y al gateway. Una retranscripción conserva la selección si sigue disponible.
- El gateway envía un WAV del tramo a `/v1/audio/transcriptions`; mantiene el idioma y la pista, no copia el vídeo y señala los tiempos del tramo como aproximados.
- Cubrir descubrimiento y rechazo de modelos remotos, reproducción del WAV, resultados y silencios, selección y persistencia; ejecutar las pruebas del proyecto.

La API de transcripción no documenta marcas de palabra ni `keep_alive`; no se presenta esta salida como alineación precisa ni se cambia la configuración global de Ollama.

## Comparación ASR

- Elegir dos modelos MLX u Ollama y ejecutar ambos secuencialmente sobre la misma pista y fragmento de 30 segundos, aislando los errores por modelo.
- Ofrecer como referencia explícita los subtítulos originales actuales, sin modificar el proyecto. Calcular WER normalizado y F1 de solapamiento de intervalos; no puntuar tiempos estimados.
- Advertir que la referencia debe estar revisada, en el idioma del audio y sincronizada, y que las líneas en los límites pueden afectar al texto comparado.
