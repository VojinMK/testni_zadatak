import argparse
import csv
from collections import Counter

from ai_service import ROOT, analyze_claim
from dashboard import main as open_dashboard
from loader import find_duplicates, load_claims
from policy import evaluate


def main():
    parser = argparse.ArgumentParser(description="AI Expense Processing Pipeline")
    parser.add_argument(
        "--no-dashboard",
        action="store_true",
        help="Process claims without opening the dashboard"
    )
    args = parser.parse_args()

    claims = load_claims(ROOT)
    duplicates = find_duplicates(claims)
    counts = Counter()
    failed = []
    temp = ROOT / "results.tmp"

    with temp.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["id", "category", "amount_eur", "decision", "reasoning"])

        for i, claim in enumerate(claims, 1):
            print(f"[{i}/{len(claims)}] Claim {claim.id}", flush=True)

            try:
                analysis = analyze_claim(claim)
            except Exception as exc:
                status = getattr(exc, "status_code", None)
                print(f"Analysis failed: {type(exc).__name__} {status or ''}")
                if status in {400, 401, 403, 404}:
                    raise SystemExit("Check your API key, model and request configuration.") from exc
                failed.append(claim.id)
                continue

            category, decision, reason = evaluate(
                claim, analysis, duplicates.get(claim.id, [])
            )

            writer.writerow([
                claim.id,
                category,
                f"{claim.document_amount:.2f}",
                decision,
                reason
            ])

            counts[decision] += 1
            print(f"  {category} | {decision} | {reason}")

    if failed:
        raise SystemExit(
            f"Incomplete run. Retry python main.py for claims {failed}. "
            "Successful calls are cached."
        )

    temp.replace(ROOT / "results.csv")
    print(f"Saved {len(claims)} claims to results.csv", dict(counts))

    if not args.no_dashboard:
        open_dashboard()


if __name__ == "__main__":
    main()