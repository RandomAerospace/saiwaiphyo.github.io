/* Visitor dashboard for the landing page.

   Live counters: Abacus (https://abacus.jasoncameron.dev), one counter per key:
     hits              every page load
     day-YYYY-MM-DD    page loads that UTC day
     cc-sg, cc-us ...  one per browser per UTC day, by country (cc-xx = unknown)
   Country lookup: api.country.is, with Cloudflare's trace page as a fallback.
   Country table and daily graph: visitors.json on the "visitor-stats" branch,
   written by .github/workflows/visitor-stats.yml. Browsers can't read ~250
   counters themselves without hitting the Abacus rate limit. */

// Order matches the 16-column sprite flags.png. snapshot.py reads this line too.
const CODES = 'ad ae af ag ai al am ao aq ar as at au aw ax az ba bb bd be bf bg bh bi bj bl bm bn bo bq br bs bt bv bw by bz ca cc cd cf cg ch ci ck cl cm cn co cr cu cv cw cx cy cz de dj dk dm do dz ec ee eg eh er es et fi fj fk fm fo fr ga gb gd ge gf gg gh gi gl gm gn gp gq gr gs gt gu gw gy hk hm hn hr ht hu id ie il im in io iq ir is it je jm jo jp ke kg kh ki km kn kp kr kw ky kz la lb lc li lk lr ls lt lu lv ly ma mc md me mf mg mh mk ml mm mn mo mp mq mr ms mt mu mv mw mx my mz na nc ne nf ng ni nl no np nr nu nz om pa pe pf pg ph pk pl pm pn pr ps pt pw py qa re ro rs ru rw sa sb sc sd se sg sh si sj sk sl sm sn so sr ss st sv sx sy sz tc td tf tg th tj tk tl tm tn to tr tt tv tw tz ua ug um us uy uz va vc ve vg vi vn vu wf ws xk ye yt za zm zw'.split(' ');

const API = 'https://abacus.jasoncameron.dev';
const NS = '9v1wp.com';
const SNAPSHOT = 'https://raw.githubusercontent.com/RandomAerospace/saiwaiphyo.github.io/visitor-stats/visitors.json';
const CARRIED_OVER = 70;      // hits on the old hits.sh counter when this one took over
const DAYS = 14;
const TOP = 10;
const LAMPS = 8;              // lamps per column in the daily graph; matches visitors.css
const LIVE = ['9v1wp.com', 'www.9v1wp.com'].includes(location.hostname); // previews only read

const $ = (id) => document.getElementById(id);
const dayKey = (back = 0) => new Date(Date.now() - back * 864e5).toISOString().slice(0, 10);
const el = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
};

async function get(url) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 8000);
  try {
    return await fetch(url, { signal: ctl.signal });
  } finally {
    clearTimeout(timer);
  }
}

// Returns the counter's value; a counter nobody has hit yet is 0.
async function counter(key, bump) {
  const r = await get(`${API}/${bump && LIVE ? 'hit' : 'get'}/${NS}/${key}`);
  if (r.status === 404) return 0;
  if (!r.ok) throw new Error(`${key}: HTTP ${r.status}`);
  return (await r.json()).value;
}

async function lookUpCountry() {
  const known = (c) => (CODES.includes(String(c).toLowerCase()) ? c.toLowerCase() : 'xx');
  try {
    const r = await get('https://api.country.is/');
    if (r.ok) return known((await r.json()).country);
  } catch { /* blocked or down: try the fallback */ }
  try {
    const m = (await (await get('https://www.cloudflare.com/cdn-cgi/trace')).text()).match(/^loc=(\w\w)$/m);
    if (m) return known(m[1]);
  } catch { /* fall through */ }
  return 'xx';
}

const regions = window.Intl && Intl.DisplayNames ? new Intl.DisplayNames(['en'], { type: 'region' }) : null;
const nameOf = (cc) => (cc === 'xx' ? 'Unknown' : (regions && regions.of(cc.toUpperCase())) || cc.toUpperCase());

function flag(cc, big) {
  const f = el('span', big ? 'flag big' : 'flag');
  const i = CODES.indexOf(cc);
  if (i < 0) {
    f.classList.add('unknown');
    f.textContent = '?';
  } else {
    f.style.setProperty('--col', i % 16);
    f.style.setProperty('--row', Math.floor(i / 16));
  }
  f.setAttribute('aria-hidden', 'true');
  return f;
}

function drawCountries(countries) {
  const rows = Object.entries(countries).filter(([, n]) => n > 0)
    .sort((a, b) => b[1] - a[1] || nameOf(a[0]).localeCompare(nameOf(b[0])));
  const real = rows.filter(([cc]) => cc !== 'xx');
  $('vs-visitors').textContent = rows.reduce((s, [, n]) => s + n, 0);
  $('vs-nations').textContent = real.length;
  if (!rows.length) return;

  $('vs-top').replaceChildren(...rows.slice(0, TOP).map(([cc, n]) => {
    const li = el('li');
    li.append(flag(cc), el('span', 'name', nameOf(cc)), el('span', 'bit', n));
    return li;
  }));
  $('vs-wall').replaceChildren(...real.map(([cc, n]) => {
    const li = el('li');
    li.title = `${nameOf(cc)}: ${n}`;
    li.append(flag(cc), el('span', 'sr', `${nameOf(cc)} `), el('span', 'bit', n));
    return li;
  }));
}

// Each day is a column of table lamps, lit in proportion to the busiest day.
function drawDays(days) {
  const list = Array.from({ length: DAYS }, (_, i) => dayKey(DAYS - 1 - i)).map((d) => [d, days[d] || 0]);
  const max = Math.max(1, ...list.map(([, n]) => n));
  const label = (d) => new Date(`${d}T00:00Z`).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' });
  const text = ([d, n]) => `${label(d)}: ${n} hit${n === 1 ? '' : 's'}`;
  const say = (day) => { $('vs-read').textContent = text(day); };
  $('vs-days').replaceChildren(...list.map((day) => {
    const li = el('li');
    const lit = el('i');
    lit.style.setProperty('--lit', Math.ceil((LAMPS * day[1]) / max));
    li.append(lit, el('span', 'sr', text(day)));
    li.addEventListener('pointerenter', () => say(day));
    li.addEventListener('click', () => say(day));
    return li;
  }));
  $('vs-days').onpointerleave = () => say(list[DAYS - 1]);
  say(list[DAYS - 1]);
}

async function start() {
  const today = dayKey();
  const stats = { countries: {}, days: {} };
  let snapshotAt = null;

  // Each browser counts towards its country once per day.
  let seen = null;
  try { seen = JSON.parse(localStorage.getItem('vs-seen')); } catch { /* storage off */ }
  const fresh = !seen || seen.day !== today;

  const visit = (async () => {
    const cc = fresh || !seen.cc ? await lookUpCountry() : seen.cc;
    $('vs-you').replaceChildren(flag(cc, true));
    // The bitmap font is ASCII only, so drop accents.
    const plain = nameOf(cc).normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/\u2019/g, "'");
    $('vs-msg').textContent = cc === 'xx' ? 'Welcome, traveller from parts unknown' : `Welcome, ${plain}`;
    const n = await counter(`cc-${cc}`, fresh);
    if (LIVE && fresh) {
      try { localStorage.setItem('vs-seen', JSON.stringify({ day: today, cc })); } catch { /* storage off */ }
    }
    return [cc, n];
  })();

  const snapshot = get(SNAPSHOT).then((r) => {
    if (!r.ok) throw new Error(`snapshot: HTTP ${r.status}`);
    return r.json();
  });

  const [hits, day, mine, snap] = await Promise.allSettled(
    [counter('hits', true), counter(`day-${today}`, true), visit, snapshot]);

  if (snap.status === 'fulfilled') {
    Object.assign(stats.countries, snap.value.countries);
    Object.assign(stats.days, snap.value.days);
    snapshotAt = new Date(snap.value.updated);
  }
  // Live values are newer than the snapshot.
  if (mine.status === 'fulfilled') stats.countries[mine.value[0]] = mine.value[1];
  if (day.status === 'fulfilled') stats.days[today] = day.value;

  const online = hits.status === 'fulfilled';
  if (online) $('vs-hits').textContent = hits.value + CARRIED_OVER;
  if (day.status === 'fulfilled') $('vs-today').textContent = day.value;
  if (snapshotAt || mine.status === 'fulfilled') drawCountries(stats.countries);
  if (snapshotAt || day.status === 'fulfilled') drawDays(stats.days);

  $('vs-state').textContent = online ? 'Online' : 'Offline';
  $('vs-asof').textContent = snapshotAt
    ? `World data as of ${snapshotAt.toISOString().slice(0, 16).replace('T', ' ')} UTC`
    : 'World data not available yet: showing your country only';
}

start();
