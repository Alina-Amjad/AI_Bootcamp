"""Settings: every version and limit in one place, overridable with environment variables."""
import os  # read environment variables
from dataclasses import dataclass  # a simple settings container
from pathlib import Path  # portable paths

ROOT = Path(__file__).resolve().parent.parent  # the project folder


@dataclass
class Settings:
    """All configuration. Versions are part of every log line so a problem can be tied to a release."""

    model_version: str = "mock-2025-01"  # which (mock) model is serving
    prompt_version: str = "v1"  # which prompt template is active: v1 (grounded) or v2 (chatty)
    docs_dir: Path = ROOT / "data" / "docs"  # where the knowledge documents live
    top_k: int = 3  # how many passages to retrieve
    min_score: float = 0.34  # below this retrieval score the service refuses to answer
    provider_delay_ms: int = 0  # artificial model latency (0 = fast tests)
    simulate_failure: str = ""  # "", "timeout" or "error": make the provider fail on purpose
    price_in_per_1k: float = 0.0005  # mock price per 1000 prompt tokens (USD)
    price_out_per_1k: float = 0.0015  # mock price per 1000 completion tokens (USD)
    log_to_stdout: bool = True  # print JSON log lines

    @classmethod
    def from_env(cls) -> "Settings":
        """Build settings from environment variables (SERVICE_MODEL_VERSION, ...)."""
        env = os.environ.get  # read a variable or use its default
        return cls(
            model_version=env("SERVICE_MODEL_VERSION", cls.model_version),
            prompt_version=env("SERVICE_PROMPT_VERSION", cls.prompt_version),
            provider_delay_ms=int(env("SERVICE_PROVIDER_DELAY_MS", "0")),
            simulate_failure=env("SERVICE_SIMULATE_FAILURE", ""),
        )
