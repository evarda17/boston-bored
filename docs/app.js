// Bored? — static web version (runs fully in the browser, no server).
// Same ranking idea as the Python app: filter -> score (mood + text + company) -> diversify (MMR).

const T = {
  en: {
    start: ["How do you want to pick?", "Answer a few questions, or let us choose."],
    seePrice: "Price on site", fbUp: "Good pick", fbDown: "Not for me", fbAsk: "Did this help?", fbYes: "Yes", fbNo: "Not really", fbPlaceholder: "Anything to fix or add? Optional, and anonymous.", fbSend: "Send", fbThanks: "Thanks, got it. This goes straight to the person building the app.", pickMood: "Tell it my mood", pickMoodHint: "Five quick questions, ideas that fit.",
    surprise: "Surprise me", surpriseHint: "No questions. A few good ideas for the next few days.",
    surpriseTitle: "A few ideas for you", again2: "Surprise me again",
    title: (c) => `Bored in ${c}?`,
    subtitle: "Five quick questions, a short list of things to do.",
    q: {
      mood: ["What are you in the mood for?", "Pick as many as you like"],
      company: ["Who's coming?", "Pick all that apply"],
      when: ["When?", "Pick all that work"],
      budget: ["Budget?", "Pick all that are OK"],
      area: ["Where?", "Pick all that are close enough"],
    },
    mood: { dancing: "Dancing", live_music: "Live music", art: "Art & museums", markets: "Markets & shopping",
            food_drink: "Food & drinks", shows: "Shows & comedy", outdoors: "Outdoors",
            lights: "Light shows & seasonal", learn: "Learn something", chill: "Something chill" },
    company: { solo: "Just me", date: "A date", friends: "Friends", family: "Family / kids" },
    when: { now: "Right now", tonight: "Tonight", weekend: "This weekend", week: "Anytime this week", upcoming: "Next few weeks" },
    budget: { free: "Free", low: "Under", mid: "Under", any: "Doesn't matter" },
    anywhere: "Anywhere", free: "Free",
    next: "Next", back: "Back", show: "Show me ideas", again: "Start over",
    placeholder: "Anything else? e.g. something cozy, with music",
    finding: "Finding things to do…", results: "Here's what I'd do",
    none: "Nothing matches all of that. Try widening the time or budget.",
    note: "Test version with sample events (made up). Tell Eliza what you think!",
    real: "Real upcoming events from", tickets: "Tickets",
  },
  ru: {
    start: ["Как выбираем?", "Ответьте на пару вопросов или доверьтесь нам."],
    seePrice: "Цена на сайте", fbUp: "Хороший вариант", fbDown: "Не моё", fbAsk: "Было полезно?", fbYes: "Да", fbNo: "Не очень", fbPlaceholder: "Что исправить или добавить? Необязательно и анонимно.", fbSend: "Отправить", fbThanks: "Спасибо, получили. Отзыв сразу уходит автору приложения.", pickMood: "По настроению", pickMoodHint: "Пять быстрых вопросов и идеи под вас.",
    surprise: "Удивите меня", surpriseHint: "Без вопросов. Несколько хороших идей на ближайшие дни.",
    surpriseTitle: "Несколько идей для вас", again2: "Ещё варианты",
    title: (c) => `Скучно в ${c === "Бостон" ? "Бостоне" : "Ереване"}?`,
    subtitle: "Пять быстрых вопросов и короткий список, чем заняться.",
    q: {
      mood: ["Чего хочется?", "Можно выбрать несколько"],
      company: ["С кем идёте?", "Выберите всё, что подходит"],
      when: ["Когда?", "Выберите всё, что подходит"],
      budget: ["Бюджет?", "Выберите всё, что подходит"],
      area: ["Где?", "Выберите районы, куда удобно"],
    },
    mood: { dancing: "Танцы", live_music: "Живая музыка", art: "Искусство и музеи", markets: "Ярмарки и шопинг",
            food_drink: "Еда и напитки", shows: "Шоу и комедия", outdoors: "На свежем воздухе",
            lights: "Огни и праздники", learn: "Узнать новое", chill: "Что-то спокойное" },
    company: { solo: "Один / одна", date: "Свидание", friends: "С друзьями", family: "С семьёй / детьми" },
    when: { now: "Прямо сейчас", tonight: "Сегодня вечером", weekend: "В выходные", week: "На этой неделе", upcoming: "В ближайшие недели" },
    budget: { free: "Бесплатно", low: "До", mid: "До", any: "Неважно" },
    anywhere: "Где угодно", free: "Бесплатно",
    next: "Дальше", back: "Назад", show: "Показать идеи", again: "Начать заново",
    placeholder: "Что-нибудь ещё? Например: уютно, с музыкой",
    finding: "Ищем, чем заняться…", results: "Вот что я бы выбрала",
    none: "Ничего не подходит под всё сразу. Попробуйте расширить время или бюджет.",
    note: "Тестовая версия с примерами событий (придуманными). Расскажите Элизе, что думаете!",
    real: "Реальные события с сайта", tickets: "Билеты",
  },
  hy: {
    start: ["Ինչպե՞ս ընտրենք", "Պատասխանիր մի քանի հարցի կամ թող մենք ընտրենք։"],
    seePrice: "Գինը կայքում", fbUp: "Լավ տարբերակ է", fbDown: "Ինձ համար չէ", fbAsk: "Օգտակա՞ր էր", fbYes: "Այո", fbNo: "Ոչ այնքան", fbPlaceholder: "Ի՞նչ ուղղել կամ ավելացնել։ Պարտադիր չէ, անանուն է։", fbSend: "Ուղարկել", fbThanks: "Շնորհակալություն, ստացանք։ Կարծիքն ուղիղ գնում է հավելվածի հեղինակին։", pickMood: "Ըստ տրամադրության", pickMoodHint: "Հինգ արագ հարց և քեզ հարմար գաղափարներ։",
    surprise: "Զարմացրու ինձ", surpriseHint: "Առանց հարցերի։ Մի քանի լավ գաղափար մոտակա օրերի համար։",
    surpriseTitle: "Մի քանի գաղափար քեզ համար", again2: "Այլ տարբերակներ",
    title: (c) => `Ձանձրանո՞ւմ ես ${c === "Բոստոն" ? "Բոստոնում" : "Երևանում"}`,
    subtitle: "Հինգ արագ հարց և կարճ ցուցակ, թե ինչով զբաղվել։",
    q: {
      mood: ["Ինչի՞ տրամադրություն ունես", "Կարող ես ընտրել մի քանիսը"],
      company: ["Ո՞ւմ հետ ես գնում", "Ընտրիր բոլոր համապատասխանները"],
      when: ["Ե՞րբ", "Ընտրիր բոլոր հարմարները"],
      budget: ["Բյուջե՞", "Ընտրիր բոլոր հարմարները"],
      area: ["Որտե՞ղ", "Ընտրիր մոտ թաղամասերը"],
    },
    mood: { dancing: "Պար", live_music: "Կենդանի երաժշտություն", art: "Արվեստ և թանգարաններ", markets: "Տոնավաճառներ և գնումներ",
            food_drink: "Ուտելիք և խմիչք", shows: "Ներկայացումներ և հումոր", outdoors: "Բացօթյա",
            lights: "Լույսեր և տոներ", learn: "Նոր բան սովորել", chill: "Ինչ-որ հանգիստ բան" },
    company: { solo: "Մենակ", date: "Ժամադրություն", friends: "Ընկերներով", family: "Ընտանիքով / երեխաներով" },
    when: { now: "Հենց հիմա", tonight: "Այսօր երեկոյան", weekend: "Հանգստյան օրերին", week: "Այս շաբաթ", upcoming: "Մոտակա շաբաթներին" },
    budget: { free: "Անվճար", low: "Մինչև", mid: "Մինչև", any: "Միևնույն է" },
    anywhere: "Ցանկացած տեղ", free: "Անվճար",
    next: "Առաջ", back: "Հետ", show: "Ցույց տուր գաղափարներ", again: "Սկսել նորից",
    placeholder: "Ուրիշ բան? Օրինակ՝ հարմարավետ, երաժշտությամբ",
    finding: "Փնտրում եմ…", results: "Ահա թե ինչ կընտրեի",
    none: "Ոչինչ չի համապատասխանում ամեն ինչին։ Փորձիր ընդլայնել ժամը կամ բյուջեն։",
    note: "Փորձնական տարբերակ՝ օրինակ միջոցառումներով (հորինված)։ Ասա Էլիզային, թե ինչ ես կարծում։",
    real: "Իրական միջոցառումներ՝", tickets: "Տոմսեր",
  },
};
const LOCALE = { en: "en-US", ru: "ru-RU", hy: "hy-AM" };
const W = { mood: 0.55, text: 0.25, company: 0.20 };

const params = new URLSearchParams(location.search);
const state = {
  city: params.get("city") === "yerevan" ? "yerevan" : (params.get("city") || "boston"),
  lang: params.get("lang") || ((navigator.language || "en").slice(0, 2) in T ? navigator.language.slice(0, 2) : "en"),
  data: {}, step: -1, surprise: false, seed: 1, seen: new Set(),
  answers: { mood: [], company: [], when: [], budget: [], area: [], text: "" },
};
const $ = (id) => document.getElementById(id);
const t = () => T[state.lang];
const L = (obj) => (obj && (obj[state.lang] || obj.en)) || "";

async function loadCity(id) {
  if (!state.data[id]) state.data[id] = await (await fetch(`data/${id}.json`, { cache: "no-cache" })).json();
  return state.data[id];
}

function money(city, n) {
  const v = n.toLocaleString(LOCALE[state.lang]);
  return city.currency_after ? `${v} ${city.currency}` : `${city.currency}${v}`;
}

function questions(city) {
  const tt = t();
  const opts = (group, keys) => keys.map((k) => ({ value: k, label: tt[group][k] }));
  return [
    { key: "mood", options: opts("mood", Object.keys(tt.mood)) },
    { key: "company", options: opts("company", Object.keys(tt.company)) },
    { key: "when", options: opts("when", Object.keys(tt.when)) },
    { key: "budget", options: [
      { value: "free", label: tt.budget.free },
      { value: "low", label: `${tt.budget.low} ${money(city, city.budgets.low)}` },
      { value: "mid", label: `${tt.budget.mid} ${money(city, city.budgets.mid)}` },
      { value: "any", label: tt.budget.any }] },
    { key: "area", options: [...city.areas.map((a) => ({ value: a.value, label: L(a.label) })),
                             { value: "anywhere", label: tt.anywhere }] },
  ];
}

// ---------- recommender ----------
function eventTimes(e, today) {
  if (e.start) { const start = new Date(e.start); return { start, end: new Date(start.getTime() + (e.hours || 2) * 3600e3) }; }
  const [h, m] = e.start_time.split(":").map(Number);
  const start = new Date(today); start.setDate(start.getDate() + e.day_offset); start.setHours(h, m, 0, 0);
  return { start, end: new Date(start.getTime() + e.hours * 3600e3) };
}

function windows(choices, now) {
  const list = choices.length ? choices : ["upcoming"];
  const dayEnd = new Date(now); dayEnd.setHours(23, 59, 0, 0);
  return list.map((c) => {
    if (c === "now") return [new Date(now - 3600e3), new Date(+now + 4 * 3600e3)];
    if (c === "tonight") { const s = new Date(now); s.setHours(17, 0, 0, 0); return [new Date(Math.max(now, s)), dayEnd]; }
    if (c === "weekend") {
      const sat = new Date(now); sat.setHours(0, 0, 0, 0);
      const dow = now.getDay(); // 0 Sun ... 6 Sat
      sat.setDate(sat.getDate() + (dow === 0 ? -1 : 6 - dow));
      const end = new Date(sat); end.setDate(end.getDate() + 2); end.setMinutes(-1);
      return [new Date(Math.max(now, sat)), end];
    }
    if (c === "week") return [now, new Date(+now + 7 * 864e5)];
    return [now, new Date(+now + 21 * 864e5)];          // no time picked: the next three weeks
  });
}

function passes(e, a, city, now, today) {
  const { start } = eventTimes(e, today);
  if (!windows(a.when, now).some(([s, f]) => start >= s && start <= f)) return false;
  if (a.budget.length) {
    const caps = { free: 0, low: city.budgets.low, mid: city.budgets.mid, any: Infinity };
    const cap = Math.max(...a.budget.map((b) => caps[b]));
    if (e.price_min < 0) { if (cap === 0) return false; }  // unknown price: hide only when "free" is asked
    else if (e.price_min > cap) return false;
  }
  const areas = a.area.filter((x) => x !== "anywhere");
  if (areas.length && !a.area.includes("anywhere") && !areas.includes(e.area)) return false;
  return true;
}

// Every answered question is a hard filter, so the questions can hide choices that lead nowhere.
function matches(e, a, city, now, today) {
  if (!passes(e, a, city, now, today)) return false;
  if (a.mood.length && !a.mood.some((m) => e.categories.includes(m))) return false;
  if (a.company.length && !a.company.some((c) => e.company.includes(c))) return false;
  return true;
}

// For one question, keep only the choices that still leave at least one event,
// given the answers to the questions before it.
function liveOptions(city, q, qs, step) {
  const now = new Date(), today = new Date(); today.setHours(0, 0, 0, 0);
  const before = EMPTY();
  qs.slice(0, step).forEach((p) => { before[p.key] = state.answers[p.key]; });
  return q.options.filter((o) => city.events.some((e) => matches(e, { ...before, [q.key]: [o.value] }, city, now, today)));
}

const words = (s) => (s || "").toLowerCase().match(/[\p{L}\p{N}]{3,}/gu) || [];

function textScore(e, query) {
  const q = new Set(words(query));
  if (!q.size) return 0;
  const ev = new Set(words(`${L(e.title)} ${L(e.description)} ${e.title.en} ${e.description.en}`));
  let hit = 0; q.forEach((w) => { if ([...ev].some((x) => x.startsWith(w) || w.startsWith(x))) hit++; });
  return hit / q.size;
}

// Dance nights are plentiful (one per studio per night), so they don't get to crowd a list
// unless the person asked for dancing.
const isDance = (e) => (e.type || "").startsWith("dance");
function capOK(chosen, c, cap) { return !isDance(c.e) || chosen.filter((d) => isDance(d.e)).length < cap; }

// A weekly night (same title) shows up once: its best-ranked date.
function onePerSeries(list) {
  const seen = new Set();
  for (let i = 0; i < list.length; i++) {
    const key = (list[i].e.title.en || "").toLowerCase();
    if (seen.has(key)) list.splice(i--, 1); else seen.add(key);
  }
}

function recommend(city, a, k = 5) {
  const now = new Date(), today = new Date(); today.setHours(0, 0, 0, 0);
  const tt = t();
  const query = [...a.mood.map((m) => tt.mood[m]), ...a.company.map((c) => tt.company[c]), a.text].join(" ");
  const scored = city.events.filter((e) => matches(e, a, city, now, today)).map((e) => {
    const mood = a.mood.length ? a.mood.filter((m) => e.categories.includes(m)).length / a.mood.length : 0.5;
    const comp = a.company.length ? (a.company.some((c) => e.company.includes(c)) ? 1 : 0) : 0.5;
    const soon = Math.exp(-(eventTimes(e, today).start - now) / (7 * 864e5));   // sooner ranks a bit higher
    return { e, s: W.mood * mood + W.text * textScore(e, query) + W.company * comp + 0.15 * soon };
  }).sort((x, y) => y.s - x.s);
  onePerSeries(scored);
  const chosen = [], danceCap = a.mood.includes("dancing") ? k : 2;
  while (scored.length && chosen.length < k) {
    let best = -1, bestVal = -Infinity;
    scored.forEach((c, i) => {
      if (!capOK(chosen, c, danceCap) && scored.some((o) => capOK(chosen, o, danceCap))) return;
      const overlap = chosen.length ? Math.max(...chosen.map((d) => {
        const A = new Set(c.e.categories), B = new Set(d.e.categories);
        const inter = [...A].filter((x) => B.has(x)).length;
        return inter / new Set([...A, ...B]).size;
      })) : 0;
      const val = 0.8 * c.s - 0.2 * overlap;
      if (val > bestVal) { bestVal = val; best = i; }
    });
    if (best < 0) break;
    chosen.push(scored.splice(best, 1)[0]);
  }
  return chosen.map(({ e }) => ({ e, start: eventTimes(e, today).start }));
}

function surprise(city, k = 3) {
  const now = new Date(), today = new Date(); today.setHours(0, 0, 0, 0);
  let x = state.seed * 9301 + 49297;                       // small seeded shuffle, new each tap
  const rnd = () => ((x = (x * 9301 + 49297) % 233280) / 233280);
  const all = city.events.map((e) => ({ e, start: eventTimes(e, today).start })).filter(({ start }) => start >= now - 3600e3);
  // look 4 days ahead; if that's thin (holidays), widen to a week, then two
  const within = (d) => all.filter(({ start }) => start <= now.getTime() + d * 864e5);
  const days = [4, 7, 14].find((d) => within(d).length >= 2 * k && within(d).filter(({ e }) => !isDance(e)).length >= k) || 21;
  let pool0 = all.filter(({ start }) => start <= now.getTime() + days * 864e5);
  if (pool0.filter(({ e }) => !state.seen.has(e.id)).length < k) state.seen.clear();   // seen them all: start a new round
  const pool = pool0.filter(({ e }) => !state.seen.has(e.id))
    .map((c) => ({ ...c, s: 0.75 * Math.exp(-(c.start - now) / (96 * 3600e3)) + 0.25 * rnd() }))
    .sort((a, b) => b.s - a.s);
  onePerSeries(pool);
  const chosen = [];
  while (pool.length && chosen.length < k) {
    let best = -1, bestVal = -Infinity;
    pool.forEach((c, i) => {
      if (!capOK(chosen, c, 1) && pool.some((o) => capOK(chosen, o, 1))) return;
      const overlap = chosen.length ? Math.max(...chosen.map((d) => {
        const A = new Set(c.e.categories), B = new Set(d.e.categories);
        return [...A].filter((v) => B.has(v)).length / new Set([...A, ...B]).size;
      })) : 0;
      const val = 0.6 * c.s - 0.4 * overlap;               // stronger variety than the quiz
      if (val > bestVal) { bestVal = val; best = i; }
    });
    if (best < 0) break;
    chosen.push(pool.splice(best, 1)[0]);
  }
  chosen.forEach(({ e }) => state.seen.add(e.id));
  return chosen.sort((a, b) => a.start - b.start).map(({ e, start }) => ({ e, start }));
}

function why(e, start, city, compact = false) {
  const tt = t();
  const picked = state.answers.mood.length ? e.categories.filter((c) => state.answers.mood.includes(c)) : e.categories.filter((c) => tt.mood[c]);
  const bits = picked.slice(compact ? 1 : 0, 2).map((c) => tt.mood[c]);   // on a ticket the band already names the first
  const area = city.areas.find((x) => x.value === e.area);
  if (area) bits.push(L(area.label));
  if (!compact) bits.push(start.toLocaleString(LOCALE[state.lang], { weekday: "short", hour: "numeric", minute: "2-digit", timeZone: city.tz || undefined }));
  return bits.join(" · ");
}

function priceText(e, city) {
  if (e.price_max === 0) return t().free;
  if (e.price_min > 0) return e.price_min === e.price_max ? money(city, e.price_max)
    : `${money(city, e.price_min)}–${money(city, e.price_max)}`;
  return "";
}

// ---------- UI ----------
function header(city) {
  $("cities").innerHTML = ["boston", "yerevan"].map((id) =>
    `<button data-city="${id}" class="${id === state.city ? "on" : ""}">${id === "boston" ? "Boston" : "Yerevan"}</button>`).join("");
  $("langs").innerHTML = [["en", "EN"], ["ru", "РУ"], ["hy", "ՀԱՅ"]].map(([id, label]) =>
    `<button data-lang="${id}" class="${id === state.lang ? "on" : ""}">${label}</button>`).join("");
  document.querySelectorAll("#cities [data-city]").forEach((b) => b.onclick = () => switchTo({ city: b.dataset.city }));
  document.querySelectorAll("#langs [data-lang]").forEach((b) => b.onclick = () => switchTo({ lang: b.dataset.lang }));
  document.body.dataset.city = state.city;
  const title = t().title(L(city.name));
  $("title").innerHTML = title.endsWith("?") ? `${title.slice(0, -1)}<span class="q">?</span>` : title;
  $("subtitle").textContent = t().subtitle;
  $("note").innerHTML = city.source
    ? `${t().real} ${(city.sources || [city.source]).map(s => `<a href="${s.url}" target="_blank" rel="noopener">${s.name}</a>`).join(", ")} · ${new Date(city.source.updated).toLocaleDateString(LOCALE[state.lang])}`
    : t().note;
  document.documentElement.lang = state.lang;
  document.title = t().title(L(city.name));
}

const EMPTY = () => ({ mood: [], company: [], when: [], budget: [], area: [], text: "" });

async function switchTo(change) {
  if (change.city && change.city !== state.city) {
    state.city = change.city; state.step = -1; state.surprise = false; state.answers = EMPTY(); state.seen.clear();
  }
  if (change.lang) state.lang = change.lang;
  const p = new URLSearchParams({ city: state.city, lang: state.lang });
  history.replaceState(null, "", `?${p}`);
  if (state.surprise && !$("results").classList.contains("hidden")) return render().then(() => show(state.data[state.city]));
  $("results").classList.add("hidden"); $("quiz").classList.remove("hidden");
  render();
}

function intro(tt) {
  $("bar").style.width = "0%";
  $("quiz").innerHTML = `
    <h2>${tt.start[0]}</h2><p class="hint">${tt.start[1]}</p>
    <div class="paths">
      <button class="path" id="pickMood"><span class="path-title">${tt.pickMood}</span><span class="path-hint">${tt.pickMoodHint}</span></button>
      <button class="path path-bold" id="surprise"><span class="path-title">${tt.surprise}</span><span class="path-hint">${tt.surpriseHint}</span></button>
    </div>`;
  $("pickMood").onclick = () => { state.surprise = false; state.step = 0; render(); };
  $("surprise").onclick = () => { state.surprise = true; state.seed = Date.now() % 100000; show(state.data[state.city]); };
}

async function render() {
  const city = await loadCity(state.city);
  header(city);
  const tt = t();
  if (state.step < 0) return intro(tt);
  const qs = questions(city), last = state.step === qs.length - 1;
  const q = { ...qs[state.step] };
  q.options = liveOptions(city, q, qs, state.step);
  state.answers[q.key] = state.answers[q.key].filter((v) => q.options.some((o) => o.value === v));
  $("bar").style.width = `${(state.step / qs.length) * 100}%`;
  const chosen = state.answers[q.key];
  $("quiz").innerHTML = `
    <h2>${tt.q[q.key][0]}</h2><p class="hint">${tt.q[q.key][1]}</p>
    <div class="chips">${q.options.map((o) =>
      `<button class="chip" aria-pressed="${chosen.includes(o.value)}" data-v="${o.value}">${o.label}</button>`).join("")}</div>
    ${last ? `<textarea id="free" placeholder="${tt.placeholder}">${state.answers.text}</textarea>` : ""}
    <div class="nav">
      <button class="btn ghost" id="back">${tt.back}</button>
      <button class="btn primary" id="next">${last ? tt.show : tt.next}</button>
    </div>`;
  document.querySelectorAll(".chip").forEach((b) => b.onclick = () => {
    const list = state.answers[q.key], i = list.indexOf(b.dataset.v);
    i >= 0 ? list.splice(i, 1) : list.push(b.dataset.v);
    b.setAttribute("aria-pressed", i < 0);
  });
  $("back").onclick = () => { state.step--; render(); };
  $("next").onclick = () => {
    if ($("free")) state.answers.text = $("free").value;
    if (last) return show(city);
    state.step++; render();
  };
}

function serial(id) {                       // a stable 6-digit "ticket number" from the event id
  let h = 7; for (const ch of String(id)) h = (h * 31 + ch.charCodeAt(0)) % 1000000;
  return String(h).padStart(6, "0");
}

function ticket(e, start, city, i) {
  const tt = t(), loc = LOCALE[state.lang], tz = city.tz || undefined;
  const day = start.toLocaleDateString(loc, { weekday: "short", day: "numeric", month: "short", timeZone: tz });
  const time = start.toLocaleTimeString(loc, { hour: "numeric", minute: "2-digit", timeZone: tz });
  const kind = tt.mood[(state.answers.mood.find((m) => e.categories.includes(m))) || e.categories.find((c) => tt.mood[c])] || "";
  const price = priceText(e, city);
  const free = e.price_max === 0;
  return `
    <article class="ticket${i % 2 ? " alt" : ""}">
      <div class="tk-main">
        <div class="tk-band"><span class="tk-type">${kind}</span><span class="tk-no">№ ${serial(e.id)}</span></div>
        <h3>${L(e.title)}</h3>
        <p class="why">${why(e, start, city, true)}</p>
        ${L(e.description) ? `<p class="desc">${L(e.description)}</p>` : ""}
        <div class="tk-foot"><p class="venue">${e.venue}</p>${thumbs(e)}</div>
      </div>
      <div class="tk-stub">
        <span class="price${price || free ? "" : " unknown"}">${price || tt.seePrice}</span>
        <span class="tk-when">${day}<br>${time}</span>
        ${e.url ? `<a class="tix" href="${e.url}" target="_blank" rel="noopener">${tt.tickets}</a>` : ""}
      </div>
    </article>`;
}

// Feedback: thumbs on each ticket, plus "Did this help?" under the results. Each response
// is sent anonymously to a Google Form (its sheet is where feedback is read). No names,
// no device ids: only the vote or comment and the context needed to act on it.
const FEEDBACK = window.BORED_FEEDBACK || null;   // set in feedback-config.js
const voted = new Map();                           // event id -> "up" | "down", this visit only
function sendFeedback(fields) {
  if (!FEEDBACK || !FEEDBACK.form) return false;
  const body = new URLSearchParams();
  const ctx = { city: state.city, lang: state.lang, path: state.surprise ? "surprise" : "mood",
                answers: state.surprise ? "" : JSON.stringify(state.answers) };
  for (const [k, v] of Object.entries({ ...ctx, ...fields })) if (FEEDBACK.fields[k] && v != null) body.append(FEEDBACK.fields[k], String(v).slice(0, 2000));
  fetch(FEEDBACK.form, { method: "POST", mode: "no-cors", body }).catch(() => {});
  return true;
}
const THUMB = '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path fill="currentColor" d="M2 21h3V9H2v12zm19.6-10.1c.3-.4.4-.8.4-1.3 0-1.1-.9-2-2-2h-6.3l1-4.6v-.3c0-.4-.2-.8-.4-1.1L13.2 1 6.6 7.6C6.2 8 6 8.5 6 9v10c0 1.1.9 2 2 2h9c.8 0 1.5-.5 1.8-1.2l3-7.1c.1-.2.1-.5.1-.7v-1.1z"/></svg>';
function thumbs(e) {
  if (!FEEDBACK) return "";
  const tt = t(), v = voted.get(e.id);
  return `<span class="fb-thumbs" role="group" aria-label="${tt.fbAsk}">
    <button class="fb-t" data-ev="${e.id}" data-v="up" aria-pressed="${v === "up"}" title="${tt.fbUp}" aria-label="${tt.fbUp}">${THUMB}</button>
    <button class="fb-t down" data-ev="${e.id}" data-v="down" aria-pressed="${v === "down"}" title="${tt.fbDown}" aria-label="${tt.fbDown}">${THUMB}</button></span>`;
}
function feedbackBox() {
  if (!FEEDBACK) return "";
  const tt = t();
  return `<form class="fb-box" id="fbBox">
    <p class="fb-ask">${tt.fbAsk}</p>
    <div class="fb-row" role="group" aria-label="${tt.fbAsk}">
      <button type="button" class="chip" data-help="yes" aria-pressed="false">${tt.fbYes}</button>
      <button type="button" class="chip" data-help="no" aria-pressed="false">${tt.fbNo}</button></div>
    <textarea id="fbText" maxlength="1500" placeholder="${tt.fbPlaceholder}" aria-label="${tt.fbPlaceholder}"></textarea>
    <button type="submit" class="btn primary">${tt.fbSend}</button>
    <p class="fb-thanks hidden" role="status">${tt.fbThanks}</p></form>`;
}
function wireFeedback(recs) {
  const byId = new Map(recs.map(({ e }) => [String(e.id), e]));
  document.querySelectorAll(".fb-t").forEach((b) => b.onclick = () => {
    const e = byId.get(b.dataset.ev); if (!e) return;
    const v = voted.get(e.id) === b.dataset.v ? "clear" : b.dataset.v;
    if (v === "clear") voted.delete(e.id); else voted.set(e.id, v);
    b.parentElement.querySelectorAll(".fb-t").forEach((x) => x.setAttribute("aria-pressed", String(voted.get(e.id) === x.dataset.v)));
    sendFeedback({ kind: "ticket", vote: v, event: `${e.id} | ${e.title.en || L(e.title)} | ${e.venue}`, tags: e.categories.join(",") });
  });
  const box = $("fbBox"); if (!box) return;
  let help = "";
  box.querySelectorAll("[data-help]").forEach((b) => b.onclick = () => {
    help = help === b.dataset.help ? "" : b.dataset.help;
    box.querySelectorAll("[data-help]").forEach((x) => x.setAttribute("aria-pressed", String(x.dataset.help === help)));
  });
  box.onsubmit = (ev) => {
    ev.preventDefault();
    const text = $("fbText").value.trim();
    if (!help && !text) { $("fbText").focus(); return; }
    sendFeedback({ kind: "overall", vote: help, comment: text,
                   event: recs.map(({ e }) => e.title.en || L(e.title)).join(" / ") });
    box.querySelectorAll("button, textarea").forEach((x) => x.disabled = true);
    box.querySelector(".fb-thanks").classList.remove("hidden");
  };
}

function show(city) {
  const tt = t();
  $("bar").style.width = "100%";
  $("quiz").classList.add("hidden");
  const res = $("results"); res.classList.remove("hidden");
  const recs = state.surprise ? surprise(city) : recommend(city, state.answers);
  res.innerHTML = `<h2>${state.surprise ? tt.surpriseTitle : tt.results}</h2>` +
    (recs.length ? `<div class="tickets">${recs.map(({ e, start }, i) => ticket(e, start, city, i)).join("")}</div>`
      : `<p class="empty">${tt.none}</p>`) +
    `<div class="nav"><button class="btn ghost" id="again">${tt.again}</button>
      ${state.surprise ? `<button class="btn primary" id="reshuffle">${tt.again2}</button>` : ""}</div>` +
    (recs.length ? feedbackBox() : "");
  wireFeedback(recs);
  $("again").onclick = () => { state.step = -1; state.surprise = false; state.answers = EMPTY();
    res.classList.add("hidden"); $("quiz").classList.remove("hidden"); render(); };
  if ($("reshuffle")) $("reshuffle").onclick = () => { state.seed += 7; show(city); window.scrollTo({ top: 0 }); };
}

if (!(state.lang in T)) state.lang = "en";
if (!["boston", "yerevan"].includes(state.city)) state.city = "boston";
render();
