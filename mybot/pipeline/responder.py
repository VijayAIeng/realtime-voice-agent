from contextlib import aclosing
from dataclasses import dataclass
from typing import AsyncIterator, Callable

from mybot.cache.policy import cache_key
from mybot.llm.base import LanguageModelError
from mybot.memory.facts import extract_facts


FALLBACK = "Sorry, my language model had a problem. Please check the server window for the error."


@dataclass
class Reply:

    source: str

    tokens: AsyncIterator[str]

    commit: Callable

    timer_seconds: int = 0


async def single(text):

    yield text


class Responder:

    def __init__(self, store, context, skills, model, response_cache):

        self.store = store

        self.context = context

        self.skills = skills

        self.model = model

        self.cache = response_cache

    def prepare(self, session_id, text):

        skill = self.skills.match(text)

        if skill:

            def commit_skill():

                if skill.action:

                    skill.action()

                    self.cache.clear()

            return Reply("skill", single(skill.reply), commit_skill, skill.timer_seconds)

        def commit_facts():

            facts = extract_facts(text)

            for key, value in facts.items():

                self.store.set_fact(key, value)

            if facts:

                self.cache.clear()

        key = cache_key(text)

        cached = self.cache.get(key) if key else None

        if cached:

            return Reply("cache", single(cached), commit_facts)

        messages = self.context.build(session_id, text)

        return Reply("llm", self._generate(messages, key), commit_facts)

    async def _generate(self, messages, key):

        parts = []

        try:

            async with aclosing(self.model.stream(messages)) as stream:

                async for token in stream:

                    parts.append(token)

                    yield token

        except LanguageModelError:

            if not parts:

                yield FALLBACK

            return

        answer = "".join(parts).strip()

        if key and answer:

            self.cache.put(key, answer)
