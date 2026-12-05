import asyncio

from mybot.llm.base import LanguageModel


class EchoModel(LanguageModel):

    name = "echo"

    async def stream(self, messages):

        question = messages[-1]["content"].rstrip(".?! ")

        reply = f"Demo mode, you said: {question}. Switch the provider to local for real answers."

        for word in reply.split(" "):

            await asyncio.sleep(0.005)

            yield word + " "
