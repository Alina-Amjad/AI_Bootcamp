"""The AI feature: retrieve passages, call the model, return an answer with its sources and usage."""
from .provider import MockProvider, REFUSAL  # the model
from .retrieval import load_passages, retrieve  # the retriever


class AnswerService:
    """Answers questions from the documents."""

    def __init__(self, settings):
        self.s = settings  # remember the settings
        self.passages = load_passages(settings.docs_dir)  # load the knowledge base once
        self.provider = MockProvider(settings)  # the (mock) model

    def answer(self, question: str) -> dict:
        """Return {"answer", "sources", "refused", usage..., "cost_usd"}."""
        found = retrieve(question, self.passages, self.s.top_k, self.s.min_score)  # best passages
        out = self.provider.generate(question, found)  # may raise ProviderError
        # Calculate input and output costs separately (USD per 1,000 tokens).
        input_cost = out["prompt_tokens"] * self.s.price_in_per_1k / 1000
        output_cost = out["completion_tokens"] * self.s.price_out_per_1k / 1000
        sources = list(dict.fromkeys(p.source for p in found))  # unique, ordered sources
        return {
            "answer": out["text"],
            "sources": sources,
            "refused": out["text"] == REFUSAL,
            "prompt_tokens": out["prompt_tokens"],
            "completion_tokens": out["completion_tokens"],
            "cost_usd": round(input_cost + output_cost, 8),
        }
