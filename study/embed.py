"""Gemini embeddings. gemini-embedding-2 takes the task as a text prefix."""
import time

from google import genai
from google.genai import errors, types

MODEL = "gemini-embedding-2"
DIMS = 768


class GeminiEmbedder:
    def __init__(self):
        self.client = genai.Client()  # reads GEMINI_API_KEY

    def _embed(self, text: str) -> list[float]:
        # One text per call: a list of strings would be merged into ONE vector.
        for attempt in range(6):
            try:
                result = self.client.models.embed_content(
                    model=MODEL, contents=text,
                    config=types.EmbedContentConfig(output_dimensionality=DIMS))
                return result.embeddings[0].values
            except errors.APIError as e:
                if e.code != 429 or attempt == 5:
                    raise
                time.sleep(2 ** attempt)  # rate limited: wait and retry

    def document(self, title: str, text: str) -> list[float]:
        return self._embed(f"title: {title} | text: {text}")

    def query(self, question: str) -> list[float]:
        return self._embed(f"task: question answering | query: {question}")
