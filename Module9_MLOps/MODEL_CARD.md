# Model card

| Item | Value |
|---|---|
| Purpose | Answers staff questions from company policy documents |
| Model / prompt | Mock model mock-2025-01, prompt v1 |
| Not for | Legal or HR decisions, or questions outside the documents |
| Evaluation set | 20 fixed cases in eval/golden_cases.jsonl (16 answerable, 4 out of scope) |
| Release gate | correctness >= 0.85, groundedness >= 0.90, refusal accuracy >= 1.0, retrieval hit >= 0.90, schema valid >= 1.0, P95 latency <= 200 ms |
| Known limits | Keyword search can miss reworded questions; small synthetic dataset; mock model, not a real LLM |
| Privacy | Logs store a hash of the question, never the question or answer text |