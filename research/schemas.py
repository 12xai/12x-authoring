"""JSON schema definition and validation for Phase 1 research output."""

RESEARCH_SCHEMA = {
    "song": str,
    "artist": str,
    "year_written": int,
    "year_recorded": int,
    "origin_story": str,
    "songwriter_hardship": str,
    "thomas_70_thread": str,
    "central_argument": str,
    "why_it_lasted": str,
    "bio_connection_to_bruce": (str, type(None)),
    "commercial_score": dict,
}

COMMERCIAL_SCORE_SCHEMA = {
    "artist_recognition": int,
    "theme_universality": int,
    "thomas_70_coherence": int,
    "bio_connection_bonus": int,
}

ORIGIN_STORY_MIN_WORDS = 200


class ResearchValidationError(ValueError):
    pass


def validate_research_json(data: dict) -> None:
    """Validate research JSON against schema. Raises ResearchValidationError on failure."""
    if not isinstance(data, dict):
        raise ResearchValidationError("Research output must be a JSON object.")

    for field, expected_type in RESEARCH_SCHEMA.items():
        if field not in data:
            raise ResearchValidationError(f"Missing required field: '{field}'")
        if isinstance(expected_type, tuple):
            if not isinstance(data[field], expected_type):
                raise ResearchValidationError(
                    f"Field '{field}' must be one of {expected_type}, got {type(data[field])}"
                )
        else:
            if not isinstance(data[field], expected_type):
                raise ResearchValidationError(
                    f"Field '{field}' must be {expected_type}, got {type(data[field])}"
                )

    score = data["commercial_score"]
    for field, expected_type in COMMERCIAL_SCORE_SCHEMA.items():
        if field not in score:
            raise ResearchValidationError(f"Missing commercial_score field: '{field}'")
        if not isinstance(score[field], expected_type):
            try:
                data["commercial_score"][field] = expected_type(score[field])
            except (TypeError, ValueError):
                raise ResearchValidationError(
                    f"commercial_score.{field} must be {expected_type}"
                )

    for score_field in ("artist_recognition", "theme_universality", "thomas_70_coherence"):
        val = data["commercial_score"][score_field]
        if not (1 <= val <= 10):
            raise ResearchValidationError(
                f"commercial_score.{score_field} must be 1–10, got {val}"
            )

    bonus = data["commercial_score"]["bio_connection_bonus"]
    if bonus not in (0, 2):
        raise ResearchValidationError(
            f"commercial_score.bio_connection_bonus must be 0 or 2, got {bonus}"
        )

    origin_words = len(data["origin_story"].split())
    if origin_words < ORIGIN_STORY_MIN_WORDS:
        raise ResearchValidationError(
            f"origin_story too short: {origin_words} words (minimum {ORIGIN_STORY_MIN_WORDS})"
        )

    if not data.get("thomas_70_thread", "").strip():
        raise ResearchValidationError("thomas_70_thread must not be empty")


def commercial_score_total(data: dict) -> int:
    s = data["commercial_score"]
    return (
        s["artist_recognition"]
        + s["theme_universality"]
        + s["thomas_70_coherence"]
        + s["bio_connection_bonus"]
    )


def effective_score(data: dict) -> float:
    """
    Convert raw scores to a 0–100 scale matching the brief's thresholds (85+/70–84/below 70).
    Base: (recognition + universality + coherence) / 30 * 100, plus bio bonus points.
    """
    s = data["commercial_score"]
    base = (s["artist_recognition"] + s["theme_universality"] + s["thomas_70_coherence"]) / 30 * 100
    return round(base + s["bio_connection_bonus"], 1)


def format_routing_recommendation(data: dict) -> str:
    score = effective_score(data)
    if score >= 85:
        return "trade_first"
    elif score >= 70:
        return "gift_first"
    else:
        return "reconsider"
