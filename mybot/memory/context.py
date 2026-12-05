SYSTEM_PROMPT = (
    "You are My-bot, a friendly English voice assistant. "
    "Your words are spoken aloud, so answer in short, natural sentences. "
    "Use one to three sentences unless the user asks for more detail. "
    "Never use lists, markdown, emojis or code blocks. "
    "If you do not know something, say so honestly."
)

COMMON_WORDS = {
    "what", "when", "where", "which", "that", "this", "with", "about", "have",
    "does", "your", "tell", "please", "could", "would", "should", "there",
}


class ContextBuilder:

    def __init__(self, store, history_turns=8, char_budget=6000):

        self.store = store

        self.history_turns = history_turns

        self.char_budget = char_budget

    def build(self, session_id, user_text):

        system = SYSTEM_PROMPT

        facts = self.store.facts()

        if facts:

            lines = "; ".join(f"{key}: {value}" for key, value in facts.items())

            system += f" Things the user told you earlier: {lines}."

        recalled = self._recall(session_id, user_text)

        if recalled:

            system += " From older chats the user said: " + " | ".join(recalled)

        history = self._trim(
            self.store.recent_messages(session_id, self.history_turns * 2)
        )

        return [
            {"role": "system", "content": system},
            *history,
            {"role": "user", "content": user_text},
        ]

    def _recall(self, session_id, user_text):

        if "remember" not in user_text.lower() and "last time" not in user_text.lower():

            return []

        words = [
            word
            for word in (raw.strip(".,?!").lower() for raw in user_text.split())
            if len(word) > 3 and word not in COMMON_WORDS | {"remember", "last", "time"}
        ]

        rows = self.store.search_past(session_id, words[:5])

        return [row["content"][:200] for row in rows]

    def _trim(self, history):

        kept = []

        used = 0

        for message in reversed(history):

            used += len(message["content"])

            if used > self.char_budget:

                break

            kept.append(message)

        return kept[::-1]
