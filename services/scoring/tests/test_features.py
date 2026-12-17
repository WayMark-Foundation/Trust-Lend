import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from features import compute_features


def tx(date, amount, balance, category):
    return {"date": date, "amountPaise": amount, "balancePaise": balance, "category": category}


TWO_MONTHS = [
    tx("2026-01-05", 100000, 120000, "salary"),
    tx("2026-01-10", -40000, 80000, "rent"),
    tx("2026-01-20", -30000, 50000, "groceries"),
    tx("2026-02-03", 60000, 110000, "gig_income"),
    tx("2026-02-12", -20000, 90000, "groceries"),
    tx("2026-02-25", -45000, 45000, "groceries"),
]


def test_empty_list_returns_zeros():
    assert compute_features([]) == {
        "avgMonthlyIncomePaise": 0,
        "incomeStability": 0.0,
        "surplusRatio": 0.0,
        "lowBalanceDays": 0,
    }


def test_two_months_by_hand():
    # Income: January 100000, February 60000. Total 160000 over 2 months, so the average is 80000.
    # Each month is 20000 away from the mean 80000, so the standard deviation is 20000
    # and stability = 1 - 20000/80000 = 0.75.
    # Debits: 40000 + 30000 + 20000 + 45000 = 135000, so surplus = 25000/160000 = 0.15625.
    # Closing balances at or below 50000: 2026-01-20 (50000) and 2026-02-25 (45000).
    result = compute_features(TWO_MONTHS)
    assert result["avgMonthlyIncomePaise"] == 80000
    assert result["incomeStability"] == pytest.approx(0.75)
    assert result["surplusRatio"] == pytest.approx(0.15625)
    assert result["lowBalanceDays"] == 2


def test_surplus_ratio_is_clamped_to_minus_one():
    # Income 100000, debits 300000, so (100000 - 300000)/100000 = -2, clamped to -1.
    # One month only, so income has no spread and stability is 1.
    # Closing balances: 100000 on 2026-03-01 (above the limit), -200000 on 2026-03-02 (below it).
    transactions = [
        tx("2026-03-01", 100000, 100000, "salary"),
        tx("2026-03-02", -300000, -200000, "rent"),
    ]
    result = compute_features(transactions)
    assert result["avgMonthlyIncomePaise"] == 100000
    assert result["incomeStability"] == pytest.approx(1.0)
    assert result["surplusRatio"] == pytest.approx(-1.0)
    assert result["lowBalanceDays"] == 1


def test_no_income_gives_zero_stability_and_surplus():
    # Only a debit, so income is 0 and both ratios fall back to 0.
    # The balance 40000 is at or below the limit, so there is one low-balance day.
    result = compute_features([tx("2026-04-01", -10000, 40000, "groceries")])
    assert result == {
        "avgMonthlyIncomePaise": 0,
        "incomeStability": 0.0,
        "surplusRatio": 0.0,
        "lowBalanceDays": 1,
    }


def test_closing_balance_uses_last_transaction_of_the_day():
    # 2026-05-02 has two transactions and closes at 110000, so it is not a low-balance day,
    # even though the balance dipped to 40000 earlier that day.
    # Every credit is income now, so the 70000 refund counts too.
    # Income 100000 + 70000 = 170000 in one month, debits 60000,
    # so surplus = (170000 - 60000)/170000 = 110000/170000.
    transactions = [
        tx("2026-05-01", 100000, 100000, "salary"),
        tx("2026-05-02", -60000, 40000, "groceries"),
        tx("2026-05-02", 70000, 110000, "refund"),
    ]
    result = compute_features(transactions)
    assert result["avgMonthlyIncomePaise"] == 170000
    assert result["surplusRatio"] == pytest.approx(110000 / 170000)
    assert result["lowBalanceDays"] == 0


def test_credits_in_any_category_count_as_income():
    # Category "other" is not salary or gig_income, but a credit is a credit.
    # Income is 100000 in January and 100000 in February, 200000 over 2 months,
    # so the average is 100000. Both months are equal, so stability = 1.
    # Debits are 20000 + 20000 = 40000, so surplus = (200000 - 40000)/200000 = 0.8.
    # Closing balances are 100000, 80000, 180000 and 160000, all above 50000, so no low days.
    transactions = [
        tx("2026-01-05", 100000, 100000, "other"),
        tx("2026-01-10", -20000, 80000, "rent"),
        tx("2026-02-05", 100000, 180000, "other"),
        tx("2026-02-10", -20000, 160000, "rent"),
    ]
    result = compute_features(transactions)
    assert result["avgMonthlyIncomePaise"] == 100000
    assert result["incomeStability"] == pytest.approx(1.0)
    assert result["surplusRatio"] == pytest.approx(0.8)
    assert result["lowBalanceDays"] == 0