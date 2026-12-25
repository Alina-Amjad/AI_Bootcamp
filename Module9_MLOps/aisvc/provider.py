"""A mock model provider: deterministic, offline, with two prompt versions and failure injection."""
import math  # rounding up token counts
import time  # artificial delay

REFUSAL = "I don't know based on the documents."  # the answer when nothing relevant was found


class ProviderError(Exception):
    """The model provider failed (timeout or error)."""

    def __init__(self, code: str, message: str):
        super().__init__(message)  # normal exception behaviour
        self.code = code
        self.message = message  # kept for the error response


def count_tokens(text: str) -> int:
    """A rough token estimate: about 1.3 tokens per word."""
    word_count = len(text.split())
    return math.ceil(word_count * 1.3)  # estimate, not a real tokenizer


class MockProvider:
    """Pretends to be an LLM. Prompt v1 stays grounded; prompt v2 adds an unsupported claim."""

    def __init__(self, settings):
        self.s = settings  # remember the settings

    def generate(self, question: str, passages: list) -> dict:
        """Return {"text", "prompt_tokens", "completion_tokens"} or raise ProviderError."""
        if self.s.provider_delay_ms:  # simulate latency
            time.sleep(self.s.provider_delay_ms / 1000)  # wait
        if self.s.simulate_failure == "timeout":  # injected failure
            raise ProviderError("PROVIDER_TIMEOUT", "The model provider did not answer in time")
        if self.s.simulate_failure == "error":  # injected failure
            raise ProviderError("PROVIDER_ERROR", "The model provider returned an error")
        if not passages:  # nothing relevant was retrieved
            text = REFUSAL  # honest refusal
        else:
            best = passages[0]  # the best passage
            text = f"According to {best.source}: {best.text}"  # grounded answer
            if self.s.prompt_version == "v2":  # the "chatty" prompt invents extra detail
                text += " This is usually confirmed by your manager within 3 weeks."  # NOT in the documents
        prompt = question + " " + " ".join(p.text for p in passages)  # what the model "read"
        return {
            "text": text,
            "prompt_tokens": count_tokens(prompt),
            "completion_tokens": count_tokens(text),
        }
