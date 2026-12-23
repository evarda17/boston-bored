from scripts import translate_titles as tt


def test_uses_existing_latin_and_cyrillic_parts(monkeypatch, tmp_path):
    monkeypatch.setattr(tt, "CACHE", tmp_path / "c.json")
    monkeypatch.setattr(tt, "_translate", lambda c, text, lang: f"{lang}:{text}")
    ev = [{"title": {"en": "ՖՈՆՏԱՆԻԱ | FONTANIA | ФОНТАНИЯ"}},
          {"title": {"en": "Վոնկա | Wonka"}},
          {"title": {"en": "Christmas at Hogwarts Express 2"}}]
    sent = tt.add_translations(ev)
    assert ev[0]["title"] == {"en": "FONTANIA", "ru": "ФОНТАНИЯ", "hy": "ՖՈՆՏԱՆԻԱ | FONTANIA | ФОНТАНИЯ"}
    assert ev[1]["title"]["en"] == "Wonka" and ev[1]["title"]["ru"] == "ru:Վոնկա | Wonka"
    assert ev[2]["title"] == {"en": "Christmas at Hogwarts Express 2"}
    assert sent == 1


def test_cache_means_no_second_request(monkeypatch, tmp_path):
    monkeypatch.setattr(tt, "CACHE", tmp_path / "c.json")
    calls = []
    monkeypatch.setattr(tt, "_translate", lambda c, text, lang: calls.append(lang) or f"{lang}-x")
    tt.add_translations([{"title": {"en": "Մոնթե"}}])
    ev = [{"title": {"en": "Մոնթե"}}]
    tt.add_translations(ev)
    assert calls == ["ru", "en"] and ev[0]["title"]["ru"] == "ru-x" and ev[0]["title"]["hy"] == "Մոնթե"
