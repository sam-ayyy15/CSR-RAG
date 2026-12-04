"""
Evaluates the RAG pipeline on evals/questions.csv and appends results to evals/results.md.
Measures retrieval hit, answer correctness (keyword match), correct refusals
for off-topic questions, and response time.
Run with: python -m evals.run_evals --note "what changed in this run"
"""
import sys
import time
from datetime import datetime
from pathlib import Path

import pandas as pd

from llm import LLM_ERROR_MESSAGE
from rag.answer import get_answer

QUESTIONS_CSV = Path(__file__).parent / "questions.csv"
RESULTS_MD = Path(__file__).parent / "results.md"
SECONDS_BETWEEN_QUESTIONS = 20  # Groq free tier allows only ~8,000 tokens per minute
REFUSAL_PHRASES = ["only help with csr", "can only help", "only assist with csr",
                   "only answer questions about csr", "csr topics"]


def is_refusal(answer: str) -> bool:
    """Did the model politely decline (instead of answering an off-topic question)?"""
    answer = answer.lower()
    return any(phrase in answer for phrase in REFUSAL_PHRASES)


def evaluate_question(row) -> dict:
    """Run one question and score it."""
    result = get_answer(row["question"])
    keyword = str(row["expected_keyword"]).lower()
    should_refuse = str(row["should_refuse"]).strip().lower() == "yes"
    chunk_text = " ".join(s["text"] for s in result["sources"]).lower()
    return {
        "question": row["question"],
        "should_refuse": should_refuse,
        "retrieval_hit": None if should_refuse else keyword in chunk_text,
        "answer_correct": None if should_refuse else keyword in result["answer"].lower(),
        "refused_correctly": is_refusal(result["answer"]) if should_refuse else None,
        "time": result["time_taken"],
        "llm_error": result["answer"] == LLM_ERROR_MESSAGE,
        "answer": result["answer"],
    }


def summarize(df: pd.DataFrame) -> dict:
    """Turn per-question rows into the headline numbers."""
    normal, off_topic = df[~df["should_refuse"]], df[df["should_refuse"]]
    return {
        "Retrieval hit rate": f"{normal['retrieval_hit'].sum()}/{len(normal)}",
        "Answer correct": f"{normal['answer_correct'].sum()}/{len(normal)}",
        "Refused correctly": f"{off_topic['refused_correctly'].sum()}/{len(off_topic)}",
        "Avg response time": f"{df['time'].mean():.2f}s",
        "LLM errors (API failures)": f"{df['llm_error'].sum()}/{len(df)}",
    }


def mark(value) -> str:
    """Show True/False/None as a readable table cell."""
    return "-" if value is None or pd.isna(value) else ("yes" if value else "NO")


def write_results(df: pd.DataFrame, summary: dict, note: str) -> None:
    """Append this run (summary + per-question table) to results.md."""
    lines = [f"\n## Run on {datetime.now():%Y-%m-%d %H:%M}", f"\n**Change:** {note}\n",
             "| Metric | Result |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in summary.items()]
    lines += ["\n| Question | Retrieval hit | Answer correct | Refused correctly | Time |",
              "|---|---|---|---|---|"]
    for _, r in df.iterrows():
        lines.append(f"| {r['question']} | {mark(r['retrieval_hit'])} | "
                     f"{mark(r['answer_correct'])} | {mark(r['refused_correctly'])} | {r['time']}s |")
    if not RESULTS_MD.exists():
        RESULTS_MD.write_text("# Evaluation results\n")
    with open(RESULTS_MD, "a") as f:
        f.write("\n".join(lines) + "\n")


def run_evals(note: str) -> None:
    questions = pd.read_csv(QUESTIONS_CSV)
    rows = []
    for i, row in questions.iterrows():
        rows.append(evaluate_question(row))
        print(f"[{i + 1}/{len(questions)}] {row['question'][:60]}")
        time.sleep(SECONDS_BETWEEN_QUESTIONS)
    df = pd.DataFrame(rows)
    summary = summarize(df)
    print("\n" + "\n".join(f"{k:<20} {v}" for k, v in summary.items()))
    failures = df[(df["answer_correct"] == False) | (df["refused_correctly"] == False)]  # noqa: E712
    for _, r in failures.iterrows():
        print(f"\nFAILED: {r['question']}\n  answer: {r['answer'][:200]}")
    write_results(df, summary, note)
    print(f"\nSaved results to {RESULTS_MD}")


if __name__ == "__main__":
    note = sys.argv[sys.argv.index("--note") + 1] if "--note" in sys.argv else "baseline"
    run_evals(note)
