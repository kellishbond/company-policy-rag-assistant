
import os
import json

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")
model = os.getenv("GROQ_MODEL")

if not api_key or not model:
    raise ValueError("Missing GROQ_API_KEY or GROQ_MODEL in .env")

client = Groq(api_key=api_key)


def generate_answer(question, evidence):
    if not evidence:
        raise ValueError("Cannot generate an answer without policy evidence.")

    context_parts = []

    for index, item in enumerate(evidence, start=1):
        context_parts.append(
            f"""
Evidence {index}:
Document: {item['doc_id']}
Section: {item['section']}
Text:
{item['text']}
"""
        )

    context = "\n".join(context_parts)

    prompt = f"""
You are a precise company policy assistant for Kestrel Nova Ltd.

Answer the employee's question using ONLY the supplied policy evidence.

STRICT RULES:

1. Never use general knowledge or invent company policies.
2. Answer every material part of the employee's question.
3. Do not omit important conditions stated in the evidence.
4. Preserve eligibility conditions, including employee type and employment status.
5. Preserve numbers, limits, deadlines, durations and approval requirements.
6. When a policy gives a minimum and specific days, include BOTH.
7. When a policy gives a duration and conditions on when or how it can be used,
   include BOTH the duration and those conditions.
8. If a question asks about an amount, compare it with the applicable policy limit.
9. If a question asks who approves something, name every required approver.
10. Use plain, concise English. Do not add irrelevant policy details.
11. Every factual statement must be supported by the supplied evidence.
12. If the evidence does not support every material part of the question,
    set supported to false.
13. Select every evidence number actually used in the answer.

IMPORTANT COMPLETENESS EXAMPLES:

- If evidence says hybrid employees must work from the office at least
  2 days per week and Tuesday and Thursday are anchor days, include both facts.
- If evidence says permanent employees receive a yearly learning budget,
  state that the entitlement applies to permanent employees.
- If evidence says paternity leave is 10 working days, within 3 months,
  and can be taken in up to two blocks, include all three conditions.
- If a hotel costs NGN 70,000 and the domestic limit is NGN 80,000,
  explicitly state that it is within the limit.
- If claims above NGN 50,000 require line manager and Finance approval,
  name both approvers.
Preserve all material policy conditions, including eligibility requirements,

minimums or maximums, limits, deadlines, exceptions, approval requirements,
and other important restrictions. Do not omit conditions that affect the answer.

Return valid JSON only in this structure:

{{
    "answer": "Complete plain-English answer",
    "supported": true,
    "evidence_numbers": [1]
}}

If the evidence is insufficient, return:

{{
    "answer": "The supplied policies do not contain the answer to that question.",
    "supported": false,
    "evidence_numbers": []
}}

EMPLOYEE QUESTION:
{question}

POLICY EVIDENCE:
{context}
"""

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0,
        max_tokens=700,
        response_format={"type": "json_object"}
    )

    result = json.loads(response.choices[0].message.content)

    if not isinstance(result.get("supported"), bool):
        raise ValueError("Invalid supported value from Groq.")

    if not isinstance(result.get("answer"), str) or not result["answer"].strip():
        raise ValueError("Groq returned an empty or invalid answer.")

    if not isinstance(result.get("evidence_numbers"), list):
        raise ValueError("Invalid evidence numbers from Groq.")

    selected_evidence = []

    if result["supported"]:
        for number in result["evidence_numbers"]:
            if (
                not isinstance(number, int)
                or isinstance(number, bool)
                or number < 1
                or number > len(evidence)
            ):
                raise ValueError("Groq returned an invalid evidence number.")

            selected_evidence.append(evidence[number - 1])

        if not selected_evidence:
            raise ValueError("Supported answer has no supporting evidence.")

    elif result["evidence_numbers"]:
        raise ValueError("Unsupported answer must not select evidence.")

    return {
        "answer": result["answer"].strip(),
        "supported": result["supported"],
        "evidence": selected_evidence
    }


if __name__ == "__main__":
    question = (
        "How many working days of paid annual leave does "
        "a full-time employee receive after completing probation?"
    )

    evidence = [
        {
            "doc_id": "01_annual_leave_policy",
            "section": "3. Entitlement",
            "text": (
                "Full-time employees receive 20 working days of "
                "paid annual leave per calendar year after completing probation."
            )
        }
    ]

    result = generate_answer(question, evidence)
    print(result)
