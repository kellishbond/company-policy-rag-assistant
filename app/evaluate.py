
import re
import time
import unicodedata

import httpx
import pandas as pd

QUESTIONS_FILE = "data/Test_questions.csv"
RESULTS_FILE = "Results.csv"
API_URL = "http://127.0.0.1:8000/ask"

EXPECTED_FACTS = {
    1: [["20 working days", "20 days"]],
    2: [
        ["5 unused days", "5 unused leave days", "5 days"],
        ["march 31", "31 march"]
    ],
    3: [
        ["more than 2", "more than two", "over 2", "over two"],
        ["consecutive working days"]
    ],
    4: [
        ["tuesday"],
        ["thursday"],
        ["2 days", "two days", "2 days per week"]
    ],
    5: [["21 days", "21 working days"]],
    6: [["30 days"]],
    7: [["24 hours"], ["it support"]],
    8: [["400,000", "400000", "400k"], ["permanent employee", "permanent"]],
    9: [
        ["10 working days", "10 days"],
        ["3 months", "three months"]
    ],
    10: [
        ["15,000", "15000", "15k"],
        ["5 working days", "5 days"],
        ["compliance"]
    ],
    11: [
        ["80,000", "80000", "80k"],
        ["line manager"],
        ["finance"]
    ],
    12: [
        ["150,000", "150000", "150k"],
        ["basic daily rate", "accrued leave", "unused annual leave"]
    ]
}

EXPECTED_DOCS = {
    1: ["01_annual_leave_policy"],
    2: ["01_annual_leave_policy"],
    3: ["02_sick_leave_policy"],
    4: ["03_remote_and_hybrid_work_policy"],
    5: ["04_business_travel_policy"],
    6: ["05_expense_reimbursement_policy"],
    7: ["06_it_equipment_and_security_policy"],
    8: ["07_learning_and_development_policy"],
    9: ["08_parental_leave_policy"],
    10: ["09_code_of_conduct_gifts_policy"],
    11: [
        "04_business_travel_policy",
        "05_expense_reimbursement_policy"
    ],
    12: [
        "07_learning_and_development_policy",
        "01_annual_leave_policy"
    ]
}

def normalize_answer(answer):
    answer = unicodedata.normalize("NFKC", answer)
    answer = re.sub(r"\s+", " ", answer)
    return answer.lower().strip()

def evaluate_answer(question_id, response):
    answered = response.get("answered", False)
    answer = response.get("answer", "")
    citations = response.get("citations", [])

    if question_id in [13, 14, 15]:
        if not answered and not citations:
            return "correct_refusal", "Correctly refused an unsupported question."
        if answered:
            return "missed_refusal", "Should have refused: the policies do not cover this question."
        return "incorrect", "Refusal response contained unexpected citations."

    if not answered:
        return "wrong_refusal", "The question is covered by the supplied policies, but the system refused."

    answer_lower = normalize_answer(answer)
    matched_groups = 0

    for alternatives in EXPECTED_FACTS[question_id]:
        if any(term in answer_lower for term in alternatives):
            matched_groups += 1

    cited_docs = {
        citation.get("doc_id")
        for citation in citations
    }

    required_docs = set(EXPECTED_DOCS[question_id])
    docs_covered = required_docs.issubset(cited_docs)

    total_groups = len(EXPECTED_FACTS[question_id])

    if matched_groups == total_groups and docs_covered and citations:
        return "correct", "Passed automated fact and citation checks."

    if matched_groups > 0 and citations:
        return "partially_correct", (
            f"Matched {matched_groups}/{total_groups} key fact checks. "
            f"All required documents cited: {docs_covered}. Review manually."
        )

    return "incorrect", (
        f"Matched {matched_groups}/{total_groups} key fact checks. "
        f"All required documents cited: {docs_covered}. Review answer."
    )

def main():
    questions = pd.read_csv(QUESTIONS_FILE)
    results = []
    failures = 0

    with httpx.Client(timeout=60.0) as client:
        for _, row in questions.iterrows():
            question_id = int(row["id"])
            question = str(row["question"])

            print(f"\nEvaluating question {question_id}: {question}")

            try:
                response = client.post(
                    API_URL,
                    json={"question": question}
                )

                if response.status_code != 200:
                    failures += 1
                    result = {
                        "id": question_id,
                        "question": question,
                        "answered": False,
                        "answer": "",
                        "citations": "",
                        "outcome": "incorrect",
                        "notes": f"API returned HTTP {response.status_code}: {response.text}"
                    }
                else:
                    data = response.json()
                    outcome, notes = evaluate_answer(question_id, data)

                    citation_summary = ";".join(
                        f"{item.get('doc_id', '')}#{item.get('section', '')}"
                        for item in data.get("citations", [])
                    )

                    result = {
                        "id": question_id,
                        "question": question,
                        "answered": data.get("answered", False),
                        "answer": data.get("answer", ""),
                        "citations": citation_summary,
                        "outcome": outcome,
                        "notes": notes
                    }

                print("Outcome:", result["outcome"])
                results.append(result)

            except Exception as error:
                failures += 1
                results.append({
                    "id": question_id,
                    "question": question,
                    "answered": False,
                    "answer": "",
                    "citations": "",
                    "outcome": "incorrect",
                    "notes": f"Request failed: {error}"
                })

            time.sleep(0.5)

    columns = [
        "id", "question", "answered", "answer",
        "citations", "outcome", "notes"
    ]

    results_df = pd.DataFrame(results, columns=columns)
    results_df.to_csv(RESULTS_FILE, index=False)

    print("\n===== EVALUATION SUMMARY =====")
    print(results_df["outcome"].value_counts().to_string())
    print(f"\nTotal questions: {len(results_df)}")
    print(f"API failures: {failures}")
    print(f"Results saved to: {RESULTS_FILE}")
    print("\nNote: Automated checks are a first pass. Review answer wording and citations manually.")

if __name__ == "__main__":
    main()