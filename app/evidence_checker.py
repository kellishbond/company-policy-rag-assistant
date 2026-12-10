
import re


STOP_WORDS = {
    "what", "when", "where", "why", "who", "which", "how",
    "is", "the", "a", "an", "of", "to", "for", "in", "on",
    "at", "from", "with", "by", "and", "or", "my", "me", "you",
    "your", "i", "it", "this", "that", "these", "those", "them",
    "do", "does", "did", "can", "could", "would", "should", "will",
    "am", "are", "was", "were", "have", "has", "had", "be", "been",
    "get", "give", "much", "many", "need", "needs", "into", "after",
    "before", "within", "about", "than", "then", "ends", "end", "far",
    "advance", "expected", "sent", "worth", "company", "ngn", "usd",
    "per", "up", "out", "over", "next"
}


SYNONYMS = {
    "trip": "travel",
    "office": "hybrid",
    "sick": "medical",
    "carried": "carry",
    "carrying": "carry",
    "requested": "request",
    "requesting": "request",
    "training": "learning",
    "courses": "course",
    "yearly": "year",
    "laptop": "device",
    "hotels": "hotel",
    "costing": "cost",
    "used": "use",
    "paid": "pay",
    "maximum": "limit",
    "max": "limit",
    "approval": "approve",
    "approvals": "approve",
    "approved": "approve",
    "approving": "approve",

    # Gift policy terminology.
    "keep": "retain",
    "kept": "retain",
    "keeping": "retain",

    # Expense terminology.
    "claim": "expense_claim",
    "claims": "expense_claim",
    "expense": "expense_claim",
    "expenses": "expense_claim",
    "item": "expense_claim",
    "items": "expense_claim",
    "reimbursement": "expense_claim",
    "reimbursements": "expense_claim",
}


PART_SEPARATOR = re.compile(
    r"\s+(?:and|&)\s+(?=(?:who|what|when|where|why|how|is|are|can|do|does|will|would|should)\b)",
    re.IGNORECASE,
)


def normalize_word(word):
    word = SYNONYMS.get(word.lower(), word.lower())

    if word.endswith("ies") and len(word) > 4:
        word = word[:-3] + "y"
    elif word.endswith("ied") and len(word) > 4:
        word = word[:-3] + "y"
    elif word.endswith("ing") and len(word) > 5:
        word = word[:-3]
    elif word.endswith("ed") and len(word) > 4:
        word = word[:-2]
    elif word.endswith("s") and len(word) > 3:
        word = word[:-1]

    return SYNONYMS.get(word, word)


def tokenize(text):
    tokens = set()

    for raw_word in re.findall(r"\b[a-zA-Z]+\b", text.lower()):
        word = normalize_word(raw_word)

        if word and word not in STOP_WORDS:
            tokens.add(word)

    return tokens


def _material_parts(question):
    """Split explicit joined questions into parts that each need evidence."""
    parts = []

    for text in PART_SEPARATOR.split(question):
        keywords = tokenize(text)

        if keywords:
            parts.append({
                "text": text.strip(),
                "keywords": keywords
            })

    return parts


def _minimum_matches(keywords):
    if len(keywords) <= 2:
        return len(keywords)

    return 2


def _candidate_for_part(chunk, part, rank):
    metadata = chunk["metadata"]

    if metadata["section"].lower().endswith("purpose"):
        return None

    searchable_text = f"{chunk['text']} {metadata['section']}"
    chunk_keywords = tokenize(searchable_text)
    matched_keywords = part["keywords"].intersection(chunk_keywords)

    if len(matched_keywords) < _minimum_matches(part["keywords"]):
        return None

    coverage = len(matched_keywords) / len(part["keywords"])

    return {
        "doc_id": metadata["doc_id"],
        "section": metadata["section"],
        "section_number": metadata.get("section_number"),
        "section_title": metadata.get("section_title"),
        "text": chunk["text"],
        "matched_keywords": matched_keywords,
        "coverage": coverage,
        "rank": rank,
        "rrf_score": chunk.get("rrf_score", 0.0),
    }


def _best_candidate(candidates):
    return max(
        candidates,
        key=lambda candidate: (
            len(candidate["matched_keywords"]),
            candidate["coverage"],
            candidate["rrf_score"],
            -candidate["rank"],
        ),
    )


def check_evidence(retrieved_chunks, question):
    """Select direct policy evidence for every material part of a question."""
    parts = _material_parts(question)

    if not retrieved_chunks or not parts:
        return {
            "sufficient": False,
            "reason": "No usable question or policy evidence.",
            "evidence": []
        }

    selected = {}

    for part in parts:
        candidates = []

        for rank, chunk in enumerate(retrieved_chunks, start=1):
            candidate = _candidate_for_part(chunk, part, rank)

            if candidate:
                candidates.append(candidate)

        if not candidates:
            return {
                "sufficient": False,
                "reason": (
                    "No direct policy evidence was retrieved for the material "
                    f"question part: {part['text']}"
                ),
                "evidence": []
            }

        best = _best_candidate(candidates)
        key = (best["doc_id"], best["section"], best["text"])

        if key not in selected:
            selected[key] = {
                "doc_id": best["doc_id"],
                "section": best["section"],
                "section_number": best["section_number"],
                "section_title": best["section_title"],
                "text": best["text"],
                "coverage": round(best["coverage"], 2),
                "supported_parts": []
            }

        selected[key]["supported_parts"].append(part["text"])

    return {
        "sufficient": True,
        "reason": "Direct policy evidence was found for every material question part.",
        "evidence": list(selected.values())
    }
