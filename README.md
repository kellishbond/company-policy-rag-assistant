# Company Policy Q&A Assistant

A Retrieval-Augmented Generation (RAG) application that answers employee questions using company policy documents. It retrieves relevant policy information, generates grounded answers using an LLM, and provides citations to the original documents.

The system is designed to avoid making up company policies. When the supplied documents do not contain sufficient information to answer a question, it returns a controlled refusal.

## Key Features

- Document ingestion and text extraction.
- Text chunking with overlapping sections.
- Semantic search using vector embeddings.
- Keyword search using BM25.
- Hybrid retrieval using Reciprocal Rank Fusion (RRF).
- Evidence validation before answer generation.
- LLM-powered answer generation using Groq.
- Source citations for supported answers.
- Controlled refusal for unsupported questions.
- REST API built with FastAPI.
- Evaluation script covering 15 test questions.

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| API framework | FastAPI |
| LLM provider | Groq |
| Embedding model | all-MiniLM-L6-v2 |
| Embedding library | Sentence Transformers |
| Vector database | ChromaDB |
| Keyword retrieval | BM25 |
| Hybrid retrieval | Reciprocal Rank Fusion |
| Testing | Pytest |
| Evaluation | Python, Pandas, HTTPX |

## Supplied Candidate Pack

This project was developed using the official Candidate Pack provided for Project 1: Company Policy Q&A Assistant.

The supplied materials included:

- **`policies/`** — 10 fictional company policy documents belonging to Kestrel Nova Ltd, provided as Markdown files.
- **`test_questions.csv`** — 15 test questions used to evaluate the assistant's ability to answer policy-related questions and correctly refuse unsupported questions.
- **`API_CONTRACT.md`** — The required API request and response formats, including the expected structure of the evaluation results CSV.

I used these materials as the source of truth when building and evaluating the application. The implementation follows the API contract and uses the supplied test questions to assess answer accuracy, citation correctness, refusal behaviour, and API reliability.

**Note:** Kestrel Nova Ltd and all company policies in the Candidate Pack are fictional and were provided exclusively for this assessment.

## RAG Architecture

The application follows this workflow:

1. **Document ingestion:** Loads the supplied company policy documents.
2. **Chunking:** Splits documents into smaller overlapping sections.
3. **Embedding:** Converts each chunk into a numerical vector using Sentence Transformers.
4. **Indexing:** Stores the vectors and associated metadata in ChromaDB.
5. **Retrieval:** Searches the vector database and BM25 keyword index.
6. **Hybrid ranking:** Combines the retrieval rankings using Reciprocal Rank Fusion.
7. **Evidence validation:** Checks whether the retrieved information sufficiently supports the question.
8. **Answer generation:** Sends validated evidence to the Groq LLM.
9. **Citation validation:** Builds citations and checks them against the source documents.
10. **Response:** Returns a grounded answer with citations or a controlled refusal.

## Design Choices and Reasons

### 1. Document Chunking

I used a chunk size of approximately **500 words**, with an overlap of **50 words**.

The overlap helps preserve context between neighbouring chunks. Without overlap, important information could be split across two chunks, making retrieval less effective.

### 2. Embedding Model

I selected **all-MiniLM-L6-v2** from Sentence Transformers.

The model produces **384-dimensional embeddings** and runs locally without requiring a paid embedding API.

I chose it because it is lightweight, relatively fast, and suitable for semantic search. It allows the system to find relevant policy information even when an employee uses different wording from the original document.

### 3. Hybrid Retrieval

I combined two retrieval approaches:

- **Vector search:** Finds information based on semantic similarity.
- **BM25 keyword search:** Finds information based on matching important words and phrases.

I combined their rankings using **Reciprocal Rank Fusion (RRF)** with a constant of 60.

I used rank-based fusion rather than directly adding retrieval scores because vector distances and BM25 scores have different scales and meanings.

The system initially retrieves up to 10 fused evidence chunks. If the evidence is insufficient, it retries with a larger retrieval pool of up to 15 chunks.

### 4. Evidence Validation

I added an evidence-checking stage before answer generation.

Its purpose is to check whether the retrieved chunks contain enough relevant information to support the important parts of a question.

This reduces the risk of the LLM answering based on loosely related policy content.

### 5. Refusal Mechanism

The system should not invent answers when the supplied policies do not contain the required information.

It first checks the retrieved evidence. If the evidence is insufficient, it retries retrieval with a larger pool.

If the evidence remains insufficient, or the answer generator declines to support an answer, the API returns a controlled refusal:

"The supplied policies do not contain the answer to that question."

A refusal contains `answered: false` and an empty citations array.

### 6. Citation Validation

Supported answers include citations identifying the source document and policy section.

The citation builder uses the retrieved evidence and validates citations against the original policy documents. This helps ensure that answers can be traced back to their sources.

## API Endpoints

### Health Check

`GET /health`

Example response:

```json
{
  "status": "ok"
}
```

### Ask a Question

`POST /ask`

Request:

```json
{
  "question": "How many days of annual leave do full-time employees receive?"
}
```

A successful response includes:

- The original question.
- `answered: true`.
- A plain-language answer.
- One or more citations.

An unsupported question returns `answered: false`, a refusal message, and an empty citations array.

## Installation and Setup

### 1. Clone the repository

```cmd
git clone https://github.com/kellishbond/company-policy-rag-assistant.git
cd company-policy-rag-assistant
```

### 2. Create a virtual environment

```cmd
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install dependencies

```cmd
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=your_configured_groq_model
```

Replace the placeholder values with your actual Groq API key and configured model.

Do not commit your `.env` file or expose your API key.

### 5. Start the API

```cmd
uvicorn app.main:app --reload
```

The API will be available at:

`http://127.0.0.1:8000`

Interactive API documentation:

`http://127.0.0.1:8000/docs`

## Evaluation

I created an evaluation script to test the application against all 15 supplied questions.

The evaluation checks whether the system:
- Answers supported questions correctly.
- Includes appropriate source citations.
- Refuses questions that are not covered by the supplied policies.
- Handles API requests without unexpected failures.

Run the evaluation:

```cmd
python -m app.evaluate
```

The script generates `Results.csv`, containing the questions, responses, citations, outcomes, and notes.

### Evaluation Results

| Metric | Result |
|---|---:|
| Total questions | 15 |
| Correct answers | 12 |
| Correct refusals | 3 |
| Partially correct | 0 |
| Incorrect answers | 0 |
| Wrong refusals | 0 |
| API failures | 0 |

The 12 answerable questions were successfully answered, while the three unsupported questions were correctly refused.

## Testing

The project includes automated tests.

Run:

```cmd
pytest
```

## Limitations and Future Improvements

- Improve retrieval consistency for questions with unusual wording.
- Expand the evaluation dataset with more complex and ambiguous questions.
- Improve evidence validation for multi-part questions.
- Add authentication and access control for production use.
- Add document update and re-indexing workflows.
- Evaluate retrieval quality using Precision@K and Recall@K.

## Project Deliverables

- Source code.
- FastAPI REST service.
- Evaluation script.
- `Results.csv` containing all 15 evaluation results.
- This README documenting setup, architecture, design choices, and evaluation.

---

**Project:** Company Policy Q&A Assistant  
**Purpose:** Demonstrate a grounded RAG system with hybrid retrieval, evidence validation, citations, and refusal handling.