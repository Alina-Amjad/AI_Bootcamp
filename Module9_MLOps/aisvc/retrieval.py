"""A tiny keyword retriever: split documents into lines and score them by word overlap."""
import re  # split text into words
from dataclasses import dataclass  # a small record type
from pathlib import Path  # work with folders

STOP = {"the", "a", "an", "of", "to", "is", "are", "for", "and", "in", "on", "at", "can", "be", "by", "or", "do", "i", "we",
        "my", "how", "what", "when", "does", "did", "get", "any", "with", "per", "must", "up", "all", "it", "that", "this"}  # words ignored in scoring


def words(text: str) -> set[str]:
    """Lower-case content words of a text (stop words removed)."""
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return set(tokens) - STOP  # remove common words and duplicates


@dataclass
class Passage:
    """One non-empty line from one document."""

    source: str  # document name without extension
    text: str  # the sentence
    score: float = 0.0  # similarity to the question (0 to 1)


def load_passages(docs_dir: Path) -> list[Passage]:
    """Read every .md file; each non-empty line is one passage."""
    out = []  # all passages
    for path in sorted(Path(docs_dir).glob("*.md")):  # every document, in a stable order
        for line in path.read_text(encoding="utf-8").splitlines():  # every line
            if line.strip():  # skip blank lines
                out.append(Passage(source=path.stem, text=line.strip()))  # one passage
    return out  # the whole knowledge base


def retrieve(question: str, passages: list[Passage], top_k: int, min_score: float) -> list[Passage]:
    """Return the best passages with a score of at least min_score."""
    q = words(question)  # content words of the question
    scored = []  # passages with their scores
    for p in passages:  # try every passage
        overlap = len(q & words(p.text))  # shared words
        score = overlap / max(len(q), 1)  # share of the question's words found in the passage
        scored.append(Passage(p.source, p.text, round(score, 3)))  # remember the score
    scored.sort(key=lambda p: (-p.score, p.source))  # best first, stable order for ties
    # Return at most top_k passages that meet the minimum score.
    return [p for p in scored[:top_k] if p.score >= min_score]
