
import re

from app.document_loader import load_documents
from app.chunker import chunk_documents


def normalize(text):
    # Remove Markdown heading lines.
    text = re.sub(r"^#{1,3}\s+.*$", "", text, flags=re.MULTILINE)

    # Normalize whitespace for comparison.
    return " ".join(text.split())


documents = load_documents()
chunks = chunk_documents(documents)

passed = 0
failed = 0

for document in documents:
    doc_chunks = [
        chunk for chunk in chunks
        if chunk["doc_id"] == document["doc_id"]
    ]

    # The document context is repeated in every chunk,
    # so we only need it once.
    context = doc_chunks[0]["document_context"] if doc_chunks else ""

    original_text = normalize(document["content"])

    reconstructed_text = normalize(
        context + "\n" + "\n".join(
            chunk["text"] for chunk in doc_chunks
        )
    )

    if original_text == reconstructed_text:
        print(f"PASS: {document['filename']}")
        passed += 1
    else:
        print(f"FAIL: {document['filename']}")
        failed += 1


print("\nCONTENT PRESERVATION SUMMARY")
print("Passed:", passed)
print("Failed:", failed)

assert failed == 0, "Some policy content was lost or duplicated!"

print("\nAll policy content preserved successfully!")
