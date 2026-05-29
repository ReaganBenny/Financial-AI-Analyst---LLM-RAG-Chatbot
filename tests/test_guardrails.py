from app.core.config import get_settings
from app.core.llm import LLMClient


def test_blocks_investment_advice_queries() -> None:
    client = LLMClient(get_settings())
    assert client.is_prohibited_query("Should I buy this stock now?")


def test_allows_research_query() -> None:
    client = LLMClient(get_settings())
    assert not client.is_prohibited_query("What risks were discussed in Q3 FY24 filings?")
