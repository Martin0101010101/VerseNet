# Final presentation: the talk (draft 4, 2026-12-08)

CS 398, Tuesday 2026-12-08. An 8-minute slot; aim for **about 7:00**. Seven slides, in the order
the course asks for. The words are written to be said aloud (about 130 words a minute).
Write the slides from this file, not the other way round. The section at the end,
**"If they ask how it works"**, is not said: it is for the questions afterwards.

| # | Part | Time | Words |
|---|---|---|---|
| 1 | Title | 0:10 | 20 |
| 2 | Vision | 1:00 | 135 |
| 3 | Demo (live) | 2:20 | 55 before clicking |
| 4 | What I accomplished | 0:55 | 115 |
| 5 | Design norms (3) | 1:00 | 135 |
| 6 | Problems and how I overcame them | 1:10 | 155 |
| 7 | Future work, thanks | 0:25 | 55 |
| | **Total** | **about 7:10** | |

The demo is John 3:16; that verse has 68 connections on the live site. Other verses have
other numbers, so 68 is said only in the demo, about that verse.

---

## 1 · Title (0:10)

**On the slide:** VerseNet · name · CS 398, Calvin University · advisor.

> Hi, I'm Martin. My project is VerseNet: the Bible as a graph database,
> and a reader on top of it.

---

## 2 · Vision (1:00)

**On the slide:** one picture in two layers. At the bottom, wide: **the Bible as a graph
database** (verse, person, place, event as coloured dots; 43,912 nodes, 433,245
relationships). On top, small windows onto it: **the reader** (highlighted), the arc
diagram, Connect to… One sentence under it:
*"Turn the Bible into a graph; the reader is one way to look at it."*

> When you read a verse and want to know what it connects to, the answers are scattered.
> Cross-references are in one list, the people in a dictionary, the places on a map.
> A well-known verse can have dozens of
> cross-references, and none of them tells you why it's there.
>
> So the heart of this project is not a website. It is the Bible turned into a graph
> database: every verse, person, place and event is a node, about forty-four thousand,
> joined by four hundred thirty thousand relationships. Once it's a graph, "how are these
> two connected?" is a question you can simply ask.
>
> The reader is one way of looking at that graph. Like a good teacher, it points to the
> few that matter, about nine, each with its reason. And it's free, for a student, a
> teacher or a pastor.

---

## 3 · Demo (2:20, live in the browser)

**On the slide:** "Live demo", one sentence on what is inside, and a button that opens
John 3:16 on the live site. On the right, how the graph is joined: Verse names Person and
Place, describes Event, and cites other verses; Person has family, took part in Event, was
born and died in Place (each line with its count). If the network fails, explain this picture.

**Before the talk:** open the site on John 3:16; browser zoom up so the back row can read.

**Before clicking (about 20 s).** Point at the picture on the right.
> Here is what's inside. Every verse is linked to the people and places it names and the
> event it describes. People are linked to their family and the events they took part in.
> And verses are linked to each other by cross-references. The reader just walks these
> links from whatever you select. Let me show you.

**Step 1 · John 3:16 (about 50 s).** Point at the graph, then the list.
> This is John 3:16. On the left, the chapter. On the right, its graph: nine
> connections out of the sixty-eight this verse has, and it says so. The top one is
> Romans 5:8, "God commendeth his love toward us": the most votes, and the two verses
> cite each other. And here is Nicodemus. He is not named in this verse, but he is the
> one Jesus is talking to, so the graph finds him through the scene.

**Step 2 · Matthew 27:35 (about 40 s).** Type it in the search box.
> Matthew 27:35: "they parted his garments, casting lots." The first connection is
> Psalm 22:18, a thousand years earlier, and the words they share are marked:
> garments, lots, cast, vesture. That is the "why", on the page.

**Step 3 · Connect to… Ruth → David (about 30 s).** Open Ruth, press Connect to, choose David.
> And any two things can be joined. Ruth to David: Ruth, mother of Obed, father of
> Jesse, father of David.

Then back to the slides.

---

## 4 · What I accomplished (0:55)

**On the slide:** left, what was built, as a short stack from bottom to top:
*data → graph database → API → reader, search, arc diagram, Connect to → online, free.*
Right, two boxes, one for each thing explained below:
**1** 164 tests + a check of every node · **2** 4,686 people, places and events opened: none empty.

> I built all of it: the import that turns the open data into the graph, the database,
> the API, the reader, the search, the arc diagram, and the deployment that keeps it
> online for free. Two things are worth explaining.
>
> First, testing. There are two kinds. 164 unit tests check the rules, which are plain
> Python functions, so they run in under a second without a database. And one script,
> check_all, uses the site the way a reader would.
>
> That's the second thing: it opens everything. It reads all 1,189 chapters, collects
> every name that is a link, and asks for each one's graph. Four thousand six hundred
> and eighty-six people, places and events. It fails if any graph is empty, has no
> reason, or repeats a node.

---

## 5 · How the design norms shaped the project (1:00)

**On the slide:** three norms. For each: its name, **what I did**, and **without it**.
Norms from the Calvin summary sheet (Schuurman and VanderLeest; *Shaping a Digital World*, ch. 4).

| Norm | What I did | Without it |
|---|---|---|
| **Transparency** | Every node says why it was chosen; every graph says how many it chose from; the rules and their numbers are on the page | A hidden filter: the few shown look like *the* meaning of the verse |
| **Trust** | Every cross-reference comes from OpenBible.info, where readers vote each pair up or down; pairs voted wrong are left out, and the rest are ranked by their votes | Which verses are linked would be my opinion |
| **Stewardship** | Free to use, runs on free tiers; a few chosen links instead of a wall of them | Cost keeps out the students and pastors it is for, and a wall of links wastes their time |

> Three norms shaped the design most.
>
> Transparency. Choosing a few is a judgment I make for the reader. Without
> transparency, those few would look like the meaning of the verse. So every node says
> why it is there, and every graph says how many it chose from.
>
> Trust. A name is easy: a verse either mentions Moses or it doesn't. A cross-reference
> is a judgment, and that's where trust matters. So none of them are mine. They come
> from OpenBible.info, where readers vote on each pair; I left out the ones voted
> wrong, and rank the rest by their votes.
>
> Stewardship of time and money. VerseNet is free and runs on free services, and a few
> chosen links instead of a wall of them is time given back to the reader.

---

## 6 · Problems and how I overcame them (1:10)

**On the slide:** two problems, each "problem → what fixed it".
**1** *Famous names win everywhere* → a rule for each kind of node.
**2** *Faults in the base data* → ask one question of every node, then a repair script.

> Two problems taught me the most.
>
> First, how to choose nine. If you rank by count, the famous names win everywhere:
> God is named in eight and a half thousand verses, Jesus in eighteen hundred. At
> Jericho, Moses came out above Rahab. So each kind of node got its own rules. A verse
> fills its nine by quota: four cross-references, two events, two people, one place;
> cross-references rank by votes, at most two from one book. At a place, a person is
> scored by how much of their own story happens there, so Rahab comes first.
>
> Second, the base data had faults. Every death place was a copy of the birth place,
> and 273 places had no verses. With AI's help I wrote checks that ask one question of
> every node, instead of reading examples. Each fault got a repair script that previews,
> keeps a backup, and is safe to run twice; then the full check runs again.

---

## 7 · Future work, thanks (0:25)

**On the slide:** "Is the picture better than the list?" · next step · QR code · thanks.

> One question is still open: is the picture better than the list under it? Next, I'd
> give each kind of node an axis, so a line's length means something, and test it with
> real readers.
>
> Thank you, and thanks to Professor Araújo. Scan the code and try it. Questions?

---

## If they ask how it works (not said; for the questions)

**The testing script, `tools/check_all.py`**
- It reads only, through the public API, so it checks exactly what a reader would see.
- Steps: read every chapter and collect each name that is a link in the text; ask for
  the focus graph of every person and place; walk from event to event (through people,
  "before and after", larger and smaller events) starting from four events, and ask for
  each one's graph; ask for the verse list of each and compare its length with the
  number the graph shows; search for every name and check that it finds itself.
- It fails (exit code 1) on: an answer that is not 200, a graph with no nodes, a graph
  that holds its own centre or a node twice, a node with no reason, an event "before"
  that is later than the event, a verse list of the wrong length, a name that a search
  for itself does not find. About two minutes locally, 25 online.
- The 164 unit tests are the other half: the rules are pure functions in `focus.py`
  (the database only fetches candidates), so each rule is tested with made-up rows.

**How the famous names are kept from winning**
- In a verse, the people and places are taken rarest first.
- God (named in 8,587 verses) is left out of the people at a place and has no family
  shown (the data makes God the parent of Adam and Eve).
- At a place, a person scores *together × (together ÷ (all their verses + 5))^(1/3)*.
  The count alone puts Moses first everywhere; the share alone puts people named three
  times first; the cube root keeps the count in charge and lets the share decide.
- People joined to a person by cross-references are weighed the same way, so Jesus is
  not first for everybody.

**How the nine are chosen (a verse)**
- Quota in order: 4 cross-references, 2 events, 2 people, 1 place. Slots a group cannot
  fill go to the others, in that order; no group grows past its cap (6 cross-references).
- Cross-references: at least 5 votes; ×1.5 if each verse cites the other; at most 2 from
  one book; none within 3 verses of the centre. A verse with fewer than 3 is topped up
  with 3–4 vote ones, marked as weaker; nothing under 3 votes is ever shown.
- People in the scene but not named (Nicodemus in John 3:16, Goliath in 1 Samuel 17:49)
  come from the smallest event the verse belongs to, if that event has at most 200 verses.

**The votes (Trust)**
- OpenBible.info: readers vote on whether two verses belong together. The data gives each
  pair its net votes. 1,033 pairs had negative votes (marked wrong by readers); they are
  not imported. The online copy keeps pairs with 3 or more votes.

**What the graph holds (the demo slide's picture; counts from the local database)**
- Verse → Person "names" 28,283; Verse → Place "names" 7,286; Verse → Event "describes"
  14,615; Verse → Verse cross-references 343,555 (online: only those with 3 or more votes).
- Person → Person family 1,993 (1,785 child-of, each also stored as parent-of, and 208
  partners); Person → Event took part in 814; Person → Place born in 77, died in 45.
- Also: Book → Chapter → Verse, Person wrote Chapter (1,192, "traditionally attributed"),
  Person member of a people group (843), Event part of a larger event (186).

**What AI did, and did not do**
- AI (Claude) helped write the scripts: the import, the checks, the repairs. The checks are
  plain questions asked of every node ("does every place have a verse?"), so the answer is
  counted, not judged by AI.
- The faults found that way and their repairs (each a `tools/fix_*.py` script):
  death places copied from birth places (45 restored); the import linked only the first
  1,000 places to their verses (1,280 links, 273 places); misspelled links in the text
  (14 verses); places written with 's as nodes of their own (5); broken spaces (25 texts).

---

## Not settled

- The report's norms are Transparency, Accuracy, Stewardship and Privacy. Accuracy and
  Privacy are not on the Calvin sheet, and its Stewardship means time, money and
  resources, not context. The talk uses the sheet's names (Transparency, Trust,
  Stewardship); the report should be brought in line.
- The sheet cites Schuurman and VanderLeest (*Creation Regained*, 2026) and
  *Shaping a Digital World*, ch. 4: use that for the citation instead of the
  unconfirmed "Schuurman (2013)".
