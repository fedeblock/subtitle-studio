# Correcciones antes del release

**Objetivo:** mejorar la sincronización, los segmentos de ASR, la elección de modelos y la apertura de AVI sin alterar los medios originales.

**Restricciones:** procesamiento local, modelos bajo demanda, no copiar el vídeo completo, no borrar los datos existentes y mantener los tiempos aproximados claramente identificados. No publicar el release si las pruebas revelan fallos bloqueantes.

1. Reproducir la desviación de `ffsubsync` con audio real y añadir pruebas de voz, offset, señales ambiguas y conservación de pistas. Usar una señal de voz más restrictiva y rechazar propuestas sin evidencia suficiente; mantener la conversión de FPS como una decisión explícita.
2. Cubrir la salida de Ollama sin marcas detalladas y generar subtítulos legibles sin perder palabras ni presentar como exactos los tiempos estimados. Comprobar límites de tramos y reanudación.
3. Filtrar los modelos por capacidades para traducción y mejora, descartando embeddings y modelos especializados en ASR, sin ocultar modelos de texto compatibles ni admitir servicios remotos.
4. Aceptar AVI por referencia e investigar una previsualización local con búsqueda y audio seleccionado sin duplicar el archivo completo. Cubrir selección, compatibilidad del navegador y saltos a marcas.
5. Ejecutar pruebas de regresión y pruebas reales aisladas con Sintel y los modelos disponibles; documentar resultados y limitaciones, actualizar el borrador y publicar solo si la validación lo permite.
