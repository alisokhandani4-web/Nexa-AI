
from core.research_quality import ResearchQuality


def run_tests():
    quality = ResearchQuality

    # Test 1: Valid article classification
    result = quality.classify_source({
        "type": "journal-article"
    })
    assert result[0] == "مقاله علمی"

    # Test 2: Generic Message type
    result = quality.classify_source({
        "type": "Message",
        "url": "https://example.com/news"
    })
    assert result[0] == "نوع نامشخص"

    # Test 3: Wikipedia domain
    result = quality.classify_source({
        "type": "unknown",
        "url": "https://fa.wikipedia.org/wiki/AI"
    })
    assert result[0] == "دانشنامه"

    # Test 4: Metadata completeness
    result = quality.assess_metadata({
        "title": "AI in Education",
        "abstract": "Research abstract",
        "author": ["Author A"],
        "issued_at": "2026-01-01",
        "publisher": "Example Publisher",
        "languages": ["en"],
        "DOI": "10.1000/example",
        "url": "https://example.com"
    })
    assert result["metadata_score"] == 100.0

    # Test 5: Empty references
    result = quality.assess_references({
        "references": []
    })
    assert result["references_count"] == 0
    assert result["references_available"] is True

    # Test 6: Missing references
    result = quality.assess_references({})
    assert result["references_count"] is None
    assert result["references_available"] is False

    # Test 7: Peer review status
    result = quality.assess_peer_review({
        "peer_reviewed": True
    })
    assert result == "داوری‌شده"

    # Test 8: Unknown peer review status
    result = quality.assess_peer_review({})
    assert result == "نامشخص"

    # Test 9: Scientific validity must remain unknown
    result = quality.evaluate({
        "document": {
            "type": "journal-article",
            "title": "Example"
        }
    })
    assert result["scientific_validity_score"] is None
    assert result["scientific_validity_status"] == "هنوز ارزیابی نشده"

    print("All 9 ResearchQuality tests passed.")


if __name__ == "__main__":
    run_tests()
