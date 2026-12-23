import csv
import re
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from pypdf import PdfReader


@dataclass(frozen=True)
class Claim:
    id: str
    description: str
    claimed_amount: Decimal
    document_amount: Decimal
    text: str


def read_document(path: Path) -> tuple[str, Decimal]:
    reader = PdfReader(path)
    text = "\n".join(page.extract_text() for page in reader.pages)
    totals = re.findall(r"^TOTAL\s+(-?\d+\.\d{2})\s+EUR\s*$", text, re.MULTILINE)
    if len(totals) != 1:
        raise ValueError(f"{path.name}: expected one EUR total")
    return text, Decimal(totals[0])


def load_claims(folder: Path) -> list[Claim]:
    claims = []
    with (folder / "claims.csv").open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            text, total = read_document(folder / "documents" / row["document"])
            claims.append(Claim(
                id=row["id"],
                description=row["description"],
                claimed_amount=Decimal(row["amount_eur"]),
                document_amount=total,
                text=text,
            ))
    if len({claim.id for claim in claims}) != len(claims):
        raise ValueError("Duplicate claim ID in claims.csv")
    return claims


def find_duplicates(claims: list[Claim]) -> dict[str, list[str]]:
    groups = defaultdict(list)
    for claim in claims:
        normalized_text = " ".join(claim.text.split())
        groups[normalized_text].append(claim.id)

    duplicates = {}
    for ids in groups.values():
        if len(ids) > 1:
            for claim_id in ids:
                duplicates[claim_id] = [other for other in ids if other != claim_id]
    return duplicates


if __name__ == "__main__":
    claims = load_claims(Path(__file__).resolve().parent)
    print(f"Loaded {len(claims)} claims")
    print("Duplicates:", find_duplicates(claims))
    for claim in claims:
        if claim.claimed_amount != claim.document_amount:
            print(f"#{claim.id}: claimed {claim.claimed_amount}, PDF {claim.document_amount}")
        if claim.document_amount < 0:
            print(f"#{claim.id}: credit note {claim.document_amount}")
