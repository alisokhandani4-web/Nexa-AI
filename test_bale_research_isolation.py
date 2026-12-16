
from core.bale_research import BaleResearchService


def test_research_sessions_are_isolated():
    service = BaleResearchService()

    service.last_search_by_chat["user_1"] = {
        "query": "موضوع اول",
        "hits": [{"title": "نتیجه اول"}]
    }

    service.last_search_by_chat["user_2"] = {
        "query": "موضوع دوم",
        "hits": [{"title": "نتیجه دوم"}]
    }

    first = service.last_search_by_chat.get("user_1")
    second = service.last_search_by_chat.get("user_2")

    assert first["query"] == "موضوع اول"
    assert second["query"] == "موضوع دوم"
    assert first["hits"][0]["title"] == "نتیجه اول"
    assert second["hits"][0]["title"] == "نتیجه دوم"


def test_user_cannot_access_another_users_report_session():
    service = BaleResearchService()

    service.last_search_by_chat["user_1"] = {
        "query": "موضوع خصوصی کاربر اول",
        "hits": [{"title": "نتیجه خصوصی"}]
    }

    assert service.last_search_by_chat.get("user_2") is None
