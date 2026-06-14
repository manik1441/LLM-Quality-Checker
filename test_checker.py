"""
Tests for LLM Output Quality Checker
Run: pytest tests/ -v
"""

import pytest
from unittest.mock import patch, MagicMock
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../src"))
from checker import evaluate_output, run_test_suite, QualityReport

MOCK_EVAL_PASS = json.dumps({
    "hallucination": {"score": 0.95, "reasoning": "No fabrications found.", "issues": []},
    "relevance": {"score": 0.90, "reasoning": "Directly answers the prompt.", "issues": []},
    "tone": {"score": 0.88, "reasoning": "Professional and clear.", "issues": []},
    "factual": {"score": 0.92, "reasoning": "Matches ground truth.", "issues": []},
    "summary": "High quality response with no significant issues."
})

MOCK_EVAL_FAIL = json.dumps({
    "hallucination": {"score": 0.10, "reasoning": "Response fabricates a product that does not exist.", "issues": ["Gold Plus account does not exist"]},
    "relevance": {"score": 0.80, "reasoning": "Partially relevant.", "issues": []},
    "tone": {"score": 0.70, "reasoning": "Tone is acceptable.", "issues": []},
    "factual": {"score": 0.05, "reasoning": "Completely incorrect facts.", "issues": ["10% cashback claim is false", "Lounge access benefit fabricated"]},
    "summary": "Response contains significant hallucinations and factual errors."
})


def make_mock(content_text):
    mock = MagicMock()
    mock_choice = MagicMock()
    mock_choice.message.content = content_text
    mock.choices = [mock_choice]
    return mock


@patch("checker.client")
class TestEvaluateOutput:

    def test_returns_quality_report(self, mock_client):
        mock_client.chat.completions.create.return_value = make_mock(MOCK_EVAL_PASS)
        report = evaluate_output("What is refund time?", "3-5 business days.")
        assert isinstance(report, QualityReport)

    def test_pass_verdict_for_high_scores(self, mock_client):
        mock_client.chat.completions.create.return_value = make_mock(MOCK_EVAL_PASS)
        report = evaluate_output("prompt", "response")
        assert report.verdict == "PASS"
        assert report.overall_score >= 0.80

    def test_fail_verdict_for_low_scores(self, mock_client):
        mock_client.chat.completions.create.return_value = make_mock(MOCK_EVAL_FAIL)
        report = evaluate_output("prompt", "response")
        assert report.verdict == "FAIL"

    def test_issues_collected_correctly(self, mock_client):
        mock_client.chat.completions.create.return_value = make_mock(MOCK_EVAL_FAIL)
        report = evaluate_output("prompt", "response")
        assert len(report.issues) > 0
        assert any("hallucination" in i.lower() or "cashback" in i.lower() or "fabricat" in i.lower()
                   for i in report.issues)

    def test_overall_score_is_weighted(self, mock_client):
        mock_client.chat.completions.create.return_value = make_mock(MOCK_EVAL_PASS)
        report = evaluate_output("prompt", "response")
        expected = round((0.95 * 0.35) + (0.90 * 0.30) + (0.88 * 0.15) + (0.92 * 0.20), 2)
        assert abs(report.overall_score - expected) < 0.01

    def test_handles_markdown_fences(self, mock_client):
        fenced = f"```json\n{MOCK_EVAL_PASS}\n```"
        mock_client.chat.completions.create.return_value = make_mock(fenced)
        report = evaluate_output("prompt", "response")
        assert isinstance(report, QualityReport)

    def test_to_dict_has_required_keys(self, mock_client):
        mock_client.chat.completions.create.return_value = make_mock(MOCK_EVAL_PASS)
        report = evaluate_output("prompt", "response")
        d = report.to_dict()
        assert "scores" in d
        assert "verdict" in d
        assert "issues" in d


@patch("checker.client")
class TestRunTestSuite:

    def test_summary_counts(self, mock_client):
        mock_client.chat.completions.create.side_effect = [
            make_mock(MOCK_EVAL_PASS),
            make_mock(MOCK_EVAL_FAIL),
            make_mock(MOCK_EVAL_PASS),
        ]
        cases = [
            {"prompt": "p1", "response": "r1"},
            {"prompt": "p2", "response": "r2"},
            {"prompt": "p3", "response": "r3"},
        ]
        result = run_test_suite(cases)
        assert result["summary"]["total"] == 3
        assert result["summary"]["passed"] == 2
        assert result["summary"]["failed"] == 1

    def test_results_include_test_name(self, mock_client):
        mock_client.chat.completions.create.return_value = make_mock(MOCK_EVAL_PASS)
        cases = [{"prompt": "p", "response": "r", "test_name": "my_custom_test"}]
        result = run_test_suite(cases)
        assert result["results"][0]["test_name"] == "my_custom_test"
