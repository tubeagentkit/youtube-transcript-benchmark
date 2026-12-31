import csv
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "spoken-language"))

import check  # noqa: E402

SAMPLES = {
    "en": "The first thing that you need to know is that this is one of the best ideas of the year.",
    "de": "Das ist nicht so einfach, und wir wissen, dass die Antwort der Frage ein Problem ist.",
    "fr": "Et vous savez que les gens ne sont pas des machines, c'est une question de regard.",
    "es": "Por eso los datos que tienen para vigilar las calles son una amenaza con el tiempo.",
    "pt": "Você não sabe, mas os dados do mundo são uma coisa que não acaba com o tempo para ninguém.",
    "it": "Non sono parole che una persona usa per parlare con gli amici della scuola.",
    "ja": "新しいアイデアのつくり方についてお話しします。これはとても大切なことだと思っています。よろしくお願いします。",
    "ko": "오늘은 막걸리에 대해서 이야기를 해 보려고 합니다. 여러분은 막걸리를 좋아하십니까? 저는 정말 좋아합니다.",
    "ru": "Сегодня мы поговорим о русском языке, потому что это очень интересная и важная тема.",
    "hi": "नमस्ते दोस्तों, आज मैं आपको अपनी कहानी सुनाने वाला हूँ और यह बहुत खास कहानी है।",
}


def test_every_language_in_the_sample_is_recognised():
    assert {language: check.text_language(text) for language, text in SAMPLES.items()} == {language: language for language in SAMPLES}


def test_short_or_wordless_text_is_not_guessed():
    assert check.text_language("[Music]") is None
    assert check.text_language("12345 " * 20) is None


def test_the_video_list_uses_only_languages_the_check_knows():
    videos = list(csv.DictReader(open(ROOT / "spoken-language" / "videos.csv", encoding="utf-8")))
    assert len(videos) == 20
    assert {video["spoken"] for video in videos} <= set(SAMPLES)
