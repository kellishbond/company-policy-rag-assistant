
import chromadb

from app.document_loader import load_documents
from app.chunker import chunk_documents
from app.embedding_service import generate_embedding


# Create a persistent ChromaDB client.
client = chromadb.PersistentClient(path="chroma_db")

# Create or access our policy collection.
collection = client.get_or_create_collection(
    name="company_policies",
    metadata={"hnsw:space": "cosine"}
)


def store_chunks(chunks):
    """
    Generate embeddings and store policy chunks in ChromaDB.
    """

    for index, chunk in enumerate(chunks):

        # Generate a unique ID for each chunk.
        chunk_id = f"{chunk['doc_id']}_{chunk['section']}_{chunk['subsection']}_{chunk['chunk_part']}"

        # Convert the chunk text into an embedding.
        embedding = generate_embedding(chunk["text"])

        # Store the chunk, embedding and metadata.
        collection.upsert(
            ids=[chunk_id],
            documents=[chunk["text"]],
            embeddings=[embedding.tolist()],
            metadatas=[{
                "doc_id": chunk["doc_id"],
                "document_title": chunk["document_title"],
                "section": chunk["section"],
                "subsection": chunk["subsection"] or "",
                "chunk_part": chunk["chunk_part"]
            }]
        )

    print(f"Successfully stored {len(chunks)} chunks.")


def search_similar_chunks(question, top_k=5):
    """
    Convert a question into an embedding
    and retrieve the most similar policy chunks.
    """

    # Convert the question into a vector.
    question_embedding = generate_embedding(question)

    # Search ChromaDB for similar vectors.
    results = collection.query(
        query_embeddings=[question_embedding.tolist()],
        n_results=top_k
    )

    return results


if __name__ == "__main__":

    documents = load_documents()
    chunks = chunk_documents(documents)

    store_chunks(chunks)
    question = "How many days of annual leave can I take?"

    results = search_similar_chunks(question)

    print("\nSEARCH RESULTS")

    for index, text in enumerate(results["documents"][0]):
        metadata = results["metadatas"][0][index]
        distance = results["distances"][0][index]

        print("\nResult:", index + 1)
        print("Document:", metadata["doc_id"])
        print("Section:", metadata["section"])
        print("Distance:", distance)
        print("Text:", text[:250])

    print("Collection name:", collection.name)
    print("Total stored records:", collection.count())
