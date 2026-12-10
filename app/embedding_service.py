
from sentence_transformers import SentenceTransformer

MODEL_NAME = "all-MiniLM-L6-v2"

# Load the embedding model.
model = SentenceTransformer(MODEL_NAME)


def generate_embedding(text):
    """
    Convert text into a numerical vector.
    """
    embedding = model.encode(text)

    return embedding


if __name__ == "__main__":
    sample_text = "Full-time employees receive 20 working days of annual leave."

    vector = generate_embedding(sample_text)

    print("Original text:", sample_text)
    print("Vector dimensions:", len(vector))
    print("First 10 numbers:", vector[:10])
