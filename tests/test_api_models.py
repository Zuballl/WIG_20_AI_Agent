import pytest
from pydantic import ValidationError

from wig20_agent.api.models import UserQuery


def test_user_query_accepts_valid_prompt() -> None:
    model = UserQuery(prompt="What is Orlen price?")
    assert model.prompt == "What is Orlen price?"


def test_user_query_rejects_too_short_prompt() -> None:
    with pytest.raises(ValidationError):
        UserQuery(prompt="hi")
