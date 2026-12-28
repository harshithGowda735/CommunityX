import os

from voqalize.sdk import Brain, SpeechChunk, SpeechEnd, SpeechStart, serve
from voqalize.sdk.wire import Config, SttConfig, TtsConfig


class SakhieBrain(Brain):
    async def on_session_start(self, session):
        await session.configure(
            Config(
                stt=SttConfig(languages=["en-IN"], patience=7),
                tts=TtsConfig(language="en-IN", voice="aurivox-1/rohan"),
            )
        )

    async def greet(self, session):
        return "Namaskara Amma... How are you doing today?"

    async def on_user_message(self, session, message):
        yield SpeechStart()
        yield SpeechChunk("I heard you say... " + message.text)
        yield SpeechEnd()


async def main():
    await serve(
        SakhieBrain,
        version="0.1.0",
        cortex_url=os.environ["VOQALIZE_CORTEX_URL"],
        api_key=os.environ["VOQALIZE_AGENT_SECRET"],
    )

