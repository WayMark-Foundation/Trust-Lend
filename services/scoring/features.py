from datetime import date, timedelta
from statistics import pstdev

LOW_BALANCE_LIMIT_PAISE = 50_000


def compute_features(transactions: list[dict]) -> dict:
    """Turn bank transactions into the four features the scoring model uses.

    Each transaction is a dict with date (YYYY-MM-DD), amountPaise (credits positive,
    debits negative), balancePaise and category. Money is always integer paise.

    Every credit (positive amount) counts as income, because Account Aggregator data
    has no reliable categories.

    lowBalanceDays counts every calendar day between the first and last transaction whose
    closing balance (carried forward on days with no transaction) is at or below Rs 500.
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

    for tx in transactions:
        day = date.fromisoformat(tx["date"])
        month = (day.year, day.month)
        monthly_income.setdefault(month, 0)

        amount = tx["amountPaise"]
        if amount > 0:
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

    # Walk every calendar day from the first to the last transaction date. A day with no
    # transaction keeps the last known closing balance.
    low_balance_days = 0
    current_day = min(end_of_day_balance)
    last_day = max(end_of_day_balance)
    balance = end_of_day_balance[current_day]
    while current_day <= last_day:
        balance = end_of_day_balance.get(current_day, balance)
        if balance <= LOW_BALANCE_LIMIT_PAISE:
            low_balance_days += 1
        current_day += timedelta(days=1)

    return {
        "avgMonthlyIncomePaise": total_income // months,
        "incomeStability": income_stability,
        "surplusRatio": surplus_ratio,
        "lowBalanceDays": low_balance_days,
    }