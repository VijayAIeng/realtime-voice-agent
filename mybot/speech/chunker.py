import re


SENTENCE_END = re.compile(r"[.!?]+[\"')\]]*\s")
CLAUSE_END = re.compile(r"[,;:]\s")
MARKDOWN = re.compile(r"[*_`~|>\x23]+")
SYMBOLS = re.compile(r"[\U00010000-\U0010ffff☀-➿]")


def clean_for_speech(text):

    text = MARKDOWN.sub(" ", text)

    text = SYMBOLS.sub(" ", text)

    return " ".join(text.split())


class SentenceChunker:

    def __init__(self, first_min_chars=8, max_chars=180):

        self.first_min_chars = first_min_chars

        self.max_chars = max_chars

        self.buffer = ""

        self.emitted = 0

    def push(self, text):

        self.buffer += text

        while True:

            cut = self._find_cut()

            if cut is None:

                return

            piece, self.buffer = self.buffer[:cut], self.buffer[cut:]

            yield from self._emit(piece)

    def flush(self):

        piece, self.buffer = self.buffer, ""

        yield from self._emit(piece)

    def _emit(self, piece):

        spoken = clean_for_speech(piece)

        if any(char.isalnum() for char in spoken):

            self.emitted += 1

            yield spoken

    def _find_cut(self):

        sentence = SENTENCE_END.search(self.buffer)

        if self.emitted == 0:

            for match in CLAUSE_END.finditer(self.buffer):

                early = sentence is None or match.end() < sentence.end()

                if early and match.end() >= self.first_min_chars:

                    return match.end()

        if sentence:

            return sentence.end()

        if len(self.buffer) > self.max_chars:

            space = self.buffer.rfind(" ", 0, self.max_chars)

            return space + 1 if space > 0 else self.max_chars

        return None
