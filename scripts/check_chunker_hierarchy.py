
from app.chunker import split_into_sections

sample_document = {
    "doc_id": "test_policy",
    "filename": "test_policy.md",
    "content": """# Test Policy

## 1. Leave Entitlement

Employees receive 20 days of leave.

### 1.1 Full-time employees

Full-time employees receive 20 working days.

### 1.2 Part-time employees

Part-time employees receive proportional leave.

## 2. Leave Approval

All leave requires approval.
"""
}

chunks = split_into_sections(sample_document)

for chunk in chunks:
    print("=" * 40)
    print("Section:", chunk["section"])
    print("Subsection:", chunk["subsection"])
    print("Text:", chunk["text"])

print("\nTotal test chunks:", len(chunks))

assert len(chunks) == 4
assert chunks[0]["subsection"] is None
assert chunks[1]["subsection"] == "1.1 Full-time employees"
assert chunks[2]["subsection"] == "1.2 Part-time employees"
assert chunks[3]["section"] == "2. Leave Approval"

print("\nAll subsection tests passed!")
