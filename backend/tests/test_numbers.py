from core.numbers import hindi_words, parse_utterance, readback


def test_readback_uses_digits_and_hindi_words() -> None:
    assert hindi_words(700) == "saat sau"
    assert hindi_words(900) == "nau sau"
    assert hindi_words(5500) == "paanch hazaar paanch sau"
    assert readback(700) == "700, saat sau, sahi?"
    assert "pachaas" == hindi_words(50)
    assert "pandrah" == hindi_words(15)


def test_self_correction_keeps_the_last_number() -> None:
    heard = parse_utterance("nau sau machine four pe nahi, saat sau")
    assert heard["value"] == 700
    assert heard["discarded"] == 900
    assert heard["machine"] == "M4"
    assert heard["unit"] == "pcs"

    english = parse_utterance("900 machine 4 pe... no, wait, 700")
    assert english["value"] == 700
    assert english["discarded"] == 900


def test_code_switch_and_confusable_pair_and_unit() -> None:
    mixed = parse_utterance("Machine four pe seven hundred pieces ban gaye")
    assert mixed["value"] == 700
    assert mixed["machine"] == "M4"

    assert parse_utterance("pachaas")["value"] == 50
    assert parse_utterance("pandrah")["value"] == 15

    kilos = parse_utterance("sixty kilo bana")
    assert kilos["value"] == 60
    assert kilos["unit"] == "kg"
