/* Decode only the requested AVI windows; no complete video copy is created. */
function configureAviPreview(video, projectId) {
  const Media = window.MediaSource;
  const type = 'video/mp4; codecs="avc1.42E01F"';
  const message = document.getElementById('media-error');
  let disposed = false, mediaSource, sourceBuffer, objectUrl, duration = 0;
  let appendQueue = Promise.resolve();
  const pending = new Map();
  const fail = error => {
    if (disposed || error?.name === 'AbortError') return;
    if (message) { message.hidden = false; message.textContent = `No se pudo previsualizar el AVI: ${error.message}`; }
  };
  if (!Media || !Media.isTypeSupported(type)) {
    fail(new Error('el navegador no admite vídeo H.264 por fragmentos.'));
    return () => {};
  }
  mediaSource = new Media();
  objectUrl = URL.createObjectURL(mediaSource);
  video.src = objectUrl;
  const buffered = time => {
    if (!sourceBuffer) return false;
    for (let i=0; i<sourceBuffer.buffered.length; i++)
      if (time >= sourceBuffer.buffered.start(i) && time < sourceBuffer.buffered.end(i) - 0.02) return true;
    return false;
  };
  function updateBuffer(action) {
    return new Promise((resolve, reject) => {
      if (disposed) return resolve();
      const done = () => { sourceBuffer.removeEventListener('error', failed); resolve(); };
      const failed = () => { sourceBuffer.removeEventListener('updateend', done); reject(new Error('el navegador no pudo decodificar el fragmento.')); };
      sourceBuffer.addEventListener('updateend', done, {once:true});
      sourceBuffer.addEventListener('error', failed, {once:true});
      try { action(); }
      catch (error) { sourceBuffer.removeEventListener('updateend', done); sourceBuffer.removeEventListener('error', failed); reject(error); }
    });
  }
  async function append(bytes, start) {
    await updateBuffer(() => { sourceBuffer.timestampOffset = start; sourceBuffer.appendBuffer(bytes); });
    if (disposed) return;
    const now = Math.max(0, video.currentTime || 0), before = Math.max(0, now - 30), after = Math.min(duration, now + 40);
    if (before > 0 && sourceBuffer.buffered.length && sourceBuffer.buffered.start(0) < before)
      await updateBuffer(() => sourceBuffer.remove(0, before));
    if (after < duration && sourceBuffer.buffered.length && sourceBuffer.buffered.end(sourceBuffer.buffered.length - 1) > after)
      await updateBuffer(() => sourceBuffer.remove(after, duration));
  }
  function requestSegment(start) {
    if (disposed || start < 0 || start >= duration || pending.has(start) || buffered(Math.min(start + 0.1, duration - 0.001))) return;
    const controller = new AbortController();
    pending.set(start, controller);
    fetch(`/api/projects/${projectId}/preview-segment?start=${start}`, {signal:controller.signal})
      .then(async response => {
        if (!response.ok) throw new Error(`error HTTP ${response.status}`);
        const bytes = await response.arrayBuffer();
        appendQueue = appendQueue.catch(() => {}).then(() => controller.signal.aborted ? undefined : append(bytes, start));
        return appendQueue;
      }).catch(fail).finally(() => pending.delete(start));
  }
  function seek() {
    if (!sourceBuffer || disposed) return;
    const start = Math.floor(Math.max(0, video.currentTime || 0) / 10) * 10;
    for (const [at, controller] of pending) if (Math.abs(at - start) > 10) controller.abort();
    requestSegment(start);
    requestSegment(start + 10);
  }
  mediaSource.addEventListener('sourceopen', async () => {
    try {
      const info = await api(`/api/projects/${projectId}/preview-meta`);
      if (disposed) return;
      duration = Number(info.duration);
      if (!Number.isFinite(duration) || duration <= 0) throw new Error('duración no disponible.');
      sourceBuffer = mediaSource.addSourceBuffer(type);
      mediaSource.duration = duration;
      seek();
    } catch (error) { fail(error); }
  }, {once:true});
  video.addEventListener('seeking', seek);
  video.addEventListener('timeupdate', seek);
  return () => {
    disposed = true;
    video.removeEventListener('seeking', seek);
    video.removeEventListener('timeupdate', seek);
    for (const controller of pending.values()) controller.abort();
    URL.revokeObjectURL(objectUrl);
  };
}
