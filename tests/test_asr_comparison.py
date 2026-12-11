from app.asr_comparison import compare_to_reference


def test_comparison_measures_word_errors_and_speech_overlap():
    reference = [{"start": 10.0, "end": 12.0, "original": "Hola mundo"}]
    output = {"srt": "1\n00:00:11,000 --> 00:00:13,000\nHola amigo\n"}
    metrics = compare_to_reference(reference, output, 0, 30)
    assert metrics["word_error_rate"] == 0.5
    assert metrics["speech_overlap_f1"] == 0.5


def test_approximate_timings_are_never_reported_as_precise():
    reference = [{"start": 10.0, "end": 12.0, "original": "Hola"}]
    output = {"srt": "1\n00:00:00,000 --> 00:00:30,000\nHola\n", "estimated_timing": True}
    metrics = compare_to_reference(reference, output, 0, 30)
    assert metrics["word_error_rate"] == 0
    assert metrics["speech_overlap_f1"] is None


def test_no_reference_text_or_no_speech_does_not_produce_false_scores():
    metrics = compare_to_reference([], {"srt": ""}, 0, 30)
    assert metrics["word_error_rate"] is None
    assert metrics["speech_overlap_f1"] is None


def test_timing_merges_overlaps_and_clips_to_same_fragment():
    reference = [{"start": 29.0, "end": 32.0, "original": "hola"}, {"start": 31.0, "end": 34.0, "original": "mundo"}]
    output = {"srt": "1\n00:00:30,000 --> 00:00:32,000\nhola\n\n2\n00:00:31,000 --> 00:00:34,000\nmundo\n"}
    assert compare_to_reference(reference, output, 30, 60)["speech_overlap_f1"] == 1
