
from app.document_loader import load_documents
from app.chunker import chunk_documents
from app.keyword_search import build_bm25_index
from app.hybrid_search import hybrid_search
from app.evidence_checker import check_evidence
from app.answer_generator import generate_answer
from app.citation_builder import build_citations, validate_citations


INITIAL_EVIDENCE_POOL = 10
RETRY_EVIDENCE_POOL = 15

REFUSAL_ANSWER = (
    "The supplied policies do not contain the answer to that question."
)

documents = load_documents()
chunks = chunk_documents(documents)
bm25 = build_bm25_index(chunks)


def refused_response(question):
    return {
        "question": question,
        "answered": False,
        "answer": REFUSAL_ANSWER,
        "citations": []
    }


def ask_question(question):
    retrieved_chunks = hybrid_search(
        question,
        chunks,
        bm25,
        top_k=INITIAL_EVIDENCE_POOL
    )

    evidence_result = check_evidence(retrieved_chunks, question)

    if not evidence_result["sufficient"]:
        retrieved_chunks = hybrid_search(
            question,
            chunks,
            bm25,
            top_k=RETRY_EVIDENCE_POOL,
            candidate_pool=RETRY_EVIDENCE_POOL
        )

        evidence_result = check_evidence(retrieved_chunks, question)

    if not evidence_result["sufficient"]:
        return refused_response(question)

    result = generate_answer(
        question,
        evidence_result["evidence"]
    )

    # A model refusal is a controlled refusal, not an API failure.
    if not result["supported"]:
        return refused_response(question)

    citations = build_citations(result["evidence"])

    if not validate_citations(
        citations,
        result["evidence"],
        documents
    ):
        raise ValueError("Citation validation failed.")

    return {
        "question": question,
        "answered": True,
        "answer": result["answer"],
        "citations": citations
    }
