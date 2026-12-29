import asyncio

from voqalize.conformance import (
    DirectConnection,
    VoqalizeDriver,
    brain_server,
    generate_keypair,
    mint_voqalize_token,
)

from brain import (
    SakhieBrain,
    classify_memory_confirmation,
    classify_reminder_response,
    extract_memory_candidate,
    is_memory_query,
)


def test_classify_reminder_response():
    assert classify_reminder_response("Yes I took it, done") == "reminder.acknowledged"
    assert classify_reminder_response("Not yet, I haven't done it") == "reminder.not_completed"
    assert classify_reminder_response("Please repeat that again") == "reminder.repeat_requested"
    assert classify_reminder_response("I cannot do that today") == "reminder.unable_to_complete"
    assert classify_reminder_response("How is the weather?") is None


def test_memory_extraction_confirmation_and_query():
    cand = extract_memory_candidate("I usually drink coffee after breakfast.")
    assert cand is not None
    assert cand["category"] == "daily_routine"
    assert cand["confidence"] == "needs_confirmation"

    # Never extract sensitive info
    assert extract_memory_candidate("My bank account OTP is 123456") is None
    assert extract_memory_candidate("My PIN is 4321") is None

    # General question is not a memory
    assert extract_memory_candidate("What is the weather today?") is None
    assert is_memory_query("What do I usually drink after breakfast?") is True
    assert is_memory_query("Good morning") is False

    # Confirmation intent
    assert classify_memory_confirmation("Yes, please remember that") == "confirm"
    assert classify_memory_confirmation("No, don't remember that") == "reject"
    assert classify_memory_confirmation("Maybe tomorrow") is None


def test_brain_greeting():
    async def run():
        keypair = generate_keypair()
        async with brain_server(SakhieBrain, public_keys=keypair.public_pem) as server:
            token = mint_voqalize_token(
                private_key_pem=keypair.private_pem,
                session_id="test-session",
                agent_id="agent_test",
            )
            driver = VoqalizeDriver(
                DirectConnection(server.url, "test-session", token=token),
                session_id="test-session",
                default_timeout=10.0,
            )
            await driver.open()
            turn = await driver.start_session()
            assert turn is not None
            assert "Namaskara Amma" in turn.text
            await driver.aclose()

    asyncio.run(run())
