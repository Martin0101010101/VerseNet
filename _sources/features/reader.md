# Reader and focus graph

**Online at** <https://versenet-657723931017.us-central1.run.app>, and at <http://127.0.0.1:8000> when the API runs locally. This is the home page.

Read the Bible on the left; on the right, see the few connections that matter most for whatever you select. This is the direction my professor and I agreed on: a search that leads to a visualization of the related nodes, but **filtered**, because a node can have hundreds of connections and showing all of them is useless. About seven to nine is enough.

## The idea

The Bible is usually read in order, front to back. The graph offers another way through it: from a verse to the verses it echoes, to the people in it, to where they were born, to what else happened there.

| | Printed Bible or reading app | VerseNet reader |
|---|---|---|
| Names in the text | Plain text, or underlined for emphasis | Each is a node: select it to see that person or place |
| Cross-references | A list in the margin, all equal | Ranked by readers' votes; only the strongest are shown |
| Moving on | Turn the page | Select any node and it becomes the new centre |

## How to use it

| Do this | To get this |
|---|---|
| Choose a book and chapter, or use the `‹` `›` buttons or the left and right arrow keys | Read a chapter |
| Type a reference in the search box and press Enter: `John 3:16`, `Jn 3`, `1 Sam 17:49`, `Psalm 23`, `约翰福音 3:16`, `约 3:16`, `诗篇 23` | Go straight to that verse or chapter |
| With a verse selected, press the up or down arrow | Move the selection to the neighbouring verse |
| Select a verse | Its focus graph: cross-references, and the people, places and events in it |
| Select an underlined name | The focus graph of that person or place, and every mention of them in the chapter is highlighted |
| Select a node in the graph | That node becomes the centre. A verse node also opens its chapter on the left |
| Select the count under a title (**Named in 896 verses**) | Every one of those verses on the left, in Bible order, 150 at a time. Select one to see its graph; **Read in context** opens its chapter; **Back to reading** returns to the chapter you were in |
| Read the line under a chapter's title (*Traditionally attributed to David*), or under a person's name (*By tradition the writer of Romans, 1 Corinthians…*) | Who the data credits with the chapter; select the name to open that person, or a book to open it where their part begins. These are traditional attributions, and the lines say so (see Limits) |
| Look for the small `◆` beside a verse number | Up to three verses per chapter with the most strong cross-references: good places to start |
| Select a step in the trail above the title (`John 3:16 › Jesus › Bethlehem`) | Go back to that step |
| Double-click any word | Its entry in the Bible dictionary, and a link to every verse that uses the word. About one word in five has an entry |
| Type a name in the search box and press Enter (`Mary`) | Everyone and everything with that name on the left, the best match's graph on the right. People who share a name are told apart: `also called Magdalene · first named in Matthew 27:56 · 14 verses` |
| Type a line of scripture (`the Lord is my shepherd`) | The verses first; names that only share a word with it are small, above them |
| **Show 50 more** under the verses of a search | The next verses of the same search |
| **Did you mean Shepherd?** | Shown when a single word was found only by a close spelling |
| **Show more** | Up to 15 connections instead of 9 |
| **How it works** in the header | The rules below, in plain language |
| **Feedback** in the header (on a phone, at the end of **How it works**) | A form for a problem or an idea: your email, a message and up to three pictures, attached or pasted. It is emailed to the maintainer, with the page you were on; a reply goes to your address |
| Open the page for the first time | Three hints from a small guide, each shown once and when it is of use: on opening, after the first verse you select, after the first person you open. Select the guide to change its skin tone. **How it works** has a link to show them again |

On a phone or a narrow window the text fills the screen and the connections slide up from the bottom.

## Reading the graph

- **Colour** shows the kind of node: blue for a verse, orange-red for a person, green for a place, ochre for an event.
- **A thicker line** is a stronger connection within its group.
- **A dashed line** is a weaker link, shown only when a verse has few strong ones.
- **A curved line between two outer nodes** means those two are also connected to each other: two verses that cite one another, a person named in a verse, a person who took part in an event. Point at a node to pick out its own lines. This is what a list cannot show.
- **The list under the graph** repeats the nodes and says why each was chosen, for example "956 votes, cited both ways".
- **Marked words** under a cross-reference are the words it shares with the selected verse ("Same words: parted, garments, cast, lots"); point at it to see them marked in the selected verse too. Once the list is scrolled down, a copy of the selected verse stays at the top of the panel, so the two can still be read together. "No words in common: the link is in the meaning" is said when there are none (Psalm 22:16 for Matthew 27:35, "they pierced my hands and my feet"). The API chooses the words (`focus.shared_words`): matched by a rough root, small words and the 17 words used in more than 1,000 verses left out. Measured on all 343,510 cross-references: 60% share at least one such word, against 5.6% of random pairs of verses, so a marked word is rarely chance. A different word for the same thing is not found (Luke's "raiment" for Matthew's "garments"; "want" and "need" in Psalm 23:1 and Philippians 4:19).
- **"Showing 9 of 83 connections"** means 83 exist and these 9 ranked highest.

## The filter: how the connections are chosen

Each kind of node has its own rules, because each connects to different things. The Cypher queries only fetch candidates; the choosing is done in Python (`src/cross_reference/api/focus.py`), in small functions that are tested without a database.

### A verse

Cross-references come from [OpenBible.info](https://www.openbible.info/labs/cross-references/), where readers vote on whether two verses belong together.

| Rule | Value | Why |
|---|---|---|
| Rank by votes | | The only human quality signal in the data |
| Bonus when each verse cites the other | × 1.5 | A two-way link is less likely to be a loose association |
| At most this many from one book | 2 | Otherwise John 3:16 shows four verses from John |
| Skip references this close to the verse | 3 verses | The reader is already looking at them |
| A strong reference has at least | 5 votes | Half of all cross-references have 3 votes or fewer |
| Top up a sparse verse to | 3 references | See "Checked on every verse" below |
| A weaker reference has at least | 3 votes | Nothing below this is ever shown |

People, places and events in the verse are listed **rarest first**: a person named in 20 verses says more about this verse than one named in 8,000.

**People in the scene who are not named.** A verse often leaves a name out: 1 Samuel 17:49 says "the Philistine", never "Goliath", and John 3:16 is spoken to Nicodemus without naming him. So the people who took part in the verse's event are added after the named ones, drawn with a dashed line and labelled "Not named in this verse, took part in David Kills Goliath".

| Rule | Value | Why |
|---|---|---|
| Which event | The smallest one the verse belongs to | 1 Samuel 17:49 is in "David Kills Goliath" (58 verses) and in "Reign of Saul" (593). The small one says who is in the scene |
| That event has at most | 200 verses | A long event is a period, not a scene: it would add Saul to every verse of his reign |
| The person is named in the event's verses at least | once | The data lists Jesus as a participant in "Creation of all things" with no verse naming him there |
| Never added | God | Named in 8,587 verses |

### A person

| Group | Chosen by |
|---|---|
| Events | The events they took part in, longest first |
| Key verses | The most-cited verse, naming the person, from each of those events; then the same events' next-best verses. Elijah has one long event, and with one verse per event his view was almost empty |
| Family | Parents first, then the spouse or children named most often. Labelled Father, Mother, Son, Daughter, Husband or Wife |
| Named together | The people named in the same verses, ranked by the score for people at a place (below). At least two shared verses; for someone named in a single verse, the others in that verse. David: Saul, Jonathan. Esther: Mordecai, Haman. Paul: Barnabas, Silas |
| Places | Where they were born and where they died |
| Joined by cross-references | People whose verses are cross-referenced (5 votes or more) with this person's verses at least twice, not counting verses that name both. Ranked like the people at a place: the count, weighed by the share of that person's own verses. One place by right, at most three; drawn with a dashed line. Elijah: Jesus, Israel, John the Baptist, then Enoch and Elisha. Daniel: Pharaoh, Jesus, Nebuchadnezzar. Esther, who has no event in the data: Hammedatha, Haman, Ahasuerus |

### A place

| Group | Chosen by |
|---|---|
| Born here, died here | People linked to the place, most-named first |
| People | Those who belong to the place: named in the same verses at least twice, ranked by the score below |
| Key verses | The most-cited verses that name it |
| Named in the same verses | Other places named in the same verses, same score. Only where the graph has room: a town named once in a list of towns (Accad, with Babel, Erech and Calneh) is shown with the towns beside it; Jerusalem's graph is full without them |

**The score for people at a place.** `together × (together ÷ (total + 5))^(1/3)`, where *together* is the number of verses naming both and *total* is every verse naming the person.

| Ranking by | Jericho | Jerusalem | Problem |
|---|---|---|---|
| Count only (first version) | Moab, Joshua, **Israel, Moses**, Rahab | David, Solomon, Jesus, Nebuchadnezzar, Hezekiah | The most-named people win everywhere. Moses never entered Jericho |
| Share only | Rahab, Moab, Nun | **Hamutal, Shammua, Shobab** | Someone named 3 times, all 3 with the city, scores 100% |
| Count × cube root of share | Moab, Joshua, **Rahab**, Moses, Israel | David, Solomon, Nebuchadnezzar, Hezekiah, Jesus | The one used |

The count stays in charge; the share only breaks the hold of names that appear everywhere. The `+ 5` stops a person with two mentions from counting as 100%. Each node shows both numbers: "Named together in 3 verses, 43% of all their mentions".

### An event

| Group | Chosen by |
|---|---|
| People | Participants, by how often each is named in the event's verses |
| Before and after | The event just before and the one just after (rules below) |
| Key verses | The most-cited verses that describe it |
| Places | The places named in its verses, by how many of its verses name them |
| Events | The larger event it belongs to, and the smaller ones inside it |

**Before and after** lets you walk along the story, one event to the next.

| Rule | Why |
|---|---|
| A scene is followed by a scene, a period by a period | 124 of the 395 events last years (reigns, lifetimes). Otherwise "David Kills Goliath" (1 day) sits between "Reign of Saul" and "Reign of David" |
| A period's neighbours are the periods under the same parent | Reign of David is followed by Reign of Solomon, not by someone's lifetime |
| Inside one year, use only events told in the same book, in that book's order | The data's sort key is right between years but orders by book inside a year: it put Herod's massacre (Matthew) before the birth of Jesus (Luke) |

### Links among the chosen nodes

A centre with nine spokes is only a list drawn in a circle. So after the nodes are chosen, one more query asks for every relationship among them, and those are drawn too. For John 3:16 that adds nine: Romans 5:8 and 1 John 4:9 cite each other (92 votes), Jesus is named in four of the five verses, and Jesus and Nicodemus both took part in "Jesus and Nicodemus". At a glance, 1 John 4:9 is the hub of that group of verses.

To keep it readable there is one line per pair, cross-references under 3 votes are left out, and nothing is linked to God, who is named in 8,587 verses and would be joined to nearly everything.

### Connect to…: the path between two nodes

The focus graph answers "what is around this node". **Connect to…**, under every title, answers what a list cannot: how do I get from Ruth to David?

> Ruth — *Mother of* → Obed — *Father of* → Jesse — *Father of* → David

It gives up to three answers, because they mean different things:

| Answer | What it is | Example |
|---|---|---|
| Line of descent | The chain of parents and children, when one person descends from the other. Shown at any length | Abraham to David: 13 generations |
| Shortest connection | The fewest steps through family links and shared events | Goliath to Solomon: Goliath, *David Kills Goliath*, David, Solomon |
| Named together | The most-cited verses that name both | Abraham and David: Matthew 1:1, Jeremiah 33:26, Matthew 1:17 |
| Joined by cross-references | A verse naming one that is cross-referenced (5 votes or more) with a verse naming the other; strongest first, each verse shown once, and not verses that already name both | Elijah and John the Baptist: Malachi 4:5 with Matthew 11:13; 2 Kings 1:8 with Mark 1:6. Joseph and Daniel: Genesis 39:21 with Daniel 1:9 |

Either end can be a person, a place, an event or a verse. A verse is joined to the people, places and events in it.

**Where it is offered, and what it offers (2026-12-02).** A verse that names nobody but God has nothing to be joined through: from John 1:12, Psalm 23:1, Romans 8:28 and Matthew 27:35, none of ten well-known people could be reached. That is 10,332 of the 31,102 verses (33%). Such a verse is joined instead through the verses it is cross-referenced with (5 votes or more): John 1:12 with 16 verses that name Jesus, Galatians 3:26 first. That gives 7,201 of them an answer; on the 3,131 with none the button is not shown. The person so reached is not followed on into a chain, which would join every verse to everyone. Where it is shown it says what it is for, and when opened it lists under "Try" up to four well-known people that a chain really reaches from there, nearest first (`/api/path-suggestions`): on Ruth, David (3 generations), Jesus Christ and Mary.

The rules that keep the answers meaningful, each from a real case:

| Rule | Why |
|---|---|
| Never through God | He is named in 8,587 verses and recorded as Adam's parent; a path through him joins anything to anything. He can be an end of a path |
| A place is not a bridge in a long chain | Abraham to David came out as "...Israel *died in* Egypt, *birthplace of* Aaron...". 26 kings died in Jerusalem. Two people born in the same town (two steps) are still shown |
| No chain longer than 6 steps | Jesus to Samuel is 29 steps through genealogies and marriages: true, and it says nothing. The page says how far apart the two are instead of showing it |
| A second route beside a line of descent only if it saves 2 steps | Otherwise it is the same line with one detour |
| Verses are ends, never steps | There are 35,000 links from verses to names; through some verse almost everything is two steps from everything else |

**How it works.** The whole story graph (parents, spouses, who took part in which event, birth and death places, which event is part of which) is 4,866 relationships. It is read from the database once and kept in memory for ten minutes, and the search is a plain breadth-first search in Python (`src/cross_reference/api/paths.py`), tested without a database. A request takes about 45 ms.

**With cross-references (2026-11-17, round 5).** Family links and events cover some people and not others: Elijah, Elisha, Isaiah, Jeremiah, Daniel, Esther, Job, Jonah, Rahab and Pilate have none that lead to another well-known person (a prophet's one event has no other participant), so no chain can reach them. Measured on every pair among 44 well-known people (946 pairs): a chain or a shared verse for 266 pairs (28%) before; with the cross-references between their verses, 433 (46%). The other 513 still show "No connection is recorded".

**Checked on 3,160 pairs** (every pair among the 80 most-named people): no errors.

| Result | Pairs |
|---|---|
| A path is shown | 691 (22%), 358 of them a line of descent |
| No chain, but verses name both | 111 (4%) |
| The nearest chain is longer than 6 steps: said, not shown | 1,080 (34%) |
| Nothing recorded | 1,278 (40%) |

So for most pairs of well-known people the honest answer is "no close connection recorded". That is the data: family and events are recorded for some people far more fully than for others (Esther to David and Rahab to Jesus both give nothing, though Matthew 1:5 names Rahab in Jesus's line).

### Sharing out the nine places

Each group has a base quota, in priority order; places a group cannot fill are handed to the others. A verse starts from 4 cross-references, 2 events, 2 people and 1 place. A person starts from 2 events, 2 key verses, 2 relatives, 2 people named together and 1 place; people joined only by cross-references, and for a place the places named beside it, have no place by right and fill what is free. So Psalm 23:1, which names only God, shows six cross-references instead of leaving the graph half empty, and a node that could appear in two groups is shown once.

## Checked on real data

| Centre | Candidates | Shown | Chosen |
|---|---|---|---|
| John 3:16 | 84 | 9 | Rom 5:8, 1 John 4:9, Rom 8:32, 1 John 4:19, John 11:25; Jesus and Nicodemus; Jesus, God, and Nicodemus (not named in the verse) |
| 1 Samuel 17:49 | | 7 | Judg 15:15, 1 Cor 1:27, Ps 18:29; David Kills Goliath, Reign of Saul; David, and Goliath (not named in the verse) |
| Genesis 3:6 | | 9 | Six cross-references; The Fall; Adam and Eve (the verse says "the woman" and "her husband") |
| Psalm 23:1 | 38 | 7 | Phil 4:19, John 10:11 (the good shepherd), Isa 40:11, Rev 7:17, John 10:27, 1 Pet 2:25; God |
| Leviticus 11:5 | 9 | 2 | Prov 30:26, and one weaker link, Ps 104:18 |
| David | 932 | 9 | Reign of David, David Kills Goliath, Death of David; 2 Sam 7:18, 1 Sam 17:45, 1 Kgs 2:10; Jesse, Solomon; Jerusalem |
| Bethlehem | | 9 | Jesus, Elimelech, Mahlon; David, Asahel, Dodo; Matt 2:6, Matt 2:1, Ruth 2:4 |
| Jericho | | 9 | Moab, Joshua, Rahab, Moses, Israel; Josh 6:26, Josh 5:13, Josh 3:16, 1 Kgs 16:34 |
| David Kills Goliath | | 9 | David, Goliath; before: Samson destroys the temple of Dagon (1101 BC), after: Death of Saul (1054 BC); 1 Sam 17:45, 17:46, 17:37; Gath; United Kingdom |
| Birth of Jesus | | 9 | Jesus; before: Birth of John the Baptist, after: Jesus circumcised; Luke 2:14, 2:11, 2:10, 2:7; Bethlehem, Nazareth |

### Checked on every verse

Twenty examples are not the Bible. I measured the verse rules on all 31,102 verses.

| Nodes shown for a verse | Hard floor of 5 votes | With the top-up rule |
|---|---|---|
| None | 1,549 verses (5%) | 639 (2%) |
| 1 or 2 | 6,720 (22%) | 2,649 (8.5%) |
| 3 to 6 | 46% | 59% |
| 7 or more | 27% | 31% |

With a hard floor, more than a quarter of the Bible gave an almost empty graph. I read a sample of the 3-4 vote references to see whether they were worth showing. Many are good (Joshua 6:20, the walls of Jericho → Judges 7:22, Gideon's trumpets; Mark 6:41, feeding the five thousand → Matthew 15:36, feeding the four thousand). Some are loose (2 Kings 5:14 → Proverbs 25:11). So they are used only to bring a sparse verse up to three references, and the page marks them as weaker. A verse with enough strong references gets none, and well-known verses are unchanged.

## What did not work at first

| First attempt | What went wrong | Fix |
|---|---|---|
| A person's key verses = the most-cited verses that mention them | David got 1 Samuel 23:16, a verse about Jonathan, and prophecies about "the house of David". Famous people are named in passing in many popular verses | Take the best verse of each event the person took part in |
| Remove duplicates before sharing out the places | David both died in Jerusalem and is the person most often named with it, and vanished from both groups | Drop a duplicate only when it is about to be shown |
| Family first, labelled "Child" | God was shown with Adam and Eve as children, and "Child" did not say whose | Family after events and verses, 2 places, real relation words, and none for God |
| A hard floor of 5 votes | 27% of verses showed two nodes or fewer | The top-up rule above |
| Draw only the centre's own connections | The picture was a star: nothing showed which neighbours belong together | Also draw the links among the chosen nodes |
| A verse's people = the names linked in its text | 1 Samuel 17:49 is David killing Goliath, and Goliath was missing | Add the participants of the verse's smallest event |
| People at a place by how many verses name both | Moses and Israel ranked above Rahab at Jericho | Weigh the count by the share of the person's own mentions |
| One key verse per event for a person | Elijah (92 verses, one long event) showed one event and one verse | After the best verse of each event, take those events' next-best verses |
| The event before and after = neighbours by the data's sort key | A one-day scene sat between two forty-year reigns, and Herod's massacre came before the birth of Jesus | Scenes with scenes, periods with periods; inside a year, the order of the book that tells it |

## Limits

- The base import linked only the first 1,000 places to their verses, so 273 places from "Ri" to "Z" (Zion, Samaria, Sodom, Sinai, Rome...) opened empty. `tools/fix_missing_mentions.py` restored the 1,280 missing relationships from the links in the verse text, on the local database and on AuraDB (2026-11-17). A database imported afresh needs the script run again.
- A little-cited verse has little to show. The filter shows fewer nodes rather than poor ones.
- Unnamed people are found only through an event. A verse with no event (Genesis 22:10, Ruth 1:16) still shows only the names in its text, and 17,252 of the 31,102 verses have no event at all (17,714 before the 21 events added on 2026-11-30).
- The place score is a compromise, not a proof. It was tested against the people the graph records as born or buried at a place: ranking by share alone is clearly worse, but the combined score and the plain count cannot be told apart on that test (7 places, 38 people; see the dev log). It decides the result for only about 38 of 1,274 places. At Bethlehem it now shows Dodo (named twice, both times with the town) where Rachel or Naomi would mean more to a reader. Each node shows its count and its share so the choice can be judged.
- "Moab" and "Israel" at Jericho are the patriarchs' person nodes: the source data links "the plains of Moab" to the man. The ranking cannot fix a wrong link.
- Events are uneven in the source data: Paul has 53, David has 3.
- Two events of the same year told in different books are never shown as before and after: the data cannot say which came first. An event's places come from its verses, so David Kills Goliath shows Gath, not the Valley of Elah, which is not linked in the text.
- The before/after rule was run on all 395 events: 270 of the 271 scenes have an event before and 270 have one after, and none is out of order by year. But some steps are not symmetric (A's next is B, yet B's previous is not A). This is where two books tell the same year in parallel and then join: the event they both lead to has two events before it and shows one. It is left that way on purpose, because putting all events in one line would state an order between Matthew's and Luke's events that the data does not have. Also, 78 of the 124 periods have no neighbouring period because the data gives them no parent.
- The events are the Theographic Bible Metadata's version of 2025-04-26 (416 events). The database was built from its version of 2023-12-15 (395); the 21 added on 2026-11-30 (`tools/fix_missing_events.py`) are the ones a later version added without changing any existing event. The gospel events still stop at the Light of the World discourse (John 8) and resume in Acts 1, so the last supper, the crucifixion and the resurrection have no event: they exist only in the source's versions from November 2026, which also change 220 details of the events already here (dates, titles, links). Matthew 27:35, "And they crucified him", therefore shows no Jesus. Esther, Ezra and Nehemiah have no events for the same reason. Titles are the source's own, misspellings included ("The Transfiguation").
- Dictionary entries are matched to people and places by name; they are not yet connected in the graph. An entry is attached only to the best-known bearer of a name, so a minor Zechariah is not given the prophet's entry.
- **Writers are traditional attributions.** The data credits a writer for 1,132 of the 1,189 chapters (the other 57 are psalms with no heading). Some the books state themselves (the opening of Paul's letters and of most prophets), many are tradition: Moses for Genesis to Deuteronomy and for Job, Jeremiah for 1–2 Kings, Samuel for Judges and Ruth, Ezra for 1–2 Chronicles, Mordecai for Esther, Paul for Hebrews. The text data has no psalm headings, so which is which cannot be told automatically; the page calls them all "traditionally attributed" rather than decide. The writer is not a node of a verse's graph: measured on every verse (2026-11-30), it would be a new node on 27,899 of 31,089 graphs (90%), the same node for a whole book, which says nothing about the verse in particular.
- The dictionary is a Bible dictionary. It has *coney* and *ephod*, not everyday old-English words such as *verily*.

## Endpoints

| Method | Path | Returns |
|---|---|---|
| GET | `/api/chapter/{book}/{chapter}` | One chapter in one query: every verse with its text, its linked text, how many strong cross-references it has (`strong`) and whether it is one of the chapter's key verses (`key`) |
| GET | `/api/verses/{person\|place\|event}/{id}?offset=0&limit=150` | Every verse that names a person or place, or describes an event, in Bible order: `total`, and one page of `verses` (`id`, `text`) |
| GET | `/api/focus/{verse\|person\|place\|event}/{id}?k=9` | The centre, the chosen nodes with the reason for each, the edges from the centre, the links among the chosen nodes, and how many candidates there were |
| GET | `/api/path?a=person:Ruth&b=person:David` | How two nodes are connected: `paths` (line of descent, shortest connection; each with its nodes and the words for every step), `together` (verses naming both), `cited` (`total`, and up to 3 `pairs` of verses, one naming each end, joined by a cross-reference), and `tooFar` when the nearest chain is too long to show. Each end is `type:id`, with a slug or a name for a person or place |
| GET | `/api/focus-rules` | The numbers the rules use. The "How it works" panel reads them from here, so its text cannot drift from the code |
| GET | `/api/define/{word}` | Dictionary entries for a word; plural and possessive forms are tried too |

`id` is an OSIS reference for a verse (`John.3.16`), a slug or a name for a person or place (`david_994`, `David`), and the title for an event.

```json
{
  "center": { "type": "verse", "id": "John.3.16", "text": "For God so loved the world..." },
  "nodes": [
    { "type": "verse", "id": "Rom.5.8", "group": "cross_ref", "votes": 956,
      "reason": "956 votes, cited both ways", "weak": false, "text": "But God commendeth..." },
    { "type": "event", "id": "Jesus and Nicodemus", "group": "event",
      "reason": "Described in 21 verses" }
  ],
  "edges": [ { "source": "verse:John.3.16", "target": "verse:Rom.5.8", "type": "CROSS_REF", "weight": 1434.0 } ],
  "links": [ { "source": "verse:1John.4.9", "target": "verse:Rom.5.8", "type": "CROSS_REF",
               "votes": 92, "label": "cross-reference, 92 votes" } ],
  "meta": { "k": 9, "shown": 9, "totalCandidates": 83 }
}
```

## Tuning the rules

Every number above is a constant at the top of `focus.py` (`MIN_VOTES`, `WEAK_VOTES`, `MIN_CROSS_REFS`, `MAX_PER_BOOK`, `QUOTAS`...). Change one, run the tests, and the "How it works" panel shows the new value by itself.
