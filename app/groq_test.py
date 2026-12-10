"""Optional manual Groq connectivity check; not an import-time pytest test."""

import os

from dotenv import load_dotenv
from groq import Groq


def main():
    load_dotenv()

    api_key = os.getenv("GROQ_API_KEY")
    model = os.getenv("GROQ_MODEL")

    if not api_key or not model:
        raise ValueError("Missing GROQ_API_KEY or GROQ_MODEL in .env")

    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "user",
                "content": "Explain RAG in one simple sentence."
            }
        ],
        max_tokens=50
    )

    print("Groq connection successful!")
    print(response.choices[0].message.content)


if __name__ == "__main__":
    main()
