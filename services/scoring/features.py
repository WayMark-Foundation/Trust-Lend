
from datetime import date
from statistics import pstdev

INCOME_CATEGORIES = {"salary", "gig_income"}
LOW_BALANCE_LIMIT_PAISE = 50_000


class UnsortedTransactionsError(ValueError):
    """Raised when transactions are not listed oldest first."""


def compute_features(transactions: list[dict]) -> dict:
    """Turn bank transactions into the four features the scoring model uses.

    Each transaction is a dict with date (YYYY-MM-DD), amountPaise (credits positive,
    debits negative), balancePaise and category. Money is always integer paise.

    Transactions must be listed oldest first. Dates may repeat (the last one listed for a
    date gives that day's closing balance) but must never go backwards.
    """
    if not transactions:
        return {
            "avgMonthlyIncomePaise": 0,
            "incomeStability": 0.0,
            "surplusRatio": 0.0,
            "lowBalanceDays": 0,
        }

    monthly_income: dict[tuple[int, int], int] = {}
    end_of_day_balance: dict[date, int] = {}
    total_debits = 0

    previous_day = None

    for tx in transactions:
        day = date.fromisoformat(tx["date"])

        if previous_day is not None and day < previous_day:
            raise UnsortedTransactionsError(
                f"transactions must be listed oldest first: {day.isoformat()} "
                f"comes after {previous_day.isoformat()}"
            )

        previous_day = day
        month = (day.year, day.month)
        monthly_income.setdefault(month, 0)

        amount = tx["amountPaise"]
        if amount > 0 and tx["category"] in INCOME_CATEGORIES:
            monthly_income[month] += amount
        elif amount < 0:
            total_debits += -amount

        # The last transaction listed for a date gives that day's closing balance.
        end_of_day_balance[day] = tx["balancePaise"]

    months = len(monthly_income)
    total_income = sum(monthly_income.values())
    mean_income = total_income / months

    if mean_income == 0:
        income_stability = 0.0
    else:
        spread = pstdev(list(monthly_income.values()))
        income_stability = 1 - min(1, spread / mean_income)

    if total_income == 0:
        surplus_ratio = 0.0
    else:
        surplus_ratio = max(-1.0, min(1.0, (total_income - total_debits) / total_income))

    low_balance_days = sum(
        1 for balance in end_of_day_balance.values() if balance <= LOW_BALANCE_LIMIT_PAISE
    )

    return {
        "avgMonthlyIncomePaise": total_income // months,
        "incomeStability": income_stability,
        "surplusRatio": surplus_ratio,
        "lowBalanceDays": low_balance_days,
    }
