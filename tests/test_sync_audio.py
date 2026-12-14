import pytest


def test_dense_window_consensus_rejects_unstable_offsets():
    from sync_audio import consensus_offset

    assert consensus_offset([-4.33, -4.37, -4.33]) == pytest.approx(-4.33)
    with pytest.raises(ValueError, match='fiable'):
        consensus_offset([-4.3, 5.8, -9.9])
    with pytest.raises(ValueError, match='fiable'):
        consensus_offset([19.9, 20.0, 19.8])


def test_shift_subtitles_preserves_text_and_rejects_negative_time():
    from sync_audio import shift_subtitles

    source = '1\n00:00:06,250 --> 00:00:09,500\n<i>Hola</i>\n'
    assert shift_subtitles(source, -4.0) == '1\n00:00:02,250 --> 00:00:05,500\n<i>Hola</i>\n'
    with pytest.raises(ValueError, match='negativos'):
        shift_subtitles(source, -10)


def test_window_offset_ignores_only_boundary_cues_dropped_for_calibration():
    from sync_audio import window_offset
    original = '1\n00:00:01,000 --> 00:00:02,000\nuno\n\n2\n00:00:05,000 --> 00:00:06,000\ndos\n\n3\n00:00:07,000 --> 00:00:08,000\ntres\n\n4\n00:00:09,000 --> 00:00:10,000\ncuatro\n'
    shifted = '1\n00:00:02,000 --> 00:00:03,000\ndos\n\n2\n00:00:04,000 --> 00:00:05,000\ntres\n\n3\n00:00:06,000 --> 00:00:07,000\ncuatro\n'
    assert window_offset(original, shifted) == pytest.approx(-3)
