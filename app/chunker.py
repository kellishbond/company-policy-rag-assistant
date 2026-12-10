
import re


MAX_WORDS = 500
OVERLAP_WORDS = 50


def split_long_section(text, max_words=MAX_WORDS, overlap=OVERLAP_WORDS):
    words = text.split()

    if len(words) <= max_words:
        return [text]

    chunks = []
    start = 0

    while start < len(words):
        end = start + max_words
        chunks.append(" ".join(words[start:end]))

        if end >= len(words):
            break

        start = end - overlap

    return chunks


def split_into_sections(document):
    content = document["content"]
    doc_id = document["doc_id"]

    heading_pattern = re.compile(
        r"^(#{1,3})\s+(.+)$",
        re.MULTILINE
    )

    headings = list(heading_pattern.finditer(content))

    chunks = []

    document_title = document["filename"].replace(".md", "")

    # Find the main document title
    for heading in headings:
        if len(heading.group(1)) == 1:
            document_title = heading.group(2).strip()
            break

    # Capture content before the first section heading.
    # This includes the fictional notice and policy metadata.
    first_section = next(
        (
            heading for heading in headings
            if len(heading.group(1)) == 2
        ),
        None
    )

    document_context = ""

    if first_section:
        document_context = content[:first_section.start()].strip()

    for index, heading in enumerate(headings):

        # Process only level-two sections
        if len(heading.group(1)) != 2:
            continue

        start = heading.end()

        end = next(
            (
                next_heading.start()
                for next_heading in headings[index + 1:]
                if len(next_heading.group(1)) <= 2
            ),
            len(content)
        )

        section_text = content[start:end].strip()
        section_name = heading.group(2).strip()

        if not section_text:
            continue

        smaller_chunks = split_long_section(section_text)

        for part_number, smaller_text in enumerate(smaller_chunks, start=1):
            chunks.append({
                "text": smaller_text,
                "doc_id": doc_id,
                "document_title": document_title,
                "document_context": document_context,
                "section": section_name,
                "chunk_part": part_number
            })

    return chunks


def chunk_documents(documents):
    all_chunks = []

    for document in documents:
        all_chunks.extend(split_into_sections(document))

    return all_chunks


if __name__ == "__main__":
    from document_loader import load_documents

    documents = load_documents()
    chunks = chunk_documents(documents)

    print(f"Total documents: {len(documents)}")
    print(f"Total chunks: {len(chunks)}")

    print("\nFirst chunk inspection:\n")

    if chunks:
        first_chunk = chunks[0]

        print("Document:", first_chunk["doc_id"])
        print("Title:", first_chunk["document_title"])
        print("Section:", first_chunk["section"])
        print("Context:", first_chunk["document_context"])
        print("Text:", first_chunk["text"][:300])

import re


MAX_WORDS = 500
OVERLAP_WORDS = 50


def split_long_section(text, max_words=MAX_WORDS, overlap=OVERLAP_WORDS):
    """
    Split long text into smaller pieces while preserving
    the original text, including its formatting.
    """

    word_matches = list(re.finditer(r"\S+", text))

    if len(word_matches) <= max_words:
        return [text]

    chunks = []
    start = 0

    while start < len(word_matches):
        end = min(start + max_words, len(word_matches))

        # Use original character positions to preserve formatting
        char_start = word_matches[start].start()
        char_end = word_matches[end - 1].end()

        chunks.append(text[char_start:char_end])

        if end >= len(word_matches):
            break

        start = end - overlap

    return chunks


def section_details(section_heading):
    """Return the API section number and the human-readable heading title."""
    match = re.match(r"^(\d+)\.\s*(.*)$", section_heading)

    if not match:
        return section_heading, section_heading

    return match.group(1), match.group(2).strip()


def create_chunks(
    text,
    doc_id,
    document_title,
    document_context,
    section,
    section_number,
    section_title,
    subsection=None
):
    """
    Create chunks and attach their source metadata.
    """

    if not text.strip():
        return []

    text_parts = split_long_section(text)

    chunks = []

    for part_number, text_part in enumerate(text_parts, start=1):
        chunks.append({
            "text": text_part,
            "doc_id": doc_id,
            "document_title": document_title,
            "document_context": document_context,
            "section": section,
            "section_number": section_number,
            "section_title": section_title,
            "subsection": subsection,
            "chunk_part": part_number
        })

    return chunks


def split_into_sections(document):
    """
    Split a Markdown document into sections and optional subsections.
    """

    content = document["content"]
    doc_id = document["doc_id"]

    heading_pattern = re.compile(
        r"^(#{1,3})\s+(.+)$",
        re.MULTILINE
    )

    headings = list(heading_pattern.finditer(content))

    # Find the document title
    document_title = document["filename"].removesuffix(".md")

    for heading in headings:
        if len(heading.group(1)) == 1:
            document_title = heading.group(2).strip()
            break

    # Capture introduction and policy metadata
    first_section = next(
        (
            heading for heading in headings
            if len(heading.group(1)) == 2
        ),
        None
    )

    document_context = ""

    if first_section:
        document_context = content[:first_section.start()].strip()

    chunks = []

    # Process each level-two section
    for index, heading in enumerate(headings):

        if len(heading.group(1)) != 2:
            continue

        section_name = heading.group(2).strip()
        section_number, section_title = section_details(section_name)
        section_start = heading.end()

        # Find where this parent section ends
        section_end = next(
            (
                next_heading.start()
                for next_heading in headings[index + 1:]
                if len(next_heading.group(1)) <= 2
            ),
            len(content)
        )

        # Find subsections belonging to this parent section
        subsections = [
            subheading
            for subheading in headings[index + 1:]
            if (
                len(subheading.group(1)) == 3
                and subheading.start() < section_end
            )
        ]

        # If there are no subsections, keep the whole section together
        if not subsections:
            section_text = content[section_start:section_end].strip()

            chunks.extend(
                create_chunks(
                    text=section_text,
                    doc_id=doc_id,
                    document_title=document_title,
                    document_context=document_context,
                    section=section_name,
                    section_number=section_number,
                    section_title=section_title
                )
            )

            continue

        # Preserve any text before the first subsection
        parent_text = content[
            section_start:subsections[0].start()
        ].strip()

        if parent_text:
            chunks.extend(
                create_chunks(
                    text=parent_text,
                    doc_id=doc_id,
                    document_title=document_title,
                    document_context=document_context,
                    section=section_name,
                    section_number=section_number,
                    section_title=section_title
                )
            )

        # Process each subsection
        for sub_index, subsection_heading in enumerate(subsections):

            subsection_start = subsection_heading.end()

            subsection_end = (
                subsections[sub_index + 1].start()
                if sub_index + 1 < len(subsections)
                else section_end
            )

            subsection_text = content[
                subsection_start:subsection_end
            ].strip()

            subsection_name = subsection_heading.group(2).strip()

            chunks.extend(
                create_chunks(
                    text=subsection_text,
                    doc_id=doc_id,
                    document_title=document_title,
                    document_context=document_context,
                    section=section_name,
                    section_number=section_number,
                    section_title=section_title,
                    subsection=subsection_name
                )
            )

    return chunks


def chunk_documents(documents):
    all_chunks = []

    for document in documents:
        document_chunks = split_into_sections(document)
        all_chunks.extend(document_chunks)

    return all_chunks


if __name__ == "__main__":
    from document_loader import load_documents

    documents = load_documents()
    chunks = chunk_documents(documents)

    print(f"Total documents: {len(documents)}")
    print(f"Total chunks: {len(chunks)}")

    print("\nFirst 3 chunks:\n")

    for chunk in chunks[:3]:
        print("=" * 60)
        print("Document:", chunk["doc_id"])
        print("Title:", chunk["document_title"])
        print("Section:", chunk["section"])
        print("Subsection:", chunk["subsection"])
        print("Part:", chunk["chunk_part"])
        print("Text:", chunk["text"][:300])
