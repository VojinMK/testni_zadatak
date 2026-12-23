import re

from ai_service import Analysis, category_totals, line_amounts
from loader import Claim

MEAL_LIMIT = 30
CLIENT_LIMIT = 80
NIGHT_LIMIT = 120
PURCHASE_LIMIT = 200
PURCHASES = {"equipment", "software", "services"}


def evaluate(claim: Claim, ai: Analysis, duplicates: list[str]) -> tuple[str, str, str]:
    totals = category_totals(claim, ai)
    category = max(totals, key=lambda key: abs(totals[key]))
    amount = claim.document_amount
    evidence = ai.evidence.strip().rstrip(".") + "."

    # Duplicate documents
    if duplicates:
        others = ", ".join(duplicates)
        return category, "MANUAL_REVIEW", f"Same receipt as claim {others}. Check which submission is valid."

    # Credit notes
    if amount < 0:
        return category, "MANUAL_REVIEW", f"Credit note for {amount:.2f} EUR. Verify the original purchase and refund."

    # Amount mismatch
    if amount != claim.claimed_amount:
        return category, "REJECTED", f"Claimed {claim.claimed_amount:.2f} EUR but the document shows {amount:.2f} EUR."

    # Alcohol and personal expenses
    if any(item.alcohol for item in ai.items):
        return category, "REJECTED", "The receipt includes alcohol, which is not reimbursable."

    if ai.purpose == "personal":
        return category, "REJECTED", f"{evidence} Personal expenses are not reimbursable."

    # Meal policy
    meal = totals.get("meal", 0)
    limit = CLIENT_LIMIT if ai.client_meal else MEAL_LIMIT
    if meal:
        if ai.client_meal and not ai.client_name.strip():
            return category, "REJECTED", "A client meal requires the client's name."
        if meal > limit:
            return category, "REJECTED", f"The meal costs {meal:.2f} EUR, above the {limit} EUR limit."

    # Accommodation policy
    for item, cost in zip(ai.items, line_amounts(claim), strict=True):
        if item.category != "accommodation":
            continue
        if not item.nights:
            return category, "MANUAL_REVIEW", "Confirm the number of nights to check the nightly room rate."
        if cost > NIGHT_LIMIT * item.nights:
            rate = cost / item.nights
            return category, "REJECTED", f"The room costs {rate:.2f} EUR per night, above the {NIGHT_LIMIT} EUR limit."

    # Public transport
    if ai.transport == "public" and set(totals) == {"transport"}:
        return category, "APPROVED", "The fare matches the receipt and public transport is covered."

    # Business purpose verification
    if ai.purpose != "business":
        check = "the trip and meeting details" if ai.transport == "taxi" else "the business purpose and supporting items"
        return category, "MANUAL_REVIEW", f"{evidence} Verify {check}."

    # Unusual taxi hours require additional verification
    if category == "transport" and ai.transport == "taxi":
        ride = re.search(r"Time:\s*([01]\d|2[0-3]):([0-5]\d)", claim.text)
        if ride and int(ride[1]) < 5:
            return category, "MANUAL_REVIEW", (
                f"The taxi receipt records a ride at {ride[1]}:{ride[2]}. "
                "Verify the business reason for travel at this hour."
            )
        return category, "APPROVED", "The claim states a business purpose and the taxi fare matches the receipt."

    # Equipment, software and services
    if category in PURCHASES and amount > PURCHASE_LIMIT:
        return category, "MANUAL_REVIEW", (
            f"The {category} invoice totals {amount:.2f} EUR, above the {PURCHASE_LIMIT} EUR limit. "
            "Verify purchase authorization."
        )

    # Expenses without a specific approval rule
    if category == "other" or (category == "transport" and ai.transport != "taxi"):
        return category, "MANUAL_REVIEW", f"{evidence} Check whether the policy covers this expense."

    # Approved expenses
    if category == "accommodation":
        return category, "APPROVED", f"Room charges of {totals[category]:.2f} EUR meet the {NIGHT_LIMIT} EUR nightly limit."

    if category == "meal":
        who = f" with {ai.client_name}" if ai.client_meal else ""
        return category, "APPROVED", f"The meal{who} costs {meal:.2f} EUR, within the {limit} EUR limit."

    return category, "APPROVED", f"{evidence} The cost is within the {PURCHASE_LIMIT} EUR limit."