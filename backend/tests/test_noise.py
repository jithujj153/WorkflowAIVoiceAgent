from pathlib import Path

from eval.mix_noise import mix, rms


def test_snr_scale_matches_the_formula() -> None:
    speech = [1.0, -1.0, 1.0, -1.0]
    noise = [1.0, 1.0, 1.0, 1.0]
    assert abs(rms(speech) - 1) < 1e-9
    assert mix(speech, noise, 0)[0] == 2
    assert abs(mix(speech, noise, 20)[0] - 1.1) < 1e-9


def test_tuning_list_is_fifteen_and_separate_from_the_empty_test_set() -> None:
    root = Path(__file__).resolve().parents[2]
    lines = [
        line.strip()
        for line in (root / "eval" / "tuning_utterances.txt").read_text().splitlines()
        if line.strip()
    ]
    assert len(lines) == 15
    assert len(set(lines)) == 15
    assert list((root / "eval" / "audio" / "test").glob("*.wav")) == []
