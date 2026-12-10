import copy
import importlib
import json
from types import SimpleNamespace

import pytest

from app.chunker import chunk_documents
from app.citation_builder import build_citations, validate_citations
from app.document_loader import load_documents
from app.evaluate import evaluate_answer
from app.evidence_checker import check_evidence
from app.keyword_search import build_bm25_index, keyword_search


DOCUMENTS = load_documents()
CHUNKS = chunk_documents(DOCUMENTS)


def _chunk(doc_id, section_number):
    return next(
        chunk for chunk in CHUNKS
        if (
            chunk["doc_id"] == doc_id
            and chunk["section_number"] == str(section_number)
        )
    )


def _retrieved(*chunks):
    return [
        {
            "text": chunk["text"],
            "metadata": chunk,
            "rrf_score": 1.0 / (index + 1),
        }
        for index, chunk in enumerate(chunks)
    ]


def test_q2_carryover_wording_is_evaluated_correctly():
    response = {
        "answered": True,
        "answer": (
            "You may carry over up to 5 unused leave days, and they must be "
            "used by 31 March."
        ),
        "citations": [{"doc_id": "01_annual_leave_policy"}],
    }

    outcome, _ = evaluate_answer(2, response)

    assert outcome == "correct"


@pytest.mark.parametrize(
    ("question", "doc_id", "section_number"),
    [
        (
            "Which days am I expected to be in the office?",
            "03_remote_and_hybrid_work_policy",
            1,
        ),
        (
            "What is my yearly budget for training and courses?",
            "07_learning_and_development_policy",
            1,
        ),
        (
            "How much paternity leave do I get?",
            "08_parental_leave_policy",
            2,
        ),
    ],
)
def test_single_part_policy_questions_select_the_direct_section(
    question,
    doc_id,
    section_number,
):
    result = check_evidence(_retrieved(_chunk(doc_id, section_number)), question)

    assert result["sufficient"] is True
    assert len(result["evidence"]) == 1
    assert result["evidence"][0]["doc_id"] == doc_id
    assert result["evidence"][0]["section_number"] == str(section_number)


def test_q11_selects_hotel_limit_and_expense_approval_evidence():
    accommodation = _chunk("04_business_travel_policy", 4)
    approvals = _chunk("05_expense_reimbursement_policy", 3)
    question = (
        "I stayed in a hotel costing NGN 70,000 per night on a domestic work "
        "trip. Is that within the limit, and who needs to approve my claim?"
    )

    result = check_evidence(_retrieved(accommodation, approvals), question)

    assert result["sufficient"] is True
    assert {
        (item["doc_id"], item["section_number"])
        for item in result["evidence"]
    } == {
        ("04_business_travel_policy", "4"),
        ("05_expense_reimbursement_policy", "3"),
    }


def test_q11_bm25_matches_approval_wording():
    bm25 = build_bm25_index(CHUNKS)
    question = "Who needs to approve my expense claim?"

    results = keyword_search(question, CHUNKS, bm25, top_k=10)

    assert any(
        result["chunk"]["doc_id"] == "05_expense_reimbursement_policy"
        and result["chunk"]["section_number"] == "3"
        for result in results
    )


@pytest.mark.parametrize(
    ("question", "irrelevant_chunk"),
    [
        (
            "What percentage of my salary does the company contribute to my pension?",
            _chunk("03_remote_and_hybrid_work_policy", 3),
        ),
        (
            "Can I bring my dog to the office?",
            _chunk("03_remote_and_hybrid_work_policy", 1),
        ),
        (
            "What is the vesting schedule for employee stock options?",
            _chunk("01_annual_leave_policy", 2),
        ),
    ],
)
def test_unsupported_questions_reject_superficially_related_chunks(
    question,
    irrelevant_chunk,
):
    result = check_evidence(_retrieved(irrelevant_chunk), question)

    assert result["sufficient"] is False
    assert result["evidence"] == []


def test_citations_use_numeric_sections_and_original_policy_quotes():
    carryover = _chunk("01_annual_leave_policy", 5)
    evidence = [{
        "doc_id": carryover["doc_id"],
        "section": carryover["section"],
        "section_number": carryover["section_number"],
        "text": carryover["text"],
    }]

    citations = build_citations(evidence)

    assert citations[0]["section"] == "5"
    assert citations[0]["quote"] == carryover["text"]
    assert validate_citations(citations, evidence, DOCUMENTS) is True


def test_invalid_citation_is_rejected_against_original_source():
    carryover = _chunk("01_annual_leave_policy", 5)
    evidence = [{
        "doc_id": carryover["doc_id"],
        "section": carryover["section"],
        "section_number": carryover["section_number"],
        "text": carryover["text"],
    }]
    citations = build_citations(evidence)
    invalid = copy.deepcopy(citations)
    invalid[0]["quote"] = "Employees receive 50 working days of annual leave."

    assert validate_citations(invalid, evidence, DOCUMENTS) is False


def test_answer_generator_prompt_requires_material_conditions(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("GROQ_MODEL", "test-model")

    generator = importlib.import_module("app.answer_generator")
    captured = {}

    class FakeCompletions:
        def create(self, **kwargs):
            captured["prompt"] = kwargs["messages"][0]["content"]
            payload = {
                "answer": "A mocked supported answer.",
                "supported": True,
                "evidence_numbers": [1],
            }
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(content=json.dumps(payload))
                    )
                ]
            )

    fake_client = SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions()))
    monkeypatch.setattr(generator, "client", fake_client)

    evidence = [{
        "doc_id": "03_remote_and_hybrid_work_policy",
        "section": "1. Hybrid working model",
        "text": _chunk("03_remote_and_hybrid_work_policy", 1)["text"],
    }]
    result = generator.generate_answer(
        "Which days am I expected to be in the office?",
        evidence,
    )

    assert result["supported"] is True
    prompt = captured["prompt"].lower()
    assert "eligibility" in prompt
    assert "minimums or maximums" in prompt
    assert "deadlines" in prompt
    assert "approval requirements" in prompt
