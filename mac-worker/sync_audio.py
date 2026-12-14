"""Speech evidence for ffsubsync without modifying the source media."""

import re
import subprocess
import threading
from bisect import bisect_left
from statistics import median


def create_voice_reference(source, audio_index, output):
    import numpy as np
    import webrtcvad

    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-i", str(source), "-map", f"0:{int(audio_index)}", "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "pipe:1"]
    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    expired = threading.Event()
    def stop():
        expired.set()
        process.kill()
    timer = threading.Timer(1800, stop)
    timer.daemon = True
    timer.start()
    frames = []
    vad = webrtcvad.Vad(3)
    try:
        while True:
            data = process.stdout.read(960 * 100)
            if not data:
                break
            frames.extend(vad.is_speech(data[i:i + 960], 16000)
                          for i in range(0, len(data) - 959, 960))
        code = process.wait()
        if expired.is_set():
            raise subprocess.TimeoutExpired(cmd, 1800)
        if code:
            raise subprocess.CalledProcessError(code, cmd)
    finally:
        timer.cancel()
        process.stdout.close()
        if process.poll() is None:
            process.kill()
            process.wait()
    if not frames or not any(frames):
        raise ValueError("No se detectó voz suficiente para sincronizar")
    np.save(output, np.repeat(np.asarray(frames, dtype=np.uint8), 3))


def validate_sync_offset(original, aligned, limit=60):
    pattern = r"(?m)^(\d+):(\d{2}):(\d{2})[,.](\d{3})\s*-->"
    def timestamps(text):
        return [int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000
                for h, m, s, ms in re.findall(pattern, text)]
    before, after = timestamps(original), timestamps(aligned)
    if not before or len(before) != len(after):
        raise ValueError("La sincronización no devolvió todos los segmentos")
    offset = median(b - a for a, b in zip(before, after))
    if abs(offset) >= limit - 1:
        raise ValueError("No se encontró una sincronización fiable; revisa el audio o ajusta los tiempos manualmente")
    return offset


def consensus_offset(offsets):
    if len(offsets) < 3 or max(offsets) - min(offsets) > 0.5 or any(abs(x) >= 19 for x in offsets):
        raise ValueError("No se encontró una sincronización fiable; revisa el audio o ajusta los tiempos manualmente")
    return median(offsets)


def shift_subtitles(text, offset):
    stamp = r"(\d+):(\d{2}):(\d{2})[,.](\d{3})"
    def shift(match):
        h, m, s, ms = map(int, match.groups())
        value = round((h * 3600 + m * 60 + s + ms / 1000 + offset) * 1000)
        if value < 0:
            raise ValueError("El ajuste produciría tiempos negativos")
        hours, value = divmod(value, 3600000)
        minutes, value = divmod(value, 60000)
        seconds, millis = divmod(value, 1000)
        return f"{hours:02}:{minutes:02}:{seconds:02},{millis:03}"
    return '\n'.join(re.sub(stamp, shift, line) if '-->' in line else line for line in text.split('\n'))


def window_offset(original, aligned):
    pattern = r'(?m)^(\d+):(\d{2}):(\d{2})[,.](\d{3})\s*-->[^\n]*\n(.*)'
    def cues(text):
        result = []
        for block in re.split(r'\n\s*\n', text.strip().replace('\r\n', '\n')):
            match = re.search(pattern, block, flags=re.DOTALL)
            if match:
                h, m, s, ms = map(int, match.groups()[:4])
                result.append((h * 3600 + m * 60 + s + ms / 1000, match.group(5).strip()))
        return result
    before, after = cues(original), cues(aligned)
    if len(after) < max(3, len(before) // 2):
        raise ValueError("No se encontró una sincronización fiable")
    offsets, cursor = [], 0
    for time, text in after:
        while cursor < len(before) and before[cursor][1] != text:
            cursor += 1
        if cursor == len(before):
            raise ValueError("No se encontró una sincronización fiable")
        offsets.append(time - before[cursor][0])
        cursor += 1
    if max(offsets) - min(offsets) > 0.1:
        raise ValueError("No se encontró una sincronización fiable")
    return median(offsets)


def recover_dense_sync(original, voice_path, tmp, executable):
    """Use nearby, overlapping speech-rich windows only if all offsets agree."""
    try:
        import numpy as np
        voice = np.load(voice_path)
    except (ImportError, OSError, ValueError) as exc:
        raise ValueError("No se encontró una sincronización fiable") from exc
    blocks = re.split(r'\n\s*\n', original.strip().replace('\r\n', '\n'))
    pattern = r'(?m)^(\d+):(\d{2}):(\d{2})[,.](\d{3})\s*-->'
    cues = []
    for block in blocks:
        match = re.search(pattern, block)
        if match:
            h, m, s, ms = map(int, match.groups())
            cues.append((h * 3600 + m * 60 + s + ms / 1000, block))
    if len(cues) < 3:
        raise ValueError("No se encontró una sincronización fiable")
    cues.sort(key=lambda item: item[0])
    starts = [item[0] for item in cues]
    best_index = max(range(len(cues)), key=lambda i: bisect_left(starts, starts[i] + 52) - i)
    best = cues[best_index][0]
    base = max(0, best - 6)
    offsets = []
    for index, adjustment in enumerate((0, 2.5, 5)):
        start = base + adjustment
        end = min(start + 60, len(voice) / 100)
        selected = [(t, block) for t, block in cues if start <= t and t < end - 4]
        if len(selected) < 3 or end - start < 15:
            continue
        segment_voice = tmp / f'voice-{index}.npy'
        segment_input = tmp / f'input-{index}.srt'
        segment_output = tmp / f'output-{index}.srt'
        np.save(segment_voice, voice[round(start * 100):round(end * 100)])
        segment_input.write_text(shift_subtitles('\n\n'.join(block for _, block in selected) + '\n', -start), encoding='utf-8')
        result = subprocess.run([str(executable), str(segment_voice), '-i', str(segment_input), '-o', str(segment_output), '--no-fix-framerate', '--max-offset-seconds', '20'], capture_output=True, text=True, timeout=1800, check=False)
        if result.returncode or not segment_output.is_file():
            continue
        offsets.append(window_offset(segment_input.read_text(encoding='utf-8'), segment_output.read_text(encoding='utf-8-sig')))
    return shift_subtitles(original, consensus_offset(offsets))
