"""Automated tests for Medicine Reminders & Dosage Safety (API layer).

Uses synthetic in-memory Reminder objects inside tests only — no fake prescription
records exist in production code or migrations.
"""

from datetime import UTC, datetime
import uuid

import pytest
from pydantic import ValidationError

from gate2_router import _evaluate_medication_instructions
from models import Reminder
from schemas import ReminderCreate, ReminderVoiceEventCreate


def _make_reminder(
    *,
    title: str = "Morning medicine",
    category: str = "medication",
    status: str = "scheduled",
    medicine_name: str | None = None,
    prescribed_dosage: str | None = None,
    tablet_quantity: str | None = None,
    meal_timing: str | None = None,
    prescription_confirmed: bool = False,
    prescription_instructions: str | None = None,
) -> Reminder:
    now = datetime.now(UTC)
    return Reminder(
        id=uuid.uuid4(),
        mother_id=uuid.uuid4(),
        created_by_id=uuid.uuid4(),
        title=title,
        category=category,
        scheduled_at=now,
        timezone="Asia/Kolkata",
        recurrence_rule="daily",
        status=status,
        medicine_name=medicine_name,
        prescribed_dosage=prescribed_dosage,
        tablet_quantity=tablet_quantity,
        meal_timing=meal_timing,
        prescription_confirmed=prescription_confirmed,
        prescription_instructions=prescription_instructions,
        created_at=now,
        updated_at=now,
    )


def test_confirmed_dosage_instruction_returned():
    rem = _make_reminder(
        title="Morning medicine",
        medicine_name="TestMed A",
        prescribed_dosage="dose-x",
        tablet_quantity="qty-x",
        meal_timing="before_food",
        prescription_confirmed=True,
    )
    out = _evaluate_medication_instructions([rem], query="How many tablets of TestMed A should I take?")
    assert out.status == "confirmed"
    assert out.safe_to_repeat is True
    assert out.medicine_name == "TestMed A"
    assert out.prescribed_dosage == "dose-x"
    assert out.tablet_quantity == "qty-x"
    assert out.meal_timing == "before_food"
    assert "before food" in out.message.lower()


def test_unconfirmed_prescription_treated_as_missing():
    rem = _make_reminder(
        medicine_name="TestMed A",
        prescribed_dosage="dose-x",
        tablet_quantity="qty-x",
        meal_timing="before_food",
        prescription_confirmed=False,
    )
    out = _evaluate_medication_instructions([rem], query="How many tablets should I take?")
    assert out.status == "missing"
    assert out.safe_to_repeat is False
    assert out.prescribed_dosage is None
    assert out.tablet_quantity is None


def test_missing_dosage_and_quantity_returns_missing():
    rem = _make_reminder(
        medicine_name="TestMed B",
        meal_timing="before_food",
        prescription_confirmed=True,
    )
    out = _evaluate_medication_instructions([rem], query="How many tablets?")
    assert out.status == "missing"
    assert out.safe_to_repeat is False


def test_conflicting_dosage_records_blocked():
    r1 = _make_reminder(
        medicine_name="TestMed C",
        tablet_quantity="qty-a",
        meal_timing="before_food",
        prescription_confirmed=True,
    )
    r2 = _make_reminder(
        medicine_name="TestMed C",
        tablet_quantity="qty-b",
        meal_timing="after_food",
        prescription_confirmed=True,
    )
    out = _evaluate_medication_instructions([r1, r2], query="How many tablets of TestMed C?")
    assert out.status == "conflicting"
    assert out.safe_to_repeat is False
    assert out.tablet_quantity is None
    assert "conflicting" in out.message.lower()


def test_multiple_distinct_medicines_return_ambiguous():
    r1 = _make_reminder(
        medicine_name="TestMed Alpha",
        tablet_quantity="qty-a",
        prescription_confirmed=True,
    )
    r2 = _make_reminder(
        medicine_name="TestMed Beta",
        tablet_quantity="qty-b",
        prescription_confirmed=True,
    )
    out = _evaluate_medication_instructions([r1, r2], query="How many tablets should I take?")
    assert out.status == "ambiguous"
    assert out.safe_to_repeat is False


def test_meal_timing_validation_rejects_invalid_value():
    with pytest.raises(ValidationError):
        ReminderCreate(
            mother_id=uuid.uuid4(),
            title="Medicine",
            category="medication",
            scheduled_at=datetime.now(UTC),
            meal_timing="empty_stomach_invalid",  # type: ignore[arg-type]
        )


def test_voice_event_supports_medicine_taken_distinct_from_acknowledged():
    ack = ReminderVoiceEventCreate(event_type="reminder.acknowledged")
    taken = ReminderVoiceEventCreate(event_type="reminder.medicine_taken")
    assert ack.event_type == "reminder.acknowledged"
    assert taken.event_type == "reminder.medicine_taken"
