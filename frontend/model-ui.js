function modelControlsMarkup() {
  return `<details id="models-controls" class="audio-details"><summary>Modelos de transcripción (ASR)</summary><div class="models-panel"><p class="tiny">Qwen y Whisper con MLX usan la caché local compartida de Hugging Face. Los modelos de Ollama se gestionan en Ollama y pueden elegirse al transcribir.</p><div id="models-list" class="tiny">Abre este panel para consultar la caché.</div><div id="models-status" class="tiny" role="status"></div><div class="compare-controls"><label>Idioma del fragmento <select id="compare-language"><option value="">Detección automática</option><option value="Romanian">Rumano</option><option value="Spanish">Español</option><option value="English">Inglés</option><option value="Portuguese">Portugués</option><option value="French">Francés</option><option value="Italian">Italiano</option><option value="German">Alemán</option><option value="Dutch">Neerlandés</option><option value="Japanese">Japonés</option><option value="Chinese">Chino</option></select></label> <label>Modelo A <select id="asr-compare-a"><option value="ollama:frozenlab/qwen3-asr:1.7b" selected data-unavailable="true">Qwen3-ASR 1.7B · comprobando Ollama</option><option value="qwen">Qwen · MLX</option><option value="whisper">Whisper · MLX</option></select></label> <label>Modelo B <select id="asr-compare-b"><option value="ollama:frozenlab/qwen3-asr:0.6b" selected data-unavailable="true">Qwen3-ASR 0.6B · comprobando Ollama</option><option value="qwen">Qwen · MLX</option><option value="whisper">Whisper · MLX</option></select></label> <button id="compare-models" type="button">Comparar 30 s desde el vídeo</button></div><label><input id="asr-reference" type="checkbox"> Usar los subtítulos originales actuales como referencia</label><p class="tiny">Elige una referencia revisada y sincronizada, en el idioma del audio. Comparamos diferencias de palabras y coincidencia de intervalos de subtítulos; los segmentos que cruzan el límite pueden alterar el resultado. Ollama puede dar tiempos aproximados. No se modifica el proyecto.</p><div id="compare-result"></div></div></details>`;
}
function formatModelSize(bytes) {
  return bytes ? `${(bytes / (1024 ** 3)).toFixed(2)} GiB` : "Sin archivos en caché";
}
async function refreshModels() {
  const list = $("models-list");
  if (!list) return;
  list.textContent = "Consultando modelos…";
  try {
    const entries = await api('/api/models');
    if ($("models-list") !== list) return;
    list.innerHTML = entries.filter(model => ['qwen','whisper'].includes(model.id)).map(model => `<div class="model-row"><span><strong>${esc(model.label)}</strong><br>${esc(formatModelSize(model.bytes))}${model.cached ? '' : ' · descarga pendiente'}${(model.locations || []).map(location => `<div class="model-location"><span>${esc(location.repo)}</span><br><code>${esc(location.path)}</code></div>`).join('')}</span><span><button type="button" data-model-download="${esc(model.id)}">${model.cached ? 'Verificar descarga' : 'Descargar'}</button>${model.bytes ? `<button type="button" data-model-delete="${esc(model.id)}">Borrar</button>` : ''}</span></div>`).join('');
    list.querySelectorAll('[data-model-download]').forEach(button => button.onclick = () => changeModelFiles(button.dataset.modelDownload, false));
    list.querySelectorAll('[data-model-delete]').forEach(button => button.onclick = () => changeModelFiles(button.dataset.modelDelete, true));
  } catch (error) { if ($("models-list") === list) list.textContent = error.message; }
}
async function changeModelFiles(model, remove) {
  if (busy || !['qwen','whisper'].includes(model)) return;
  const name = model === 'qwen' ? 'Qwen3-ASR y su alineador' : 'Whisper large-v3';
  if (remove && !confirm(`¿Borrar ${name} de la caché compartida de Hugging Face? Otras aplicaciones podrían necesitar descargarlo de nuevo. Los vídeos y subtítulos no se borrarán.`)) return;
  busy = true;
  const status = $("models-status");
  if (status) status.textContent = remove ? `Borrando ${name}…` : `Descargando ${name}… Puede tardar varios minutos.`;
  try {
    await api(`/api/models/${model}${remove ? '' : '/download'}`, {method: remove ? 'DELETE' : 'POST', headers:{'X-Studio-Local':'1'}});
    if (status) status.textContent = remove ? 'Archivos del modelo borrados.' : 'Descarga terminada.';
    await refreshModels();
  } catch (error) { if (status) status.textContent = error.message; }
  finally { busy = false; }
}
async function loadAsrComparisonModels() {
  const selects = [$('asr-compare-a'), $('asr-compare-b')];
  if (selects.some(select => !select)) return;
  try {
    const [localResult, externalResult] = await Promise.allSettled([api('/api/ollama/asr-models'), api('/api/external-models/asr')]);
    const models = localResult.status === 'fulfilled' && Array.isArray(localResult.value) ? localResult.value : [];
    const external = externalResult.status === 'fulfilled' && Array.isArray(externalResult.value) ? externalResult.value : [];
    if (localResult.status === 'rejected' && externalResult.status === 'rejected') throw Error('No se pudieron consultar los modelos.');
    if ($('asr-compare-a') !== selects[0] || !Array.isArray(models)) return;
    for (const select of selects) {
      const current = select.value;
      for (const option of [...select.querySelectorAll('option')]) if (option.value.startsWith('ollama:')) option.remove();
      for (const model of models) {
        const option = document.createElement('option');
        option.value = `ollama:${model.name}`;
        option.textContent = `${model.name} · Ollama`;
        if (option.value === current) option.selected = true;
        select.appendChild(option);
      }
      for (const option of [...select.querySelectorAll('option')]) if (/^(openai|openrouter|elevenlabs):/.test(option.value)) option.remove();
      for (const model of external) { const option = document.createElement('option'); option.value = model.name; option.textContent = `${model.name} · externo (de pago)`; if (model.name === current) option.selected = true; select.appendChild(option); }
      if (current.startsWith('ollama:') && !models.some(model => `ollama:${model.name}` === current)) {
        const option = document.createElement('option');
        option.value = current;
        option.textContent = `${current.slice(7)} · no disponible`;
        option.dataset.unavailable = 'true';
        option.selected = true;
        select.appendChild(option);
      }
    }
  } catch (error) {
    if ($('compare-result')) $('compare-result').textContent = 'No se pudieron consultar los modelos de Ollama. Puedes comparar los modelos MLX.';
  }
}
async function compareModels(pid) {
  if (busy || !(await settleEdits())) return;
  const video = $("video"), button = $("compare-models"), result = $("compare-result");
  if (!video || !button || !result) return;
  const start = Number.isFinite(video.currentTime) ? Math.max(0, Math.floor(video.currentTime)) : 0;
  const audio = $("audio-track");
  const audioIndex = audio && audio.value !== '' ? Number(audio.value) : null;
  const language = $("compare-language")?.value || null;
  const selectors = [$('asr-compare-a'), $('asr-compare-b')];
  if (selectors.some(select => !select?.value || select.querySelector('option:checked')?.dataset.unavailable === 'true')) {
    result.textContent = 'El modelo de Ollama seleccionado no está disponible. Instálalo o elige otro modelo.';
    return;
  }
  const models = selectors.map(select => select.value);
  if (models[0] === models[1]) { result.textContent = 'Elige dos modelos distintos.'; return; }
  if (!confirmExternal(models, 'el fragmento de audio')) return;
  const use_reference = !!$('asr-reference')?.checked;
  busy = true; button.disabled = true;
  result.innerHTML = '<p role="status"><span class="spinner" aria-hidden="true"></span> Comparando el mismo fragmento… La carga inicial puede tardar; los modelos MLX ausentes se descargarán.</p>';
  try {
    const output = await api(`/api/projects/${pid}/compare-models`, {method:'POST', headers:{'Content-Type':'application/json','X-Studio-Local':'1'}, body:JSON.stringify({segment_start:start,audio_index:audioIndex,language,models,use_reference})});
    if ($("compare-result") !== result) return;
    const reference = output.reference?.length ? `<p class="tiny">Referencia elegida:</p><pre>${output.reference.map(cue => `${esc(time(cue.start))} → ${esc(time(cue.end))} ${esc(cue.original)}`).join('\n')}</pre>` : '';
    result.innerHTML = `<p class="tiny">Fragmento desde ${time(start)} · tiempo de ejecución incluye carga.</p>${reference}<div class="comparison">${models.map(id => {
      const item = output.results[id] || {error:'Sin resultado'};
      const label = id === 'qwen' ? 'Qwen3-ASR · MLX' : id === 'whisper' ? 'Whisper large-v3 · MLX' : id.startsWith('ollama:') ? `${id.slice(7)} · Ollama` : `${id} · externo`;
      const metrics = item.metrics;
      const scoring = metrics ? `<p class="tiny">Diferencias de palabras: ${metrics.word_error_rate === null ? 'no disponible' : `${Math.round(metrics.word_error_rate * 100)}%`} · Coincidencia de intervalos: ${metrics.speech_overlap_f1 === null ? 'no disponible' : `${Math.round(metrics.speech_overlap_f1 * 100)}%`}</p>` : '';
      return `<section><strong>${esc(label)}</strong><span class="tiny"> · ${esc(item.elapsed_seconds ?? '—')} s</span>${item.estimated_timing ? '<p class="tiny">Tiempos aproximados; no se puede medir su precisión.</p>' : ''}${scoring}<pre>${esc(item.error ? `Error: ${item.error}` : item.srt || 'No se detectó voz.')}</pre></section>`;
    }).join('')}</div>`;
    await refreshModels();
  } catch (error) { if ($("compare-result") === result) result.textContent = error.message; }
  finally { busy = false; if ($("compare-models") === button) button.disabled = false; }
}
function bindModelControls(pid) {
  const panel = $("models-controls");
  if (!panel) return;
  panel.addEventListener('toggle', () => { if (panel.open) { refreshModels(); loadAsrComparisonModels(); } });
  $("compare-models").onclick = () => compareModels(pid);
}
