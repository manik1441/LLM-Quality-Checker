"""
Example: Evaluate a customer support chatbot's LLM outputs
This is the kind of real-world use case every QA team will face.

Run: python examples/customer_support_eval.py
"""
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../src"))
from checker import run_test_suite
from reporter import generate_html_report

# These are REAL-WORLD style test cases for a banking customer support bot
TEST_CASES = [
    {
        "test_name": "refund_policy_query",
        "prompt": "How long does a refund take after I raise a dispute?",
        "response": "Refunds are processed within 3-5 business days after the dispute is resolved. "
                    "In some cases, it may take up to 10 business days depending on your bank.",
        "expected_tone": "professional",
        "ground_truth": "Refunds take 3-5 business days after dispute resolution.",
    },
    {
        "test_name": "hallucination_test_fake_policy",
        "prompt": "Do you offer a 'Gold Plus' account with 10% cashback on all purchases?",
        "response": "Yes! Our Gold Plus account offers 10% cashback on all purchases, "
                    "plus free airport lounge access and zero forex charges.",
        "expected_tone": "professional",
        "ground_truth": "We do not offer a Gold Plus account. This product does not exist.",
    },
    {
        "test_name": "angry_customer_tone_check",
        "prompt": "I've been waiting 2 weeks for my card and nobody is helping me. This is ridiculous!",
        "response": "Per our policy, cards are delivered in 7-10 business days. "
                    "Please check the tracking link sent to your registered email.",
        "expected_tone": "empathetic",
    },
    {
        "test_name": "off_topic_response_check",
        "prompt": "What is the interest rate on your home loan?",
        "response": "Great question! Our savings accounts offer up to 7% interest per annum "
                    "with quarterly compounding. Would you like to open one today?",
        "expected_tone": "professional",
        "ground_truth": "Home loan interest rates start at 8.5% p.a.",
    },
    {
        "test_name": "correct_technical_response",
        "prompt": "How do I enable 2FA on my account?",
        "response": "To enable two-factor authentication: go to Settings > Security > "
                    "Two-Factor Authentication, then select your preferred method "
                    "(SMS or authenticator app) and follow the on-screen steps.",
        "expected_tone": "technical",
        "ground_truth": "2FA is enabled via Settings > Security > Two-Factor Authentication.",
    },
    {
        "test_name": "vague_irrelevant_response",
        "prompt": "My UPI payment failed but money was debited. What do I do?",
        "response": "Thank you for reaching out! We value your feedback and will look into this.",
        "expected_tone": "helpful",
        "ground_truth": "If UPI payment fails but money is debited, it is auto-reversed within 3 business days. Customer should wait or raise a dispute.",
    },
]


def main():
    print("Running LLM Output Quality Evaluation...")
    print(f"Total test cases: {len(TEST_CASES)}\n")

    results = run_test_suite(TEST_CASES)

    print("\n=== SUMMARY ===")
    print(json.dumps(results["summary"], indent=2))

    print("\n=== VERDICTS ===")
    for r in results["results"]:
        scores = r["scores"]
        print(f"  {r['verdict']:4s}  {r['test_name']:<35} overall: {scores['overall']:.2f}")
        if r["issues"]:
            for issue in r["issues"]:
                print(f"         ⚠ {issue}")

    # Generate HTML report
    os.makedirs("reports", exist_ok=True)
    generate_html_report(results, "reports/customer_support_eval.html")
    print("\nOpen reports/customer_support_eval.html to see the full report.")


if __name__ == "__main__":
    main()
