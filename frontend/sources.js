const DEFAULT_ASR_MODEL = 'ollama:frozenlab/qwen3-asr:1.7b';
function asrModelPicker(project) {
  const previous = asrModelPreference() || project.asr_model || DEFAULT_ASR_MODEL;
  const ollama = previous.startsWith('ollama:');
  return `<label>Modelo <select id="asr-model"><option value="qwen" ${previous === 'qwen' ? 'selected' : ''}>Qwen3-ASR 1.7B · MLX</option><option value="whisper" ${previous === 'whisper' ? 'selected' : ''}>Whisper large-v3 · MLX</option>${ollama ? `<option value="${esc(previous)}" selected data-unavailable="true">${esc(previous.slice(7))} · comprobando Ollama</option>` : previous.includes(':') ? `<option value="${esc(previous)}" selected data-unavailable="true">${esc(previous)} · comprobando proveedor</option>` : ''}</select></label> <button type="button" id="find-ollama-asr">Buscar modelos en Ollama</button><p class="source-note" id="asr-ollama-status">Qwen y Whisper se descargan al primer uso. Ollama utiliza modelos de audio locales ya instalados.</p>${externalModelMarkup('asr')}`;
}
async function loadOllamaAsrModels(pid) {
  const select = $('asr-model'), status = $('asr-ollama-status');
  if (!select || !status) return;
  status.textContent = 'Buscando modelos de audio…';
  try {
    const external = await api('/api/external-models/asr');
    if ($('asr-model') !== select) return;
    const prior = select.value;
    for (const option of [...select.querySelectorAll('option')]) if (/^(openai|openrouter|elevenlabs):/.test(option.value)) option.remove();
    for (const model of external) {
      const option = document.createElement('option'); option.value = model.name; option.textContent = `${model.name} · externo (de pago)`;
      if (option.value === prior) option.selected = true; select.appendChild(option);
    }
    if (/^(openai|openrouter|elevenlabs):/.test(prior) && !external.some(model => model.name === prior)) {
      const option = document.createElement('option'); option.value = prior; option.textContent = `${prior} · clave o modelo no disponible`; option.dataset.unavailable = 'true'; option.selected = true; select.appendChild(option);
    }
  } catch (_) { /* Ollama remains usable if external catalog is unavailable. */ }
  try {
    const models = await api('/api/ollama/asr-models');
    if ($('asr-model') !== select || !detail || detail.project.id !== pid) return;
    const previous = select.value;
    for (const option of [...select.querySelectorAll('option')]) if (option.value.startsWith('ollama:')) option.remove();
    for (const model of models) {
      const option = document.createElement('option');
      option.value = `ollama:${model.name}`;
      option.textContent = `${model.name} · Ollama`;
      if (option.value === previous) option.selected = true;
      select.appendChild(option);
    }
    if (previous.startsWith('ollama:') && !models.some(model => `ollama:${model.name}` === previous)) {
      const option = document.createElement('option');
      option.value = previous; option.textContent = `${previous.slice(7)} · no disponible`; option.dataset.unavailable = 'true'; option.selected = true; select.appendChild(option);
    }
    status.textContent = previous.startsWith('ollama:') && !models.some(model => `ollama:${model.name}` === previous) ? 'El modelo seleccionado no está disponible en Ollama. Instálalo o elige otro modelo y vuelve a buscar.' : 'Ollama: modelos locales con entrada de audio. Su compatibilidad y tiempos deben comprobarse. Los modelos MLX se descargan al elegirlos si faltan.';
  } catch (error) {
    if ($('asr-model') === select) status.textContent = 'No se puede consultar Ollama. Ábrelo y vuelve a buscar.';
  }
  if ($('asr-model') === select) {
    const update = () => { if (/^(openai|openrouter|elevenlabs):/.test(select.value)) status.textContent = 'Servicio externo: se enviará audio a Internet y puede generar costes. Revisa las condiciones del proveedor.'; };
    select.addEventListener('change', update); update();
  }
}
function groupSources(options, projectName = "") {
  const groups = [
    { title: "Pistas del vídeo", items: [] },
    { title: "Junto al vídeo", items: [] },
    { title: "Carpeta de subtítulos", items: [] },
  ];
  let hidden = 0;
  const otherEpisodes = [];
  const episode = (name) => {
    const match = /(?:s(\d{1,2})e(\d{1,3})|(?:^|\D)(\d{1,2})x(\d{1,3}))/i.exec(name);
    return match ? `${Number(match[1] || match[3])}:${Number(match[2] || match[4])}` : null;
  };
  const targetEpisode = episode(projectName);
  for (const option of options) {
    if (!option.supported) { hidden++; continue; }
    const isOther = option.match === false || (option.match === undefined && option.kind === "file" && targetEpisode && episode(option.label) !== targetEpisode);
    if (isOther) { otherEpisodes.push(option); continue; }
    const index = option.kind === "embedded" ? 0 : option.label.includes("/") ? 2 : 1;
    groups[index].items.push(option);
  }
  return { groups: groups.filter(group => group.items.length), hidden, otherEpisodes };
}
function selectedSource() {
  const options = [...document.querySelectorAll('input[name="subtitle-source"]')];
  return options.find(option => option.checked === true)?.value ||
    options.find(option => option.checked === undefined && option.hasAttribute('checked'))?.value || "";
}
function irishModelUnsupported(model) {
  return model === 'qwen' || model === 'whisper' || /^ollama:frozenlab\/qwen3-asr(?::|$)/i.test(model || '');
}
function updateAsrLanguageNotice() {
  const notice = $('asr-language-status');
  if (!notice) return;
  const irish = $('asr-language')?.value === 'Irish';
  notice.hidden = !irish;
  if (!irish) return;
  const model = $('asr-model')?.value || '';
  notice.textContent = irishModelUnsupported(model)
    ? 'Qwen3-ASR y Whisper estándar no admiten gaélico irlandés. Elige un modelo compatible, como ElevenLabs Scribe.'
    : model.startsWith('elevenlabs:')
      ? 'Scribe admite gaélico irlandés; se enviará audio a ElevenLabs y puede generar costes. Revisa la transcripción.'
      : 'Comprueba que el modelo seleccionado admite gaélico irlandés; la compatibilidad depende del proveedor.';
}
function sourceChoices(project) {
  if (project.prefer_asr) {
    const languages = [["", "Detección automática"], ["Romanian", "Rumano"], ["Spanish", "Español"], ["English", "Inglés"], ["Irish", "Gaélico irlandés"], ["Portuguese", "Portugués"], ["French", "Francés"], ["Italian", "Italiano"], ["German", "Alemán"], ["Dutch", "Neerlandés"], ["Japanese", "Japonés"], ["Chinese", "Chino"]];
    return `<div class="source-picker"><h2>Nueva transcripción</h2><p class="source-note">La versión anterior queda guardada en la biblioteca. Puedes elegir otra pista de audio junto al vídeo.</p><div id="subtitle-source" role="radiogroup" aria-label="Fuente de subtítulos"><input type="radio" name="subtitle-source" value="asr" checked hidden><div id="asr-options">${asrModelPicker(project)}<label>Idioma hablado <select id="asr-language">${languages.map(([value,label]) => `<option value="${value}" ${value === (project.asr_language || '') ? 'selected' : ''}>${label}</option>`).join('')}</select></label><p id="asr-language-status" class="source-note" role="status" hidden></p><p class="source-note">Para varios idiomas, usa detección automática. En rumano, revisa los tiempos.</p></div></div><div class="source-cta"><button id="start-project" class="primary">Transcribir</button></div><div id="subtitle-preview" class="subtitle-preview" hidden></div></div>`;
  }
  const {groups, hidden, otherEpisodes} = groupSources(project.subtitle_options || [], project.name);
  const items = groups.flatMap(group => group.items);
  const recommended = items.find(item => item.recommended) || items.find(item => item.kind === 'file' && !item.label.includes('/')) || items.find(item => item.kind === 'file') || items[0];
  const noSources = groups.length === 0;
  const noUsable = noSources || project.prefer_asr;
  const radio = (value, label, checked = false) => `<label class="source-option"><input type="radio" name="subtitle-source" value="${esc(value)}" ${checked ? "checked" : ""}><span>${esc(label)}</span></label>`;
  const descriptions = groups.map(group => `<section class="source-group"><h3>${esc(group.title)}</h3>${group.items.map(item => radio(item.id, item.label + (item.recommended ? " · recomendada" : ""), item.id === recommended?.id)).join("")}</section>`).join("");
  const otherNote = otherEpisodes.length ? `<details class="source-note"><summary>${otherEpisodes.length} ${otherEpisodes.length === 1 ? "subtítulo de otro episodio oculto" : "subtítulos de otros episodios ocultos"}</summary>${otherEpisodes.map(item => `<div>${esc(item.label)}</div>`).join("")}</details>` : "";
  const hiddenNote = hidden ? `<p class="source-note">${hidden === 1 ? '1 pista de imagen oculta: necesita OCR.' : `${hidden} pistas de imagen ocultas: necesitan OCR.`}</p>` : noSources ? '<p class="source-note">No se encontraron subtítulos disponibles.</p>' : '';
  return `<div class="source-picker"><h2>Subtítulos</h2>${project.alternate_source ? '<p class="source-note">Elige y previsualiza otra pista. La versión anterior y sus ediciones siguen en la biblioteca; el vídeo no se copia.</p>' : ''}<div class="source-cta"><button id="start-project" class="primary" ${noUsable ? '' : 'disabled'}>${noUsable ? 'Transcribir' : 'Abrir y revisar'}</button>${noUsable ? "" : '<span class="source-note">Elige una fuente; después podrás revisar o traducir.</span>'}</div><div id="subtitle-source" class="${noSources ? '' : 'source-list-scroll'}" role="radiogroup" aria-label="Fuente de subtítulos">${descriptions}${hiddenNote}${otherNote}<section class="source-group"><h3>${noUsable ? 'Generar subtítulos' : 'Si ninguna sirve'}</h3>${radio('asr','Transcribir el audio',noUsable)}<div id="asr-options" ${noUsable ? '' : 'hidden'}>${asrModelPicker(project)}<label>Idioma hablado <select id="asr-language"><option value="">Detección automática</option><option value="Romanian">Rumano</option><option value="Spanish">Español</option><option value="English">Inglés</option><option value="Irish">Gaélico irlandés</option><option value="Portuguese">Portugués</option><option value="French">Francés</option><option value="Italian">Italiano</option><option value="German">Alemán</option><option value="Dutch">Neerlandés</option><option value="Japanese">Japonés</option><option value="Chinese">Chino</option></select></label><p id="asr-language-status" class="source-note" role="status" hidden></p><p class="source-note">Para varios idiomas, usa detección automática. En rumano, revisa los tiempos.</p></div></section></div>${(project.source_warnings || []).map(w => `<p class="source-note">${esc(w)}</p>`).join('')}<div id="subtitle-preview" class="subtitle-preview" hidden></div></div>`;
}
function updateDraftAction() {
  const button = $("start-project");
  if (!button) return;
  const source = selectedSource();
  button.disabled = !source;
  const hint = document.querySelector('.source-cta .source-note');
  if (hint) hint.hidden = !!source;
  if ($("asr-options")) $("asr-options").hidden = source !== "asr";
  button.textContent = source === "asr" ? "Transcribir" : "Abrir y revisar";
}
