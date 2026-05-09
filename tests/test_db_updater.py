import pytest

from wig20_agent.db.updater import insert


def test_insert_requires_same_length_inputs() -> None:
    with pytest.raises(ValueError):
        insert(prices=[1.0], names=["PKN", "KGH"], total_value=[1])
