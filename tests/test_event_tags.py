from scripts.event_tags import classify


def test_dj_night_is_dancing_not_live_music():
    m = classify("Friday night: lessons then a big Latin dance party with DJ until 2am", "clubs")
    assert "dancing" in m and "live_music" not in m


def test_dj_and_live_band_keeps_both():
    m = classify("Salsa night with a live band and DJ Sonerito", "clubs")
    assert "dancing" in m and "live_music" in m


def test_concert_category_alone_still_counts():
    assert classify("Shushan Petrosyan", "concert") == ["live_music"]


def test_christmas_puppet_show_is_a_show_not_lights():
    m = classify("Սանտա 911 Ամանորի ինտերակտիվ երաժշտական ներկայացում", "for kids")
    assert m[0] == "shows" and "lights" not in m


def test_skating_is_outdoors():
    assert "outdoors" in classify("Wild Ice Skating at the open-air rink", "other")


def test_russian_and_armenian_words():
    assert "art" in classify("Выставка живописи в галерее")
    assert "learn" in classify("Մաստեր կլաս՝ կերամիկայի դասընթաց")
