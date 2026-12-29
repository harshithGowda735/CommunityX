from dataclasses import dataclass, field
import re
from typing import Any


@dataclass(frozen=True)
class StructuredIntent:
    action_type: str
    arguments: dict[str, Any] = field(default_factory=dict)
    needs_clarification: bool = False
    clarification_prompt: str | None = None
    requires_confirmation: bool = False
    language: str = "en-IN"


def _detect_language(text: str) -> str:
    if any("\u0c80" <= ch <= "\u0cff" for ch in text):
        return "kn"
    if any("\u0900" <= ch <= "\u097f" for ch in text):
        return "hi"
    return "en-IN"


def parse_everyday_intent(text: str, caregiver_name: str | None = None) -> StructuredIntent | None:
    """Parse Kannada, Hindi, or English everyday voice requests into structured intents.

    Strictly excludes messaging/payment/booking intents (out of Gate 4 scope).
    """
    cleaned = text.strip()
    low = cleaned.lower()
    lang = _detect_language(cleaned)
    who = caregiver_name or "your family"

    # 1. Stop music (EN / KN / HI — generous matching for noisy playback STT)
    if re.search(r"\bstop\b", low) or any(
        p in low
        for p in (
            "turn off",
            "close youtube",
            "close music",
            "quit music",
            "enough music",
            "ನಿಲ್ಲಿಸು",
            "ನಿಲ್ಲಿಸಿ",
            "ನಿಲ್ಲು",
            "बंद करो",
            "बंद कर",
            "रोको",
            "band karo",
            "bas karo",
        )
    ):
        return StructuredIntent(action_type="music.stop", language=lang)

    # 2. Pause music
    if any(p in low for p in ("pause the music", "pause music", "pause song", "pause playing")):
        return StructuredIntent(action_type="music.pause", language=lang)

    # 3. Play devotional / music (EN / KN / HI)
    play_triggers = (
        "play ",
        "listen to",
        "bhajan",
        "भजन",
        "ಭಜನೆ",
        "ಹಾಕು",
        "ಬಜಿಸು",
        "ಬಾಜಿಸು",
        "बजाओ",
        "सुनाओ",
        "music",
        "song",
        "गाना",
        "ಹಾಡು",
    )
    if any(t in low for t in play_triggers):
        query = re.sub(
            r"^.*?\b(play|put on|listen to)\s+(a|an|the|some)?\s*",
            "",
            cleaned,
            count=1,
            flags=re.IGNORECASE,
        ).strip(" .?!")
        # Ambiguous generic request -> ask clarification
        if query.lower() in ("music", "a song", "song", "some music", "anything", "something", "gaana", ""):
            return StructuredIntent(
                action_type="music.play",
                arguments={"query": "devotional music"},
                needs_clarification=True,
                clarification_prompt="What would you like to hear, Amma? For example, a Hanuman bhajan or peaceful devotional music.",
                language=lang,
            )
        category = "devotional" if any(k in low for k in ("bhajan", "hanuman", "shiva", "krishna", "devotional", "aarti", "mantra", "भजन", "ಭಜನೆ")) else "music"
        return StructuredIntent(
            action_type="music.play",
            arguments={"query": query, "category": category},
            language=lang,
        )

    # 4. Call son/daughter (always consequential -> requires explicit confirmation)
    if any(
        p in low
        for p in (
            "talk to my son",
            "talk to my daughter",
            "call my son",
            "call my daughter",
            "i want to talk to",
            "ಕಾಲ್ ಮಾಡು",
            "ಮಾತಾಡಬೇಕು",
            "कॉल करो",
            "बात करनी है",
        )
    ):
        return StructuredIntent(
            action_type="family.call_request",
            arguments={"target": who},
            requires_confirmation=True,
            language=lang,
        )

    # 5. General everyday help
    if any(
        p in low
        for p in (
            "help me",
            "can you help",
            "need help",
            "ಸಹಾಯ",
            "मदद",
        )
    ):
        return StructuredIntent(
            action_type="assistant.help",
            arguments={"topic": cleaned[:120]},
            language=lang,
        )

    return None
