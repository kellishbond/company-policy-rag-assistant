
from pathlib import Path

# Locate the policies folder
POLICIES_DIR = Path(__file__).resolve().parent.parent / "data" / "policies"


def load_documents():
    documents = []

    # Find all Markdown files
    for file_path in sorted(POLICIES_DIR.glob("*.md")):

        # Read each document
        content = file_path.read_text(encoding="utf-8")

        # Store document information
        documents.append({
            "doc_id": file_path.stem,
            "filename": file_path.name,
            "content": content
        })

    return documents


if __name__ == "__main__":
    docs = load_documents()

    print(f"Total documents loaded: {len(docs)}")

    for doc in docs:
        print(f"- {doc['filename']}")
