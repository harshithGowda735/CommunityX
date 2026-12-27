import asyncio

from voqalize.conformance import (
    DirectConnection,
    VoqalizeDriver,
    brain_server,
    generate_keypair,
    mint_voqalize_token,
)

from brain import SakhieBrain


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
