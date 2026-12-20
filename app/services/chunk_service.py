import re

# Very common words that say nothing about the topic of a question.
STOP_WORDS = {
    "a", "an", "and", "any", "are", "as", "at", "be", "by", "can", "did", "do",
    "does", "for", "from", "had", "has", "have", "how", "i", "if", "in", "is",
    "it", "its", "me", "my", "of", "on", "or", "should", "that", "the", "their",
    "there", "this", "to", "was", "we", "were", "what", "when", "where", "which",
    "who", "why", "will", "with", "would", "you", "your",
}


class ChunkService:
    """Splits a text into chunks and finds the ones that match a question."""

    CHUNK_SIZE = 200  # words in one chunk
    OVERLAP = 40  # words repeated from the previous chunk
    MAX_CHUNKS = 4  # how many chunks we send to the LLM

    def find_relevant_chunks(self, text: str, question: str) -> list[str]:
        keywords = set(self._get_words(question)) - STOP_WORDS
        chunks = self.split(text)

        scored = []
        for position, chunk in enumerate(chunks):
            words = self._get_words(chunk)
            different = len(keywords & set(words))  # how many keywords appear
            total = sum(word in keywords for word in words)  # how often they appear
            if different > 0:
                scored.append((different, total, position))

        # Best first: most different keywords, then most matches, then earliest.
        scored.sort(key=lambda item: (-item[0], -item[1], item[2]))
        best_positions = [position for _, _, position in scored[: self.MAX_CHUNKS]]

        # Put the winners back in reading order.
        return [chunks[position] for position in sorted(best_positions)]

    def split(self, text: str) -> list[str]:
        words = text.split()
        step = self.CHUNK_SIZE - self.OVERLAP
        chunks = []
        for start in range(0, len(words), step):
            chunks.append(" ".join(words[start : start + self.CHUNK_SIZE]))
            if start + self.CHUNK_SIZE >= len(words):
                break  # this chunk already reached the end of the text
        return chunks

    def _get_words(self, text: str) -> list[str]:
        words = re.findall(r"\w+", text.lower())
        # Drop a final "s" from longer words, so "refunds" matches "refund".
        return [w[:-1] if len(w) > 4 and w.endswith("s") else w for w in words]
