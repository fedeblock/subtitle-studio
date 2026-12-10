"""Compare ASR output with an explicitly chosen subtitle reference."""

import re

from app.subtitles import parse_srt


def _words(text):
    text = re.sub(r"<[^>]*>|\{[^}]*\}", " ", text)
    return re.findall(r"\w+(?:['’]\w+)*", text.casefold(), flags=re.UNICODE)


def _error_rate(reference, hypothesis):
    if not reference:
        return None
    previous = list(range(len(hypothesis) + 1))
    for i, word in enumerate(reference, 1):
        current = [i]
        for j, candidate in enumerate(hypothesis, 1):
            current.append(min(current[-1] + 1, previous[j] + 1, previous[j - 1] + (word != candidate)))
        previous = current
    return previous[-1] / len(reference)


def _intervals(cues, start, end):
    intervals = sorted((max(start, c["start"]), min(end, c["end"])) for c in cues if c["end"] > start and c["start"] < end)
    merged = []
    for left, right in intervals:
        if right <= left:
            continue
        if merged and left <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], right))
        else:
            merged.append((left, right))
    return merged


def compare_to_reference(reference, output, start, end):
    predicted = parse_srt(output.get("srt", ""))
    reference = [c for c in reference if c["end"] > start and c["start"] < end]
    expected_words = _words(" ".join(c["original"] for c in reference))
    actual_words = _words(" ".join(c["original"] for c in predicted))
    ref_intervals = _intervals(reference, start, end)
    out_intervals = _intervals(predicted, start, end)
    ref_duration = sum(right - left for left, right in ref_intervals)
    out_duration = sum(right - left for left, right in out_intervals)
    overlap = sum(max(0, min(b, d) - max(a, c)) for a, b in ref_intervals for c, d in out_intervals)
    f1 = None
    if ref_duration and not output.get("estimated_timing"):
        f1 = 2 * overlap / (ref_duration + out_duration)
    return {"word_error_rate": _error_rate(expected_words, actual_words), "speech_overlap_f1": f1}
