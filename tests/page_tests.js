// Tests for the logic inside the reader page (src/cross_reference/viz/read.html).
//
// The page is one HTML file with its script inside, so there is nothing to import.
// This file reads the page, takes the script out, and runs it in Node with a stand-in
// for the browser (a document whose elements accept anything, a fetch that only knows
// the list of books). Then it calls the page's own functions and checks what they return.
//
// What this covers: the functions that decide something (reading a typed reference,
// the address of each view, how search results are laid out, the line that says which
// Mary). What it does not cover: drawing, clicking and layout. Those need a real browser.
//
// Run it:   node tests/page_tests.js
// It is also run by  python -m unittest  (tests/test_page.py), which skips it when Node
// is not installed.
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const assert = require('assert');

const html = fs.readFileSync(path.join(__dirname, '..', 'src', 'cross_reference', 'viz', 'read.html'), 'utf8');
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map((m) => m[1]);
assert.strictEqual(scripts.length, 1, 'the page should have exactly one inline script');

// The 66 books as /api/books returns them: id, title, chapters.
const BOOKS = ('Gen:Genesis:50 Exod:Exodus:40 Lev:Leviticus:27 Num:Numbers:36 Deut:Deuteronomy:34 Josh:Joshua:24 Judg:Judges:21 ' +
  'Ruth:Ruth:4 1Sam:1_Samuel:31 2Sam:2_Samuel:24 1Kgs:1_Kings:22 2Kgs:2_Kings:25 1Chr:1_Chronicles:29 2Chr:2_Chronicles:36 ' +
  'Ezra:Ezra:10 Neh:Nehemiah:13 Esth:Esther:10 Job:Job:42 Ps:Psalms:150 Prov:Proverbs:31 Eccl:Ecclesiastes:12 ' +
  'Song:Song_of_Solomon:8 Isa:Isaiah:66 Jer:Jeremiah:52 Lam:Lamentations:5 Ezek:Ezekiel:48 Dan:Daniel:12 Hos:Hosea:14 ' +
  'Joel:Joel:3 Amos:Amos:9 Obad:Obadiah:1 Jonah:Jonah:4 Mic:Micah:7 Nah:Nahum:3 Hab:Habakkuk:3 Zeph:Zephaniah:3 Hag:Haggai:2 ' +
  'Zech:Zechariah:14 Mal:Malachi:4 Matt:Matthew:28 Mark:Mark:16 Luke:Luke:24 John:John:21 Acts:Acts:28 Rom:Romans:16 ' +
  '1Cor:1_Corinthians:16 2Cor:2_Corinthians:13 Gal:Galatians:6 Eph:Ephesians:6 Phil:Philippians:4 Col:Colossians:4 ' +
  '1Thess:1_Thessalonians:5 2Thess:2_Thessalonians:3 1Tim:1_Timothy:6 2Tim:2_Timothy:4 Titus:Titus:3 Phlm:Philemon:1 ' +
  'Heb:Hebrews:13 Jas:James:5 1Pet:1_Peter:5 2Pet:2_Peter:3 1John:1_John:5 2John:2_John:1 3John:3_John:1 Jude:Jude:1 Rev:Revelation:22')
  .split(' ').map((b) => { const [id, title, n] = b.split(':'); return { id, title: title.replace(/_/g, ' '), chapterCount: +n }; });

// ---- a stand-in for the browser ----------------------------------------------
function element() {
  return {
    innerHTML: '', textContent: '', value: '', scrollTop: 0, clientWidth: 800, clientHeight: 600, disabled: false,
    style: {}, dataset: {}, children: [],
    classList: { add() {}, remove() {}, toggle() {}, contains() { return false; } },
    addEventListener() {}, removeEventListener() {}, insertAdjacentHTML() {}, setAttribute() {}, appendChild() {},
    querySelector() { return null; }, querySelectorAll() { return []; }, closest() { return null; },
    getBoundingClientRect() { return { width: 800, height: 600, top: 0, left: 0, right: 800, bottom: 600 }; },
    focus() {}, blur() {}, remove() {}, scrollIntoView() {},
  };
}
const elements = new Map();
const pushed = [];                    // every address the page writes
const location = { hash: '', pathname: '/', search: '' };
const sandbox = {
  console, URLSearchParams, encodeURIComponent, decodeURIComponent, setTimeout, clearTimeout, Promise,
  document: {
    getElementById(id) { if (!elements.has(id)) elements.set(id, element()); return elements.get(id); },
    querySelector() { return null; }, querySelectorAll() { return []; }, addEventListener() {},
    body: element(), documentElement: element(), title: '', createElement: element,
  },
  location,
  history: {
    pushState(_s, _t, url) { pushed.push(url); location.hash = String(url).slice(String(url).indexOf('#')); },
    replaceState(_s, _t, url) { const u = String(url); if (u.includes('#')) location.hash = u.slice(u.indexOf('#')); },
  },
  localStorage: { getItem() { return null; }, setItem() {} },
  matchMedia() { return { matches: false }; },
  CSS: { escape: (text) => String(text) }, requestAnimationFrame(run) { return setTimeout(run, 0); },
  addEventListener() {}, getSelection() { return { toString() { return ''; } }; },
  fetch: async (url) => String(url).startsWith('/api/books')
    ? { ok: true, status: 200, json: async () => BOOKS }
    : { ok: false, status: 404, json: async () => ({ detail: 'not in the test' }) },
};
sandbox.window = sandbox;
const context = vm.createContext(sandbox);
vm.runInContext(scripts[0], context, { filename: 'read.html <script>' });
const page = (code) => vm.runInContext(code, context);   // evaluate inside the page

// ---- the tests ---------------------------------------------------------------
const tests = [];
const test = (name, body) => tests.push([name, body]);

test('a typed reference is read: English, short forms, Chinese', () => {
  const cases = {
    'John 3:16': 'John.3.16', 'john 3:16': 'John.3.16', 'Jn 3': 'John.3', 'Jn 3:16': 'John.3.16',
    '1 Sam 17:49': '1Sam.17.49', '1Sam 17:49': '1Sam.17.49', 'I Samuel 17': '1Sam.17', '2 Kings 2:11': '2Kgs.2.11',
    'Psalm 23': 'Ps.23', 'Psalms 23:1': 'Ps.23.1', 'Ps 119:105': 'Ps.119.105', 'Gen 1:1': 'Gen.1.1', 'Genesis 1': 'Gen.1',
    'Rev 22:21': 'Rev.22.21', 'Song of Solomon 2:1': 'Song.2.1', '1 Cor 13:13': '1Cor.13.13', 'Rom 8:28-30': 'Rom.8.28',
    '约翰福音 3:16': 'John.3.16', '约 3:16': 'John.3.16', '诗篇 23': 'Ps.23',
    '约3章16节': 'John.3.16', '创世记 1:1': 'Gen.1.1', '约翰福音 3：16': 'John.3.16',
  };
  for (const [typed, want] of Object.entries(cases)) {
    const r = page(`parseReference(${JSON.stringify(typed)})`);
    assert.ok(r, `"${typed}" should be read as a reference`);
    assert.strictEqual(page(`refOsis(${JSON.stringify(r)})`), want, `"${typed}"`);
  }
});

test('what is not a reference is left to the search', () => {
  for (const typed of ['David', 'the Lord is my shepherd', '7 years of plenty', '3rd Tour of Galilee', 'John 99', 'Jude 2:1',
    'love', 'Mary Magdalene', 'Psalm 151', 'Gen 0', '']) {
    const r = page(`parseReference(${JSON.stringify(typed)})`);
    assert.ok(!r || r.bare, `"${typed}" should not be read as a chapter or verse`);
  }
});

test('a name that is also a book is offered, never jumped to', () => {
  assert.strictEqual(page(`parseReference('Ruth').bare`), true);
  assert.strictEqual(page(`parseReference('John').bare`), true);
  assert.ok(page(`refOffer('Ruth')`), 'Ruth is offered as "Go to"');
  assert.strictEqual(page(`refLabel(parseReference('Ruth'))`), 'Ruth');
});

test('verse names: "Psalm 23:1", not "Psalms 23:1"', () => {
  assert.strictEqual(page(`prettyRef('Ps.23.1')`), 'Psalm 23:1');
  assert.strictEqual(page(`prettyRef('1Sam.17.49')`), '1 Samuel 17:49');
  assert.strictEqual(page(`chapterTitle('Ps')`), 'Psalm');
  assert.strictEqual(page(`bookTitle('Ps')`), 'Psalms');
});

test('every view has an address, and the address brings the view back', () => {
  const views = [
    ['#John.3', { book: 'John', chapter: 3, focus: null, search: null, list: null }],
    ['#John.3/verse/John.3.16', { book: 'John', chapter: 3, focus: { type: 'verse', id: 'John.3.16' }, search: null, list: null }],
    ['#Ruth.4/person/boaz_519', { book: 'Ruth', chapter: 4, focus: { type: 'person', id: 'boaz_519' }, search: null, list: null }],
    ['#search/Mary', { search: 'Mary', focus: null, list: null }],
    ['#search/Mary/person/mary_1943', { search: 'Mary', focus: { type: 'person', id: 'mary_1943' }, list: null }],
    ['#verses/person/david_994', { list: { type: 'person', id: 'david_994' }, focus: { type: 'person', id: 'david_994' }, search: null }],
    ['#verses/person/david_994/verse/1Sam.17.45', { list: { type: 'person', id: 'david_994' }, focus: { type: 'verse', id: '1Sam.17.45' }, search: null }],
    ['#verses/event/David%20Kills%20Goliath', { list: { type: 'event', id: 'David Kills Goliath' }, search: null }],
    ['#John.3/path/person%3Aruth_2450%7Cperson%3Adavid_994', { focus: { type: 'path', id: 'person:ruth_2450|person:david_994' }, search: null, list: null }],
    ['#Gen.1/word/firmament', { book: 'Gen', chapter: 1, focus: { type: 'word', id: 'firmament' } }],
  ];
  for (const [hash, want] of views) {
    assert.strictEqual(page(`readHash(${JSON.stringify(hash)})`), true, `${hash} should be understood`);
    const state = JSON.parse(page('JSON.stringify(state)'));
    for (const [key, value] of Object.entries(want)) assert.deepStrictEqual(state[key], value, `${hash}: ${key}`);
    location.hash = '';
    page('writeHash()');
    assert.strictEqual(location.hash, hash, `the view read from ${hash} should write the same address`);
  }
});

test('a verse id typed as the address opens that verse in its chapter', () => {
  // #John.3.16 used to be refused, and the page silently opened the last place read (round 8).
  assert.strictEqual(page('readHash("#John.3.16")'), true, '#John.3.16 should be understood');
  const state = JSON.parse(page('JSON.stringify(state)'));
  assert.deepStrictEqual([state.book, state.chapter, state.focus, state.search, state.list],
    ['John', 3, { type: 'verse', id: 'John.3.16' }, null, null]);
  location.hash = '';
  page('writeHash()');
  assert.strictEqual(location.hash, '#John.3/verse/John.3.16', 'it is then written in the usual form');
});

test('the underline of a name in the text leaves out the punctuation after it', () => {
  // The data puts it inside the link: "[God:](...)". 19,605 of 40,710 links (round 8).
  const html = page(`renderVerseText({ mdText: "named [Nicodemus,]([/person/nicodemus_2204) a ruler. ` +
    `from [God:]([/person/god_1324) for [Moses’]([/person/moses_2108) face [Jerusalem?]([/place/jerusalem_636) end" })`);
  const names = [...html.matchAll(/<span class="ent [^"]*"[^>]*>([^<]*)<\/span>(.?)/g)].map((m) => [m[1], m[2]]);
  assert.deepStrictEqual(names, [['Nicodemus', ','], ['God', ':'], ['Moses’', ' '], ['Jerusalem', '?']],
    'the name is underlined, the punctuation follows it; a possessive apostrophe belongs to the name');
  assert.ok(html.includes('data-id="nicodemus_2204"') && html.includes('data-type="place"'), 'the links still lead to the node');
});

test('the writer under a chapter title says it is a tradition, and opens the person', () => {
  const one = page(`writersLine([{ id: 'david_994', name: 'David' }])`);
  assert.ok(one.startsWith('<div class="by">Traditionally attributed to '), one);
  assert.ok(one.includes('class="ent person" data-type="person" data-id="david_994">David</span>'), 'the name opens David like any underlined name');
  const three = page(`writersLine([{ id: 'gad_1', name: 'Gad' }, { id: 'nathan_2', name: 'Nathan' }, { id: 'samuel_3', name: 'Samuel' }])`);
  assert.ok(/>Gad<\/span>, <span[^>]*>Nathan<\/span> and <span[^>]*>Samuel<\/span><\/div>$/.test(three), three);
  assert.strictEqual(page(`writersLine([])`), '', 'an anonymous psalm shows no line');
  assert.ok(!page(`writersLine([{ id: 'x', name: '<b>bad</b>' }])`).includes('<b>'), 'text from the data cannot become markup');
});

test('what a person wrote: whole books named, part of a book counted, one chapter named', () => {
  const html = page(`wroteLine([
    { book: 'Rom', title: 'Romans', chapters: 16, of: 16, first: 1 },
    { book: 'Ps', title: 'Psalms', chapters: 76, of: 150, first: 3 },
    { book: 'Prov', title: 'Proverbs', chapters: 1, of: 31, first: 30 },
    { book: '1Sam', title: '1 Samuel', chapters: 6, of: 31, first: 25 }])`);
  const links = [...html.matchAll(/data-book="([^"]+)" data-chapter="(\d+)">([^<]+)</g)].map((m) => [m[1], +m[2], m[3]]);
  assert.deepStrictEqual(links, [['Rom', 1, 'Romans'], ['Ps', 3, '76 Psalms'], ['Prov', 30, 'Proverbs 30'], ['1Sam', 25, '6 chapters of 1 Samuel']]);
  assert.ok(html.startsWith('<div id="f-wrote">By tradition the writer of '), html);
  assert.strictEqual(page('wroteLine(undefined)'), '', 'someone who wrote nothing shows no line');
});

test('an address that means nothing is refused', () => {
  for (const hash of ['', '#', '#nonsense', '#verses/verse/John.3.16', '#verses/book/Gen', '#John']) {
    assert.strictEqual(page(`readHash(${JSON.stringify(hash)})`), false, hash);
  }
});

test('the line that says which Mary', () => {
  const line = (item) => page(`personLine(${JSON.stringify(item)})`);
  assert.strictEqual(line({ who: 'also called Magdalene', first: 'Matt.27.56', mentions: 14 }),
    'also called Magdalene · first named in Matthew 27:56 · 14 verses');
  assert.strictEqual(line({ who: '', first: 'Luke.10.39', mentions: 11 }), 'first named in Luke 10:39 · 11 verses');
  assert.strictEqual(line({ who: '', first: 'Rom.16.6', mentions: 1 }), 'first named in Romans 16:6 · 1 verse');
  assert.strictEqual(line({ label: 'Love' }), '', 'nothing known: no line');
});

const verse = (id, text) => ({ label: id, id, description: text || 'text', extra: 5 });
const results = (over) => Object.assign({ query: 'q', total: 3, true_verse_count: 0, results: {}, verse_match: 'all',
  name_match: 'exact', lead: 'names', suggest: null, verse_more: 50 }, over);
const htmlOf = (data) => page(`searchHtml(${JSON.stringify(data)})`);

test('a name search lists people before verses', () => {
  const out = htmlOf(results({ query: 'Mary', true_verse_count: 46, results: {
    Person: [{ label: 'Mary', id: 'mary_1943', description: '', who: 'also called Magdalene', first: 'Matt.27.56', mentions: 14 }],
    Verse: [verse('Mark.15.47')] } }));
  assert.ok(out.indexOf('People') < out.indexOf('Verses'), 'People come first');
  assert.ok(out.includes('also called Magdalene'), 'the person says who she is');
  assert.ok(!out.includes('class="chips"'), 'no small row of names');
  assert.strictEqual(JSON.stringify(page(`topResult(${JSON.stringify(results({ results: { Person: [{ id: 'mary_1943' }], Verse: [verse('Mark.15.47')] } }))})`)),
    JSON.stringify({ type: 'person', id: 'mary_1943' }));
});

test('a line of scripture puts the verse first and the names in a small row', () => {
  const data = results({ query: 'the Lord is my shepherd', lead: 'verses', true_verse_count: 4, results: {
    Person: [{ label: 'God', id: 'god_1324', description: 'x' }], Dictionary: [{ label: 'Shepherd', id: 'Shepherd', description: 'x' }],
    Verse: [verse('Ps.23.1', 'The LORD is my shepherd; I shall not want.')] } });
  const out = htmlOf(data);
  assert.ok(out.includes('class="chips"'), 'names are in the small row');
  assert.ok(!out.includes('>People<'), 'no People heading');
  assert.ok(out.includes('Psalm 23:1'));
  assert.deepStrictEqual(JSON.parse(JSON.stringify(page(`topResult(${JSON.stringify(data)})`))), { type: 'verse', id: 'Ps.23.1' });
});

test('a long verse is shown whole; a long description is marked as cut', () => {
  const long = 'word '.repeat(60).trim();
  const out = htmlOf(results({ results: { Verse: [verse('Esth.8.9', long)] }, true_verse_count: 1 }));
  assert.ok(out.includes(long) && !out.includes(long + '&hellip;'), 'verse: no ellipsis');
  const cut = htmlOf(results({ results: { Person: [{ label: 'Moses', id: 'moses_2108', description: 'd'.repeat(200) }] } }));
  assert.ok(cut.includes('&hellip;'), 'description of 200 characters: marked');
});

test('more verses are offered only when there are more', () => {
  const twenty = Array.from({ length: 20 }, (_, i) => verse(`Ps.${i + 1}.1`));
  assert.ok(htmlOf(results({ results: { Verse: twenty }, true_verse_count: 363 })).includes('Show 50 more of the remaining 343'));
  assert.ok(htmlOf(results({ results: { Verse: twenty }, true_verse_count: 30 })).includes('Show 10 more of the remaining 10'));
  assert.ok(!htmlOf(results({ results: { Verse: twenty }, true_verse_count: 20 })).includes('morev'));
});

test('a misspelling gets a suggestion, and close spellings are labelled', () => {
  const out = htmlOf(results({ query: 'shepard', suggest: 'Shepherd', name_match: 'fuzzy', verse_match: null,
    results: { Dictionary: [{ label: 'Shepherd', id: 'Shepherd', description: 'x' }] } }));
  assert.ok(out.includes('Did you mean') && out.includes('data-q="Shepherd"'));
  assert.ok(out.includes('close spellings'));
});

test('nothing found: the message fits the language typed', () => {
  assert.ok(htmlOf(results({ query: 'xyzzy', total: 0 })).includes('Check the spelling'));
  assert.ok(htmlOf(results({ query: '耶稣', total: 0 })).includes('King James Version'));
});

test('text from the data cannot become markup', () => {
  const out = htmlOf(results({ query: '<img src=x onerror=alert(1)>', results: {
    Person: [{ label: '<b>bold</b>', id: 'a"b', description: '<script>x</script>' }] } }));
  assert.ok(!out.includes('<img') && !out.includes('<script>') && !out.includes('<b>bold'), 'escaped');
  assert.ok(out.includes('data-id="a&quot;b"'));
});

test('links inside a description are shown as their words only', () => {
  assert.strictEqual(page(`plainText('son of [Jesse](/person/jesse_1640), see [2 Sam. 17:25](/2sam#2Sam.17.25)')`), 'son of Jesse, see 2 Sam. 17:25');
  assert.strictEqual(page(`plainText('cut in the address [Ruth](/person/ru')`), 'cut in the address Ruth');
  assert.strictEqual(page(`plainText('cut in the words [Ru')`), 'cut in the words Ru');
});

test('a label in the picture never runs past the edge', () => {
  const W = 560;
  // rightmost node of the picture: the label starts at 461 and has 99 units left
  const room = page(`labelRoom('start', 461, ${W}, false)`);
  assert.ok(room >= 12 && room <= 16, `about 14 letters fit, got ${room}`);
  assert.strictEqual(page(`fitLabel('Matthias replaces Judas', null, ${room}, false)`).length, room);
  assert.ok(page(`fitLabel('Matthias replaces Judas', null, ${room}, false)`).endsWith('\u2026'));
  // a verse keeps its chapter and verse: the short form, not a cut
  assert.strictEqual(page(`fitLabel('1 Corinthians 15:55', '1Cor 15:55', ${room}, false)`), '1Cor 15:55');
  assert.strictEqual(page(`fitLabel('John 3:16', 'John 3:16', ${room}, false)`), 'John 3:16');
  // a label above or below a node is centred and has the whole width
  assert.strictEqual(page(`fitLabel('Matthias replaces Judas', null, labelRoom('middle', 280, ${W}, false), false)`), 'Matthias replaces Judas');
  // on the left the room is what lies before the label
  assert.ok(page(`labelRoom('end', 99, ${W}, false)`) === room);
  // on a phone the type is larger, so fewer letters fit, and a verse is always short
  assert.ok(page(`labelRoom('start', 461, ${W}, true)`) < room);
  assert.strictEqual(page(`fitLabel('1 Corinthians 15:55', '1Cor 15:55', 14, true)`), '1Cor 15:55');
});

test('only close spellings and a suggestion: nothing is opened by itself', () => {
  const fuzzy = results({ query: 'shepard', suggest: 'Shepherd', name_match: 'fuzzy', verse_match: null,
    results: { Person: [{ label: 'Shear-jashub', id: 'shear_1' }] } });
  assert.strictEqual(page(`topResult(${JSON.stringify(fuzzy)})`), null);
  const withVerses = results({ query: 'Jerusalam', suggest: 'Jerusalem', name_match: 'fuzzy', verse_match: 'fuzzy',
    results: { Place: [{ label: 'Jerusalem', id: 'jerusalem_636' }], Verse: [verse('Ps.122.6')] } });
  assert.deepStrictEqual(JSON.parse(JSON.stringify(page(`topResult(${JSON.stringify(withVerses)})`))), { type: 'place', id: 'jerusalem_636' });
});

test('the words two verses share are marked, and nothing else', () => {
  const html = page(`markWords('They part my garments among them, and cast lots upon my vesture.', ['part', 'garments', 'cast', 'lots'])`);
  assert.ok(html.includes('<mark class="same">garments</mark>') && html.includes('<mark class="same">part</mark>'));
  assert.ok(!html.includes('<mark class="same">among</mark>'), 'a word not in the list stays plain');
  assert.ok(!page(`markWords('apart', ['part'])`).includes('<mark'), 'only whole words are marked');
  assert.ok(page(`markWords('<b>Lots</b>', ['lots'])`).includes('&lt;b&gt;<mark class="same">Lots</mark>'), 'text is escaped; case is ignored');
  assert.strictEqual(page(`markWords('a & b', [])`), 'a &amp; b');
  assert.ok(page(`sameLine({ shared: ['garments', 'lots'] })`).includes('Same words: garments, lots'));
  assert.ok(page(`sameLine({ shared: [] })`).includes('No words in common'));
  assert.strictEqual(page(`sameLine({ type: 'person' })`), '', 'only cross-references get the line');
});

test('the selected verse is pinned above its cross-references, and nothing else is', () => {
  const verse = { type: 'verse', id: 'Matt.27.35', label: 'Matt.27.35', text: 'And they <crucified> him' };
  page(`pinVerse(${JSON.stringify(verse)}, [{ type: 'verse', shared: ['parted'] }])`);
  const pin = page(`$('f-pin')`);
  assert.strictEqual(pin.hidden, false);
  assert.ok(pin.innerHTML.includes('Matthew 27:35') && pin.innerHTML.includes('&lt;crucified&gt;'), 'its name and its escaped text');
  page(`pinVerse({ type: 'person', id: 'david_994', label: 'David' }, [])`);
  assert.strictEqual(pin.hidden, true, 'a person has no verse to pin');
  assert.strictEqual(pin.innerHTML, '');
  page(`pinVerse(${JSON.stringify(verse)}, [{ type: 'person' }])`);
  assert.strictEqual(pin.hidden, true, 'a verse with no cross-references has nothing to compare');
});

test('on a narrow screen, the address of a list of verses opens it with nothing selected', () => {
  page(`window.__wide = window.matchMedia; window.matchMedia = () => ({ matches: true })`);
  try {
    assert.strictEqual(page('readHash("#verses/person/david_994")'), true, 'it used to stop with "reading type of null"');
    assert.strictEqual(page('state.focus'), null);
    assert.strictEqual(page('state.list.id'), 'david_994');
  } finally {
    page('window.matchMedia = window.__wide');
  }
});

test('first-visit hints: each once, each at its own moment', () => {
  assert.strictEqual(page(`coachFor('open', {})`), 'welcome');
  assert.strictEqual(page(`coachFor('verse', { welcome: true })`), 'graph');
  assert.strictEqual(page(`coachFor('person', {})`), 'connect');
  assert.strictEqual(page(`coachFor('verse', { graph: true })`), null, 'a hint already shown is not shown again');
  assert.strictEqual(page(`coachFor('place', {})`), null, 'nothing to say about a place');
  assert.ok(page(`coachText('graph', { meta: { shown: 9, totalCandidates: 84 } })`).includes('out of 84'));
  assert.ok(!page(`coachText('graph', { meta: { shown: 2, totalCandidates: 2 } })`).includes('out of'), 'no "few out of" when all are shown');
  assert.ok(page(`coachText('connect')`).includes('Ruth, mother of Obed'));
  const svg = page(`scholarSvg(SKIN_TONES[4])`);
  assert.strictEqual(svg.split(page('SKIN_TONES[4]')).length - 1, 4, 'face, neck and both hands take the tone');
});

test('Connect to: not offered where nothing can be joined; suggestions when it is', () => {
  assert.strictEqual(page(`connectBlock({ type: 'verse', id: 'John.1.12', connectable: false })`), '');
  assert.ok(page(`connectBlock({ type: 'verse', id: 'John.3.16', connectable: true })`).includes('connect-open'));
  assert.ok(page(`connectBlock({ type: 'person', id: 'ruth_2450' })`).includes('see how this is joined'), 'a person always has it, and it says what it is for');
  const hits = page(`suggestionHits([{ type: 'person', id: 'david_994', label: 'David', summary: 'David descends from <Ruth>: 3 generations' }])`);
  assert.ok(hits.includes('<h4>Try</h4>') && hits.includes('data-id="david_994"') && hits.includes('&lt;Ruth&gt;'));
  assert.strictEqual(page(`suggestionHits([])`), '', 'nothing to offer shows nothing');
});

test('a path has an address made of its two ends', () => {
  const id = page(`pathId({ type:'person', id:'ruth_2450' }, { type:'person', id:'david_994' })`);
  assert.strictEqual(id, 'person:ruth_2450|person:david_994');
});

test('feedback: the same refusals as the server, sooner, and the page sent with it', () => {
  const ok = { email: 'reader@example.org', message: 'Moab is shown as a person.', pictures: [] };
  assert.strictEqual(page(`feedbackProblem(${JSON.stringify(ok)})`), null);
  assert.strictEqual(page(`feedbackProblem(${JSON.stringify({ ...ok, email: 'not an address' })})[0]`), 'fb-email');
  assert.strictEqual(page(`feedbackProblem(${JSON.stringify({ ...ok, message: '   ' })})[0]`), 'fb-message');
  assert.strictEqual(page(`feedbackProblem(${JSON.stringify({ ...ok, pictures: [{}, {}, {}, {}] })})[0]`), 'fb-files');
  assert.strictEqual(page(`(state = { book: 'John', chapter: 3, focus: { type: 'verse', id: 'John.3.16' }, search: null }, feedbackWhere().label)`), 'John 3:16');
});

(async () => {
  await new Promise((resolve) => setTimeout(resolve, 50));   // let the page load its books
  assert.strictEqual(page('books.length'), 66, 'the page should have loaded the 66 books');
  let failed = 0;
  for (const [name, body] of tests) {
    try { body(); console.log(`ok    ${name}`); } catch (e) { failed += 1; console.log(`FAIL  ${name}\n      ${String(e.message).split('\n').join('\n      ')}`); }
  }
  console.log(`\n${tests.length - failed} of ${tests.length} page tests passed`);
  process.exit(failed ? 1 : 0);
})();
