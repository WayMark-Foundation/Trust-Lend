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
    # Low balance days: the balance is 50000 from 2026-01-20 and carries forward until
    # 2026-02-03 (Jan 20-31 is 12 days, Feb 1-2 is 2 more, so 14), then 2026-02-25
    # closes at 45000 for 1 more day. Total 15.
    result = compute_features(TWO_MONTHS)
    assert result["avgMonthlyIncomePaise"] == 80000
    assert result["incomeStability"] == pytest.approx(0.75)
    assert result["surplusRatio"] == pytest.approx(0.15625)
    assert result["lowBalanceDays"] == 15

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


def test_month_without_income_counts_as_zero():
    # Two months in the data, but only January has income, so the average is 100000/2 = 50000.
    # Monthly income is 100000 and 0, the mean is 50000, the standard deviation is 50000,
    # so stability = 1 - min(1, 50000/50000) = 0.
    # Surplus = (100000 - 20000)/100000 = 0.8.
    transactions = [
        tx("2026-01-10", 100000, 100000, "salary"),
        tx("2026-02-10", -20000, 80000, "groceries"),
    ]
    result = compute_features(transactions)
    assert result["avgMonthlyIncomePaise"] == 50000
    assert result["incomeStability"] == pytest.approx(0.0)
    assert result["surplusRatio"] == pytest.approx(0.8)
    assert result["lowBalanceDays"] == 0

def test_credits_in_any_category_count_as_income():
    # Category "other" is not salary or gig_income, but a credit is a credit.
    # Income is 100000 in January and 100000 in February, 200000 over 2 months,
    # so the average is 100000. Both months are equal, so stability = 1 - 0/100000 = 1.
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


def test_quiet_days_carry_the_last_balance_forward():
    # Balance is Rs 3 (300 paise) on 2026-06-01 and nothing happens until 2026-06-11.
    # Days Jun 1 to Jun 10 are all low (10 days). Jun 11 closes at 100300, so it is not low.
    transactions = [
        tx("2026-06-01", 300, 300, "salary"),
        tx("2026-06-11", 100000, 100300, "salary"),
    ]
    assert compute_features(transactions)["lowBalanceDays"] == 10


def test_recovered_balance_stops_counting_after_a_gap():
    # Low on Jun 1, recovers on Jun 2, then a quiet gap with a healthy balance.
    # Only Jun 1 is low; the quiet days Jun 3-9 carry the healthy 200000 forward.
    transactions = [
        tx("2026-06-01", -10000, 40000, "groceries"),
        tx("2026-06-02", 160000, 200000, "salary"),
        tx("2026-06-10", -10000, 190000, "groceries"),
    ]
    assert compute_features(transactions)["lowBalanceDays"] == 1