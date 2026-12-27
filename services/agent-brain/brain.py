import os

from voqalize.sdk import Brain, SpeechChunk, SpeechEnd, SpeechStart, serve


class SakhieBrain(Brain):
    async def greet(self, session):
        return "Namaskara Amma! How are you today?"

    async def on_user_message(self, session, message):
        yield SpeechStart()
        yield SpeechChunk("I heard you say: " + message.text)
        yield SpeechEnd()


async def main():
    await serve(
        SakhieBrain,
        version="0.1.0",
        cortex_url=os.environ["VOQALIZE_CORTEX_URL"],
        api_key=os.environ["VOQALIZE_AGENT_SECRET"],
    )

