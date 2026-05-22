"""Phase 1: ChatGPT research pipeline — songwriter biography via OpenAI web search."""

import json
import re
import sys

from openai import OpenAI

import config
from research.schemas import (
    ORIGIN_STORY_MIN_WORDS,
    ResearchValidationError,
    validate_research_json,
)

RESEARCH_SYSTEM = (
    "You are researching the biographical origin story of a songwriter for a wisdom book "
    "series. Search the web for accurate, specific biographical detail. "
    "Return only a valid JSON object — no preamble, no markdown fences, no explanation."
)


def _build_prompt(song: str, artist: str, retry: bool = False) -> str:
    if retry:
        preamble = (
            f'The previous search on "{song}" by {artist} returned insufficient biographical '
            f"detail. Search more specifically for:\n"
            f"- The exact circumstances and timeline in which {artist} wrote \"{song}\"\n"
            f"- Documented quotes or statements by {artist} about the song's origin\n"
            f"- Specific life events, losses, or turning points in {artist}'s biography "
            f"around the time of writing\n\n"
        )
    else:
        preamble = f'Research the biographical origin story of "{song}" by {artist}.\n\n'

    return (
        preamble
        + "Return a JSON object with EXACTLY this structure.\n"
        + "IMPORTANT: origin_story MUST be at least 400 words of narrative prose — "
        + "specific events, dates, people, circumstances. Do not summarise. Narrate.\n\n"
        + "{\n"
        + '  "song": "<song title>",\n'
        + '  "artist": "<songwriter or performing artist name>",\n'
        + '  "year_written": <four-digit integer year the song was written>,\n'
        + '  "year_recorded": <four-digit integer year the song was recorded>,\n'
        + '  "origin_story": "<REQUIRED: minimum 400 words of narrative biography — '
        + "the specific story of how this song came to be written: "
        + "where the songwriter was in their life, what was happening around them, "
        + "the specific moment or period that produced the song, "
        + "documented details, named people, real places, "
        + 'real timeline. Do not summarise. Write narrative prose.>",\n'
        + '  "songwriter_hardship": "<the specific difficulty, loss, creative tension, '
        + "or internal struggle that preceded or accompanied writing this song — "
        + 'specific, not generic>",\n'
        + '  "thomas_70_thread": "<where this principle is visible in the songwriter\'s '
        + "own biography — NOT in the lyrics, in the life: "
        + "the thing they had inside them and either brought forth or suppressed, "
        + "and what followed. Minimum 80 words. "
        + 'Named after Gospel of Thomas logion 70>",\n'
        + '  "central_argument": "<one sentence only: the structural argument the song '
        + "makes — not a lyric quote, not a plot summary, the argument the song is making "
        + 'about human experience>",\n'
        + '  "why_it_lasted": "<why this song continues to find listeners across decades — '
        + 'specific, not general. What need does it meet? What truth does it name?>",\n'
        + '  "bio_connection_to_bruce": null,\n'
        + '  "commercial_score": {\n'
        + '    "artist_recognition": <integer 1-10: how widely recognised is this artist>,\n'
        + '    "theme_universality": <integer 1-10: how universally does the theme resonate>,\n'
        + '    "thomas_70_coherence": <integer 1-10: how clearly does Thomas 70 map onto this song>,\n'
        + '    "bio_connection_bonus": 0\n'
        + "  }\n"
        + "}\n\n"
        + "Return only the JSON object. No markdown. No preamble. No trailing text."
    )


def _extract_json(text: str) -> dict:
    text = text.strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    raise ValueError(f"Could not extract JSON from response. First 400 chars:\n{text[:400]}")


def _research_call(client: OpenAI, prompt: str) -> dict:
    """Call gpt-4o-search-preview (live web access) via Chat Completions."""
    response = client.chat.completions.create(
        model="gpt-4o-search-preview",
        messages=[
            {"role": "system", "content": RESEARCH_SYSTEM},
            {"role": "user", "content": prompt},
        ],
        max_tokens=2000,
    )
    raw = response.choices[0].message.content
    return _extract_json(raw)


def _coerce_numeric_fields(data: dict) -> dict:
    for field in ("year_written", "year_recorded"):
        if field in data and not isinstance(data[field], int):
            try:
                data[field] = int(str(data[field])[:4])
            except (ValueError, TypeError):
                data[field] = 0
    score = data.get("commercial_score", {})
    for field in ("artist_recognition", "theme_universality", "thomas_70_coherence", "bio_connection_bonus"):
        if field in score and not isinstance(score[field], int):
            try:
                score[field] = int(score[field])
            except (ValueError, TypeError):
                score[field] = 0
    return data


def run_research(song: str, artist: str) -> dict:
    """
    Research the biographical origin story for a song/artist.
    Returns validated dict matching the research schema.
    Retries with targeted queries if origin_story < 200 words.
    """
    client = OpenAI(api_key=config.OPENAI_API_KEY)

    print(f'  Researching "{song}" by {artist} (web search)...', file=sys.stderr)
    data = _research_call(client, _build_prompt(song, artist))
    data = _coerce_numeric_fields(data)

    origin_words = len(data.get("origin_story", "").split())
    if origin_words < ORIGIN_STORY_MIN_WORDS:
        print(
            f"  origin_story only {origin_words} words — retrying with targeted queries...",
            file=sys.stderr,
        )
        retry_data = _research_call(client, _build_prompt(song, artist, retry=True))
        retry_data = _coerce_numeric_fields(retry_data)
        retry_words = len(retry_data.get("origin_story", "").split())
        if retry_words > origin_words:
            data = retry_data

    validate_research_json(data)
    print(
        f"  Research complete: {len(data['origin_story'].split())} words in origin_story.",
        file=sys.stderr,
    )
    return data
