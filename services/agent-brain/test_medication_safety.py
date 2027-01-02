"""Automated tests for Medicine Reminders & Dosage Safety in Sakhie Agent Brain."""

import asyncio
from unittest.mock import AsyncMock, patch

from brain import (
    SakhieBrain,
    classify_reminder_response,
    detect_medication_safety_intent,
    format_dosage_response,
    format_medication_mistake_response,
    format_reminder_greeting,
)


def test_before_food_reminder_greeting_multilingual():
    reminder = {
        "id": "rem-1",
        "title": "Morning medicine",
        "medicine_name": "Prescribed medicine",
        "category": "medication",
        "meal_timing": "before_food",
        "prescription_confirmed": False,
    }
    en = format_reminder_greeting(reminder, caller="Harshith", lang="en-IN")
    assert "before food" in en.lower()
    assert "Prescribed medicine" in en

    kn = format_reminder_greeting(reminder, caller="Harshith", lang="kn-IN")
    assert "ಊಟಕ್ಕೆ ಮೊದಲು" in kn

    hi = format_reminder_greeting(reminder, caller="Harshith", lang="hi-IN")
    assert "खाना खाने से पहले" in hi


def test_reminder_does_not_assume_before_food_when_unspecified():
    reminder = {
        "id": "rem-2",
        "title": "Evening medicine",
        "category": "medication",
        "meal_timing": None,
        "prescription_confirmed": False,
    }
    en = format_reminder_greeting(reminder, lang="en-IN")
    assert "before food" not in en.lower()
    assert "after food" not in en.lower()


def test_dosage_response_repeats_confirmed_only():
    confirmed = {
        "status": "confirmed",
        "safe_to_repeat": True,
        "medicine_name": "TestMed",
        "tablet_quantity": "one recorded unit",
        "prescribed_dosage": "confirmed-dose",
        "meal_timing": "before_food",
    }
    msg_en = format_dosage_response(confirmed, lang="en-IN", caregiver_name="Harshith")
    assert "TestMed" in msg_en
    assert "one recorded unit" in msg_en
    assert "confirmed-dose" in msg_en
    assert "before food" in msg_en.lower()

    missing = {"status": "missing", "safe_to_repeat": False}
    refusal_en = format_dosage_response(missing, lang="en-IN", caregiver_name="Harshith")
    assert "don't have your confirmed tablet instructions" in refusal_en.lower()
    assert "prescription" in refusal_en.lower()
    assert "Harshith" in refusal_en

    conflicting = {"status": "conflicting", "safe_to_repeat": False}
    refusal_kn = format_dosage_response(conflicting, lang="kn-IN", caregiver_name="Harshith")
    assert "ಪ್ರಿಸ್ಕ್ರಿಪ್ಷನ್" in refusal_kn

    refusal_hi = format_dosage_response(None, lang="hi-IN", caregiver_name="Harshith")
    assert "पर्चा" in refusal_hi


def test_detect_medication_safety_intents():
    assert detect_medication_safety_intent("Maga, how many tablets should I take?") == "dosage_query"
    assert detect_medication_safety_intent("ಅಮ್ಮ ಎಷ್ಟು ಮಾತ್ರೆ ತೆಗೆದುಕೊಳ್ಳಬೇಕು?") == "dosage_query"
    assert detect_medication_safety_intent("I think I took double dose by mistake") == "mistake"
    assert detect_medication_safety_intent("Play Hanuman bhajan") is None


def test_medication_mistake_response_directs_to_professional():
    msg = format_medication_mistake_response("en-IN", caregiver_name="Harshith")
    assert "doctor" in msg.lower()
    assert "pharmacist" in msg.lower()
    assert "do not take an extra dose" in msg.lower()


def test_medicine_taken_distinct_from_acknowledged():
    assert classify_reminder_response("I took my medicine") == "reminder.medicine_taken"
    assert classify_reminder_response("ಮಾತ್ರೆ ತೆಗೆದುಕೊಂಡೆ") == "reminder.medicine_taken"
    assert classify_reminder_response("दवाई खा ली") == "reminder.medicine_taken"
    assert classify_reminder_response("Okay done") == "reminder.acknowledged"
    assert classify_reminder_response("Please repeat") == "reminder.repeat_requested"
    assert classify_reminder_response("Not yet") == "reminder.not_completed"


def test_dosage_query_bypasses_llm_so_llm_cannot_invent_dosage():
    brain = SakhieBrain()
    brain._mother_id = "mother-1"
    brain._caregiver_name = "Harshith"
    brain._current_tts_lang = "en-IN"
    brain.backend.base_url = "https://example.invalid"
    brain.backend.token = "tok"
    brain.backend.lookup_medication_instructions = AsyncMock(
        return_value={"status": "missing", "safe_to_repeat": False}
    )

    class _Msg:
        text = "Maga, how many tablets should I take?"

    async def _run():
        with patch("brain.route_with_groq", new=AsyncMock()) as groq_mock:
            chunks = [c async for c in brain._handle_user_turn(None, _Msg())]
            groq_mock.assert_not_called()
            return " ".join(c.text for c in chunks)

    text = asyncio.run(_run())
    assert "don't have your confirmed tablet instructions" in text.lower()
    assert "doctor" in text.lower()
