"""Unit tests for the rule-based SEO heuristics."""
from app.utils import seo


def test_question_detection():
    assert seo.is_question("how to recover abandoned carts")
    assert seo.is_question("what is email automation")
    assert seo.is_question("best abandoned cart tools")
    assert not seo.is_question("abandoned cart software")


def test_long_tail_detection():
    assert seo.is_long_tail("how to build abandoned cart emails")  # >=4 words
    assert seo.is_long_tail("best crm")  # modifier
    assert not seo.is_long_tail("crm")


def test_branded_detection():
    assert seo.is_branded("acme pricing", ["acme"])
    assert not seo.is_branded("ecommerce pricing", ["acme"])


def test_intent_detection():
    assert seo.detect_intent("email automation pricing") == "transactional"
    assert seo.detect_intent("best email tools") == "commercial"
    assert seo.detect_intent("how email automation works") == "informational"
    assert seo.detect_intent("login") == "navigational"


def test_expected_ctr_monotonic():
    assert seo.expected_ctr(1) > seo.expected_ctr(5) > seo.expected_ctr(15) > seo.expected_ctr(40)


def test_jaccard_similarity():
    a = "how to create abandoned cart email"
    b = "abandoned cart email setup"
    assert seo.jaccard(a, b) >= 0.34
    assert seo.jaccard("email pricing", "weather forecast") == 0.0


def test_slugify():
    assert seo.slugify("How to Build an Abandoned Cart!") == "how-to-build-an-abandoned-cart"
