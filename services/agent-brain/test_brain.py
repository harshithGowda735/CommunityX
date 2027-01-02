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
    classify_travel_outcome,
    extract_memory_candidate,
    extract_reported_fare,
    is_memory_query,
)
from intents import parse_everyday_intent


def test_multilingual_everyday_intents():
    # English devotional music
    en_play = parse_everyday_intent("Play a Hanuman bhajan", caregiver_name="Harshith")
    assert en_play is not None and en_play.action_type == "music.play"
    assert "Hanuman bhajan" in en_play.arguments["query"]

    # Ambiguous music request asks clarification
    amb = parse_everyday_intent("I want to listen to music")
    assert amb is not None and amb.needs_clarification is True

    # Kannada & Hindi music requests
    kn = parse_everyday_intent("ಹನುಮಾನ್ ಭಜನೆ ಹಾಕು")
    assert kn is not None and kn.action_type == "music.play" and kn.language == "kn"
    hi = parse_everyday_intent("हनुमान भजन बजाओ")
    assert hi is not None and hi.action_type == "music.play" and hi.language == "hi"

    # Stop music (EN / KN / HI)
    assert parse_everyday_intent("Stop the music").action_type == "music.stop"
    assert parse_everyday_intent("ಸಂಗೀತ ನಿಲ್ಲಿಸು").action_type == "music.stop"
    assert parse_everyday_intent("गाना बंद करो").action_type == "music.stop"

    # Call request always requires explicit confirmation
    call = parse_everyday_intent("I want to talk to my son", caregiver_name="Harshith")
    assert call is not None and call.action_type == "family.call_request"
    assert call.requires_confirmation is True

    # Help
    assert parse_everyday_intent("Can you help me with something?").action_type == "assistant.help"


def test_groq_router_returns_none_without_key():
    from llm_router import route_with_groq

    result = asyncio.run(route_with_groq("nillisu", api_key=""))
    assert result is None


def test_gate4a_system_prompt_includes_context_and_safety():
    from llm_router import SYSTEM_PROMPT

    rendered = SYSTEM_PROMPT.format(
        caregiver="Harshith",
        foreground_app="com.google.android.youtube",
        activation_source="floating_bubble",
        active_reminder="none",
        pending_memory="none",
        pending_travel_state="IDLE",
        active_safety_incident="none",
        preferred_language="en-IN",
    )
    assert "com.google.android.youtube" in rendered
    assert "floating_bubble" in rendered
    assert "app.open" in rendered
    assert "phonepe" in rendered
    assert "google pay" in rendered
    assert "safety.check_message" in rendered
    assert "safety.followup_answer" in rendered
    assert "media.volume_set" in rendered
    assert "android.navigation_back" in rendered
    assert "Never propose payments" in rendered
    assert "travel.temple_request" in rendered
    assert "travel.report_fare" in rendered
    assert "travel.confirm_booking" in rendered
    assert "travel.cancel_booking" in rendered
    assert "travel.report_outcome" in rendered


def test_brain_gate4b_lifecycle_hooks_exist():
    b = SakhieBrain()
    assert callable(getattr(b, "on_user_idle", None))
    assert callable(getattr(b, "on_session_end", None))
    assert callable(getattr(b, "on_finalize", None))
    assert callable(getattr(b, "on_error", None))


def test_manual_uber_fare_extraction_and_outcome():
    # Valid multilingual fare reports
    assert extract_reported_fare("It is showing 120 rupees.") == (120, False)
    assert extract_reported_fare("135 rupayi torstide") == (135, False)
    assert extract_reported_fare("150 rupaye dikha raha hai") == (150, False)
    assert extract_reported_fare("The fare is ₹95") == (95, False)

    # Ambiguous fare reports ask clarification
    assert extract_reported_fare("It is showing 120 or 150 rupees") == (None, True)
    assert extract_reported_fare("It is showing some rupees") == (None, True)
    assert extract_reported_fare("It is showing 5 dollars") == (None, True)

    # Unrelated numbers are NOT interpreted as fares
    assert extract_reported_fare("Call me at 5 pm today") == (None, False)
    assert extract_reported_fare("I waited for 20 minutes") == (None, False)
    assert extract_reported_fare("Bus number 335 is here") == (None, False)

    # User-reported outcomes
    assert classify_travel_outcome("I booked it in Uber") == "booked"
    assert classify_travel_outcome("Book maadide") == "booked"
    assert classify_travel_outcome("Book kar diya") == "booked"
    assert classify_travel_outcome("I cancelled it") == "cancelled"
    assert classify_travel_outcome("Beda, did not book") == "cancelled"
    assert classify_travel_outcome("What is the weather?") is None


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


def test_multiturn_continuous_conversation_stays_alive():
    """Verify multiple back-and-forth turns complete without premature session close."""
    async def run():
        keypair = generate_keypair()
        async with brain_server(SakhieBrain, public_keys=keypair.public_pem) as server:
            token = mint_voqalize_token(
                private_key_pem=keypair.private_pem,
                session_id="test-multiturn-session",
                agent_id="agent_test",
            )
            driver = VoqalizeDriver(
                DirectConnection(server.url, "test-multiturn-session", token=token),
                session_id="test-multiturn-session",
                default_timeout=10.0,
            )
            await driver.open()
            greet = await driver.start_session()
            assert greet is not None and "Namaskara Amma" in greet.text

            utterances = [
                "Good evening, how are you?",
                "Can you help me with something?",
                "What do I usually drink after breakfast?",
                "Please play a Hanuman bhajan",
                "Stop the music",
                "Thank you, I will talk to you soon",
            ]
            for text in utterances:
                turn = await driver.user_says(text)
                assert turn is not None and turn.text.strip() != "", f"Silent turn for: {text}"
            await driver.aclose()

    asyncio.run(run())


def test_inbound_server_health_and_unauth_ws_rejected():
    from unittest.mock import patch
    from fastapi.testclient import TestClient
    from starlette.websockets import WebSocketDisconnect
    from server import app

    client = TestClient(app)
    root_health = client.get("/health")
    assert root_health.status_code == 200
    assert root_health.json()["status"] == "ok"
    assert root_health.json()["active_sessions"] == 0

    live = client.get("/health/live")
    assert live.status_code == 200
    assert live.json()["status"] == "alive"

    # Readiness returns 503 when required config is missing
    with patch.dict("os.environ", {"VOQALIZE_AGENT_ID": "", "GROQ_API_KEY": ""}, clear=False):
        not_ready = client.get("/health/ready")
        assert not_ready.status_code == 503
        assert "VOQALIZE_AGENT_ID" in not_ready.json()["missing_required_config"]
        assert "GROQ_API_KEY" in not_ready.json()["missing_required_config"]

    # Readiness returns 200 when required config is present (no secrets exposed)
    with patch.dict("os.environ", {"VOQALIZE_AGENT_ID": "test-agent", "GROQ_API_KEY": "test-key"}, clear=False):
        ready = client.get("/health/ready")
        assert ready.status_code == 200
        assert ready.json()["status"] == "ready"
        assert "test-key" not in ready.text

    providers = client.get("/health/providers")
    assert providers.status_code == 200
    assert providers.json()["flags"]["inbound_unverified_allowed"] is False

    # Missing session_id or token must be rejected with close code 1008
    rejected = False
    try:
        with client.websocket_connect("/brain") as ws:
            ws.receive_text()
    except WebSocketDisconnect as exc:
        rejected = (exc.code == 1008)
    assert rejected is True


def test_explicit_fare_extraction_and_localized_travel_phrases():
    from brain import extract_explicit_fare_inr, travel_phrase

    assert extract_explicit_fare_inr("It is showing 240 rupees") == 240
    assert extract_explicit_fare_inr("₹185") == 185
    assert extract_explicit_fare_inr("120 rupayi torstide") == 120
    assert extract_explicit_fare_inr("no fare here") is None
    assert extract_explicit_fare_inr("either 120 or 180 rupees") is None

    assert "₹240" in travel_phrase("confirm_fare", "kn-IN", fare=240)
    assert "ಮುಂದುವರಿಯೋಣವೇ" in travel_phrase("confirm_fare", "kn-IN", fare=240)
    assert "₹240" in travel_phrase("confirm_fare", "hi-IN", fare=240)
    assert "क्या आगे बढ़ें" in travel_phrase("confirm_fare", "hi-IN", fare=240)
    assert "ISKCON" in travel_phrase("opening_uber_check_fare", "kn-IN", dest="ISKCON Temple")

