
from app.document_loader import load_documents
from app.chunker import chunk_documents

from app.vector_store import search_similar_chunks
from app.keyword_search import build_bm25_index, keyword_search

# RRF constant.
RRF_K = 60
DEFAULT_CANDIDATE_POOL = 10


def reciprocal_rank_fusion(vector_results, keyword_results, top_k=5):
    """
    Combine vector and BM25 rankings using RRF.
    """

    fused_scores = {}
    chunk_lookup = {}

    # Process vector search rankings.
    for rank, text in enumerate(vector_results["documents"][0], start=1):

        metadata = vector_results["metadatas"][0][rank - 1]

        chunk_id = (
            f"{metadata['doc_id']}_"
            f"{metadata['section']}_"
            f"{metadata.get('subsection', '')}_"
            f"{metadata['chunk_part']}"
        )

        fused_scores[chunk_id] = (
            fused_scores.get(chunk_id, 0) + 1 / (RRF_K + rank)
        )

        chunk_lookup[chunk_id] = {
            "text": text,
            "metadata": metadata
        }

    # Process BM25 rankings.
    for rank, result in enumerate(keyword_results, start=1):

        chunk = result["chunk"]

        chunk_id = (
            f"{chunk['doc_id']}_"
            f"{chunk['section']}_"
            f"{chunk['subsection'] or ''}_"
            f"{chunk['chunk_part']}"
        )

        fused_scores[chunk_id] = (
            fused_scores.get(chunk_id, 0) + 1 / (RRF_K + rank)
        )

        chunk_lookup[chunk_id] = {
            "text": chunk["text"],
            "metadata": {
                "doc_id": chunk["doc_id"],
                "document_title": chunk["document_title"],
                "section": chunk["section"],
                "subsection": chunk["subsection"] or "",
                "chunk_part": chunk["chunk_part"]
            }
        }

    # Sort chunks by their combined RRF scores.
    ranked_chunks = sorted(
        fused_scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    results = []

    for chunk_id, score in ranked_chunks[:top_k]:

        results.append({
            "chunk_id": chunk_id,
            "text": chunk_lookup[chunk_id]["text"],
            "metadata": chunk_lookup[chunk_id]["metadata"],
            "rrf_score": score
        })

    return results


def hybrid_search(
    question,
    chunks,
    bm25,
    top_k=DEFAULT_CANDIDATE_POOL,
    candidate_pool=DEFAULT_CANDIDATE_POOL
):

    # Retrieve candidates from both search methods.
    pool_size = max(top_k, candidate_pool)

    vector_results = search_similar_chunks(question, top_k=pool_size)

    keyword_results = keyword_search(
        question,
        chunks,
        bm25,
        top_k=pool_size
    )

    # Combine both rankings.
    return reciprocal_rank_fusion(
        vector_results,
        keyword_results,
        top_k=top_k
    )


if __name__ == "__main__":

    documents = load_documents()
    chunks = chunk_documents(documents)

    bm25 = build_bm25_index(chunks)

    question = "How many working days of paid annual leave does a full-time employee receive after completing probation?"

    results = hybrid_search(question, chunks, bm25)

    print("\nHYBRID SEARCH RESULTS")

    for rank, result in enumerate(results, start=1):

        print("\nResult:", rank)
        print("Document:", result["metadata"]["doc_id"])
        print("Section:", result["metadata"]["section"])
        print("RRF Score:", round(result["rrf_score"], 6))
        print("Text:", result["text"][:250])
