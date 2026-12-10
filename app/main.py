
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from app.rag_pipeline import ask_question


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


app = FastAPI(
    title="Kestrel Nova Policy Assistant",
    description="A RAG-powered company policy question-answering API",
    version="1.0.0"
)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)

    @field_validator("question")
    @classmethod
    def validate_question(cls, value):
        if not value.strip():
            raise ValueError("Question cannot be empty.")
        return value


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
def ask(request: AskRequest):
    return ask_question(request.question)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
):
    return JSONResponse(
        status_code=422,
        content={
            "error": "Invalid request. Please provide a question between 1 and 1000 characters."
        }
    )


@app.exception_handler(Exception)
async def internal_exception_handler(
    request: Request,
    exc: Exception
):
    logger.exception("Internal API error while processing request")

    return JSONResponse(
        status_code=500,
        content={"error": "An internal server error occurred."}
    )
