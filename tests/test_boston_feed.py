from datetime import datetime, timedelta

from scripts import fetch_boston_events as fb

RSS = """<rss><channel>
<item><title>A Tree For Boston</title><link>https://www.boston.gov/calendar/tree-boston-5</link>
<description><![CDATA[<p><b>Event Date:</b></p><ul><li><time datetime="2026-12-23T12:30:00Z">Wed, 12/23/2026 - 12:30pm</time>
-<time datetime="2026-12-23T13:30:00Z">Wed, 12/23/2026 - 1:30pm</time></li></ul>
<p><b>Address:</b> </p><p class="address"><span>Boston Common Christmas Tree</span><br><span>140 Tremont St</span><br><span>Boston, MA 02116</span><br><span>United States</span></p>
<p>Free holiday celebration at the Common for families.</p><p><b>Contact Department:</b> Parks</p>]]></description></item>
<item><title>Business Certification Office Hours</title><link>https://www.boston.gov/calendar/bco-0</link>
<description><![CDATA[<ul><li><time>Wed, 12/23/2026 - 10:00am</time>-<time>Wed, 12/23/2026 - 1:00pm</time></li></ul>
<p class="address"><span>VIRTUAL</span><br><span>EVENT</span></p><p>Office hours.</p>]]></description></item>
</channel></rss>"""


class FakeResp:
    def __init__(self, content=b"", data=None):
        self.content, self._data = content, data

    def json(self):
        return self._data


def test_boston_gov_rss(monkeypatch):
    monkeypatch.setattr(fb, "get", lambda client, url, **kw: FakeResp(RSS.encode()))
    now = datetime(2026, 12, 23, 8, tzinfo=fb.TZ)
    ev = fb.boston_gov_events(None, now, now + timedelta(days=21))
    assert len(ev) == 1  # virtual office hours dropped
    e = ev[0]
    assert e["start"] == "2026-12-23T12:30:00-05:00" and e["hours"] == 1
    assert e["area"] == "downtown_backbay" and e["price_min"] == 0
    assert "family" in e["company"] and "lights" in e["categories"] and "outdoors" in e["categories"]


def test_mit_public_only(monkeypatch):
    def ev(i, audience, types, free=True):
        return {"event": {"id": i, "title": f"Event {i}", "private": False, "experience": "inperson",
                          "free": free, "ticket_cost": None, "location_name": "Kresge",
                          "description_text": "Jazz concert", "localist_url": f"https://calendar.mit.edu/event/{i}",
                          "filters": {"event_audience": [{"name": a} for a in audience],
                                      "event_types": [{"name": t} for t in types]},
                          "event_instances": [{"event_instance": {"start": "2026-12-28T19:00:00-05:00",
                                                                   "end": "2026-12-28T21:00:00-05:00"}}]}}
    data = {"events": [ev(1, ["Public"], ["Performing Arts"]), ev(2, ["MIT Community"], ["Exhibits"]),
                       ev(3, ["Public"], ["Institute Holidays"])], "page": {"next_page": None}}
    monkeypatch.setattr(fb, "get", lambda client, url, **kw: FakeResp(data=data))
    now = datetime(2026, 12, 23, 8, tzinfo=fb.TZ)
    out = fb.mit_events(None, now, now + timedelta(days=21))
    assert [e["id"] for e in out] == ["m1"]
    assert out[0]["hours"] == 2 and out[0]["price_min"] == 0 and "live_music" in out[0]["categories"]
