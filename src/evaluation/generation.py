"""Generation evaluation metrics — citation accuracy, faithfulness."""

import re


def citation_accuracy(answer: str, source_chunks: list[dict]) -> tuple[float, list[str]]:
    """Check if every [N] citation in the answer maps to an existing chunk.

    Returns (accuracy_fraction, list_of_invalid_citations).
    """
    citation_pattern = re.compile(r"\[(\d+)\]")
    matches = citation_pattern.findall(answer)

    if not matches:
        return 1.0, []  # No citations to validate

    valid = 0
    invalid = []
    for match in matches:
        idx = int(match) - 1
        if 0 <= idx < len(source_chunks):
            valid += 1
        else:
            invalid.append(f"[{match}]")

    return valid / len(matches) if matches else 1.0, invalid


def faithfulness_score(answer: str, source_chunks: list[dict]) -> float:
    """Estimate faithfulness by checking if key claims reference sources.

    Heuristic: fraction of sentences that contain at least one citation.
    """
    sentences = re.split(r"(?<=[.!?])\s+", answer.strip())
    if not sentences:
        return 0.0

    cited = 0
    for sent in sentences:
        if re.search(r"\[\d+\]", sent):
            cited += 1

    return cited / len(sentences)


def hallucination_rate(answer: str, source_chunks: list[dict]) -> float:
    """Estimate hallucination rate — fraction of sentences without citations.

    Lower is better. 0.0 = fully grounded.
    """
    return 1.0 - faithfulness_score(answer, source_chunks)
