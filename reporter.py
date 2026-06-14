"""
Report Generator — produces a clean HTML report from test suite results.
"""

from datetime import datetime


def score_color(score: float) -> str:
    if score >= 0.80:
        return "#22c55e"
    elif score >= 0.60:
        return "#f59e0b"
    return "#ef4444"


def verdict_badge(verdict: str) -> str:
    colors = {"PASS": "#22c55e", "WARN": "#f59e0b", "FAIL": "#ef4444"}
    color = colors.get(verdict, "#94a3b8")
    return f'<span style="background:{color};color:#fff;padding:3px 10px;border-radius:12px;font-size:12px;font-weight:600;">{verdict}</span>'


def score_bar(score: float) -> str:
    pct = int(score * 100)
    color = score_color(score)
    return f'''
    <div style="display:flex;align-items:center;gap:8px;">
      <div style="flex:1;background:#e2e8f0;border-radius:4px;height:8px;">
        <div style="width:{pct}%;background:{color};border-radius:4px;height:8px;"></div>
      </div>
      <span style="font-size:12px;font-weight:600;color:{color};width:36px;">{pct}%</span>
    </div>'''


def generate_html_report(suite_results: dict, output_path: str = "reports/llm_quality_report.html"):
    summary = suite_results["summary"]
    results = suite_results["results"]
    timestamp = datetime.now().strftime("%d %b %Y, %I:%M %p")

    health = summary["health_score"]
    health_val = float(health.replace("%", ""))
    health_color = score_color(health_val / 100)

    rows = ""
    for r in results:
        scores = r["scores"]
        issues_html = ""
        if r["issues"]:
            issues_html = "<ul style='margin:4px 0 0 0;padding-left:16px;'>" + \
                "".join(f"<li style='font-size:12px;color:#64748b'>{i}</li>" for i in r["issues"]) + \
                "</ul>"
        else:
            issues_html = '<span style="font-size:12px;color:#22c55e;">No issues found</span>'

        rows += f"""
        <tr style="border-bottom:1px solid #e2e8f0;">
          <td style="padding:14px 12px;font-weight:500;font-size:13px;">{r['test_name']}</td>
          <td style="padding:14px 12px;">{verdict_badge(r['verdict'])}</td>
          <td style="padding:14px 12px;min-width:120px;">{score_bar(scores['hallucination'])}</td>
          <td style="padding:14px 12px;min-width:120px;">{score_bar(scores['relevance'])}</td>
          <td style="padding:14px 12px;min-width:120px;">{score_bar(scores['tone'])}</td>
          <td style="padding:14px 12px;min-width:120px;">{score_bar(scores['factual'])}</td>
          <td style="padding:14px 12px;">
            <div style="font-size:12px;color:#475569;max-width:260px;">{r['response'][:120]}...</div>
            {issues_html}
          </td>
        </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>LLM Quality Report</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #f8fafc; color: #1e293b; }}
    .container {{ max-width: 1200px; margin: 0 auto; padding: 32px 24px; }}
    table {{ width: 100%; border-collapse: collapse; background: #fff; border-radius: 12px; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,0.08); }}
    th {{ background: #f1f5f9; padding: 12px; text-align: left; font-size: 12px; font-weight: 600; color: #64748b; text-transform: uppercase; letter-spacing: 0.05em; }}
    tr:hover {{ background: #f8fafc; }}
  </style>
</head>
<body>
  <div class="container">
    <div style="margin-bottom:28px;">
      <h1 style="font-size:22px;font-weight:700;color:#0f172a;">LLM Output Quality Report</h1>
      <p style="color:#64748b;font-size:13px;margin-top:4px;">Generated: {timestamp}</p>
    </div>

    <!-- Summary cards -->
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:16px;margin-bottom:28px;">
      <div style="background:#fff;border-radius:12px;padding:20px;box-shadow:0 1px 3px rgba(0,0,0,0.08);text-align:center;">
        <div style="font-size:28px;font-weight:700;color:{health_color};">{health}</div>
        <div style="font-size:12px;color:#64748b;margin-top:4px;">Health Score</div>
      </div>
      <div style="background:#fff;border-radius:12px;padding:20px;box-shadow:0 1px 3px rgba(0,0,0,0.08);text-align:center;">
        <div style="font-size:28px;font-weight:700;color:#1e293b;">{summary['total']}</div>
        <div style="font-size:12px;color:#64748b;margin-top:4px;">Total Tests</div>
      </div>
      <div style="background:#fff;border-radius:12px;padding:20px;box-shadow:0 1px 3px rgba(0,0,0,0.08);text-align:center;">
        <div style="font-size:28px;font-weight:700;color:#22c55e;">{summary['passed']}</div>
        <div style="font-size:12px;color:#64748b;margin-top:4px;">Passed</div>
      </div>
      <div style="background:#fff;border-radius:12px;padding:20px;box-shadow:0 1px 3px rgba(0,0,0,0.08);text-align:center;">
        <div style="font-size:28px;font-weight:700;color:#f59e0b;">{summary['warned']}</div>
        <div style="font-size:12px;color:#64748b;margin-top:4px;">Warnings</div>
      </div>
      <div style="background:#fff;border-radius:12px;padding:20px;box-shadow:0 1px 3px rgba(0,0,0,0.08);text-align:center;">
        <div style="font-size:28px;font-weight:700;color:#ef4444;">{summary['failed']}</div>
        <div style="font-size:12px;color:#64748b;margin-top:4px;">Failed</div>
      </div>
    </div>

    <!-- Results table -->
    <table>
      <thead>
        <tr>
          <th>Test Name</th>
          <th>Verdict</th>
          <th>Hallucination</th>
          <th>Relevance</th>
          <th>Tone</th>
          <th>Factual</th>
          <th>Response / Issues</th>
        </tr>
      </thead>
      <tbody>
        {rows}
      </tbody>
    </table>
  </div>
</body>
</html>"""

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Report saved: {output_path}")
    return output_path
