from backend.app.citations import check_citations, render_tags

PASSAGES = [{"sid": "S1"}, {"sid": "S2"}]


def test_valid_citation():
    assert check_citations("Adults need 7 to 9 hours [S1].", PASSAGES)


def test_no_citation_fails():
    assert not check_citations("Adults need 7 to 9 hours.", PASSAGES)


def test_invented_citation_fails():
    assert not check_citations("Adults need 7 to 9 hours [S7].", PASSAGES)


def test_grouped_tags_are_accepted():
    assert check_citations("Adults need 7 to 9 hours [S1, S2].", PASSAGES)


def test_grouped_tag_with_invented_source_fails():
    assert not check_citations("Adults need 7 to 9 hours [S1, S7].", PASSAGES)


def test_render_tags_writes_the_source_name_where_a_tag_stood_in_for_it():
    passages = [{"sid": "S1", "org": "CSEP / PHAC"}, {"sid": "S2", "org": "World Health Organization"}]
    assert render_tags("According to [S1], adults need 7 to 9 hours of sleep.", passages) == "According to CSEP / PHAC, adults need 7 to 9 hours of sleep."
    assert render_tags("Move more. [S2] also recommends strength work [S1].", passages) == "Move more. World Health Organization also recommends strength work."
    assert render_tags("Adults need 7 to 9 hours [S1, S2].", passages) == "Adults need 7 to 9 hours."
