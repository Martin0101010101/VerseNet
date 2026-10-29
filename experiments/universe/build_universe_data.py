"""Build the compact dataset for the VerseNet 3D prototype.

Sources: Theographic Bible metadata (same source as the Neo4j DB) + Martin's cross_refs_clean.csv.
Output: data.json with per-verse positions for 4 views + cross-references.
"""
import json, csv, collections, math
import numpy as np

T = 'theographic-bible-metadata/json/'
verses = json.load(open(T + 'verses.json'))
books = json.load(open(T + 'books.json'))
places = json.load(open(T + 'places.json'))
chapters = json.load(open(T + 'chapters.json'))

bk = {b['id']: b['fields'] for b in books}
divs = ['Pentateuch', 'Historical', 'Poetry-Wisdom', 'Major Prophets', 'Minor Prophets',
        'Gospels', 'Acts', 'Pauline Epistles', 'General Epistles', 'Revelation']
pl = {}
for p in places:
    f = p['fields']
    try:
        pl[p['id']] = (float(f['latitude']), float(f['longitude']), f.get('displayTitle') or f.get('kjvName'))
    except (KeyError, ValueError, TypeError):
        pass

verses.sort(key=lambda x: x['fields']['verseID'])
V = []
for x in verses:
    f = x['fields']
    b = bk[f['book'][0]]
    osis = f['osisRef']
    _, c, n = osis.split('.')
    V.append(dict(osis=osis, book=b['bookName'], bo=b['bookOrder'], div=divs.index(b['bookDiv']),
                  ch=int(c), vn=int(n), text=f['verseText'].strip(), year=f.get('yearNum'),
                  places=[p for p in f.get('places', []) if p in pl], chid=f['chapter'][0]))
N = len(V)
idx = {v['osis']: i for i, v in enumerate(V)}
print('verses', N)

# ---------- Fill missing years from neighbours (book order) ----------
last = None
for v in V:
    if v['year'] is None:
        v['year'] = last
    else:
        last = v['year']
nxt = None
for v in reversed(V):
    if v['year'] is None:
        v['year'] = nxt
    else:
        nxt = v['year']

# ---------- Map: verse place, else most common place in chapter ----------
chap_places = collections.defaultdict(collections.Counter)
for v in V:
    for p in v['places']:
        chap_places[v['chid']][p] += 1
for v in V:
    if v['places']:
        v['map'] = v['places'][0]; v['mapExact'] = 1
    elif chap_places[v['chid']]:
        v['map'] = chap_places[v['chid']].most_common(1)[0][0]; v['mapExact'] = 0
    else:
        v['map'] = None; v['mapExact'] = 0

rng = np.random.default_rng(7)

def norm(a, lo=-1, hi=1):
    a = np.asarray(a, float)
    return lo + (a - a.min()) / (a.max() - a.min() + 1e-9) * (hi - lo)

# ---------- Canon: a helix scroll read from Genesis to Revelation ----------
t = np.arange(N) / (N - 1)
turns = 14
ang = t * turns * 2 * math.pi
canon = np.stack([np.cos(ang) * 55, (t - 0.5) * 260, np.sin(ang) * 55], 1)
canon += rng.normal(0, 1.4, canon.shape)

# ---------- Time: x = year (piecewise, OT compressed), spread by division ----------
def year_x(y):
    if y is None:
        return 0
    if y < -2200:  # primeval history
        return -150 + (y + 4004) / (1804) * 30
    if y < 0:
        return -120 + (y + 2200) / 2200 * 150
    return 50 + y / 100 * 90
time = np.array([[year_x(v['year']), 0, 0] for v in V], float)
for i, v in enumerate(V):
    a = v['div'] / 10 * 2 * math.pi
    r = 18 + rng.random() * 22
    time[i, 1] = math.sin(a) * r
    time[i, 2] = math.cos(a) * r
time[:, 0] += rng.normal(0, 1.2, N)

# ---------- Map: lat/lon projected, jittered; unknown = faint ring above ----------
geo = np.zeros((N, 3))
lat0, lon0 = 32.0, 35.5
for i, v in enumerate(V):
    if v['map']:
        la, lo, _ = pl[v['map']]
        x = (lo - lon0) * 14 * math.cos(math.radians(lat0))
        z = -(la - lat0) * 14
        # compress very distant places (Rome, Spain) toward the frame
        d = math.hypot(x, z)
        if d > 120:
            s = (120 + 6 * math.log(d - 119)) / d
            x *= s; z *= s
        geo[i] = [x + rng.normal(0, 1.2), rng.normal(0, 1.5) + (0 if v['mapExact'] else 4), z + rng.normal(0, 1.2)]
    else:
        a = rng.random() * 2 * math.pi
        r = math.sqrt(rng.random()) * 34
        geo[i] = [150 + math.cos(a) * r, -4 + rng.normal(0, 0.8), -150 + math.sin(a) * r]

# ---------- Meaning: TF-IDF -> LSA -> UMAP 3D ----------
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
import umap
texts = [v['text'] for v in V]
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
KJV_STOP = set(ENGLISH_STOP_WORDS) | set('unto thee thou thy thine ye hath hast shalt shall saith said say came come went go let lord god man men people things thing day days also yea behold according made make did done doth dost art wilt wherefore therefore upon hand even like thus ever away hear heard pass know great good little word words spake speak put give gave given took take set brought bring'.split())
vec = TfidfVectorizer(stop_words=list(KJV_STOP), min_df=3, max_df=0.3, sublinear_tf=True,
                    token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z]+\b")
X = vec.fit_transform(texts)
vocab = np.array(vec.get_feature_names_out())
Z = TruncatedSVD(n_components=100, random_state=7).fit_transform(X)
Z /= (np.linalg.norm(Z, axis=1, keepdims=True) + 1e-9)
emb = umap.UMAP(n_components=3, n_neighbors=30, min_dist=0.15, metric='cosine', random_state=7).fit_transform(Z)
def pnorm(a, span):
    lo, hi = np.percentile(a, [1.5, 98.5])
    return np.clip((a - (lo + hi) / 2) / ((hi - lo) / 2), -1.25, 1.25) * span
meaning = np.stack([pnorm(emb[:, 0], 120), pnorm(emb[:, 1], 90), pnorm(emb[:, 2], 120)], 1)
print('umap done')

# ---------- Semantic neighbours (for "hidden connections") ----------
from sklearn.neighbors import NearestNeighbors
nn = NearestNeighbors(n_neighbors=6, metric='cosine', algorithm='brute').fit(X)
dist, nbr = nn.kneighbors(X)

# ---------- Cross references ----------
refs = collections.defaultdict(list)
for r in csv.DictReader(open('/mnt/user-data/uploads/VerseNet/src/cross_reference/data/cross_refs_clean.csv')):
    a, b, w = idx.get(r['from_verse']), idx.get(r['to_verse']), int(r['votes'])
    if a is not None and b is not None and w >= 5:
        refs[a].append((b, w))
xref = []
deg = np.zeros(N, int)
for a, lst in refs.items():
    lst.sort(key=lambda t: -t[1])
    for b, w in lst[:25]:
        xref.append([a, b, w]); deg[a] += 1; deg[b] += 1
print('xrefs', len(xref))

# Hidden-connection candidates: semantically closest but never cross-referenced
refset = set()
for a, b, w in xref:
    refset.add((a, b)); refset.add((b, a))
hidden = []
seen = set()
for i in range(N):
    for j, d in zip(nbr[i][1:6], dist[i][1:6]):
        j = int(j)
        key = (min(i, j), max(i, j))
        if key in seen or V[i]['bo'] == V[j]['bo'] or key in refset or (key[1], key[0]) in refset:
            continue
        if d > 0.55 or len(V[i]['text']) < 45 or len(V[j]['text']) < 45:
            continue
        shared = X[i].multiply(X[j])
        cols = shared.indices[np.argsort(-shared.data)]
        if len(cols) < 2:
            continue
        seen.add(key)
        hidden.append([key[0], key[1], round(float(1 - d), 3), ' '.join(vocab[cols[:4]])])
hidden.sort(key=lambda h: -h[2])
hidden = hidden[:5000]
print('hidden candidates', len(hidden))

# ---------- Meaning-cluster labels: KMeans on the LSA space, top words per cluster ----------
from sklearn.cluster import KMeans
km = KMeans(n_clusters=24, random_state=7, n_init=4).fit(meaning)
clusters = []
for c in range(24):
    m = km.labels_ == c
    w = np.asarray(X[m].mean(0)).ravel()
    top = vocab[np.argsort(-w)[:3]]
    cen = meaning[m].mean(0)
    clusters.append([' · '.join(top), [round(float(x), 1) for x in cen], int(m.sum())])

def q(a):
    return [round(float(x), 1) for x in a]

out = dict(
    books=[b['fields']['bookName'] for b in sorted(books, key=lambda b: b['fields']['bookOrder'])],
    divs=divs,
    places={k: [round(v[0], 3), round(v[1], 3), v[2]] for k, v in pl.items()},
    v=[[v['bo'] - 1, v['ch'], v['vn'], v['div'], v['year'] if v['year'] is not None else 0, v['text'],
        v['map'] or '', v['mapExact'], int(deg[i])] for i, v in enumerate(V)],
    pos=dict(canon=q(canon.ravel()), time=q(time.ravel()), map=q(geo.ravel()), meaning=q(meaning.ravel())),
    xref=xref,
    hidden=hidden,
    clusters=clusters,
)
json.dump(out, open('data.json', 'w'), separators=(',', ':'))
import os
print('size MB', os.path.getsize('data.json') / 1e6)
