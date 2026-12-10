
import re

from rank_bm25 import BM25Okapi

from app.document_loader import load_documents
from app.chunker import chunk_documents


# Keep related policy terms in the same lexical form. This improves recall for
# policy wording such as "approval" when a question asks who must "approve".
TOKEN_NORMALIZATION = {
    "approve": "approve",
    "approval": "approve",
    "approvals": "approve",
    "approved": "approve",
    "approving": "approve",
}


def tokenize(text):
    """
    Convert text into lowercase words.
    """
    tokens = re.findall(r"\b\w+\b", text.lower())

    return [
        TOKEN_NORMALIZATION.get(token, token)
        for token in tokens
    ]


def build_bm25_index(chunks):
    """
    Build a BM25 index from policy chunks.
    """

    tokenized_chunks = [
        tokenize(chunk["text"])
        for chunk in chunks
    ]

    bm25 = BM25Okapi(tokenized_chunks)

    return bm25


def keyword_search(query, chunks, bm25, top_k=5):
    """
    Search policy chunks using BM25.
    """

    query_tokens = tokenize(query)

    scores = bm25.get_scores(query_tokens)

    ranked_indices = sorted(
        range(len(scores)),
        key=lambda index: scores[index],
        reverse=True
    )[:top_k]

    results = []

    for index in ranked_indices:
        results.append({
            "chunk": chunks[index],
            "score": float(scores[index])
        })

    return results


if __name__ == "__main__":

    documents = load_documents()
    chunks = chunk_documents(documents)

    bm25 = build_bm25_index(chunks)

    question = "What is the annual leave entitlement?"

    results = keyword_search(question, chunks, bm25)

    print("BM25 SEARCH RESULTS")

    for rank, result in enumerate(results, start=1):

        chunk = result["chunk"]

        print("\nResult:", rank)
        print("Document:", chunk["doc_id"])
        print("Section:", chunk["section"])
        print("BM25 Score:", round(result["score"], 4))
        print("Text:", chunk["text"][:250])
