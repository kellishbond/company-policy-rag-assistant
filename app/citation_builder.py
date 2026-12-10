import re


def _section_number(item):
    """Read a section number from new chunks and older persisted metadata."""
    if item.get("section_number"):
        return str(item["section_number"])

    match = re.match(r"^(\d+)", str(item.get("section", "")))
    if not match:
        raise ValueError("Evidence is missing a top-level section number.")

    return match.group(1)


def build_citations(evidence):
    """Build contract-compliant citations from source-preserving evidence."""
    citations = []

    for item in evidence:
        quote = item["text"]

        if not quote:
            raise ValueError("Cannot cite an empty evidence chunk.")

        citations.append({
            "doc_id": item["doc_id"],
            "section": _section_number(item),
            "quote": quote
        })

    return citations


def _section_body(document_content, section_number):
    """Return one top-level Markdown section body from its original document."""
    heading = re.compile(
        rf"^##\s+{re.escape(str(section_number))}\.\s+.*$",
        re.MULTILINE
    )
    match = heading.search(document_content)

    if not match:
        return None

    next_heading = re.compile(r"^##\s+", re.MULTILINE).search(
        document_content,
        match.end()
    )
    end = next_heading.start() if next_heading else len(document_content)

    return document_content[match.end():end]


def validate_citations(citations, evidence, documents=None):
    """Validate citations against evidence and, when provided, source policies."""
    if not citations:
        return False

    documents_by_id = {
        document["doc_id"]: document["content"]
        for document in (documents or [])
    }

    for citation in citations:
        quote = citation.get("quote", "")

        if not quote:
            return False

        valid_evidence = False

        for item in evidence:
            if (
                citation.get("doc_id") == item.get("doc_id")
                and citation.get("section") == _section_number(item)
                and quote in item.get("text", "")
            ):
                valid_evidence = True
                break

        if not valid_evidence:
            return False

        if documents is not None:
            source = documents_by_id.get(citation.get("doc_id"))

            if source is None:
                return False

            section_body = _section_body(source, citation.get("section"))

            if section_body is None or quote not in section_body:
                return False

    return True
