"""Tag events by what their title and description actually say (English, Russian, Armenian).

The listing site's own category ("Concert", "Clubs", "Performing Arts") is only a weak hint:
a "club" night with a DJ is dancing, not live music; a Christmas puppet show is a show,
not a light display. Each mood needs evidence in the text, and the site category only
adds one point to the moods it usually means.
"""
from __future__ import annotations

import re

LEX = {
    "live_music": ["concert", "live music", "live band", "band", "orchestra", "symphon", "quartet", "quintet", "trio",
                   "jazz", "choir", "singer", "vocal", "recital", "acoustic", "unplugged", "tribute", "philharmon",
                   "համերգ", "կենդանի երաժշտ", "նվագախումբ", "երգիչ", "երգչուհ", "ջազ", "ֆիլհարմոն", "վոկալ", "ակուստիկ",
                   "концерт", "живая музыка", "живой звук", "оркестр", "квартет", "джаз", "хор ", "певец", "певица",
                   "вокал", "филармон"],
    "dancing": ["dance party", "social dancing", "dancing", "dj", "disco", "salsa", "bachata", "kizomba", "tango",
                "swing", "merengue", "party", "դիսկո", "դիջեյ", "պարային", "պարեր", "պարել", "փարթի",
                "танц", "дискотек", "диджей", "вечеринк"],
    "shows": ["theatre", "theater", "play ", "performance", "comedy", "stand-up", "standup", "stand up", "circus",
              "puppet", "musical", "opera", "ballet", "spectacle", "magic show", "illusion", "comedy show", "ice show",
              "puppet show", "variety show", "the show",
              "թատրոն", "ներկայացում", "կատակերգ", "կրկես", "տիկնիկ", "բալետ", "օպերա", "մյուզիքլ", "շոու",
              "спектакл", "театр", "комеди", "стендап", "цирк", "кукол", "балет", "опера", "мюзикл", "шоу"],
    "outdoors": ["skating", "ice rink", "rink", "park", "hike", "walking tour", "outdoor", "garden", "common",
                 "սահադաշտ", "չմուշկ", "զբոսայգի", "զբոսանք", "каток", "коньк", "парк", "прогулк", "экскурс"],
    "learn": ["workshop", "master class", "masterclass", "lecture", "talk", "seminar", "course", "class ",
              "դասընթաց", "մաստեր", "դասախոս", "վարպետաց", "лекци", "мастер-класс", "семинар", "курс", "урок"],
    "art": ["exhibition", "exhibit", "gallery", "museum", "painting", "photography", "art exhibit", "art show",
            "art fair", "artwork", "contemporary art", "sculpture",
            "ցուցահանդես", "պատկերասրահ", "թանգարան", "նկարների", "выставк", "галере", "музе", "живопис"],
    "food_drink": ["dinner", "tasting", "wine", "beer", "food", "brunch", "restaurant", "cocktail", "supper",
                   "ընթրիք", "գինի", "համտես", "ռեստորան", "ужин", "дегустац", "вино", "ресторан", "коктейл"],
    "lights": ["light show", "lights", "illumination", "fireworks", "tree lighting", "lantern", "glow",
               "լուսային", "հրավառ", "фейерверк", "иллюминац", "светов"],
    "chill": ["meditation", "yoga", "cinema", "film", "movie", "screening", "reading", "book club",
              "յոգա", "ֆիլմ", "կինո", "кино", "фильм", "йога", "медитац"],
}
STRONG_LIVE = ["live music", "live band", "orchestra", "concert", "jazz", "vocalist", "singer", "band",
               "ջազ", "վոկալ", "երգիչ", "джаз", "вокал", "певиц", "певец", "համերգ", "կենդանի", "նվագախումբ",
               "концерт", "живая музыка", "живой звук", "оркестр", "philharmon", "ֆիլհարմոն", "филармон"]
DJ = ["dj", "դիջեյ", "диджей"]

# what a listing site's category usually means (one point of evidence, never enough alone
# unless the text says nothing at all)
PRIOR = {
    "concert": ["live_music"], "classical": ["live_music"], "jazz": ["live_music"], "rock": ["live_music"],
    "pop": ["live_music"], "folk": ["live_music"], "opera": ["shows", "live_music"], "ballet": ["shows"],
    "theater": ["shows"], "drama": ["shows"], "comedy": ["shows"], "stand up": ["shows"], "musical": ["shows"],
    "for kids": ["shows"], "puppetry": ["shows"], "circus": ["shows"], "clubs": ["dancing"],
    "exhibition": ["art"], "museum": ["art"], "workshop": ["learn"], "master class": ["learn"],
    "lecture": ["learn"], "cinema": ["chill"], "festival": [], "other": [],
    "performing arts": ["shows"], "exhibits": ["art"], "athletics/recreation": ["outdoors"],
    "workshops/fairs": ["learn"], "conferences/seminars/lectures": ["learn"], "community event": [],
    "iap (independent activities period)": ["learn"],
}


def _hits(text: str, words: list[str]) -> int:
    return sum(1 for w in words if re.search(rf"(?<![\w]){re.escape(w.strip())}", text))


def classify(text: str, hints: list[str] | str | None = None, limit: int = 3) -> list[str]:
    low = f" {(text or '').lower()} "
    score = {m: _hits(low, words) for m, words in LEX.items()}
    hints = [hints] if isinstance(hints, str) else (hints or [])
    for h in hints:
        for m in PRIOR.get((h or "").lower(), []):
            score[m] += 1
    # a DJ night is not live music unless the text clearly says there is live music too
    if _hits(low, DJ) and not _hits(low, STRONG_LIVE):
        score["live_music"] = 0
    ranked = [m for m, s in sorted(score.items(), key=lambda kv: -kv[1]) if s > 0]
    return ranked[:limit] or ["shows"]
