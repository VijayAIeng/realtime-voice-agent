class LanguageModelError(Exception):

    pass


class LanguageModel:

    name = "base"

    async def stream(self, messages):

        raise NotImplementedError

        yield ""

    async def warm_up(self):

        try:

            async for _ in self.stream([{"role": "user", "content": "Hi"}]):

                break

            return True

        except LanguageModelError:

            return False

    async def close(self):

        return None
