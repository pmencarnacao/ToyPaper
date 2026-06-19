"""Descriptive analysis for the Stack Overflow toy paper.

This script is intentionally dependency-free: it uses only Python's standard
library so it can run in minimal workshop environments.
"""

from __future__ import annotations

import csv
import math
import os
from collections import Counter, defaultdict
from statistics import mean, median

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA = os.path.join(ROOT, "data", "results.csv")
FIG_DIR = os.path.join(ROOT, "paper", "figures")
RESULTS_TABLE = os.path.join(ROOT, "results_table.csv")
SUMMARY_STATS = os.path.join(ROOT, "analysis", "summary_stats.csv")

PROFESSIONAL_BRANCH = "I am a developer by profession"
MISSING = {"", "NA"}


def is_missing(value: str | None) -> bool:
    return value is None or value.strip() in MISSING


def parse_float(value: str | None) -> float | None:
    if is_missing(value):
        return None
    text = value.strip()
    if text == "Less than 1 year":
        return 0.5
    if text == "More than 50 years":
        return 51.0
    try:
        return float(text)
    except ValueError:
        return None


def ai_use_binary(value: str) -> int:
    return 1 if value.startswith("Yes") else 0


def read_data():
    csv.field_size_limit(10_000_000)
    rows = []
    with open(DATA, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames or []
        for row in reader:
            rows.append(row)
    return columns, rows


def invert_matrix(a):
    n = len(a)
    aug = [[float(a[i][j]) for j in range(n)] + [1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(aug[r][col]))
        if abs(aug[pivot][col]) < 1e-12:
            raise ValueError("Singular matrix in OLS design")
        aug[col], aug[pivot] = aug[pivot], aug[col]
        scale = aug[col][col]
        aug[col] = [x / scale for x in aug[col]]
        for r in range(n):
            if r == col:
                continue
            factor = aug[r][col]
            if factor:
                aug[r] = [aug[r][c] - factor * aug[col][c] for c in range(2 * n)]
    return [row[n:] for row in aug]


def mat_vec(m, v):
    return [sum(m[i][j] * v[j] for j in range(len(v))) for i in range(len(m))]


def ols(y, ai, workexp, devtypes):
    roles = sorted(Counter(devtypes), key=lambda r: (-Counter(devtypes)[r], r))
    baseline = roles[0]
    dummy_roles = [r for r in roles if r != baseline]
    k = 3 + len(dummy_roles)  # intercept, ai, workexp, role dummies
    xtx = [[0.0 for _ in range(k)] for _ in range(k)]
    xty = [0.0 for _ in range(k)]
    x_rows = []

    role_index = {role: 3 + i for i, role in enumerate(dummy_roles)}
    for yi, ai_i, xp_i, role in zip(y, ai, workexp, devtypes):
        x = [0.0] * k
        x[0] = 1.0
        x[1] = ai_i
        x[2] = xp_i
        if role != baseline:
            x[role_index[role]] = 1.0
        x_rows.append(x)
        for i in range(k):
            xty[i] += x[i] * yi
            for j in range(k):
                xtx[i][j] += x[i] * x[j]

    xtx_inv = invert_matrix(xtx)
    beta = mat_vec(xtx_inv, xty)
    residuals = [yi - sum(xi[j] * beta[j] for j in range(k)) for yi, xi in zip(y, x_rows)]
    rss = sum(e * e for e in residuals)
    df = len(y) - k
    sigma2 = rss / df
    se = [math.sqrt(max(0.0, sigma2 * xtx_inv[i][i])) for i in range(k)]
    t_ai = beta[1] / se[1]
    # Large-sample two-sided normal approximation; n is large in this survey.
    p_ai = math.erfc(abs(t_ai) / math.sqrt(2.0))
    y_mean = mean(y)
    tss = sum((yi - y_mean) ** 2 for yi in y)
    r2 = 1.0 - rss / tss if tss else float("nan")
    return {
        "coef_ai": beta[1],
        "se_ai": se[1],
        "p_ai": p_ai,
        "t_ai": t_ai,
        "n": len(y),
        "k": k,
        "df": df,
        "r2": r2,
        "baseline_role": baseline,
        "role_count": len(roles),
    }


def pdf_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def make_pdf(path: str, title: str, commands: list[str], width: int = 612, height: int = 432):
    stream = "\n".join(commands).encode("latin-1", errors="replace")
    objects = []
    objects.append("<< /Type /Catalog /Pages 2 0 R >>")
    objects.append("<< /Type /Pages /Kids [3 0 R] /Count 1 >>")
    objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {width} {height}] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>")
    objects.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    objects.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")
    objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream.decode('latin-1')}\nendstream")
    offsets = [0]
    out = "%PDF-1.4\n%\xE2\xE3\xCF\xD3\n"
    for idx, obj in enumerate(objects, 1):
        offsets.append(len(out.encode("latin-1")))
        out += f"{idx} 0 obj\n{obj}\nendobj\n"
    xref_pos = len(out.encode("latin-1"))
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
    for off in offsets[1:]:
        out += f"{off:010d} 00000 n \n"
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n"
    with open(path, "wb") as f:
        f.write(out.encode("latin-1", errors="replace"))


def text(x, y, s, size=10, bold=False):
    font = "/F2" if bold else "/F1"
    return f"BT {font} {size} Tf {x} {y} Td ({pdf_escape(s)}) Tj ET"


def rect(x, y, w, h, fill="0.30 0.55 0.80"):
    return f"{fill} rg {x:.2f} {y:.2f} {w:.2f} {h:.2f} re f"


def line(x1, y1, x2, y2):
    return f"0 0 0 RG 0.75 w {x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S"


def figure_satisfaction(path, rows):
    labels = [r["AISelect"] for r in rows]
    means = [float(r["mean_job_sat"]) for r in rows]
    ns = [int(r["n"]) for r in rows]
    maxv = max(means) if means else 10
    plot_x, plot_y, plot_w, plot_h = 70, 92, 490, 260
    bar_w = plot_w / len(labels) * 0.62
    gap = plot_w / len(labels)
    commands = [text(55, 390, "Mean job satisfaction by AI-tool use", 15, True), line(plot_x, plot_y, plot_x, plot_y + plot_h), line(plot_x, plot_y, plot_x + plot_w, plot_y)]
    for tick in range(0, 11, 2):
        y = plot_y + plot_h * tick / 10
        commands += [line(plot_x - 4, y, plot_x, y), text(35, y - 3, str(tick), 8)]
    for i, (label, m, n) in enumerate(zip(labels, means, ns)):
        x = plot_x + i * gap + gap * 0.19
        h = plot_h * m / 10
        commands.append(rect(x, plot_y, bar_w, h))
        commands.append(text(x + 3, plot_y + h + 6, f"{m:.2f}", 8, True))
        short = label.replace("Yes, I use AI tools ", "Yes: ").replace("No, and I don't plan to", "No: no plan").replace("No, but I plan to soon", "No: plan")
        commands.append(text(x - 10, 60, short[:18], 7))
        commands.append(text(x + 1, 48, f"n={n}", 7))
    commands.append(text(240, 24, "AI-use category", 9))
    commands.append(text(16, 228, "JobSat", 9))
    make_pdf(path, "fig1", commands)


def figure_experience(path, values):
    bins = [(0, 1), (1, 3), (3, 5), (5, 10), (10, 15), (15, 20), (20, 30), (30, 40), (40, 60)]
    counts = []
    for lo, hi in bins:
        counts.append(sum(1 for v in values if lo <= v < hi))
    maxc = max(counts) if counts else 1
    plot_x, plot_y, plot_w, plot_h = 70, 92, 490, 260
    bar_w = plot_w / len(bins) * 0.65
    gap = plot_w / len(bins)
    commands = [text(55, 390, "Years of professional coding experience", 15, True), line(plot_x, plot_y, plot_x, plot_y + plot_h), line(plot_x, plot_y, plot_x + plot_w, plot_y)]
    for i in range(5):
        tick = maxc * i / 4
        y = plot_y + plot_h * i / 4
        commands += [line(plot_x - 4, y, plot_x, y), text(22, y - 3, f"{int(tick)}", 8)]
    for i, ((lo, hi), c) in enumerate(zip(bins, counts)):
        x = plot_x + i * gap + gap * 0.17
        h = plot_h * c / maxc
        commands.append(rect(x, plot_y, bar_w, h, "0.40 0.65 0.45"))
        commands.append(text(x - 2, 60, f"{lo}-{hi}", 7))
        commands.append(text(x + 2, plot_y + h + 6, str(c), 7))
    commands.append(text(220, 24, "Years of professional experience", 9))
    commands.append(text(12, 228, "Count", 9))
    make_pdf(path, "fig2", commands)


def main():
    if not os.path.exists(DATA):
        raise SystemExit("Missing data/results.csv; cannot analyze.")
    os.makedirs(FIG_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(SUMMARY_STATS), exist_ok=True)

    columns, rows = read_data()
    row_count = len(rows)
    column_count = len(columns)

    related = {
        "AI-tool use": [c for c in columns if "AI" in c],
        "job satisfaction": [c for c in columns if "JobSat" in c],
        "years of professional coding experience": [c for c in columns if c in {"YearsCodePro", "YearsCode", "WorkExp"}],
        "primary developer role": [c for c in columns if c == "DevType"],
    }

    required = ["MainBranch", "AISelect", "JobSat", "WorkExp", "DevType"]
    missing_cols = [c for c in required if c not in columns]
    if missing_cols:
        raise SystemExit(f"CSV missing expected columns: {', '.join(missing_cols)}")

    analysis = []
    for row in rows:
        if row.get("MainBranch") != PROFESSIONAL_BRANCH:
            continue
        ai_select = row.get("AISelect", "")
        job_sat = parse_float(row.get("JobSat"))
        work_exp = parse_float(row.get("WorkExp"))
        dev_type = row.get("DevType", "")
        if is_missing(ai_select) or job_sat is None or work_exp is None or is_missing(dev_type):
            continue
        analysis.append({
            "ai_select": ai_select,
            "ai_use": ai_use_binary(ai_select),
            "job_sat": job_sat,
            "work_exp": work_exp,
            "dev_type": dev_type,
        })

    if not analysis:
        raise SystemExit("No usable analysis rows after dropping missing values.")

    by_ai = defaultdict(list)
    for r in analysis:
        by_ai[r["ai_select"]].append(r["job_sat"])
    ai_order = sorted(by_ai, key=lambda k: (-len(by_ai[k]), k))
    by_ai_rows = [
        {
            "AISelect": cat,
            "n": len(vals),
            "mean_job_sat": f"{mean(vals):.4f}",
            "median_job_sat": f"{median(vals):.4f}",
        }
        for cat, vals in ((cat, by_ai[cat]) for cat in ai_order)
    ]

    y = [r["job_sat"] for r in analysis]
    ai = [r["ai_use"] for r in analysis]
    work = [r["work_exp"] for r in analysis]
    roles = [r["dev_type"] for r in analysis]
    reg = ols(y, ai, work, roles)

    role_counts = Counter(roles)
    ai_counts = Counter(r["ai_select"] for r in analysis)
    ai_user_share = sum(ai) / len(ai)

    with open(RESULTS_TABLE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["term", "estimate", "std_error", "p_value", "n", "controls"])
        writer.writerow(["AI use", f"{reg['coef_ai']:.6f}", f"{reg['se_ai']:.6f}", f"{reg['p_ai']:.6g}", reg["n"], "WorkExp + DevType fixed effects"])

    with open(SUMMARY_STATS, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["metric", "value"])
        writer.writerow(["raw_rows", row_count])
        writer.writerow(["raw_columns", column_count])
        writer.writerow(["professional_developer_rows", sum(1 for r in rows if r.get("MainBranch") == PROFESSIONAL_BRANCH)])
        writer.writerow(["analysis_rows_after_dropping_missing", len(analysis)])
        writer.writerow(["ai_user_share_analysis", f"{ai_user_share:.4f}"])
        writer.writerow(["overall_mean_job_sat", f"{mean(y):.4f}"])
        writer.writerow(["overall_median_job_sat", f"{median(y):.4f}"])
        writer.writerow(["mean_workexp", f"{mean(work):.4f}"])
        writer.writerow(["median_workexp", f"{median(work):.4f}"])
        writer.writerow(["reg_ai_coef", f"{reg['coef_ai']:.6f}"])
        writer.writerow(["reg_ai_se", f"{reg['se_ai']:.6f}"])
        writer.writerow(["reg_ai_p_value_normal_approx", f"{reg['p_ai']:.6g}"])
        writer.writerow(["reg_r2", f"{reg['r2']:.6f}"])
        writer.writerow(["reg_baseline_devtype", reg["baseline_role"]])
        writer.writerow(["reg_devtype_categories", reg["role_count"]])

    with open(os.path.join(ROOT, "analysis", "satisfaction_by_ai_use.csv"), "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["AISelect", "n", "mean_job_sat", "median_job_sat"])
        writer.writeheader()
        writer.writerows(by_ai_rows)

    figure_satisfaction(os.path.join(FIG_DIR, "fig1_satisfaction_by_ai_use.pdf"), by_ai_rows)
    figure_experience(os.path.join(FIG_DIR, "fig2_years_experience.pdf"), work)

    print("Data inspection")
    print(f"row count: {row_count}")
    print(f"column count: {column_count}")
    for label, matches in related.items():
        print(f"{label} columns: {', '.join(matches) if matches else 'none found'}")

    print("\nAnalysis frame")
    print(f"professional developer rows before dropping missing: {sum(1 for r in rows if r.get('MainBranch') == PROFESSIONAL_BRANCH)}")
    print(f"analysis frame rows after dropping missing values: {len(analysis)}")

    print("\nMean and median satisfaction by AI-use category")
    for r in by_ai_rows:
        print(f"{r['AISelect']}: n={r['n']}, mean={r['mean_job_sat']}, median={r['median_job_sat']}")

    print("\nOLS coefficient on AI use")
    print("model: JobSat = alpha + beta*AI_use + WorkExp + DevType fixed effects + error")
    print(f"AI_use coefficient: {reg['coef_ai']:.6f}")
    print(f"SE: {reg['se_ai']:.6f}")
    print(f"p-value: {reg['p_ai']:.6g} (large-sample normal approximation)")
    print(f"n={reg['n']}, R^2={reg['r2']:.4f}, DevType categories={reg['role_count']}, baseline DevType={reg['baseline_role']}")

    print("\nOther descriptive statistics")
    print(f"AI-user share in analysis frame: {ai_user_share:.2%}")
    print(f"overall JobSat mean={mean(y):.4f}, median={median(y):.4f}")
    print(f"WorkExp mean={mean(work):.2f}, median={median(work):.2f}")
    print("AISelect distribution:")
    for cat, count in ai_counts.most_common():
        print(f"  {cat}: {count} ({count / len(analysis):.2%})")
    print("Top DevType categories:")
    for role, count in role_counts.most_common(10):
        print(f"  {role}: {count} ({count / len(analysis):.2%})")

    fig1 = os.path.join(FIG_DIR, "fig1_satisfaction_by_ai_use.pdf")
    fig2 = os.path.join(FIG_DIR, "fig2_years_experience.pdf")
    print("\nFigure checks")
    print(f"{os.path.relpath(fig1, ROOT)} exists: {os.path.exists(fig1)}")
    print(f"{os.path.relpath(fig2, ROOT)} exists: {os.path.exists(fig2)}")

    print("\nWhat I did")
    print("I inspected the Stack Overflow survey CSV, identified the AI-use, satisfaction, experience, and developer-role variables, filtered to professional developers with complete AISelect, JobSat, WorkExp, and DevType values, computed descriptive statistics, estimated a descriptive OLS association between AI-tool use and job satisfaction controlling for experience and developer role, and saved the paper inputs and two PDF figures.")


if __name__ == "__main__":
    main()
