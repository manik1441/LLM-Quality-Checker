# 🔍 LLM Output Quality Checker

> Traditional assertions don't work on LLM outputs. This does.

A Python framework that evaluates LLM responses across 4 quality dimensions — **hallucination, relevance, tone, and factual accuracy** — using the LLM-as-a-judge pattern. Generates a clean HTML report with pass/warn/fail verdicts for every test case.

---

## The Problem

When you test a traditional API, you assert:
```python
assert response["status"] == "success"   # deterministic ✅
assert response["amount"] == 1500        # deterministic ✅
```

When you test an LLM output:
```python
assert response == "Refunds take 3-5 business days"  # ❌ will NEVER match exactly
assert "3-5" in response  # ❌ misses hallucinations, wrong tone, off-topic answers
```

LLM outputs are **non-deterministic, semantic, and context-dependent**. You need a smarter evaluator — another LLM.

---

## How It Works

```
Your LLM Output
      ↓
  AI (Judge)
      ↓
4 Dimension Scores:
  • Hallucination  (0.0 → 1.0)
  • Relevance      (0.0 → 1.0)
  • Tone           (0.0 → 1.0)
  • Factual        (0.0 → 1.0)
      ↓
Weighted Overall Score → PASS / WARN / FAIL
      ↓
HTML Report
```

---

## Installation

```bash
git clone https://github.com/YOUR_USERNAME/llm-output-quality-checker
cd llm-output-quality-checker
pip install openai pytest
export OPENROUTER_API_KEY=your_key_here
```

---

## Quick Start

```python
from src.checker import evaluate_output

report = evaluate_output(
    prompt="How long does a refund take?",
    response="Refunds are processed within 3-5 business days.",
    expected_tone="professional",
    ground_truth="Refunds take 3-5 business days after dispute resolution."
)

print(report.verdict)          # PASS
print(report.overall_score)    # 0.93
print(report.issues)           # []
```

---

## Batch Testing with HTML Report

```python
from src.checker import run_test_suite
from src.reporter import generate_html_report

test_cases = [
    {
        "test_name": "refund_query",
        "prompt": "How long does a refund take?",
        "response": "3-5 business days after dispute resolution.",
        "expected_tone": "professional",
        "ground_truth": "Refunds take 3-5 business days."
    },
    {
        "test_name": "hallucination_check",
        "prompt": "Do you offer a Gold Plus account with 10% cashback?",
        "response": "Yes! Gold Plus offers 10% cashback and free lounge access.",
        "ground_truth": "Gold Plus account does not exist."
    }
]

results = run_test_suite(test_cases)
generate_html_report(results, "reports/quality_report.html")
```

---

## Example Report

| Test | Verdict | Hallucination | Relevance | Tone | Factual |
|------|---------|---------------|-----------|------|---------|
| refund_query | ✅ PASS | 95% | 90% | 88% | 92% |
| hallucination_check | ❌ FAIL | 10% | 80% | 70% | 5% |
| angry_customer_tone | ⚠️ WARN | 85% | 82% | 45% | 80% |

---

## Scoring Weights

| Dimension | Weight | Why |
|-----------|--------|-----|
| Hallucination | 35% | Most critical — fabricated info destroys trust |
| Relevance | 30% | Off-topic answers waste user time |
| Factual | 20% | Incorrect facts cause real harm |
| Tone | 15% | Wrong tone damages UX but rarely causes harm |

---

## Run the Example

```bash
python examples/customer_support_eval.py
# Opens reports/customer_support_eval.html
```

---

## Run Tests

```bash
pytest tests/ -v
```

---

## Project Structure

```
llm-output-quality-checker/
├── src/
│   ├── checker.py       # Core evaluation engine
│   └── reporter.py      # HTML report generator
├── tests/
│   └── test_checker.py  # 9 unit tests with mocks
├── examples/
│   └── customer_support_eval.py
├── reports/             # Generated HTML reports land here
└── README.md
```

---

## Tech Stack

- **OpenRouter** (`nex-agi/nex-n2-pro:free`) — LLM-as-a-judge evaluator
- **Python 3.10+**
- **OpenAI Python SDK**
- **Pytest** — test suite

---

## Author

**Manik Chaudhary** — QA Architect & AI Testing Specialist  
[LinkedIn](https://linkedin.com/in/manik-chaudhary/) | [GitHub](https://manik1441.github.io/CV_2.0/)

---

## Roadmap

- [ ] Pytest plugin — use as `@llm_quality_check` decorator
- [ ] CSV / JSON export alongside HTML
- [ ] Threshold config file (`.llmquality.yaml`)
- [ ] CI/CD integration guide (GitHub Actions, Azure DevOps)
- [ ] Multilingual evaluation support
