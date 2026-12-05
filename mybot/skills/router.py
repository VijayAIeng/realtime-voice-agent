import datetime
import re
from dataclasses import dataclass
from typing import Callable, Optional


NUMBER_WORDS = {
    "a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "fifteen": 15,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
}

UNIT_SECONDS = {"second": 1, "minute": 60, "hour": 3600}

TIMER = re.compile(r"\btimer (?:for )?(\w+) (second|minute|hour)s?\b")
TIME = re.compile(r"\b(what(?:'s| is)? the time|what time is it)\b")
DATE = re.compile(r"\b(what(?:'s| is)? (?:the |today's )date|what day is (?:it|today))\b")
REMEMBER = re.compile(r"^(?:please )?remember (?:that )?(.{3,200})$")
RECALL = re.compile(r"\bwhat do you (?:remember|know) about me\b")
NAME = re.compile(r"\bwhat(?:'s| is) my name\b")
FORGET = re.compile(r"\bforget (?:everything|all) about me\b")


@dataclass
class SkillResult:

    reply: str

    action: Optional[Callable] = None

    timer_seconds: int = 0


class SkillRouter:

    def __init__(self, store, now=datetime.datetime.now):

        self.store = store

        self.now = now

    def match(self, text):

        query = text.lower().strip().rstrip(".?!")

        if TIME.search(query):

            return SkillResult(f"It is {self.now():%I:%M %p}.".replace("It is 0", "It is "))

        if DATE.search(query):

            today = self.now()

            return SkillResult(f"Today is {today:%A}, {today.day} {today:%B %Y}.")

        timer = TIMER.search(query)

        if timer:

            return self._timer(*timer.groups())

        if FORGET.search(query):

            return SkillResult("Done. I have forgotten what you told me.", self.store.clear_facts)

        if NAME.search(query):

            name = self.store.facts().get("name")

            reply = f"Your name is {name}." if name else "You have not told me your name yet."

            return SkillResult(reply)

        if RECALL.search(query):

            facts = self.store.facts()

            if not facts:

                return SkillResult("I do not know anything about you yet.")

            summary = ", ".join(f"{key.split(':')[0]} is {value}" for key, value in facts.items())

            return SkillResult(f"Here is what I know. {summary}.")

        remember = REMEMBER.search(query)

        if remember and not remember.group(1).startswith("my name"):

            note = remember.group(1)

            return SkillResult(
                "Okay, I will remember that.",
                lambda: self.store.set_fact(f"note:{note[:40]}", note),
            )

        return None

    def _timer(self, amount, unit):

        value = int(amount) if amount.isdigit() else NUMBER_WORDS.get(amount)

        if not value:

            return None

        seconds = value * UNIT_SECONDS[unit]

        if seconds > 86400:

            return SkillResult("I can only set timers up to one day.")

        plural = "" if value == 1 else "s"

        return SkillResult(f"Timer set for {value} {unit}{plural}.", timer_seconds=seconds)
