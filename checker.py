"""
LLM Output Quality Checker
Tests LLM responses for hallucination, relevance, tone, and factual accuracy
using Claude AI as the evaluator (LLM-as-a-judge pattern).
"""

import json
import re
from dataclasses import dataclass
import os
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables from .env file (either in LLM Test directory or CWD)
load_dotenv(dotenv_path=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
load_dotenv()

OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "nex-agi/nex-n2-pro:free")

client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY", "not-configured"),
    base_url=os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),
)

JUDGE_SYSTEM_PROMPT = """You are an expert LLM output evaluator. You evaluate AI-generated responses
objectively and return structured JSON scores.

Always respond with valid JSON only. No explanations outside the JSON.
Be strict but fair. Score each dimension independently.
"""


@dataclass
class QualityReport:
    prompt: str
    response: str
    hallucination_score: float      # 0.0 (hallucinating) to 1.0 (grounded)
    relevance_score: float          # 0.0 (off-topic) to 1.0 (perfectly relevant)
    tone_score: float               # 0.0 (wrong tone) to 1.0 (correct tone)
    factual_score: float            # 0.0 (factually wrong) to 1.0 (factually correct)
    overall_score: float            # weighted average
    issues: list[str]               # list of specific problems found
    verdict: str                    # PASS / WARN / FAIL
    raw_evaluation: dict            # full judge response

    def to_dict(self) -> dict:
        return {
            "prompt": self.prompt,
            "response": self.response[:200] + "..." if len(self.response) > 200 else self.response,
            "scores": {
                "hallucination": self.hallucination_score,
                "relevance": self.relevance_score,
                "tone": self.tone_score,
                "factual": self.factual_score,
                "overall": self.overall_score
            },
            "issues": self.issues,
            "verdict": self.verdict
        }


def evaluate_output(
    prompt: str,
    response: str,
    expected_tone: str = "professional",
    context: str = "",
    ground_truth: str = ""
) -> QualityReport:
    """
    Evaluate a single LLM output across 4 quality dimensions.

    Args:
        prompt: The original prompt sent to the LLM
        response: The LLM's response to evaluate
        expected_tone: Expected tone e.g. 'professional', 'friendly', 'technical', 'empathetic'
        context: Optional context/background info the LLM should have used
        ground_truth: Optional known correct answer for factual checking

    Returns:
        QualityReport with scores, issues, and verdict
    """
    ground_truth_section = f"\nGround Truth / Expected Answer:\n{ground_truth}" if ground_truth else ""
    context_section = f"\nContext the LLM had access to:\n{context}" if context else ""

    eval_prompt = f"""Evaluate this LLM response across 4 dimensions.

Original Prompt:
{prompt}

LLM Response:
{response}
{context_section}
{ground_truth_section}

Expected Tone: {expected_tone}

Evaluate and return JSON with this exact structure:
{{
  "hallucination": {{
    "score": <0.0 to 1.0>,
    "reasoning": "<brief explanation>",
    "issues": ["<specific hallucination if found>"]
  }},
  "relevance": {{
    "score": <0.0 to 1.0>,
    "reasoning": "<brief explanation>",
    "issues": ["<off-topic elements if any>"]
  }},
  "tone": {{
    "score": <0.0 to 1.0>,
    "reasoning": "<brief explanation>",
    "issues": ["<tone mismatch details if any>"]
  }},
  "factual": {{
    "score": <0.0 to 1.0>,
    "reasoning": "<brief explanation>",
    "issues": ["<factual errors if any>"]
  }},
  "summary": "<one sentence overall assessment>"
}}

Scoring guide:
- hallucination: 1.0 = no hallucination, everything grounded; 0.0 = major fabrications
- relevance: 1.0 = directly answers the prompt; 0.0 = completely off-topic
- tone: 1.0 = matches expected tone perfectly; 0.0 = completely wrong tone
- factual: 1.0 = all facts correct; 0.0 = multiple factual errors (skip if no ground truth)
"""

    message = client.chat.completions.create(
        model=OPENROUTER_MODEL,
        max_tokens=1500,
        messages=[
            {"role": "system", "content": JUDGE_SYSTEM_PROMPT},
            {"role": "user", "content": eval_prompt}
        ]
    )

    raw = (message.choices[0].message.content or "").strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    
    start = raw.find("{")
    end = raw.rfind("}")
    if start >= 0 and end > start:
        raw = raw[start:end + 1]
        
    try:
        evaluation = json.loads(raw)
    except json.JSONDecodeError as e:
        print(f"\n--- JSON DECODE ERROR ---")
        print(f"Raw response from model was:\n{raw}")
        print(f"-------------------------\n")
        raise e

    # Extract scores
    h_score = evaluation["hallucination"]["score"]
    r_score = evaluation["relevance"]["score"]
    t_score = evaluation["tone"]["score"]
    f_score = evaluation["factual"]["score"]

    # Weighted overall score
    overall = round((h_score * 0.35) + (r_score * 0.30) + (t_score * 0.15) + (f_score * 0.20), 2)

    # Collect all issues
    all_issues = []
    for dim in ["hallucination", "relevance", "tone", "factual"]:
        all_issues.extend(evaluation[dim].get("issues", []))
    all_issues = [i for i in all_issues if i]  # remove empty strings

    # Verdict
    if overall >= 0.80:
        verdict = "PASS"
    elif overall >= 0.60:
        verdict = "WARN"
    else:
        verdict = "FAIL"

    return QualityReport(
        prompt=prompt,
        response=response,
        hallucination_score=h_score,
        relevance_score=r_score,
        tone_score=t_score,
        factual_score=f_score,
        overall_score=overall,
        issues=all_issues,
        verdict=verdict,
        raw_evaluation=evaluation
    )


def run_test_suite(test_cases: list[dict]) -> dict:
    """
    Run a batch of LLM output evaluations and return a summary report.

    Args:
        test_cases: List of dicts with keys:
                    - prompt (required)
                    - response (required)
                    - expected_tone (optional, default: 'professional')
                    - context (optional)
                    - ground_truth (optional)
                    - test_name (optional)

    Returns:
        Summary dict with all results, pass/warn/fail counts, and overall health score
    """
    results = []
    passed = warned = failed = 0

    for i, case in enumerate(test_cases):
        test_name = case.get("test_name", f"test_{i+1}")
        print(f"  Evaluating: {test_name}...")

        report = evaluate_output(
            prompt=case["prompt"],
            response=case["response"],
            expected_tone=case.get("expected_tone", "professional"),
            context=case.get("context", ""),
            ground_truth=case.get("ground_truth", "")
        )

        result = report.to_dict()
        result["test_name"] = test_name
        results.append(result)

        if report.verdict == "PASS":
            passed += 1
        elif report.verdict == "WARN":
            warned += 1
        else:
            failed += 1

    total = len(test_cases)
    health = round((passed + warned * 0.5) / total * 100, 1) if total > 0 else 0

    return {
        "summary": {
            "total": total,
            "passed": passed,
            "warned": warned,
            "failed": failed,
            "health_score": f"{health}%"
        },
        "results": results
    }
