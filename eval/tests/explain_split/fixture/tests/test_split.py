import pytest

from billing.split import split_amount


def test_even_split():
    assert split_amount(900, [1, 1, 1]) == [300, 300, 300]


def test_sums_to_total():
    assert sum(split_amount(1000, [1, 1, 1])) == 1000


def test_proportional():
    assert split_amount(1000, [3, 1]) == [750, 250]


def test_rejects_empty():
    with pytest.raises(ValueError):
        split_amount(100, [])
