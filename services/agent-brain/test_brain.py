import asyncio

from voqalize.conformance import (
    DirectConnection,
    VoqalizeDriver,
    brain_server,
    generate_keypair,
    mint_voqalize_token,
)

from brain import SakhieBrain, classify_reminder_response


def test_classify_reminder_response():
    assert classify_reminder_response("Yes I took it, done") == "reminder.acknowledged"
    assert classify_reminder_response("Not yet, I haven't done it") == "reminder.not_completed"
    assert classify_reminder_response("Please repeat that again") == "reminder.repeat_requested"
    assert classify_reminder_response("I cannot do that today") == "reminder.unable_to_complete"
    assert classify_reminder_response("How is the weather?") is None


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
