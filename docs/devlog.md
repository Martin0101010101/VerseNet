# Dev log

What changed, why, and what's next. Newest first.

Each entry has two voices. The first part is the formal record: what was built and the numbers. Some entries then have a **Personal log · 个人笔记**, written the way I actually think (Chinese with English mixed in): what was hard, what I got wrong first, and how the project got from one idea to the next.

:::{note}
Entries before October 2026 were reconstructed from project notes and file history, so their dates are approximate.
:::

---

## 2026-11-16 · Focus graph, reader, dictionary

**What I did**
- Direction from the meeting with my professor: a search that leads to a visualization of the related nodes, but filtered, because a node can have hundreds of connections and showing them all is useless. About 7-9 is enough
- Wrote the filter as `GET /api/focus/{verse|person|place|event}/{id}`. The rules are in `src/cross_reference/api/focus.py`; each node type has its own:
  - **Verse**: cross-references by votes (x1.5 if cited both ways, at most 2 per book, none within 3 verses, 5 votes or more; a verse with too few is topped up with 3-4 vote ones, see "Checking the filter" below), plus the people, places and events in the verse, rarest first
  - **Person**: events, then key verses, then family (parents first), birth and death place
  - **Place**: people born or buried there, people most often named with it, most-cited verses
  - **Event**: participants, most-cited verses, parent and child events
- Built a reader at `/` (left: the chapter, right: the focus graph). Select a verse or an underlined name to centre the graph on it; select a node to walk on. The old search page moved to `/search`
- Added `GET /api/chapter/{book}/{chapter}`: one query per chapter instead of one per verse
- Dictionary: people and places show an introduction, and double-clicking a word in the text looks it up (`GET /api/define/{word}`, plural and possessive forms included)
- Tests: 27 -> 55
- **Put it online**: synced the repaired database to AuraDB (43,896 nodes, 298,045 relationships, every count verified) and deployed the API and pages to Google Cloud Run: <https://versenet-657723931017.us-central1.run.app>. All data now comes from the online API ([details](guide/deployment.md))

**Checked against real data**

| Centre | Candidates | Shown | Result |
|---|---|---|---|
| John 3:16 | 83 | 9 | Rom 5:8, 1 John 4:9, Rom 8:32... The neighbouring verse John 3:15 and a 3rd and 4th verse from John were dropped |
| Ps 23:1 | 38 | 7 | Phil 4:19, John 10:11 (the good shepherd), Isa 40:11 |
| Lev 11:5 | 9 | 2 | Prov 30:26 (5 votes) and one weaker link, Ps 104:18 (3 votes). The 2-vote references are never shown |
| David | 932 | 9 | 3 events, 2 Sam 7:18, 1 Sam 17:45, Jesse, Solomon, Jerusalem |

**What did not work at first**
- Key verses of a person by total cross-reference votes: David got 1 Sam 23:16 (a verse about Jonathan) and prophecies about the "house of David". Famous people are named in passing in many popular verses. Fix: take the best verse of each event the person took part in
- A person listed in two groups could vanish: David both died in Jerusalem and is the person most named with it, and was dropped from both. Found in live testing; regression test added
- Family first, with the label "Child": God was shown with Adam and Eve as children. Family now comes after events and verses, takes 2 slots, says Father / Son / Wife, and is not shown for God

**Data problems found**
- Death places were wrong for everyone: the base import stored the real death place in an empty `Year` node and copied the birth place into `DIED_IN -> Place` (Moses "died in Egypt"). `tools/fix_death_places.py` restores 45 real death places, removes 73 wrong edges and 16 empty Year nodes (Year: 266 -> 250). Applied locally, then synced to AuraDB
- 25 Person descriptions contain a broken space character ("1?Samuel"). The reader hides it, and `tools/fix_broken_spaces.py` fixed it at the source (105 characters in 25 descriptions)
- `PARTNER_OF` is stored in both directions, so spouses come back twice (deduplicated in code)
- KJV spellings: the database has Melchisedec, and Peter is stored as Simon
- Events are uneven: Paul has 53, David 3
- A verse's people come from the text links, so 1 Sam 17:49 ("the Philistine") is not linked to Goliath

**Deployment problems and what fixed them**
- Aura was paused after two idle weeks: resumed it in the console
- "Unable to retrieve routing information" on every network. I first blamed the campus network; a phone hotspot failed the same way. `tools/check_aura.py` showed the real cause: Windows lacked the root certificate that signs Aura (SSL.com TLS RSA Root CA 2022). The tools and the API now use the `certifi` list
- First Cloud Run deploy failed with `PERMISSION_DENIED`: the project's default service account needed the `roles/run.builder` role

**Bug found after going live: every book listed twice**
- **What I saw**: in the reader's book list, Genesis, Exodus and every other book appeared twice
- **Cause**: an old bug in `/api/books`, not something the deployment introduced. In the graph a Testament reaches each Book by two paths: directly (`Testament -> Book`) and through its Division (`Testament -> Division -> Book`, for example the Law or the Gospels). The query follows both (`CONTAINS*1..2`), so each book came back twice: 132 rows instead of 66
- **A hidden second effect**: at the last chapter of a book, "next chapter" went back to chapter 1 of the same book instead of on to the next book, because the next entry in the list was the same book again
- **Fix, in two places so one covers for the other**: the query now uses `RETURN DISTINCT` (checked on the database: 132 rows become 66), and the reader page also drops duplicates itself, so the list stays right even if the API ever returns repeats
- **Lesson**: when two node types are connected by more than one path, a variable-length match returns one row per path. Count the rows a query returns against the number expected (66 books) before trusting it

**Checking the filter on every verse, not just examples**
- **Question**: the 5-vote floor was a first guess, tested on about 20 verses. What does it do across the whole Bible?
- **Measured on all 31,102 verses**: half of all cross-references have 3 votes or fewer, so with a hard 5-vote floor 1,549 verses (5%) showed nothing at all and 6,720 (22%) showed only 1-2 nodes. More than a quarter of the Bible gave an almost empty graph
- **Were the 3-4 vote references worth showing?** I read a sample. Many are good (Josh 6:20, the walls of Jericho -> Judg 7:22, Gideon's trumpets; Mark 6:41, feeding the 5,000 -> Matt 15:36, feeding the 4,000). Some are loose (2 Kgs 5:14 -> Prov 25:11). So: useful, but not as reliable as the strong ones
- **New rule**: strong references (5+ votes) are always chosen first. Only when a verse has fewer than 3 of them is it topped up to 3 with 3-4 vote references. These are labelled "weaker link" and drawn with a dashed line, so the reader can tell. Nothing under 3 votes is ever shown, and a verse with enough strong references gets no weaker ones
- **Result**: verses showing nothing fall from 5% to 2%, verses showing 1-2 nodes from 22% to 8.5%. 11,895 verses gain something. Well-known verses are unchanged (John 3:16 shows the same nine nodes)
- Because the online database keeps references with 3+ votes, local and online still give identical results

**Trail**
- The focus panel now shows the path walked, for example `Leviticus 11:5 > John 3:16 > Jesus and Nicodemus`. Selecting an earlier step goes back to it and shortens the path
- Tests: 55 -> 58

**Search results inside the reader**
- This is the flow my professor asked for: search, then see the related nodes. Pressing Enter in the search box now fills the left side with every result (people, places, events, dictionary, books, verses) and opens the best match in the focus graph on the right
- Selecting another result re-centres the graph while the results stay in view, so several can be compared quickly. "Read in context" on a verse opens its chapter with the verse highlighted; "Back to reading" returns to the text
- The verse group says how many it shows out of how many matched ("the 20 most relevant of 895"), and says so when no verse had all the words
- The quick suggestions under the search box still work for jumping straight to one result

**One look for the whole site**
- The arc diagram was dark and the reader light, so they looked like two projects. The arc diagram now uses the reader's paper palette, has the same header, and each verse in a connection has an "Open in the reader" link
- The reader's search now does everything the old search page did except the question-answering panel, so the link to the old page is gone from the header. The page itself is still at `/search`

**Reader details**
- Poetry (Job, Psalms, Proverbs, Song of Solomon, Lamentations) is set one verse per line
- The text and the panel dim while something is loading, but only if it takes longer than a moment
- A legend under the graph names the colours, and shows the dashed line when a weaker link is present
- Keyboard: left and right arrows turn the chapter, `/` jumps to the search box, Escape closes what is open
- Phones and narrow windows: the text fills the screen and the connections slide up from the bottom, with shorter labels in larger type

**"How it works" panel**
- A link in the header opens a plain-language explanation of how each kind of node chooses its connections. This is the answer to "why these nine?"
- The numbers in the text (5 votes, 2 per book, topped up to 3...) are not typed into the page. They come from a new endpoint, `GET /api/focus-rules`, which reports the constants in `focus.py`. If a rule is tuned, the explanation changes with it and cannot go out of date
- Tests: 58 -> 59

**From a star to a graph: links among the neighbours**
- **The weakness**: the focus graph was a centre with nine spokes. The nine outer nodes were never connected to each other, so it was really a list drawn in a circle. The first question it invites is "how is this different from a list?"
- **What changed**: after the nodes are chosen, one more query asks the database for every relationship among them, and the page draws those as curved lines. For John 3:16 that adds 11: Romans 5:8 and 1 John 4:9 cite each other (92 votes), Jesus is named in five of the six verses, and Jesus took part in "Jesus and Nicodemus"
- **Kept readable**: one line per pair; cross-references under 3 votes are left out; and no links to God, who is named in 8,587 verses and would be joined to nearly everything. Pointing at a node dims the other lines and picks out its own. The same links are listed in words under "Between these nodes"
- **Cost**: one extra query per view (John 3:16 still answers in about 50 ms locally)
- Tests: 59 -> 63

**People the verse does not name**
- **The weakness**: a verse's people came only from the names linked in its text. 1 Samuel 17:49 is David killing Goliath, but it says "the Philistine", so Goliath was missing. John 3:16 is spoken to Nicodemus and did not show him
- **Rule**: take the smallest event the verse belongs to and add its participants who are not named in the verse, after the named ones, with a dashed line and the reason "Not named in this verse, took part in David Kills Goliath"
- **Three guards, each from a real case**:
  - Only the smallest event: 1 Sam 17:49 is also in "Reign of Saul" (593 verses), which would add Saul to every verse of his reign
  - Only if that event has at most 200 verses. Measured first: of the 11,417 verses that could gain someone, 8,021 would gain them from an event of more than 100 verses, so without a limit most additions would come from periods, not scenes
  - The person must be named in at least one verse of the event (the data lists Jesus in "Creation of all things" with none), and God is never added
- **Result**: 1 Sam 17:49 shows Goliath, John 3:16 shows Nicodemus, Genesis 3:6 ("the woman... her husband") shows Adam and Eve, Acts 9:4 shows Ananias
- **Side effect, accepted**: Nicodemus takes the place of John 3:16's sixth cross-reference (1 Tim 1:15), so it now has 9 links among its nodes instead of 11
- **Limit**: 17,714 of the 31,102 verses belong to no event, so nothing can be added to them

**People at a place: count weighed by share**
- **The weakness**: people at a place were ranked by how many verses name both. The most-named people won everywhere: at Jericho, Moses and Israel (8 verses each) ranked above Rahab (3)
- **Tried and rejected**: ranking by share alone (verses together / all verses naming the person). At Jerusalem that put Hamutal, Shammua and Shobab first: each is named 3 times, always with the city
- **Rule**: `together x (together / (total + 5)) ^ (1/3)`. The count stays in charge, the cube root of the share breaks the hold of names that appear everywhere, and the `+ 5` stops a person with two mentions from counting as 100%

| Place | Before | After |
|---|---|---|
| Jericho | Moab, Joshua, Israel, Moses, Rahab | Moab, Joshua, **Rahab**, Moses, Israel |
| Jerusalem | David, Solomon, Jesus, Nebuchadnezzar, Hezekiah | David, Solomon, Nebuchadnezzar, Hezekiah, Jesus |
| Bethlehem | David, Asahel, Joab | David, Asahel, Dodo |

- Each node now says both numbers: "Named together in 3 verses, 43% of all their mentions"
- **Honest assessment**: Jericho is better, Jerusalem about the same, Bethlehem arguably not (Dodo is named twice, both times with the town; Rachel or Naomi would mean more). The exponent and the smoothing were chosen by looking at five places, which is the same mistake as the 5-vote floor before it was measured. So it was measured next (below)
- "Moab" and "Israel" at Jericho are a data problem the ranking cannot fix: the source links "the plains of Moab" to the patriarch's person node
- Tests: 63 -> 70

**Measuring the place score: the data cannot decide**
- **Question**: is count x share^(1/3) really better than the plain count, or did it only look better on five places?
- **How much it matters at all**: of 1,274 places, only 219 have anyone named with them in 2 or more verses. Only 59 have more than 3 such people and 32 more than 5. For every other place all candidates are shown anyway, so the order changes nothing. The rule decides what is shown for a few dozen places
- **A ground truth**: the graph records who was born or died at a place. Those people belong to it, so a good ranking should put them near the top. Only 7 places have such people among more than 3 candidates (Jerusalem, Egypt, Babylon, Hebron, Haran, Mamre, Mount Hor), 38 people in all
- **Measured** (share of local / non-local pairs ranked the right way round, 0.5 = chance, averaged over the 7 places; and how many of the top 5 are local):

| Ranking | Pairs in the right order | Top 5 |
|---|---|---|
| Count only | 0.59 | 0.80 |
| Share only | 0.58 | 0.49 |
| Count x share^(1/3), +5 (the one used) | 0.66 | 0.77 |
| Count x share^(1/2), +5 | 0.67 | 0.77 |
| Count x share, +5 | 0.70 | 0.77 |

- **Reading it honestly**: share alone is clearly worse, which confirms rejecting it. Between the plain count and the combined score the difference is small and goes both ways (a little better on one measure, a little worse on the other). With 7 places and 38 people that is inside the noise. The test is also lopsided: 26 of the 38 people are at Jerusalem, most of them kings of Judah
- **Decision**: keep the combined score, for a reason the numbers do not give: it removes the cases that are plainly wrong to a reader (Moses at Jericho) and every node shows its count and share. But the exponent is a judgement, not a measured optimum, and this entry should not be read as proof
- **What would settle it**: a hand-made list of who belongs to perhaps 30 well-known places. That is reading work, not code

**Events: before and after, and places**
- **The weakness**: an event was the thinnest of the four views: participants, verses and the larger event it belongs to. Nothing led from one event to the next, so the story could not be walked
- **What the data has**: all 395 events have a start year and a `sortKey`; none is linked to a place or to another event except through `PART_OF`
- **Before and after**: the event just before and the one just after, as two nodes in a new group
  - A scene is followed by a scene, a period by a period. 124 events are periods of years (reigns, lifetimes). Without this rule "David Kills Goliath" (1 day) sat between "Reign of Saul" (40 years) and "Reign of David" (40 years). Now: Samson destroys the temple of Dagon (1101 BC) before, Death of Saul (1054 BC) after
  - A period's neighbours are the periods under the same parent: Reign of David is followed by Reign of Solomon
- **A data problem found on the way**: `sortKey` orders years correctly (checked on all 270 neighbouring pairs of scenes: the year never goes backwards), but inside one year it orders by book, not by time. It put "Herod slays male children" (Matthew) before "Birth of Jesus" (Luke), both 3 BC
  - **Fix**: inside the centre's year, only events told in the centre's main book are used, in the order that book tells them. Birth of Jesus is now followed by "Jesus Circumsized" (Luke 2:21), and Herod's massacre sits between the flight to Egypt and the return, as Matthew tells it
  - **Cost of the fix**: two events of the same year told in different books are never put next to each other, because the data cannot say which came first
- **Places**: the places named in the event's verses, by how many of its verses name them (Saul's conversion: Damascus; The Fall: Eden; Birth of Jesus: Bethlehem, Nazareth). 220 of the 395 events have at least one
- **The nine places are now shared out** as 3 people, 2 before/after, 2 verses, 1 place, 1 larger or smaller event (was 4 people, 3 verses, 2 events)
- Known gaps: "Reign of Saul" has no parent in the data, so Reign of David shows no period before it; and the place linked for David Kills Goliath is Gath (Goliath's home town), because the Valley of Elah is not linked in those verses
- Tests: 70 -> 74

**Running the event rules on all 395 events: a bug the ten examples missed**
- **Why**: the rule had been looked at on ten events. So every event's focus graph was requested from the running API (395 requests, no errors) and the answers counted
- **First run: 27 scenes had no event before or after at all.** All 27 were in Acts. Cause: the data writes a start date in two forms, `-1066` for 366 events and `0033-05-15` for 29, and the code only read the first. Those 29 had no year, so they found no neighbours, and no other event could find them either. None of the ten examples was one of them
- **Fix**: read the year from either form. The page header had the same fault and would have shown "AD 0033-05-15"; the API now sends the year already formatted
- **Second run**:

| | Result |
|---|---|
| Scenes (271) with an event before / after | 270 / 270: every one except the first and the last |
| Chosen by the same-year, same-book rule | 252 of those 540 |
| Before later than the centre, or after earlier | 0 |
| Periods (124) with a neighbouring period | 46 have one; 78 have none |
| Events with at least one place | 220 of 395 |
| Events showing 7 or more nodes / 3 to 6 / 2 or fewer | 276 / 118 / 1 |

- **What is still wrong, measured**:
  - 24 of the 270 steps are not symmetric: A's next is B, but B's previous is not A. It happens where the story changes book (Matthew's order and Luke's order of the same year) or changes year. Walking forward and then back can land somewhere else
  - 78 periods have no neighbour, because most lifetimes and reigns have no parent event in the data to make them siblings
  - "Reign of Jeconiah" (3 months, so a scene) is followed by "Espousal of Mary", 592 years later: between them the data has only periods (the prophets)
- **A gap in the source data found by reading the list**: there are no events for the last supper, the crucifixion or the resurrection. The gospel events stop at the Bread of Life sermon and the next event is in Acts 1. So the passion chapters have no event, and their verses cannot gain unnamed people from one
- **Lesson**: this is the third time tonight that "it works on the examples" was wrong on the full data (the 5-vote floor, the place score, and now this). The ten examples were chosen because they are well known, and the well-known events all use the common date form

**The same check on every person and every place: 273 places had lost their verses**
- **How**: read all 1,189 chapters through the API, collected every name that is a link in the text (3,061 people, 1,223 places), and requested the focus graph of each one, as a reader clicking every name would
- **Found 1, the serious one: 265 places opened with an empty graph and "named in 0 verses"**, among them Zion, Samaria, Syria, Tyre, Sodom, Shechem, Sidon, Shiloh, Sinai and Rome
  - **Cause**: the verse text links them, but the graph has no `MENTIONS` relationship for them. Of 6,824 place links in the text, 1,237 have no relationship; 273 places are affected
  - **The cut is exact**: places are numbered alphabetically. Of the places numbered 1000 and above, 268 have no relationship and 8 have one. The base import linked the first 1,000 places and stopped, so everything from "Ri..." to "Z" was left out. This has been in the data since the first import
  - **Why nobody saw it**: every place we had tested starts with a letter before R (Jerusalem, Bethlehem, Jericho, Egypt, Babylon, Hebron)
  - **Fix**: `tools/fix_missing_mentions.py` reads the links in the text and adds the missing relationships. Like the other repair scripts it only previews by default, writes down what it adds, never deletes, and works on the local database and on AuraDB
  - **It also changes earlier results**: verses that name these places showed no place node, and the measurements above (the place score, places of events) were made without them. They should be run again after the repair
- **Found 2: well-known people with an almost empty view.** 34 people named in 6 or more verses showed 4 nodes or fewer: Elijah (92 verses) and Daniel (72) showed one event and one verse
  - **Cause**: key verses were "the best verse of each event", and these people have exactly one, long event ("Prophecies of Elijah")
  - **Fix**: after the best verse of each event, take the same events' next-best verses, and let the verse group grow to 6. Elijah and Daniel now show 7 nodes; David, who has three events, is unchanged
- **Found 3, small**: 4 links in the text point to a slug that has no node (two daughters of Lot, Timna, Vale of Succoth) and give "not found"; one "person", `zoar_3099`, is named in no verse
- **What was fine**: no node pointing at itself, no node shown twice, no server errors. 1,379 people (45%) show only 1-2 nodes, but 1,355 of them are named in just 1 or 2 verses and nothing they have is left out, so that is the data, not the rule
- **Speed**: the median person view took about 60 ms; five people with very common names (Zechariah, Azariah, Michael...) took about 1.7 s under load. The likely cause, not yet confirmed, is the check for "is this the best-known bearer of the name", which is repeated for every namesake. Not fixed yet
- Tests: 74 -> 75

**Documentation**
- New page, [Reader and focus graph](features/reader.md): the idea, how to use it, every rule with its value and reason, the results on real data and on all 31,102 verses, what did not work at first, and the limits
- The API reference lists the four new endpoints and the online address; the search page's doc notes that the reader now has search built in

**Next**
- Bring the question-answering panel into the reader, or retire it
- Keep tuning the rules as I read with it
- Decide with my professor how to connect the Dictionary nodes to the graph (today they are matched by name only)

### Personal log · 个人笔记 (2026-11-16)

今天是这个 project 到目前为止最长的一天，从下午四点做到半夜。早上它还只是一个跑在我 laptop 上的 search page，晚上已经是一个 online 的 reader，带 filter 过的 graph。整个过程是我和 Claude 一起做的：我定方向、挑毛病、在我电脑上跑命令，Claude 写代码、查数据库、在浏览器里测。下面按时间顺序记，重点记**卡住的地方**和**一开始想错的地方**，因为这些才是这个 project 真正怎么 iterate 出来的。

#### 1. 起点：老师的一句话

上次 meeting 的结论其实就一句：要一个 search，搜出来是 visualization，把相关的 node 展示出来，**但是必须 filter**。因为一个 node 的 connection 可以有几百个，全画出来没有任何用，七八九个就够了。

我自己另外加了一个想法：能不能做成像微读圣经那样可以读经的东西，但是背后是 graph database。我一开始的设想是"每一节经文 call 一次 node"。Claude 建议改成**每一章 call 一次**，点某一节的时候才去查它的 connection。理由很实际：一章平均二十多节，每节一个 request 的话，读一章要发几十个 request，放到线上会很慢。这个我接受了。

还有一个意外的好消息：数据库里每节经文除了 `verseText` 还有一个 `mdText`，里面人名已经标成了 link。所以"人名可以点"这件事数据是现成的，不用自己做 NER。

#### 2. Top-K：我最担心的是 filter 出一堆垃圾

这是整个 project 的重中之重，我当时原话是"你不能给我 filter 一堆垃圾"。

Claude 一开始讲概念我没听懂，后来是**直接拿真实数据算给我看**我才懂的。John 3:16 有 80 个候选 cross-reference，只按票数排，前 8 条里有 4 条都来自约翰福音，其中一条还就是上一节。这就是为什么光按 votes 排不够，要加规则：

- 互相引用的加分（A 引 B，B 也引 A，说明不是单方面的牵强联想）
- 同一卷书最多 2 条（不然一屏全是同一卷）
- 跳过紧挨着的上下节（读者本来就看得到）
- 票数太低的不显示，**凑不够就少显示，不硬凑**

最后一条是我最认同的。1 Samuel 17:49（大卫用石子打歌利亚）只有 16 个候选，最高才 6 票，硬凑 9 个的话后面 6 个就是垃圾。

#### 3. 我提的一个 pushback：每种 node 应该不一样

Claude 前面的例子全是 verse，我问了一句"你这个 Top-K 是只针对 verse 的吗"，又说"每一种不同的 node 它应该不一样啊"。

这个问题问对了。数据库里有 11 种 node，真正需要自己的 focus graph 的是 4 种：Verse、Person、Place、Event。它们连的东西完全不同，规则也必须不同。比如 David 被 896 节经文提到，他的 graph 里该放哪几节？这和 verse 的 cross-reference 是完全不同的问题。

#### 4. 第一个真的做错的地方：人物的 key verses

人物的"关键经文"，第一版的做法是：在提到他的所有经文里，选被引用总票数最高的。听起来很合理。

结果 David 选出来的是 1 Samuel 23:16（讲约拿单去见大卫，主角其实是约拿单）和几节"大卫家"的预言。Moses 选出来的是 Joshua 1:5。全是**顺带提到名字**的热门经文，不是关于这个人本人的。

有意思的是冷门人物完全没问题：Melchisedec 选出来的 Psalm 110:4、Hebrews 6:20、Genesis 14:18 非常准。问题只出在名人身上，因为名人被太多热门经文顺带提到。

修法：有 event 的人，从**他参与的 event** 里每个 event 选一节最高票且提到他的经文。David 就变成了 2 Samuel 7:18 和 1 Samuel 17:45（"我来攻击你是靠着万军之耶和华的名"）。这个才对。

**Takeaway**：一个打分方法在 20 个例子上看起来对，不代表它对。要专门找名人、冷门、家谱这种极端情况去试。

#### 5. 意外发现：数据库里所有人的死亡地点都是错的

这个不是在找 bug 的时候发现的，是在验证人物规则的时候看数据觉得不对劲：Moses 生于 Egypt，死于 Egypt？Jesus 死于 Bethlehem？

查下去发现：73 个人的"死亡地点"和"出生地点"**完全一样**。是原始数据 import 的时候出的错。

更妙的是真正的死亡地点其实还在库里，只是放错了位置：有 16 个空的 `Year` node，没有年份，只有一个 id，而这 16 个 id **全部对应一个 Place**。也就是说 import 的时候把死亡地点错当成年份存了。顺着这个把 45 个人的真实死亡地点还原了回来：Moses → Mount Nebo，Jesus → Jerusalem，Aaron → Mount Hor，Saul → Mount Gilboa。

这里还有一个小插曲：Claude 想直接改数据库，被它自己的安全机制拦住了（因为是删除操作）。所以改成写一个 script 让我来跑，默认只 preview、先 backup、可以重复运行。回头看这样反而更好，因为线上库以后也能用同一个 script。

**Takeaway**：别人给的 database 不要默认它是对的。这个 bug 在库里应该很久了，一直没人发现，是因为之前没有哪个功能真的去用"死亡地点"这个字段。

#### 6. 第二个 bug：David 从 Jerusalem 的图里消失了

接口写完，45 个 test 全过。然后 Claude 去浏览器里看真实输出，发现 Jerusalem 的图里**没有 David**。

原因很绕：David 既"死于耶路撒冷"，又是和耶路撒冷一起出现最多的人，所以他同时在两个组里。去重逻辑把他留在了"死于此地"那一组，但那一组只有 1 个名额，被 Jesus 占了。结果 David 两边都没上。

**Takeaway**：test 全过不代表功能对。这个 bug 是 mock 数据测不出来的，只有拿真实数据走完整条链路才看得到。之后每次改完我们都会在浏览器里实际点一遍。

#### 7. 我截图发现的问题：God 的孩子是 Adam 和 Eve

Reader 第一版出来之后我自己用，点了 God，family 那一栏写着"Adam · Child""Eve · Child"。我当时的感觉是：这个 family 真的有必要吗？有点多余，但我不知道怎么改。

问题其实有三个叠在一起：数据上 God 确实被记成 Adam 的 parent，放在图里很怪；"Child"有歧义，看不出是谁的孩子；family 排在最前面占 3 个名额，但对多数人物来说 event 和经文更有用。

最后没有删掉 family，而是改了：God 不显示 family；标签写成 Father / Son / Wife；顺序挪到 event 和经文后面；默认只占 2 个名额。我觉得不删是对的，David → Solomon、Ruth → Boaz 这种关系正是读者想顺着走的。

#### 8. 词典：原来我有这个功能但一直没用上

我读圣经的时候经常有单词不知道什么意思，就问能不能把 definition 放到右边。库里其实有 6,519 个 Dictionary node，但它们是孤立的，和任何东西都没有连线（这个我之前就想跟老师讨论）。

查了一下发现它是一本圣经百科词典，不是古英语词典：*coney*、*ephod*、*publican* 都有，*verily*、*begotten* 没有。还有 1,143 个人名和 724 个地名在里面有条目，而人物 node 自己带简介的只有 121 个，所以词典正好补上。

做了两件事：人物和地点的图上面显示简介；读经的时候**双击任何一个词**查词典。有一个细节我觉得处理得不错：同名的人很多（26 个 Zechariah），词典条目只给最有名的那一位，不然先知的介绍会被安到另外 25 个人身上。

#### 9. 乱码字符：第一次只修了一半

David 的简介里有"2�Samuel"这种乱码。Claude 第一次说修好了，我一看 Aaron 的页面还是有，就指出来了。

第一次只在"简介"那一段的渲染里做了替换。第二次改成在**页面所有文字的统一出口**处理，然后又写了 script 把数据库里的源头也修掉（25 条简介，105 个坏字符）。

**Takeaway**：同一个问题如果可能在多个地方出现，就要在唯一的出口修，或者在源头修，不要在某一个出现的地方打补丁。

#### 10. 部署：今天最折腾的部分

我的最终目的一直是全部放到线上。这一段花的时间比写功能还多，而且几乎全是环境问题，没有一个是代码问题。

**(a) Aura 被暂停了。** 线上数据库两周没用，免费版自动 pause 了，要去 console 点 resume。

**(b) 连不上，而且 Claude 第一次诊断错了。** 报错是 `Unable to retrieve routing information`，什么信息都没有。Claude 写了个诊断 script，看到是证书验证失败，又看到我的 IP 是学校的网段，就判断是**校园网在拦截加密连接**，让我换手机热点。

我换了热点，**还是一样**。所以这个结论是错的。

第二版诊断 script 直接把证书是谁签发的打印出来，才看到真相：证书是 SSL.com 签的，完全正规，是**我电脑的 Windows 里没有这张根证书**。Windows 的根证书是按需下载的，浏览器会自动补，Python 不会。和网络一点关系都没有。修法是让 Python 用 `certifi` 自带的证书列表，后来直接写进了 project 的 script 和 API 里，不用每次手动设置。

**Takeaway**："换个网络试试"是一个很好的排除法，它一下就证伪了第一个假设。诊断的时候，能直接看证据（证书是谁签的）就不要靠推断（IP 是学校的所以是学校的问题）。

**(c) 我把密码贴到了对话里。** 问"哪个是密码"的时候直接把整个 `.env.aura` 贴了出去。以后问这种问题要先把值换成 xxxx。这个库只是公开数据的副本，风险不大，但密码之后应该换掉。

**(d) 选 Google Cloud 还是别的。** 我问过能不能全免费、不用别的系统。Render 是免费而且不用绑卡，但闲置后第一次打开要等一分钟左右；Cloud Run 要绑卡，但唤醒只要几秒。最后选了 Cloud Run。

**(e) PowerShell 的 PATH 打架。** 装完 gcloud 之后，旧窗口不认识 `gcloud`。Claude 给了一条刷新 PATH 的命令，结果把 `.venv` 挤掉了（提示符还显示 `(.venv)`，但 python 已经变成系统的了，test 报找不到 fastapi）。重新 activate 之后又把 gcloud 挤掉了。来回两次。最干净的办法其实就是把 terminal 整个关掉重开。

**(f) Cloud Run 第一次 deploy 报 `PERMISSION_DENIED`。** 新 project 的默认 service account 没有 build 权限，加一个 `roles/run.builder` 就好了。

第二次 deploy 成功，拿到了网址。打开的那一刻还是挺有成就感的。

#### 11. 上线之后马上发现的 bug：每卷书出现两次

我在线上版点开书卷下拉框，Genesis、Genesis、Exodus、Exodus……每卷都是两个。

这是 `/api/books` 里的一个老 bug，不是部署造成的。Testament 到 Book 有两条路径：直接连，和经过 Division（律法书、福音书这种分类）再连。查询两条都走了，所以每卷书返回两次，132 行而不是 66 行。

它还有一个隐藏的副作用：读到一卷书最后一章点"下一章"，会回到同一卷的第 1 章，因为列表里下一项还是同一卷书。

这个 bug 以前一直存在但没人注意，因为旧的 search page 不用书卷列表，arc diagram 里重复的书正好叠在一起看不出来。

#### 12. 把验证从"20 个例子"扩大到"整本圣经"

我说今天还没完，还有很多事要做。于是 Claude 把 5 票的门槛在**全部 31,102 节**上统计了一遍，结果很说明问题：全库一半的 cross-reference 只有 3 票或更少。硬性 5 票的话，5% 的经文什么都不显示，22% 只显示一两个 node。**超过四分之一的圣经点开几乎是空的。**

这个是之前只看 20 个例子完全看不出来的，因为我们挑的例子都是名句。

然后去看 3–4 票的引用到底好不好。不少是好的：约书亚记 6:20（耶利哥城墙倒塌）→ 士师记 7:22（基甸吹角）；马可福音 6:41（五饼二鱼）→ 马太福音 15:36（喂饱四千人）。也有牵强的。

所以规则改成"先强后补"：5 票以上的永远优先；只有强引用不足 3 条的时候，才用 3–4 票的补到 3 条，而且**用虚线画、标明 weaker link**。这样既没有塞垃圾，也不会大面积空图。空图从 5% 降到 2%，只有一两个 node 的从 22% 降到 8.5%。

**Takeaway**：这是今天我觉得最像"研究"的一步。先有一个猜的数字，然后在全量数据上量出它的后果，再去读样本判断质量，最后改规则并且把不确定性如实告诉用户（虚线）。

#### 13. 晚上补齐的几样

- **Trail**：图上面显示走过的路径，`John 3:16 › Jesus › Bethlehem`，可以点回去。没有这个走三步就迷路了。
- **Search results**：搜索按回车，左边是完整结果，右边是最匹配那条的图。这才是老师说的"search → visualization"的完整流程。
- **风格统一**：arc diagram 原来是深色的，reader 是浅色的，看起来像两个 project。改成同一套配色。
- **诗篇分行、键盘翻页、手机布局、图例。**
- **How it works**：一页说明，解释每种 node 怎么选。这里有一个我很喜欢的设计：说明里的数字（5 票、每卷 2 条……）不是写死在页面里的，而是从后端读 `focus.py` 里的常量。以后调规则，说明自动跟着变，不会出现文字和实际算法对不上。

#### 14. 回头看：今天这个 project 是怎么长出来的

- **方向是一层层被问出来的**。老师给了"要 filter"，我加了"要能读经"，然后是"每种 node 不一样""family 有必要吗""单词不认识怎么办"。几乎每一个功能都是从我用的时候觉得不对劲开始的。
- **数据比我以为的脏**。死亡地点全错、乱码字符、配偶关系存了两遍、书卷查出来两次。这些都不是我们制造的，是一直在那里，只是以前没有功能去碰它们。
- **"看起来对"和"对"差很远**。Key verses、David 消失、5 票门槛，三个都是"例子上看着对，放大一看不对"。
- **环境问题比代码问题更耗时间**，而且最容易诊断错。

#### 15. 半夜的最后一步：从"星形"变成真正的 graph

我问 Claude 现在还有什么可以提升的，它给的第一条让我有点意外，因为是在说我们自己做的东西的短板：现在的图其实只是**星形**。中心连着 9 个点，但这 9 个点彼此之间没有任何线。严格说只是把一个列表画成了放射状，老师很可能会问"这和列表有什么区别"。

这句话是对的。我一直说这个 project 是"用 graph 的方式呈现圣经"，但画出来的东西在结构上还不是 graph。

改法其实不复杂：选完 9 个 node 之后，再问数据库一次"这 9 个之间互相有什么关系"，然后画成弧线。John 3:16 一下多出来 11 条：Romans 5:8 和 1 John 4:9 互相引用（92 票），Jesus 在 6 节里的 5 节被点名，Jesus 参与了 "Jesus and Nicodemus" 这个 event。一眼就能看出 1 John 4:9 是这一组经文的枢纽，这是列表完全给不了的信息。

两个需要取舍的地方：

- **God 不连线**。God 被 8,587 节经文提到，几乎每一节都会连到他，线会多到没有意义。这和之前"God 不显示 family"是同一个道理：太普遍的东西没有信息量。
- **线多了会乱**。11 条弧线叠在一起确实有点密。解决办法是鼠标指到某个 node 上，其他的线变淡，只突出它自己的；图下面还有一个文字列表"Between these nodes"把每条线说清楚。

**Takeaway**：做完一个东西之后，最有价值的问题是"老师看到会问什么"。这个短板我自己用了一晚上都没有注意到，因为我知道它背后是 graph database，就默认画出来的也是 graph。

#### 16. 我知道还不够好的地方

- 经文里没点名的人不会出现在图里（1 Samuel 17:49 写的是"那非利士人"，所以没有 Goliath）。**→ 当晚就修了，见第 17 节。**
- 前端没有自动测试，全靠手动点。
- 手机上只在模拟的窄窗口里看过，没用真机试。
- 选得"对不对"，目前人工看过的例子还是太少。这个只有我自己去读才知道。

#### 17. 还没完：修 filter 的两个已知弱点

我跟 Claude 说我还没打算给老师 demo，还在做。它就接着修了上面第 16 节里和 filter 质量有关的两条。

**(a) 经文里没点名的人。** 1 Samuel 17:49 整节讲的是大卫打死歌利亚，但 KJV 写的是 "the Philistine"，所以图里只有 David。修法是借 event：这节经文属于 "David Kills Goliath" 这个 event，event 的参与者里有 Goliath，那就把他补进来，用虚线画，写明 "Not named in this verse"。

但直接这么做会出垃圾，这里有三个坑，都是先查数据才看到的：

- 这节经文同时还属于 "Reign of Saul"（593 节）。如果所有 event 的参与者都补，Saul 会出现在他在位期间的每一节经文里。所以**只用最小的那个 event**。
- 有些经文最小的 event 本身就很大（"Prophecies of Daniel" 357 节）。Claude 先统计了一下：能补人的 11,417 节里，有 8,021 节是从 100 节以上的大 event 补的。也就是说不设上限的话，大部分补进来的人都来自"一个时期"而不是"一个场景"。所以加了上限 200 节。
- 数据里 "Creation of all things" 的参与者有 Jesus，但这个 event 没有一节经文提到他。所以要求这个人**至少在 event 的某一节里被点名**。

结果：1 Sam 17:49 有了 Goliath；John 3:16 多了 Nicodemus（这节话本来就是对他说的）；Genesis 3:6 写的是 "the woman" 和 "her husband"，现在显示 Adam 和 Eve。

**(b) 地点页偏向名人。** 原来按"一起出现的经文数"排，Jericho 排出来 Moses 和 Israel 在 Rahab 前面，而 Moses 根本没进过耶利哥。

第一反应是改成按**比例**排（这个人被提到的经文里，有多少是和这个地点一起的）。Claude 先在真实数据上试了，结果更糟：Jerusalem 排第一的变成 Hamutal、Shammua、Shobab，都是只被提到 3 次、3 次都和耶路撒冷一起的人。纯次数偏向名人，纯比例偏向无名小卒。

最后用的是两个乘起来：`次数 × 比例的立方根`，再加一个平滑项。次数还是主导，比例只是把到处都出现的名字往下压一点。Jericho 变成 Moab、Joshua、**Rahab**、Moses、Israel。

这一条 Claude 自己说得很直接：Jericho 变好了，Jerusalem 差不多，**Bethlehem 不一定变好**（Joab 换成了 Dodo，一个只被提到两次的人）。而且那个立方根和平滑项是看了五个地点调出来的，这和之前"5 票门槛只看了 20 个例子"是同一个错误，还没有在所有地点上量过。

**Takeaway**：

- 改规则之前先查数据，三个坑里有两个是统计出来的，不是想出来的。
- 一个"听起来更合理"的指标（比例）可以比原来的更差。两个极端都试过，才知道为什么要折中。
- 一个 fix 不一定在所有例子上都变好。如实写下来，比只报好的例子有用。
- 数据本身的错规则修不了：Jericho 的 "Moab" 其实是数据把 "plains of Moab" 连到了 Moab 这个人身上。

#### 18. 量了一遍，结论是"数据判断不了"

上一节最后说地点公式还没在所有地点上量过，我说可以，量。这次的结果和 5 票门槛那次很不一样，那次是数据给了一个很清楚的答案，这次是**数据给不出答案**。

先是一个没想到的事实：这条规则影响的范围很小。1,274 个地点里，只有 219 个有"一起出现两次以上的人"，其中候选人超过 5 个的只有 32 个。其他地点候选人本来就全部显示，怎么排都一样。也就是说我们在调的东西只决定几十个地点的结果。

然后是"怎么算排得对"。没有标准答案，Claude 找了一个库里现成的：生在这里或死在这里的人肯定属于这个地方，好的排法应该把他们排在前面。但能用来测的只有 7 个地点、38 个人，其中 26 个都在耶路撒冷，大多是犹大的王。

结果：

- 纯比例明显最差（top 5 命中 0.49，其他都是 0.77–0.80）。这个结论是站得住的。
- 纯次数和现在用的公式之间，一个指标好一点（0.59 → 0.66），另一个指标差一点（0.80 → 0.77）。7 个地点的样本，这点差别就是噪音。

Claude 的说法是：这个公式**既没有被证明更好，也没有被证明更差**。它建议保留，理由不是数字，而是它去掉了读者一眼就觉得错的情况（Moses 在 Jericho），而且每个 node 都显示次数和比例。但那个立方根是判断，不是量出来的最优值。要改回纯次数只是一行。

**Takeaway**：

- "量一遍"不保证有答案。有时候量完的结论就是样本太小、判断不了，这也是一个要如实写下来的结果。
- 先问"这条规则影响多少东西"。32 个地点的事，不值得花太多时间调参数。
- 真正能解决的办法是人工列一份"这 30 个地点谁属于这里"的名单。那是读经的工作，不是写代码的工作。

#### 19. Event 图：加上"前一件、后一件"（已经过了午夜）

四种 node 里 event 的图最单薄，只有参与者、经文和上级 event。Claude 提议加两样：发生地点，和时间线上的前一件、后一件。我说就这个。

听起来只是"按时间排序取相邻的两个"，但数据里有两个坑：

**坑一：场景和时期混在一起。** 395 个 event 里有 124 个是"时期"（Reign of Saul 40 年、Lifetime of Adam 930 年），其余是一两天的"场景"。直接按时间排，"David Kills Goliath" 的前一件是 "Reign of Saul"，后一件是 "Reign of David"，这不是读者想要的"下一件事"。规则：场景接场景，时期接时期。

**坑二：数据的排序字段在同一年内是错的。** 这个是 Claude 看 "Birth of Jesus" 的前后时发现的：按 `sortKey` 排，"Herod slays male children"（希律杀婴儿）排在耶稣降生**前面**。查下去发现 `sortKey` 年份是对的（270 对相邻场景年份从不倒退），但同一年之内它是按**书卷**排的，不是按时间：马太福音的事件全排在路加福音前面。

修法挺巧的：同一年之内，只用"讲这个 event 的那卷书"里的其他 event，按那卷书自己的章节顺序排。Birth of Jesus 主要在 Luke，所以后一件是 Luke 2:21 的割礼；希律杀婴儿在 Matthew，所以它的前后是逃往埃及和从埃及回来。代价是：同一年、不同书卷的两件事永远不会被排成前后，因为数据本身不知道谁先谁后。

地点比较简单：event 和地点之间没有直接的线，就从它的经文里提到的地点取。扫罗归主 → Damascus，The Fall → Eden。

还不够好的：

- 只看了 10 个 event，没有在全部 395 个上跑过。**→ 马上就跑了，见第 20 节。**
- David Kills Goliath 的地点显示的是 Gath（歌利亚的老家），不是以拉谷，因为经文里 Valley of Elah 没有被标成 link。
- Reign of David 前面没有显示 Reign of Saul，因为数据里 Reign of Saul 没有挂在 United Kingdom 下面。

**Takeaway**："按时间排序"这种看起来最简单的事，也要先拿一个我确定知道答案的例子去验（耶稣降生前后是什么，谁都知道）。如果只看 David Kills Goliath，这个排序 bug 根本发现不了。

#### 20. 在全部 395 个 event 上跑了一遍，立刻跑出一个 bug

上一节我自己写了"只看了 10 个 event"。Claude 问要不要全部跑一遍，我说 ok。做法很直接：把 395 个 event 的图一个一个从本地 API 请求出来，然后数。

第一遍结果：**有 27 个场景完全没有前一件和后一件。** 一看名单，全是使徒行传的（五旬节、保罗的宣教旅程）。原因是数据里的起始日期有两种写法：366 个 event 写的是 `-1066` 这种年份，另外 29 个写的是 `0033-05-15` 这种完整日期。代码只认第一种，所以这 29 个 event 直接被当成"没有年份"，既找不到邻居，别人也找不到它们。页面标题那里也有同样的问题，会显示成 "AD 0033-05-15"。

我们看的那 10 个例子里**一个都没有**这种日期。这个 bug 如果不全量跑，会一直带到线上，直到有人点进使徒行传的 event 才发现。

修完再跑一遍：

- 271 个场景里 270 个有前一件、270 个有后一件（只有第一个和最后一个没有，这是对的）。
- 没有一个"前一件"的年份比自己晚，没有一个"后一件"比自己早。
- 124 个时期里只有 46 个有相邻的时期，78 个没有。因为大多数 Lifetime / Reign 在数据里没有上级 event，没法算"兄弟"。
- **24 步不对称**：A 的后一件是 B，但 B 的前一件不是 A。都发生在换书卷或者换年份的地方。也就是往前走一步再往回走，可能回不到原地。这个没修，如实记下来。

还有一个不是统计出来、是读 event 名单时看到的：**数据里没有最后的晚餐、钉十字架、复活这几个 event。** 福音书的 event 到 "Bread of Life Sermon" 就停了，下一个直接是使徒行传第 1 章。这是圣经里最核心的一段，居然是空的。这个要不要补、怎么补，应该跟老师讨论。

**Takeaway**：

- 今晚第三次了：5 票门槛、地点公式、event 前后，三次都是"例子上对，全量上不对"。例子是我们挑的，挑的都是有名的，而有名的恰好都是数据最规整的那部分。
- 全量跑一遍的成本很低（395 个请求，不到 20 秒），以后加规则应该先跑再说"做完了"。
- 同一个字段在数据里可能有不止一种格式。写解析之前先看一眼这个字段有哪几种写法。

#### 21. 把每一个人、每一个地点都点一遍：今晚最大的发现

Claude 建议把同样的全量检查用在人物和地点上。我一开始没看懂它在说什么，它解释了一遍：就是让程序替我把经文里每一个能点的名字都点开一次，然后统计。一共 3,061 个人、1,223 个地点，几分钟跑完。

**结果一：265 个地点点开是空的。** 而且不是冷门地点：**Zion、Samaria、Sodom、Sinai、Tyre、Sidon、Shiloh、Rome**，全部显示 "named in 0 verses"。锡安在圣经里出现一百多次，我的数据库说是零次。

原因查出来很干净：经文的 `mdText` 里这些地名都是 link，但 graph 里没有对应的 `MENTIONS` 连线。地点是按字母顺序编号的，编号 1000 以上的地点里 268 个没有连线，只有 8 个有。也就是说当初 import 的时候**只处理了前 1,000 个地点就停了**，从 "Ri" 开头到 "Z" 的地点全部漏掉。这个 bug 从第一天就在库里。

为什么一直没发现？因为我们测过的地点是 Jerusalem、Bethlehem、Jericho、Egypt、Babylon、Hebron，**首字母全在 R 之前**。纯属运气不好（或者说运气太好）。

修法和死亡地点那次一样：写一个 script（`tools/fix_missing_mentions.py`），从经文的 link 里把缺的 1,237 条连线补回来，默认只 preview，由我来跑。

这个发现还有一个连带后果：今晚前面量的东西（地点公式、event 的地点）都是在缺了这 273 个地点的数据上量的，修完之后应该重新跑。

**结果二：有名的人图几乎是空的。** Elijah 被 92 节经文提到，他的图只有 2 个 node。Daniel（72 节）也是 2 个。一共 34 个这样的人。

原因是今天下午我们自己定的规则（第 4 节）：key verses = 每个 event 选一节。David 有 3 个 event 所以没问题，但先知们都只有一个很长的 event（"Prophecies of Elijah"），所以只选出一节。当时改这个规则是为了修 David，修好了 David，顺手弄坏了 Elijah，而我们只回去看了 David。

修法：每个 event 先各选一节，名额还有剩就继续从这些 event 里选次好的。Elijah 和 Daniel 现在都是 7 个 node，David 不变。

**没问题的部分也要记**：没有 node 指向自己，没有重复，没有报错。45% 的人只显示 1–2 个 node，听起来很糟，但查了一下，这些人几乎全是只被提到一两次的（家谱里的名字），他们有的东西全都显示了。这是数据如此，不是规则的问题。

**Takeaway**：

- 这是今晚第四次全量检查，也是查出来最严重的一次。273 个地点丢了全部经文，其中有锡安和罗马，而我用这个库已经大半年了。
- 测试用的例子如果有共同点（都有名、首字母都靠前），就会一起漏掉同一类问题。
- 修一个例子（David）的时候，要回头看它有没有弄坏别的例子（Elijah）。最可靠的办法还是全量跑。
- "import 只处理了前 1,000 条"是很典型的错误，数据导完之后应该数一下每种连线的覆盖率。

---

## 2026-11-04 · Search engine fixes

**What I did**
- Fixed same-named people and places: search results, links and profiles now use each node's unique `slug`. Searching *Jesus* used to open Jesus called Justus (Colossians 4:11, mentioned once); it now opens Jesus Christ (1,831 verses). A profile such as *John* used to mix the verses of all four Johns; each now shows only its own, plus a list of everyone with that name
- Replaced substring search with Neo4j full-text indexes: whole words, several words, English stemming, typo tolerance, and ranking by relevance and importance ([details](features/search.md))
- Added `tools/search_indexes.py` and made the Aura migration recreate the indexes
- Tests: 13 → 27, plus a browser test of the search page; checked live against the real API and database
- Fixed a crash on every person page introduced during the change (caught in live testing; regression test added)

**Before → after**

| Query | Before | After |
|---|---|---|
| `Jesus` | Opened a 1-verse person | Jesus Christ first |
| `eve` | 4,346 verses (*evening*, *ever*…) | Eve, and the 4 verses about her |
| `faith hope` | 0 results | 9 verses, 1 Corinthians 13:13 first |
| `in the beginning` | Unordered | Genesis 1:1, John 1:1 |
| `glbeah` (typo) | Nothing | Gibeah |
| `shepherd` | Genesis first | John 10:11, Ezekiel 34:2, Psalm 23:1 |

**Next**
- Make verses clickable to show their cross-references
- Deploy the API to Google Cloud Run

---

## 2026-11-03 · Database deployed online

**What I did**
- Created a Neo4j AuraDB Free instance (`VerseNet`, `2657bd1b`)
- Wrote `tools/migrate_to_aura.py`, which copies the local graph to Aura, creates the API's indexes and verifies every count
- Ran the first sync: 43,912 nodes and 298,118 relationships in 91 seconds, all counts verified ([details](guide/deployment.md))

**Why**
- So the project can be used online, not only on my laptop
- AuraDB Free caps relationships at 400,000 and the full graph has 431,547, so the online copy keeps only cross-references with 3 or more votes (210,126 of 343,555). Everything else is copied unchanged

**Next**
- Deploy the API to Google Cloud Run and point it at Aura
- Add a setting so the local API can mirror the online vote filter, plus a script that compares local and online query results

---

## 2026-10-28 · Cross-reference rebuild and project cleanup

**What I did**
- Rebuilt the cross-reference data with a new three-step pipeline: `export_verse_index.py` → `clean_cross_refs_v2.py` → `import_cross_refs_v2.py` ([details](data/cross-references.md))
- Added `GET /api/cross-refs/verse/{osisRef}`: every cross-reference for one verse, filterable by confidence and direction
- Gave each `CROSS_REF` edge a `confidence` level (`low` / `medium` / `high`) and range properties (`isRange`, `rangeEnd`, `rangeSize`)
- Moved the 3D universe prototype to `experiments/universe/`
- Made the API importable without a `.env` file (tests no longer need a database), replaced the deprecated `on_event` shutdown hook, and added tests for the new endpoint (13 tests pass)
- Restructured this documentation site and added this dev log
- Published a [Bible dictionary search](features/dictionary.md) that runs entirely in the browser: 3,964 Easton's entries with 23,625 linked scripture references, the first part of VerseNet anyone can use on the public site
- Found that the source dictionary data already links 2,663 entries to specific people and places, but the Neo4j import dropped those fields

**Why**
- The original cleaning script skipped every verse-range reference (e.g. `Gen.1.1 → John.1.1-John.1.3`): 88,150 rows, about a quarter of the dataset
- 1,033 negatively voted pairs (ones OpenBible users marked as wrong) had been imported without any flag
- There was no way to ask the most basic study question: "what does this one verse connect to?"

**Before → after**

| | Before | After |
|---|---|---|
| `CROSS_REF` edges | 256,648 | **343,555** |
| Range references | 0 (dropped) | **87,939** |
| Negatively voted pairs | 1,033, unflagged | **0** (excluded, logged in a rejects file) |
| Properties per edge | 1 (`votes`) | **12** |
| Total relationships | 344,640 | **431,547** |

**Audit findings still open**
- 6,519 `Dictionary` nodes have no relationships; their verse links exist only inside their text
- A few nodes have no connections: `Pharisees`, `Nation of Israel`, `Disciples of John`, and 2 people
- `server.py` (about 1,400 lines) should be split into route modules

**Next**
- Make verses in the search page clickable to show their cross-references
- Connect `Dictionary` nodes to the verses they cite
- Add screenshots to these docs

---

## 2026-09-27 · Restart and 3D universe prototype

**What I did**
- Restarted the project after the summer break
- Built a 3D prototype that shows all 31,102 verses as stars, with four switchable layouts: canon order, time, map and meaning ([details](experiments/universe.md))

**Why**
- To explore the core question behind the project: can the Bible be presented as a multi-dimensional space rather than a linear text?
- Prepared for a meeting with Professor Araújo on September 28

**Next**
- Decide on fall priorities after the advisor meeting

---

## 2026-05-07 · Milestone 3 report and documentation site

**What I did**
- Wrote the [Milestone 3 report](report.md)
- Published this documentation site to GitHub Pages with a GitHub Actions workflow (Python 3.12, because Jupyter Book is incompatible with 3.13)
- Added the Team and Resources pages

**Result**
- All four success criteria met at the stretch level

---

## 2026-04-21 · Midterm presentation and graph audit

**What I did**
- Presented a 10-slide midterm talk
- Audited the graph: found 6,519 isolated `Dictionary` nodes and proposed new node and relationship types

---

## 2026-04-20 · Search engine and graph-grounded Q&A

**What I did**
- Built the multi-entity search engine (`search.html`) with person profiles, readable references (`1 Kings 22:17` instead of `1Kgs.22.17`) and true verse counts
- Fixed a bug where a search for "shepherd" reported 10 verses instead of 74
- Added `POST /api/qa/ask`: graph-grounded answers with citations, intent routing, rate limiting and tests
- Built the arc diagram (`arc_diagram.html`)

---

## 2026-04-08 · Cross-references imported

**What I did**
- Connected Claude Desktop to the Neo4j database through MCP (required upgrading to Java 21 and installing APOC)
- Cleaned the OpenBible dataset and imported 256,648 `CROSS_REF` relationships
- Added an index on `Verse.osisRef`, which cut the import from 20–30 minutes to about 7 seconds
