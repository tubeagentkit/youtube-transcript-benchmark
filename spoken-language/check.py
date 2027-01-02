"""Does an API return the language spoken in the video, or a translation of it?

Many talks carry captions in several languages. An API that picks English for you returns the English
captions of a Spanish talk: a valid transcript, but not what the speaker said.

    GYT_API_KEY=... python3 spoken-language/check.py            # prints a summary, writes results/<date>.csv

The language is judged from the returned text (alphabet and common words), not from the language label in the
answer. Each video is asked for three ways: no language, language=original (the API finds out what is spoken), and the
spoken language by name. To test another API, write a function like get_youtube_transcript() below and add it to SERVICES.
"""
import concurrent.futures
import csv
import datetime
import json
import os
import pathlib
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

HERE = pathlib.Path(__file__).parent
ALPHABETS = {"ja": "[\u3040-\u30ff]", "ko": "[\uac00-\ud7af]", "ru": "[\u0400-\u04ff]", "hi": "[\u0900-\u097f]"}
COMMON_WORDS = {
    "en": "the and that you is to of this",
    "de": "und der die das nicht ist wir ein",
    "fr": "et les des que est pas vous une",
    "es": "que los las una por con para el",
    "pt": "que não uma com para você os do",
    "it": "che non una sono per con gli della",
}


def text_language(text):
    """The language a text is written in, among the ten in videos.csv. None for a text too short to judge."""
    if len(text) < 40:
        return None
    for language, letters in ALPHABETS.items():
        if len(re.findall(letters, text)) / len(text) > 0.2:
            return language
    words = re.findall(r"\w+", text.lower())
    share = {language: sum(words.count(w) for w in common.split()) for language, common in COMMON_WORDS.items()}
    best = max(share, key=share.get)
    return best if share[best] else None


def get_youtube_transcript(video_id, language):
    """GetYouTubeTranscript, the hosted API run by this repository's maintainers. language=None sends no language."""
    query = {"v": video_id, **({"language": language} if language else {})}
    request = urllib.request.Request(
        "https://getyoutubetranscript.com/api/v1/transcript?" + urllib.parse.urlencode(query),
        headers={"x-api-key": os.environ["GYT_API_KEY"], "user-agent": "transcript-benchmark/1.0"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        body = json.load(response)
    data = body.get("data", body)
    return data["transcript"], data["language_code"], data.get("original_language")


SERVICES = {"GetYouTubeTranscript": get_youtube_transcript}
ORIGINAL = "original"


def check(job):
    service, video, asked = job
    row = {"service": service, "video_id": video["id"], "spoken": video["spoken"], "asked": asked or "(nothing)"}
    try:
        text, label, says_spoken = SERVICES[service](video["id"], asked)
        found = text_language(text)
        return {**row, "label": label, "says_spoken": says_spoken or "", "text_is": found or "unclear", "words": len(text.split()), "right": found == video["spoken"], "error": ""}
    except urllib.error.HTTPError as error:
        return {**row, "label": "", "says_spoken": "", "text_is": "", "words": 0, "right": False, "error": f"http_{error.code}"}
    except Exception as error:
        return {**row, "label": "", "says_spoken": "", "text_is": "", "words": 0, "right": False, "error": type(error).__name__}


def main():
    if not os.environ.get("GYT_API_KEY"):
        sys.exit("Set GYT_API_KEY first.")
    videos = list(csv.DictReader(open(HERE / "videos.csv", encoding="utf-8")))
    jobs = [(service, video, asked) for service in SERVICES for mode in (None, ORIGINAL, "by name") for video in videos for asked in [video["spoken"] if mode == "by name" else mode]]
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(check, jobs))
    target = HERE / "results" / f"{datetime.datetime.now(datetime.timezone.utc).date()}.csv"
    with open(target, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for service in SERVICES:
        for name, asked_this_way in (("no language named", lambda asked: asked == "(nothing)"), ("language=original", lambda asked: asked == ORIGINAL), ("spoken language named", lambda asked: asked not in ("(nothing)", ORIGINAL))):
            group = [r for r in rows if r["service"] == service and asked_this_way(r["asked"])]
            print(f"{service}, {name}: {sum(r['right'] for r in group)} of {len(group)}", [f"{r['video_id']} {r['spoken']}->{r['text_is'] or r['error']}" for r in group if not r["right"]])


if __name__ == "__main__":
    main()
