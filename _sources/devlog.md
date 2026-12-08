# Dev log

What changed, why, and what's next. Newest first.

This is the formal record: what was built, the numbers, and what went wrong. A more personal account, of what was hard and what I got wrong first, is kept separately in the [personal log](devlog-personal.md) (in English, with my original notes in Chinese).

:::{note}
Entries before October 2026 were reconstructed from project notes and file history, so their dates are approximate.
:::

---

## 2026-12-08 · Arc diagram: the cross-testament button is now "New → Old"

**What was seen**: Martin asked why the button said "Old → New", when the New Testament is the newer one.

**What it did**: the arrow is the direction of the cross-reference, not of time. The button kept only references listed under an Old Testament verse that point to the New. Counted on the local database: **42,954** go Old → New and **29,917** go New → Old, so the other half, the New Testament pointing back to the Old (Matthew 27:35 → Psalm 22:18, as in the demo), could not be shown on its own.

**Fix, as Martin chose**: the button is now "New → Old" and shows only that direction (`arc_diagram.html`, filter `NT-OT`; `docs/features/arc-diagram.md`). Showing both directions under "Old ↔ New" was offered and not chosen.

**Checked**: on the local page, at 300 votes, 167 book pairs are drawn, exactly the New → Old pairs (194 go Old → New). 164 tests pass. `tools/check_all.py` on the local API: all checks passed (129 s). **Deployed** as revision `versenet-00031-tn5`; online, `/api/health` is ok and the button shows 157 book pairs, all New → Old (fewer than locally: the online copy keeps only cross-references with 3 or more votes). `check_all.py --online` was not run

---

## 2026-12-08 · The final presentation: seven slides, from a written talk

**What was done**
- **The talk was written first**, at Martin's request (the 9-slide deck was too busy): `slides/script.md`, seven parts in the order the course asks for (title, vision, demo, what I accomplished, design norms, problems, future work), about 7 minutes at 130 words a minute, with a section of answers for the questions afterwards (how `check_all.py` works, how the nine are chosen, what AI did and did not do)
- Martin's changes to the talk: the vision says the project is **the Bible turned into a graph database**, and the reader is one way of looking at it; 68 is said only about John 3:16 (other verses have other counts); Trust is about where the cross-references come from (OpenBible.info's reader votes, pairs voted wrong left out); the problems are how the nine are chosen against famous names and how the base data was checked node by node
- **`slides/build_slides.py` rewritten to seven slides**, same look, fewer words. The demo slide is a single link that opens John 3:16 on the live site (`/#John.3/verse/John.3.16`). **The speaker notes are now read from `script.md`**, so the talk has one source. The unused chart and the 68-dot pictures were removed
- **The demo slide shows what the graph holds**, at Martin's request: one sentence and a picture of how the four kinds of node are joined (Verse names Person and Place, describes Event, cites other verses; Person has family, took part in Event, was born and died in Place), each line with its count from the local database (asked once with Cypher: 28,283 / 7,286 / 14,615 / 343,555 / 1,993 / 814 / 122). The talk gains about 20 seconds before the first click, so it now runs about 7:25
- **The typo-forgiving search was taken out of the talk and slide 4**, at Martin's request; slide 4 now explains the two checks only. The talk runs about 7:10
- **The design norms now come from the Calvin sheet** (Transparency, Trust, Stewardship), cited as Schuurman and VanderLeest in *Creation Regained* (2026) and *Shaping a Digital World*, ch. 4, which replaces the unconfirmed "Schuurman (2013)" on the slide

**Checked**
- Every slide exported through PowerPoint and looked at; fixed: the subtitle broke over two lines, the linked words took the theme's blue (the link is now on the shapes), the typo example wrapped
- The demo link opened John 3:16 on the live site. 164 tests pass. Martin scanned the QR code with his phone: it works

**Not done**
- The report still names Accuracy and Privacy as norms, which are not on the Calvin sheet, and its Stewardship means something else: to be brought in line. No backup video of the demo (Martin's choice). `check_all.py --online` was still not run after the deploy of 2026-12-07

---

## 2026-12-07 · The final presentation, built from code; no Chinese on the search box

**What was done**
- **The slides for the 8-minute final presentation (2026-12-08)**, 9 slides, as a PowerPoint file made entirely by code, so it can be changed and rebuilt. Martin asked that nothing be a generated image
  - `slides/fetch_data.py` asks the local API once and keeps the answers in `slides/data.json`: the focus graph of John 3:16, all its cross-references, Matthew 27:35 and the path from Ruth to David
  - `slides/build_slides.py` draws every slide with `python-pptx`: the graphs as ordinary circles and lines (each named in the Selection Pane), the results as a native chart, the QR code as squares. The numbers are in one place (`NUMBERS`), the words to say in the speaker notes. `--render` exports each slide as PNG through PowerPoint, to look at them. Rebuilding overwrites changes made by hand in PowerPoint
  - `python-pptx` and `qrcode` were installed in `.venv` only for this; the API does not need them, so `requirements.txt` was not changed. `slides/render/` is in `.gitignore`
- **A number corrected on the way**: the slides first said John 3:16 had "hundreds" of connections. Counted: **84 candidates** (80 cross-referenced verses, 3 people, 1 event), of which 9 are shown. The report's vision says a verse "can have hundreds"; that is true of some verses, not of John 3:16
- **No Chinese in the deck**, at Martin's request (the talk is in English): "also in Chinese" and "和合本" were taken out
- **The search box no longer shows Chinese**: its hint was "John 3:16, 约 3:16"; now "John 3:16, Psalm 23". Typing a Chinese reference still works (since round 1, 2026-11-17); it is still described in "How it works" and in [Reader](features/reader.md)

**Checked**
- Every slide exported through PowerPoint and looked at, twice; faults fixed: lines drawn with the theme's shadow, overlapping labels, a title broken over two lines, the Events bar too short to read (the chart now shows shares, labelled with counts). No Chinese character left in the slides or the notes (counted by a script)
- 164 tests pass; the local page shows the new hint
- `tools/check_all.py` on the local API: all checks passed (102 s). **Deployed** as revision `versenet-00030-6ts` (`slides/` added to `.dockerignore`, so the deck stays out of the image); online, `/api/health` is ok and the page shows the new hint

**Found after deploying: the slides and the live demo give different counts.** Online, John 3:16 shows "Showing 9 of **68**", not 84: the Aura copy keeps only cross-references with 3 or more votes (64 of the 80). The nine chosen are the same. The slides were drawn from the local database, so the audience would see 84 on a slide and 68 in the demo
- **Fixed the same evening, as Martin chose**: `slides/data.json` fetched again from the live site (`fetch_data.py --online`), and the places where 84 was typed into `build_slides.py` (a caption, the Transparency card, two speaker notes) now read the count from the data. Rebuilt and looked at: "A verse has 68 connections", 64 verses, 3 people, 1 event; no "84" left in the slides or notes. The Neo4j box on slide 5 still gives the whole graph (343,555 cross-references), as the report does

**Not done**
- The QR code was not scanned with a phone. The backup video of the demo is not recorded. The citation on the norms slide (Schuurman, 2013) is still to be confirmed against the book. `check_all.py --online` was not run after this deploy

---

## 2026-12-06 · Send feedback: the first real email, through Resend

**What was done**
- **Martin chose Resend** as the sender, after Gmail's app-password page answered "not available for your account" (the account had no 2-Step Verification)
- `.env` switched to Resend: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER` and a new `FEEDBACK_FROM` were changed by Claude with line replacements, no value shown; `FEEDBACK_TO` and the key (`SMTP_PASSWORD`) were typed by Martin
- **A fault in the setup found before it bit**: with Resend, `SMTP_USER` is the word `resend`, and the code takes the sender from it when `FEEDBACK_FROM` is unset (`feedback.py`, `settings()`), so every message would have been refused. The deployment guide did not say so. Now [Deployment](guide/deployment.md) and `.env.example` give the Resend settings in full, with `FEEDBACK_FROM` required, and Resend's free-plan rule: only to the address the account was made with

**Checked**
- Local API, Neo4j connected; `POST /api/feedback` with a test message answered `{"sent": true}`, and **Martin received the email**. The first real email through a real mail server
- In the browser, **Feedback** in the header opens the form, with the email, message and pictures fields. 164 tests pass

**Deployed the same day**
- `cloudrun.env.yaml` switched to Resend the same way (Martin typed the key). `tools/check_all.py` on the local API: all checks passed (135 s). Deployed as revision `versenet-00029-jqg`; online `POST /api/feedback` answered `{"sent": true}`, and **Feedback** is in the header of the live page

**Not done**
- A picture was not sent through the real server, only text. `check_all.py --online` (25 minutes) was not run after this deploy; only `/api/health` and the feedback call were tried online

---

## 2026-12-04 · Send feedback

**What is asked for**
- **Asked by Martin**: a form in the reader with the sender's email, a message and pictures (screenshots of a problem), delivered to his own email. His address must not appear in the page or the repository, which are public
- The graph of a range, built earlier the same day and checked on all 1,255 chapters and books, was set aside at Martin's word before it was committed ("先不弄这个东西"): it is kept whole in a git stash (`git stash list`: "Range graph for a chapter or a book"), to be taken up later with `git stash pop`

**What was built**
- **`src/cross_reference/api/feedback.py`** and `POST /api/feedback`. Everything about the recipient comes from environment variables (`FEEDBACK_TO`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`), set in `.env` and `cloudrun.env.yaml` like the database password. Without them the form answers "Feedback is not set up on this server yet" instead of failing. The email goes by SMTP with STARTTLS; the reader's address is the `Reply-To`, so answering the email answers the reader. Nothing is stored
- **What a stranger can send is checked on the server**: an email address, a message of 1 to 5,000 characters, at most three pictures of at most 3 MB each, each judged a PNG, JPEG, GIF or WebP by its first bytes, not its name (a program renamed `.png` is refused). At most five messages an hour from one address, counted in memory (a restart forgets it). A field hidden from people catches robots that fill in every field. The mail server's own error is never shown to the reader
- **The pictures arrive as base64 inside JSON**, so no new package is needed to read a form upload (FastAPI needs `python-multipart` for that)
- **The form** (`read.html`): **Feedback** in the header opens it; on a phone it is at the end of **How it works** instead, because in the header it took a line of its own and pushed the search box down. A screenshot can be attached or **pasted with Ctrl+V**, shown as a thumbnail with a button to take it off. A picture over 3 MB is made smaller in the browser (at most 2,000 pixels a side, JPEG) rather than refused: a large screenshot is the usual case. The form says which page is sent with it ("John 3:16"), and sends the full address so that it can be opened from the email. The email is remembered for next time. The same refusals as the server's are given at once, beside the field, and cleared when the reader starts to fix it

**Checked**
- 13 tests in `tests/test_feedback.py` (checking, the limit, the settings, the email built, the order of the SMTP steps with a stand-in mail server, and the endpoint's 200, 400, 429, 502 and 503), and one page check. 164 tests in all, 28 page checks
- In the browser, against a local server whose sending was replaced by writing the email to a file: an empty send names the missing email; a pasted picture and a message arrive as an email with the right `To`, `Reply-To`, subject, page and a PNG attachment; a 24 MB picture (noise, the worst case) arrived as a 1.45 MB JPEG; at phone width (375 pixels) the form fits, the header keeps two lines, and Escape closes it

**Not verified**
- **No email has been sent through a real mail server.** That needs Martin's choice of sender (a Gmail account with an app password, or a service such as Resend) and his credentials, which he types himself. Until then the site answers "not set up". The setup is in [Deployment](guide/deployment.md)
- A real paste from the clipboard was simulated with a script, not done by hand; a real phone has not been tried
- Five an hour from one address: on Cloud Run each instance counts on its own, so with several instances a sender could get a few more

---

## 2026-12-04 · A graph for a range of verses: measured, not built

**What is asked for, and what was counted before anything is designed**
- **Asked by Martin**, from a conversation with Professor Araújo: a private workspace in which a reader chooses a passage, a chapter or a whole book (all of Genesis) and sees its nodes and connections. Not all of them, which would be too much: a number chosen by a rule. Later, accounts open to anyone. Also asked for, and written in the to-do list in `CLAUDE.md`: a "Send feedback" form with the sender's email, a message and pictures, delivered to Martin's own email. Nothing was built
- **My view**: these are two things of different size. The graph of a range needs no account and is of the kind already built four times (a rule in `focus.py`, tests, the page); the workspace with accounts open to everyone is the large part, and mostly engineering. And the centre is not "a chapter" but "a set of verses", of which a verse, a passage, a chapter and a book are sizes, so one rule can serve all
- **Counted on every chapter (1,189) and every book (66)**, with cross-references of 5 votes or more. Read from the online database, because the local one was not running; the online copy holds every cross-reference of 3 votes or more, so these counts are the local ones

| | The middle chapter | The middle book |
|---|---|---|
| Verses | 24 | 216 |
| People, not counting God | 3 (208 chapters have none) | 18 |
| Places | 2 (365 have none) | 12 |
| Events | 0 (637 have none) | 1 (31 have none) |
| Cross-references leaving it | 118 | 1,566 |
| Other chapters, or books, they reach | 74 chapters | 58 of the 65 other books |
| Its verses that point at the one it points at most | 5 (22% of its verses) | 82 (42%) |

- **The cross-references cannot be shown one by one, and need not be.** A middle chapter has 118 of them to 74 other chapters. But a chapter as a whole does point somewhere: in 87% of chapters three or more of its verses point at one other chapter, in 51% five or more. (Compared with chance in the next entry: three or more happens by chance in 54% of chapters, so the 87% says little; five or more does not.) Counted that way the answer reads well: Matthew 27 points at Mark 15 (22 of its verses), Luke 23 (19), John 19 (16) and Isaiah 53 (10), the parallel accounts and the prophecy; Isaiah 53 at John 19, 1 Peter 2 and Matthew 27; Genesis 22 at Hebrews 11 and James 2; Leviticus 11 at Deuteronomy 14, where the same laws are given again
- **People: the score already used for a place works for a range.** Count in the range, weighed by the share of the person's own verses. Matthew 27 by count alone: Jesus, Pilate, Barabbas, Elijah, Mary. By the score: Pilate, Jesus, Barabbas, Joseph of Arimathea, Mary. Ruth by count: Naomi, Boaz, Ruth, Moab, Elimelech; by the score Mahlon takes the place of Moab, which is the patriarch's node wrongly linked to the land. Genesis: Abraham, Joseph, Jacob, Isaac, Pharaoh
- **What will not work as it is**
  - **A book reaches nearly every other book** (58 of 65 at the middle), and the ones it points at most are simply the largest: Genesis at Psalms, Hebrews, Exodus, Isaiah; Romans at 1 Corinthians, Psalms, John, Isaiah. For a book the count has to be set against what the size of the other book would give by itself. Not done
  - **Many ranges have little but cross-references**: Psalm 23 and Isaiah 53 name nobody but God, and more than half of the chapters have no event
  - **Near and far are mixed**: John 3 points most at John 1, 6, 5 and 8, its own book. The measurement of 2026-12-01 showed these are two different things, and a rule should keep them apart
- **Not measured**: a passage shorter than a chapter; what chance alone would give for "three verses point at one chapter", so 87% is a count and not yet evidence of a pattern; and whether any of this helps a reader. The measuring script is not in the repository

**Measured again with chance beside it: the 87% was mostly chance**
- **What was missing above**: nothing to compare with. So the same links were counted again with their far ends shuffled among all links (seed 1): each verse keeps its number of links and each chapter is pointed at as often as before; only which goes where is by chance. Passages were added: each chapter cut into runs of about 8 verses, 3,906 in all. And the range's own book was left out in a second count, to keep near apart from far
- **Chapters: its verses that point at the one other chapter it points at most**

| | 3 or more | 5 or more | 10 or more |
|---|---|---|---|
| As it is, any other chapter | 87% | 51% | 14% |
| By chance | 54% | 16% | 0% |
| As it is, another book only | 71% | 34% | 9% |
| By chance | 53% | 15% | 0% |

- **So "three verses point at one chapter" says little**: it happens by chance in more than half of the chapters, because some chapters are pointed at from everywhere. The 87% written above is a true count and was the wrong thing to lean on. What chance does not give is five verses or more (a third of chapters, into another book) and ten or more (9% against none)
- **Two of my examples do not stand.** John 3 points most, outside its book, at 1 John 5 with 8 verses; shuffled, its best is 9. Romans 8 at Galatians 5 with 14; shuffled, 11. Those that do stand: Matthew 27 at Mark 15 with 22 verses against 4 by chance; Leviticus 11 at Deuteronomy 14 with 5 against 2; Genesis 22 at Hebrews 11 with 6 against 4, barely
- **Passages**: three or more of a passage's verses point at one chapter in 44% (31% into another book), against 14% by chance; five or more in 10% against none. For a passage three is already a sign, and about a third of passages have it. Matthew 27:26–33 points at Mark 15 with 5 of its 8 verses, against 1 by chance
- **What this means for a rule**: the number of verses pointing at a chapter cannot be used as it is. It has to be set against what that chapter would receive anyway, as was already seen for whole books; then the same rule serves a passage, a chapter and a book. And many ranges will have no chapter that stands out, which the page should say rather than fill
- **Not measured**: the shuffle was made once; how a rule that sets the count against expectation would choose has not been tried; whether it helps a reader

**A rule tried: count against expectation, and at least three verses**
- **The rule**: a place (a chapter, or a book for a whole book) is shown for a range when the range sends it far more links than it would receive anyway, and several different verses of the range do so. Expected = the links leaving the range × that place's share of all links. Surprise = (links − expected) ÷ √expected. Tried on the real links and on three shuffles (seeds 1–3), for every passage (3,906), chapter (1,189) and book (66). Nothing built: a script outside the repository
- **The surprise alone is not enough.** Expected counts are often below 1, and then one or two links give a large surprise by chance: with surprise 7 or more, a third of chapters pass by chance. **Asking that three or more verses of the range point there does most of the work**:

| Ranges with at least one place shown | As it is | By chance |
|---|---|---|
| Chapter: surprise 7, 2 or more verses | 98% | 34% |
| Chapter: surprise 7, **3 or more verses** | **86%** | **5.8%** |
| Chapter: surprise 10, 3 or more verses | 82% | 0.6% |
| Passage of about 8 verses: surprise 7, 3 or more verses | 42% | 1.8% |
| Book: surprise 7, 2 or more verses | 100% | 0% (one shuffle) |

- **So, as a first rule: surprise 7 or more, from 3 or more verses.** A chapter then shows 3 places at the middle; a passage shows something in 42% of cases and says it has nothing otherwise
- **What it chooses**: Matthew 27: Mark 15 (22 verses), Luke 23, John 19, Psalm 22, John 18, the parallel accounts and the psalm the soldiers fulfil. Isaiah 53: Matthew 27, John 19, Mark 15, 1 Peter 2, Luke 23. Genesis 1: Psalm 148, Psalm 104, Psalm 8, Job 38, the other accounts of creation. Psalm 119: Psalm 19, Romans 7, Psalm 1. Leviticus 11: Deuteronomy 14. For books (2 verses or more): Revelation: Daniel, Ezekiel, Zechariah; Leviticus: Exodus, Deuteronomy, Numbers; 2 Peter: Jude; Romans: Galatians; Matthew: Luke, Mark; John: 1 John; Ruth: Genesis. The size of the other book no longer decides: Genesis no longer points first at Psalms
- **What it does not yet do well**
  - **Near and far are mixed**: John 3 points first at John 1, 6, 5 and 8; Romans 8 at Romans 7, 6, 5 beside Galatians 5; Ruth 1 at Ruth 2 and 3. As found on 2026-12-01, these are two different things; the rule should show the range's own book apart from the rest
  - **A short range loses its best links.** Psalm 23 has 6 verses; John 10 (the good shepherd) and Ezekiel 34 are reached from 2 of them, so with "3 or more verses" Psalm 23 shows nothing. The number of verses may have to depend on the size of the range; not tried
- **Not measured**: whether a reader is helped; how many places to show at most; people, places and events for a range (the place score was only looked at, on page 1 of this entry)

**I had measured the wrong thing: what Martin asked for is what is inside a range**
- **A misunderstanding, mine.** Everything above measures where a range points *outward* (Matthew 27 to Mark 15, Psalm 22). Martin asked for the connections *inside* a range: given a chapter or a book, its people, places and events, and how they are joined to each other within it. He said to do only that for now. The outward counts are kept above because they are true and may serve later (Psalm 23 has nothing inside, and only outward links to show), but they answer a different question
- **Counted inside every chapter and book** (God left out; read from the online database). Nodes: the people, places and events named in the range. Links among them that the range itself holds: two named in the same verse of the range; parent, child or spouse, both named in it; a person named in it taking part in an event it describes. Also counted: cross-references between two verses of the range, 3 or more verses apart

| | Chapters (1,189): quarter / middle / quarter | Books (66) |
|---|---|---|
| People, places, events | 3 / 7 / 15 (most 151) | 12 / 31 / 180 (Genesis 584) |
| Pairs named in one verse | 1 / 6 / 27 | 12 / 57 / 520 |
| Family links | 0 / 0 / 2 | 1 / 4 / 29 |
| All links among them | 1 / 7 / 32 | 12 / 68 / 601 |
| Cross-references inside, 3+ verses apart | 0 / 1 / 3 | 33 / 134 / 429 |

- **Most chapters can be drawn whole**: 85% have 20 nodes or fewer, 67% ten or fewer. 116 chapters have nothing inside at all (Psalm 23 among them). Half of the books have more than 30, and Genesis 584: there it must be chosen
- **Choosing for a large range**: keeping the top nodes by the place score (count in the range × the cube root of its share of the node's own verses) holds together. In the 181 chapters with more than 20 nodes, the top 15 have 36 links among them at the middle and almost none left without a link (0 at the middle). Genesis keeps Abraham, Joseph, Jacob, Isaac, Pharaoh, Esau, Laban, Sarah, Rachel, Egypt and the famine, the flood, Sodom; its strongest pairs: Abraham and Sarah (27 verses), Joseph and Egypt, Esau and Jacob, Abraham and Isaac. Ruth keeps all its family, twelve links among its top 15
- **Each range is held together differently**: Matthew 27 by people named together (20 pairs, no family); John 3 by its events and by cross-references between its own verses (19); Ruth 1 by family (Elimelech and Naomi, their sons Mahlon and Chilion, married to Ruth and Orpah). So the picture needs all three kinds of line, and the layout may follow what holds a range together: generations where family does
- **Things the counts showed**: in John the top 15 are mostly events (Feast of Tabernacles, Bread of Life Sermon), which crowd out the people; a share for each kind may be needed, as the focus graph has. Same-named nodes sit side by side and must be told apart on the page ("Moab" and "Moab", "Mary" and "Mary"). In Ruth 1 the data links "Moab" and "Judah" to the patriarchs, not the lands, and in Matthew 27 there is a place node named "Place"
- **A sketch of Ruth 1, drawn whole**, shown in the conversation: the people by generation, married couples side by side, the two places below. Not built
- **Not measured**: passages; which links to draw when a kept range still has many (36 at the middle); whether the cross-references inside a range belong in the same picture; whether a reader is helped. The scripts are not in the repository
- **A sketch of Genesis, with the reader in mind first.** Martin asked that each step be judged by whether it is of use to a reader. Who opens a whole book: someone starting Genesis, or a pastor planning a series. What they need first: who the main people are, how they are related, in which chapters each one's story is told, and where it moves. A network of 15 nodes and 36 lines answers none of these at a glance. So the sketch is a chart along the book: chapters 1 to 50 from left to right, one bar per person (thick over the chapters that hold the middle 80% of their verses, thin from first to last), in order of generation (Noah, Abraham and Sarah, Isaac, Esau and Jacob, Leah, Rachel and their father Laban, Joseph, Pharaoh), the main events above (creation and the fall, the flood, Sodom, Joseph in Egypt) and three places below (Haran, Sodom, Egypt). Each person, place and event kind was given its own places, so that events do not crowd out people as they did in John. On the page each bar would open its chapters. Left out: "Canaan" the person, linked in the data where the land is meant. Whether a reader finds it useful is not known
- **Kept in a new Gallery page.** Martin liked the Genesis chart and asked for it to be kept, like an exhibition. `docs/gallery.md`, under its own heading in the documentation, shows it as `docs/images/gallery-genesis-chapters.svg` (the same drawing, with its colours written into the file so that it shows outside the conversation), with what it answers, how it was made, what it leaves out and what is not known. The documentation builds; the file was looked at in the browser
- **Nodes and connections back in.** Martin's point: the data is nodes and connections, and the chart hides the connections (family is only written beside a name). A second sketch, shown in the conversation and not kept yet: the same people as dots in the style of the focus graph, each placed where it means something (one row per generation; left to right roughly where their story starts, moved apart where they would overlap), with the connections drawn: family as a family tree, Joseph and Pharaoh joined for the 26 verses naming both, dotted lines to the flood and to Sodom, green lines to Sodom, Paddan-aram and Egypt with their width by the verses naming both (Joseph and Egypt, 29). Left to right is only approximate there; the chart's bars are exact

---

## 2026-12-02 · First-visit hints

**A guide for the first visit: three hints, not a tour**
- **Asked by Martin**: someone opening the page for the first time is told nothing: that a verse can be selected, that names open, that "Connect to…" exists. His idea was a tutorial as in a mobile game: a small figure with a speech bubble, Next, Next, Next through five features. Not a cartoon: a scholar, whose skin tone the reader can choose
- **First design, then dropped.** I drew five steps with the page dimmed behind them (an introduction, the graph, how to read it, Connect to…, search). Martin asked me to judge it as a user would, from what is known of users. What I found: Nielsen Norman Group reports that tours shown on arrival are often skipped, and in their study of 70 people those who read a tutorial did no better than those who skipped it (91% against 94% of tasks done) and rated the tasks harder; Chameleon's counts of product tours put three or four steps at about 72–74% finished and five steps at about 22% (their 2024 figure; the years differ, the direction does not); a small case (8 people) found hints read when they appeared where the feature was used. These are mobile apps and business software, not a Bible reader: the direction is credible, the numbers are not ours. Against that, my five steps taught Connect to… before the reader had opened a person, explained a search box, and covered the page they were about
- **What was built**: three hints, each one sentence, each shown once, each when it is of use, with nothing dimmed. On opening: "Select any verse to see what Scripture says elsewhere about it." After the reader selects a verse: "These are the few that matter most, out of 84. Marked words are what the two verses share." (the number is that verse's own). After the reader first opens a person: "Wonder how two people are joined? Try Connect to… Ruth and David: Ruth, mother of Obed, father of Jesse, father of David", with the button outlined. A small scholar with a book stands beside each; selecting the figure changes the skin tone of face and hands through six tones, and the choice is kept. "Got it" closes a hint. What was seen is kept in the browser (`versenet.coach`), and "How it works" has a link to show the hints again. The page's own first drawing does not count as the reader's step, so the second hint waits for a verse the reader selects
- **Not built, on purpose**: the full tour, and any other language than English
- **Checked**: 1 page test (26 in all; 145 Python tests unchanged). Seen by eye in Chrome on the local page, with real clicks: the first hint under the text on opening, the second beside the graph after selecting John 3:18 ("out of 38"), the third after opening Nicodemus with "Connect to…" outlined; nothing after a reload. At phone width, in a 400-pixel frame: the hint sits across the bottom, over the panel. By script: the tone changes on selecting the figure, a second verse brings no hint, no errors
- **Not known**: whether the hints help. Only people opening the page for the first time can show that. The second and third hints cover the lower right corner of the graph until closed. Deployed with the change below

**"Connect to…" said nothing, and on a third of the verses it led nowhere**
- **Seen by Martin**, looking at John 1:12 with the new hints: the button is a bare "Connect to…", and it shows nothing of what it is for
- **Measured, and it was worse than a poor label.** Ten well-known people (Abraham, Moses, David, Jesus, Paul, Peter, Mary, Elijah, Adam, Isaiah) were asked for from several starting points. From John 1:12, Psalm 23:1, Romans 8:28 and Matthew 27:35: **none of the ten is reached**, by a chain, a shared verse or a cross-reference. From Genesis 22:2, two; from John 3:16 and Nicodemus, six; from Ruth, seven. The cause: a verse is joined through the people, places and events in it, and never through God; a verse that names only God has nothing to start from. Counted in the database: **10,332 of the 31,102 verses (33%)** have no event, no place and no person but God. On all of them the button was a dead end, and the third hint was pointing readers at it
- **Three changes**
  - **Not offered where it cannot work.** A verse's focus now says whether a path can start from it (`center.connectable`), and the page leaves the button out when it cannot
  - **The button says what it is for**: beside "Connect to…", "see how this is joined to another person, place, event or verse"
  - **Opened, the box is not empty.** It lists under "Try" up to four of those ten people that a chain really reaches from here, nearest first, each with the chain in a few words ("David descends from Ruth: 3 generations"). New endpoint `/api/path-suggestions`; it reads the story graph already kept in memory and answers in about 40 ms locally. Where nothing is reached, nothing is listed. For this, the search for chains in `build_paths` became a function of its own (`paths.routes`), unchanged in what it does
- **Checked**: 4 Python tests and 1 page test (149 and 27 in all); the full local check passed in 113 seconds with every count as before. Real answers: Ruth gives David (3 generations), Jesus Christ (34) and Mary (44); John 3:16 gives Jesus Christ, Mary, Moses, Simon Peter; John 1:12 and Psalm 23:1 give none and have no button. Seen by eye in Chrome, local, with real clicks: the line beside the button, the three people offered on Ruth, David chosen and the path opened; no button on John 1:12, the button on John 3:16
- **Not done**: letting a verse be joined through its cross-references (John 1:12 through Galatians 3:26 and Romans 8:14), which would give those 10,332 verses a way out. That changes a rule and needs measuring on all the data first. The suggestions are chains only; people joined only by a shared verse or a cross-reference are not offered. Not seen at phone width
- **Deployed** on 2026-12-02 with the hints (revision `versenet-00027-l7j`). The site serves exactly the local page (same checksum), and the answers online are the local ones: Ruth is offered David (3 generations), Jesus Christ and Mary; John 3:16 four people; John 1:12 none, and it is marked as not connectable. The suggestions took 0.3 to 0.4 s online once the story graph was in memory (1.5 s the first time). The online full check was not run and the online page was not gone through by eye

**A verse joined through the verses it is cross-referenced with**
- **The gap left above**: 10,332 verses name nobody but God, so no path starts from them and the button was taken away. Martin asked for the way out to be built
- **Not a new rule, an old one carried over.** Between two people the page already answers "Joined by cross-references": a verse naming one is cross-referenced with a verse naming the other. A verse as one end was left out of it. Now, when one end is a verse, the answer is the verses it is cross-referenced with (5 votes or more) that name the other end. John 1:12, "as many as received him", is cross-referenced with 16 verses that name Jesus, Galatians 3:26 first (165 votes)
- **Measured before building**, on those 10,332 verses: 5,483 are cross-referenced with a verse that names a person other than God, two people at the median, 26 at most. Counting places and events as well: **7,201 get the button back, 3,131 still have nothing** (Leviticus 11:5 is one). The people reached most often: Jesus Christ (3,537 verses), the Holy Spirit (1,111), Jacob (Israel) (1,056), Moses (719), David (573)
- **Where it stops, on purpose**: the person reached is not followed on into a chain (John 1:12, Galatians 3:26, Jesus, son of Mary…). A verse has cross-references to many verses and those name many people; followed further, every verse would be joined to everyone, which is the reason verses are ends and never steps
- **What changed**: `paths.verses_cited` takes a verse as an end (`verse_cited`); a verse is `connectable` when a verse it is cross-referenced with names someone; and where fewer than four chains can be offered, the suggestions are filled with the people named in the verses it is cross-referenced with, strongest first ("Jesus Christ, named in Gal 3:26, which is cross-referenced with this verse"). On the page the selected verse is not repeated above each pair, and the sentence that introduces the answer says what is true of a verse
- **Something it does on the way**: round 8 found that Matthew 27:35, "And they crucified him", shows no Jesus, because the passion has no event in the data. Connect to… now offers Jesus Christ there, through John 19:23. The graph itself is unchanged: he is still not a node of that verse
- **Checked**: 2 Python tests added and 2 changed (151 in all; 27 page tests); the full local check passed in 129 seconds with every count as before. Real answers: John 1:12 offers Jesus Christ, the Holy Spirit and Jacob (Israel); Psalm 23:1 Jesus Christ, David and Ephratah; Romans 8:28 four people; Leviticus 11:5 none and no button; John 3:16 its four chains as before. Seen by eye in Chrome, local, with real clicks: the button on John 1:12, the three people offered, Jesus Christ chosen, and the answer with its three verses
- **To know about it**: the people come from the data's links in the text, which join "the Lord" in 2 Corinthians 6:17 and "his Son" in Galatians 4:6 to Jesus. Jesus is offered on a third of these verses, which is true of them and says less each time. The suggestions for such a verse are people only, though a place or an event can be typed. Not seen at phone width
- **Deployed** the same day (revision `versenet-00028-4kh`). The site serves exactly the local page (same checksum), and the answers online are the local ones: John 1:12 has the button and is offered Jesus Christ, the Holy Spirit and Jacob (Israel), with the same 16 verses for Jesus, Galatians 3:26 first; Psalm 23:1 and Matthew 27:35 as locally; Leviticus 11:5 has no button. The suggestions took 0.3 to 0.4 s online.
- **Then checked online, as Martin asked**
  - **The full online check passed**, in 1,435 seconds, with every count as before (people 228 / 1,797 / 1,035, places 303 / 651 / 263, events 409 reached, 25 uneven steps, 21 names whose first result is another). A person's graph took 0.94 s at the median. One list of verses took 7.0 s (Shemaiah), the next 3.2 s: single delays, not looked into
  - **The online page gone through in Chrome**, at laptop width, as a first visitor (the record of hints seen was cleared for this site): by real clicks, the first hint on opening, the second after selecting John 3:18 ("out of 36"), the third after opening Jesus Christ with the button outlined; "Connect to…" on Jesus offering Mary (1 generation) and Moses; on John 1:12 the button with its line of words, the three people offered, Jesus Christ chosen and the three verses shown. By script: no button on Leviticus 11:5; Matthew 27:35 with its shared words and the verse pinned; David, Bethlehem, the Transfiguration, the path from Ruth to David, the three kinds of search, David's 150 verses, the dictionary, "Show more", "How it works" and its link to show the hints again, the arc diagram (300 and 60). No error in the page at any step
  - **At phone width**, in a 400-pixel frame on the online site, which had not been looked at for these changes: the first two hints across the bottom, the button on John 1:12 with its words, and the three people offered under "Try". No errors. A frame is not a phone: touch was not tried
  - Clearing the record of hints also cleared the last place read for this site in Martin's Chrome, so it now opens where this walk ended

---

## 2026-12-01 · Is the graph decoration?

**A research question, with nothing in the reader changed**
- **Asked by Martin**: the graph beside the text feels like decoration. Does it do real work for someone studying the Bible, and how could the choosing or the picture be made better? A friend had suggested that the picture need not be a ring of evenly placed points, and that the length of a line could mean something. He also asked whether a free tool could stand in for any part of Logos, which is too expensive. He asked for thinking only
- **My answer, an opinion and not a measurement**: the choosing does real work and the drawing does not. Position on the ring means nothing, so the list under the graph says nearly everything the picture says. `reader.md` already puts it this way ("a centre with nine spokes is only a list drawn in a circle"), and the curved lines among the chosen nodes were the answer at the time. The proposal: give the picture an axis, a different one for each kind of node, as each kind already has its own rules for choosing: a verse on the order of the Bible, an event on time, a place on a map, a person by generations. Once there is an axis, the length of a line means something without being given a meaning
- **Whether the data has those axes**: every verse has its place in the order of the Bible; all 416 events have a date; 1,246 of 1,269 places have coordinates; 2,035 of 3,069 people have a family relationship. Only 75 people have a year of birth, so people cannot be laid out by time
- **Why a line cannot yet say what kind of connection it is**: of all 343,555 cross-references, the two verses share a person other than God, a place or an event in 62,112 (18%), and describe the same event from two different books in 1,237. The rest are likeness of wording or theme, which the people, places and events do not explain. Telling those apart would need the two texts compared
- **How others do it**, from one round of searching and my own knowledge, not a survey: Logos is a library with original-language tools (by subscription, about $10 to $20 a month as the search found it); the free sites give a list of cross-references; the well-known pictures (Chris Harrison's arcs, viz.bible, CrossRefViz) draw tens or hundreds of thousands at once and choose nothing; BibleProject follows one theme through the Bible in a video; the Thompson Chain-Reference Bible prints chains to follow; Biblearc has the reader mark the logic of a passage by hand. I found nothing that shows a chosen few beside the text with the reason for each, and no study that groups the network of cross-references. Not finding is not proof

**Measured on every verse: would an axis have anything to show?**
- **What was asked of each verse**: its focus graph as the reader gets it (the local API, nine nodes), and of the cross-references in it: where each lies in the Bible, on which side of the verse, how far the graph reaches from its earliest verse to its latest, and whether the chosen verses fall into groups (two are joined when they cite each other, which is what the curved lines draw). Two things to compare with: every cross-reference of 5 votes or more in the database, to tell the data from the rules; and the same number of verses drawn at random from the whole Bible, to tell a pattern from what any set of verses would show. All 31,102 graphs were read, none failed, in 288 seconds
- **A quarter of the verses have nothing to lay out**: 7,304 (23.5%) show fewer than three cross-references. The numbers below are about the other 23,798
- **It would not be a blob**: in 4.4% of the graphs everything lies within 5% of the Bible. The middle graph reaches across 41% of it (a quarter of them under 19%, a quarter over 62%)
- **The example I showed Martin was not typical.** For Psalm 23:1 all six cross-references lie later in the Bible, and the sketch made much of that. Counted: 28% of the graphs point one way only (16% all later, 12% all earlier); 72% have verses on both sides. Verses drawn at random point one way more often (40%), not less
- **The pattern that is in the data is near and far.** Of the 110,206 cross-references shown, 24.4% are in the verse's own book, seven times what chance gives (3.3%), and 19.6% are in the other testament, half of what chance gives (41.3%). So a typical graph is a few verses close by and, in half of the graphs (49.5%), at least one across the testaments: 46.6% of Old Testament verses reach the New, and 56.1% of New Testament verses reach the Old. 30.5% have both a verse in their own book and one in the other testament. Matthew 27:35 shows what that looks like: two long lines back to Psalm 22, three short ones to the same moment in Mark, Luke and John, and one to Acts. There the length of the line separates two kinds of connection
- **The rules do not make this up**: with every cross-reference of 5 votes or more, and no limit of two per book, the shares are nearly the same (22.8% in the verse's own book, 23.4% in the other testament), and only 2.1% of verses have all of theirs in their own book
- **Groups**: no two of the chosen verses are joined in 30.1% of the graphs; all are one group in 12.7%; a group with others apart in 48.3%; two groups or more in 9.0%. But where there is a group, it is only a pair in 44.8% of cases. A group of three or more with something outside it, as in Psalm 23:1, is 26.0%. It depends on how many are shown: of the 8,205 graphs with six cross-references, 57.6% have it and 7.2% have no line at all; of the 11,033 with three, 51.1% have no line. The verse with the most votes stands outside a group formed by the others in 16.5% (23.9% where six are shown)
- **What this does not say**
  - Whether a reader learns more from such a picture. That needs people, not counts
  - That earlier and later in the Bible are earlier and later in time. Within a testament they are not (the Psalms and the prophets are not in the order they were written); only the step between the testaments is
  - That verses not joined are about different things. John 10:27 is not joined to John 10:11 in the data: the grouping counts lines, not meaning
  - Three as the least number worth laying out is my choice, and the random draw was made once (seed 1)
- **Seen on the way, not changed**: 45 cross-references lead from a verse to itself (21 of them with 5 votes or more). Every one is a range that begins at its own verse, such as Luke 6:20 to Luke 6:20–24, and is marked as coming from OpenBible unchanged; whether the source file has them was not checked. The graph never shows them, because references within three verses of the centre are skipped
- **Where it stands**: for about three verses in four an axis would show something, and something different from verse to verse; what it would show is near against far, not direction. Grouping is worth drawing only where many cross-references are shown, about a quarter of the verses. Nothing is decided and nothing in the reader has changed. The measuring script is not in the repository

**Sketches, then the first thing built: the words two verses share**
- **Two sketches shown in the conversation, not built**: Matthew 27:35 on an axis of the whole Bible, with the near verses enlarged below, which put the four Gospels side by side (the same arrangement as a synopsis of the Gospels, though it comes from the votes and nobody laid it out); and Romans 8:28, with one far link (Genesis 50:20) and a group of five letters that cite each other. Several ways to go further were discussed: the shared words, a strip beside the chapter showing how far each verse reaches, an axis for each kind of node, a walked path drawn on the Bible, and where each link comes from. Martin chose the shared words first
- **The idea**: 82% of cross-references have no person, place or event in common, so the graph says "429 votes" and nothing of why. Learning happens when two passages are compared, and the page sent the reader away to the other verse instead
- **Measured before building**, on all 343,510 cross-references against as many random pairs of verses (the same rough root and list of small words the code uses): counting every content word, 69% of cross-references share one, and so do 15% of random pairs, mostly "Lord" and "God". Leaving out the 17 roots found in more than 1,000 verses (behold, children, day, father, God, hand, house, Israel, king, land, Lord, people, say, shalt, son, thing, word): 60% against 5.6%, so a marked word is about ten times likelier to be a real link than chance. Leaving out every root in more than 300 verses: 43% against 1.6%, too much lost. The second was chosen
- **What was built**: under each cross-reference in the list, its words that the selected verse also uses are marked, with a line "Same words: parted, garments, cast, lots", or "No words in common: the link is in the meaning". Pointing at the cross-reference, in the list or the graph, marks the same words in the selected verse at the top. The API chooses the words (`focus.shared_words`, constants `SHARED_STOP_WORDS` and `COMMON_WORDS`); the page only marks them. The "How it works" panel says how words are matched and what is missed
- **A test found a fault in the first rule**: the root was cut only when four letters were left, so "loveth" was not matched with "love" or "lovest". Now three letters are enough, and a final "e" is dropped (love, loveth, lovest, loved, loves all become "lov"). The measurement above was run again with the new rule; the numbers given are the second run
- **Real answers**: Matthew 27:35 shares parted, garments, cast, lots, vesture with Psalm 22:18 and nothing with Psalm 22:16; Luke 23:34 is matched on parted, cast, lots but not on "raiment". Psalm 23:1 shares "shepherd" with John 10:11, Isaiah 40:11 and 1 Peter 2:25, and nothing with Philippians 4:19, which says "need" for "want". John 3:16 and 1 John 4:9 share love, begotten, world
- **A claim of mine corrected**: in the sketch of Romans 8:28 I said Genesis 50:20 had no word in common with it, a link of meaning only. It shares "good" ("God meant it unto good", "work together for good"), which is the point of the link
- **Checked**: 4 Python tests and 1 page test (142 and 23 in all, all passing). Seen by eye, local, at laptop width: the marks in the six cross-references of Matthew 27:35, and the marks in the verse at the top when pointing at Psalm 22:18 and Luke 23:34, cleared on leaving
- **Not checked, or not done**: not seen at phone width, where there is no pointing, so only the marks in the list show there; the verse at the top is out of sight once the list is scrolled down, so the marks there are seen only near the top of the list; how often a marked word is wrong was estimated against random pairs, not counted by reading; the full check was not run (the change adds two fields and moves no node)
- **Deployed** the same evening (revision `versenet-00024-jtz`). The site serves exactly the local page (same checksum), and the words online for Matthew 27:35, Romans 8:28 and Psalm 23:1 are the local ones, word for word. Not looked at online by eye: the page and the answers are the same as those seen locally
- **The verse out of sight, then fixed.** Pointing at a cross-reference marked the shared words in the selected verse at the top of the panel, but once the list was scrolled down that verse had gone off the top, so the two could not be read together, which was the point. Now a copy of the verse sticks at the top of the panel, above the list, once its text at the top has scrolled away (`pinVerse`, CSS `position: sticky`), and the shared words are marked there too. It shows only for a verse with cross-references, and goes when the text at the top comes back into sight, when another kind of node is opened, and in the other views of the panel (paths, search). On a phone, where nothing can be pointed at, it still keeps the verse in sight while the marked words of the cross-references are read
  - One page test added (24 in all): the verse is pinned with its name and escaped text, and not for a person or for a verse without cross-references. Seen by eye, local: at laptop width (Romans 8:28, pointing at Genesis 50:20 marks "good" in the pinned verse) and at the narrow width (Matthew 27:35 at the bottom of the list, Psalm 22:18 marking parted, garments, cast, lots); gone again at the top and on David's graph; no errors in the console. The pointing was done by script, not by hand. Deployed the same evening (revision `versenet-00025-hsb`); the site serves exactly the local page (same checksum). Only the page changed

**Going through the whole web page in the browser**
- **Asked by Martin**: leave the phone aside, but the web page in a browser must have no faults at all. So the online site was used in Chrome at laptop width the way a reader would, step by step, watching the page and its errors: opening it, choosing and moving between verses, the arrow keys, the chapter buttons and the links at the foot of a chapter, a person, a place, an event, "Show more", the trail, the browser's Back, search by name, by a line of scripture and by a misspelling, "Did you mean", the list of every verse naming David, "Read in context", "Connect to…" (David to Ruth), "How it works", a double-click on a word, and the arc diagram with its buttons. Most of it worked. Six faults were found, all fixed
- **1. A list of verses stopped the page on a narrow screen.** Opening an address such as `#verses/person/david_994` on a screen narrower than 860 pixels (a phone, or a narrow window) gave "Cannot read properties of null (reading 'type')" and the list never came. On a narrow screen the list opens with nothing selected, and the next line read the type of that nothing. Found in the narrow browser pane, not in Chrome: at laptop width it cannot happen, which is why it was not seen before. So reloading or sharing such an address on a phone did not work. Fixed in `readHash`, with a page test that fails on the page as it was
- **2. The address stayed bare.** Opened from the saved place, the page showed Psalm 2 and David but the address had no `#…`, so it could not be copied or shared until something was clicked. The address is now written as soon as the page opens
- **3. The search box kept old words.** After a search for "shepard" and going on to David's verses, the box still said "shepard". It now shows the words of the search on the left, or nothing, except while the reader is typing
- **4. "art" was marked as a shared word.** Psalm 2:7 and its cross-references were matched on "art" ("Thou art my Son"), the old form of "are". The old forms of be, do and have (art, wast, wert, wilt, dost, didst, hadst, canst and the like) are now small words. Measured again on all cross-references: 59.8% share a word against 5.6% of random pairs, the same as before to one decimal; the numbers written earlier stand
- **5. People and places were introduced in mid-sentence.** David's "About" began "beloved, the eighth and youngest son of Jesse". It is not cut short: the descriptions come from Easton's Bible Dictionary, which writes "DAVID, beloved, …", and the name was taken off at import. 172 of the 219 descriptions begin in lower case or with a bracket (88 people, 84 places: Aaron, Abraham, Jerusalem, Corinth…). The name is now put back in front when it is missing ("David, beloved, …"; "God (A.S. and Dutch God), …"), in `focus.with_headword`. The data is unchanged
- **6. The arc diagram's slider showed the wrong number.** At verse level the diagram counts verse pairs with a fifth of the votes on the slider (300 means 60), and the line under it said 60, but the number beside the slider still said 300. It now shows the number in use
- **Seen and left**: the event "The Transfiguation" is spelled so in the source, as written in round 8. Isaac's description begins with the meaning of another entry ("laughter. (1) Israel, or the kingdom of the ten tribes"): Easton's text, not checked further
- **Checked**: 3 Python tests and 1 page test (145 and 25 in all, all passing); the full local check passed in 107 seconds with every count as before. Each fault was seen fixed in the local page: the address on opening, the box after a search, Psalm 2:7 now matched only on "begotten", David's and other introductions, the slider at 300 and 60. In the narrow browser pane the whole way that had stopped now works: the foot-of-chapter links, the left arrow, David's 150 verses, "Read in context", David under Psalm 23 and his "76 Psalms". These steps were driven by script in the page, the earlier ones by clicking in Chrome. Deployed the same evening (revision `versenet-00026-7qj`): the reader and the arc diagram online are the local files (same checksums), David's introduction begins "David, beloved", and Psalm 2:7 is matched on "begotten" only
- **Then checked online, as Martin asked**
  - **The full online check passed**, in 1,459 seconds, with every count as in the local run and the last online run (people 228 / 1,797 / 1,035, places 303 / 651 / 263, events 409 reached, 25 uneven steps, 21 names whose first result is another). A person's graph took 0.96 s at the median. One request took 20.6 s (Zaccur), the next slowest 2.0 s: a single delay, not looked into
  - **The online page gone through again in Chrome**, at laptop width: the page opened on the saved place with its address written; John 3:16, Matthew 27:35 with its shared words and the verse pinned above the list, David with "David, beloved", Bethlehem, the Transfiguration, search for Mary, "shepard" with "Did you mean", David's 150 verses with the search box empty, the path from David to Ruth, Psalm 2:7 matched on "begotten", a double-click on "shepherd", "Show more", the trail, Back, "How it works" opened and closed with Escape, the right arrow key. Then by real clicks: Romans 8:31 and 8:28 in the text, the James 1:12 node, a card in the list, typing "Nicodemus" and choosing it from the suggestions (the box empties), typing "约 3:16" (John 3:16), choosing Ruth in the book list. No error in the page at any step. A first click on Romans 8:28 did nothing; the second did, and a first click on 8:31 worked at once, so it was the tool clicking while the page scrolled, not the page
  - **At phone width, online**: Chrome's window could not be made narrower, so the online site was loaded in a 400-pixel frame inside the page. There the address `#verses/person/david_994`, which had stopped the page, opened the 150 verses; a verse opened the panel from the bottom and the close button shut it; Matthew 27:35 pinned the verse at the top of the panel with the shared words marked; search worked. No errors. A frame is not a phone: touch was not tried

**Tidying the repository**
- **Asked by Martin**: organize the project. The layout itself was sound (`src/`, `tests/`, `tools/`, `docs/`); what confused was what had gone out of date, and loose files
- **README rewritten.** It is the first page anyone sees on GitHub, and five of its links led nowhere (`docs/features/cross_reference/…`, `search.html`), it described the search page and the Q&A endpoint removed on 2026-11-17, gave 395 events (416 now), and did not mention the reader or the focus graph at all. Now one page: what it is, what it can do, the data and where it comes from (counted again: 43,912 nodes, 433,245 relationships), how to run it, where things are, the documentation. Every link checked
- **Removed**: `src/cross_reference/api/disambig_snippet.py`, a fragment of an old query that nothing imports (with `git rm`, so history keeps it). Outside git, from Martin's computer only: a stray `_build/` at the root (a documentation build in the wrong place), an empty `notebooks/` folder, and `_extractBio_fix.txt`, a note from April
- **`pyproject.toml`** now lists `certifi`, as the requirements files already did
- **Documentation contents**: the retired Q&A page sat among the working features. It now sits with the 3D experiment under "Retired and experimental"; the file did not move, so every link to it still works
- **Left as it is, on purpose**: `tools/` was not split into folders, because the scripts import each other and `CLAUDE.md` and `docs/tools.md` give their paths in the commands to run; the package name `cross_reference`, though it names only the project's first part, because renaming it touches deployment, tests and every document. `docs/report.md` is out of date and is a task of its own
- **Checked**: the documentation builds (one warning, about highlighting Cypher, which was there before); 145 tests pass

**The project report rewritten**
- **Asked by Martin.** `docs/report.md` was from October and described Milestone 3: a search page that no longer exists, a Q&A feature since removed, everything run on one computer, 256,648 cross-references. It said nothing of the reader, the focus graph, Connect to…, the deployment or the checking
- **Kept**: the course's structure (vision, background, ethical considerations, success criteria, approach, results, future work, conclusion), the advisor and evaluator, and the **four success criteria exactly as agreed**, with their results brought up to date. The reader, the focus graph and Connect to… were not in the original plan, so they are given a section of their own ("Beyond the original criteria") instead of new criteria written after the fact
- **New**: the rules of the focus graph for each kind of node; the architecture as it runs now (Cloud Run, AuraDB, the keep-alive, GitHub Pages); the way of working (measure before adding, check on all the data, use it as a reader would, say what was not verified) with the ideas dropped after counting; an evaluation from measurements on all the data, each from this log; the question of whether the picture is decoration, stated as open; future work from the research question
- **Ethics, brought up to date**: the site is now online, so privacy says what Cloud Run's request logs keep (the words of a search, since a search is sent in the address); writers are labelled tradition; the data faults and how they were found
- **A reference corrected**: the course book was cited as "Croegaert, A. (2011). *Shaping a digital world*". The book is by Derek C. Schuurman (IVP Academic, 2013), from my own knowledge and not checked against a library record; Martin should confirm it against the copy used in the course
- **Checked**: every number was taken from this log or from `reader.md` and `search.md`, and three of my first sentences were narrowed on reading them back: all 21 names whose first search result is another had been called "looked at" (15 were, in round 5); the import time was given as current (it was measured at Milestone 3 only); the agreement with the advisor was dated (no date is recorded). The documentation builds. Not read by the advisor

---

## 2026-11-30 · The site was down

**Back after nine days: every address of the online site answered 503**
- **First cause: the Google Cloud billing account had been closed.** The Cloud Run log said "The request failed because billing is disabled for this project"; the project was still linked to its billing account, but the account itself was not open. Why it closed is not known here. Martin reopened it
- **Then still 503, for at least seven minutes after billing was back.** The service reported Ready, yet 12 requests out of 12, five seconds apart, were refused in about 0.1 s, and none of them appears in the service's log: they were stopped by Google before reaching the code. A new revision with the same image and the same settings (`gcloud run services update versenet --region us-central1 --update-labels restarted=2026-11-30`, about 20 seconds, no rebuild) fixed it at once: 6 of 6 health checks answered 200 and reached the database. Revision `versenet-00020-r7j`
- **Second cause: the Aura instance had paused.** Its address did not resolve at all ("DNS name does not exist"), and I took that to mean the instance had been deleted. **That was wrong**: the console showed it there, paused. While paused its address is withdrawn; on 2026-11-16 the address resolved because the instance was already resuming. Resumed by Martin. With the saved login it answers with 43,891 nodes, which is the 43,896 copied on 2026-11-16 less the 5 possessive places removed in round 4, so nothing had to be copied again
- **Keeping it from pausing again: `.github/workflows/keep-alive.yml`.** Once a day (13:00 UTC) GitHub asks the deployed `/api/health`, which runs one query on the database, so the instance is used every day. It counts as success only when the answer says `"neo4j": "connected"`, because `/api/health` answers 200 even when the database is unreachable. Checked on the real answer and on three failing ones (the database down, Google's 503 page, no answer). [Deployment](guide/deployment.md) says what it is for and what is not known
- **A baseline first: the full local check, before anything was changed.** All checks passed, in 172 seconds. Every count is the one written on 2026-11-18: people with 1–2 nodes 228, places 303, people with 7 or more 1,034; 2,534 key verses in 977 chapters; 22 uneven before/after steps. One number moved: names whose first search result is something else, 20 to 21. The 21st is the Jacob of Matthew 1:15, named in two verses, who now comes after "Jacob (Israel)": the change made in round 7, which was not recounted then. The slowest requests were the names starting with A, asked first while the database's cache was cold, which is also why the run took 172 seconds and not about 120
- **The Aura password is changed at last.** It was pasted into a chat on 2026-11-16, and that chat was later shared by link. The Aura console has no button for it: "Recover Database Credentials" only links to a page that suggests creating another user or cloning the instance, and `ALTER CURRENT USER SET PASSWORD` typed into the console's Query tab was refused (`42NFF permission/access denied`). Most likely the console connects as the person signed in to the website, who has no database password; that was not checked. New script, `tools/change_aura_password.py`: it connects as the database user in `.env.aura` (the server confirms it is `2657bd1b`), asks for the new password twice without showing it, changes it, connects again with the new one, and only then replaces the password line in `.env.aura` and `cloudrun.env.yaml`. It never prints a password and writes no backup, since a backup would be one more file holding one. Run by Martin in his own terminal: it worked first time, so AuraDB Free does allow a user to change their own password, from a driver
  - Before it touched anything real, its file handling was tried on fake files shaped like the real ones: only the password line changes, Windows line endings and every other line are kept, the YAML still reads, and passwords that would not fit in both files (spaces, quotes, under 12 characters) are refused
- **Not verified**: whether Aura counts a read as use is not known, so the keep-alive may not keep the instance awake; that takes a week to see. Run once by hand on GitHub after the push: success in 8 seconds, log "attempt 1: {"status":"ok","neo4j":"connected"}". After the redeploy the online page John 3:16 was looked at, not only its answers. That the old password no longer works was not tried: only the shared chat holds it
- Tests: unchanged, 135 in Python and 18 for the page, all passing

**Using it as a reader would: round 8 (as the professor would open it first)**
- **Method**: a fresh browser, no saved place, a laptop-sized window, and the passages a first visitor is likely to try. The home page (John 3:16) is right. Then Matthew 27:35, "And they crucified him": **no Jesus, no Golgotha, no event**, only six cross-references. The verse says "him", and the rule that adds the people of a scene works only through an event
- **Counted on every narrative book**: whole runs of chapters have no event at all. Matthew 15–28, Mark 7–16, Luke 10–24, John 7–21, all of Ruth and Esther, Numbers but one chapter
- **First explanation, wrong**: the events come from the Theographic Bible Metadata (Robert Rouse, the data behind viz.bible; github.com/robertrouse/theographic-bible-metadata). Its current file has 501 events, the database 395, and the missing ones are exactly eventID 398 to 511. That looked like the import stopping part way, as with the places in round 1 of 2026-11-17, and I said so. A repair script written on that idea stopped itself: it first checks that the 395 events already here are identical in the source, and 220 details were not (dates a year apart, other lengths, other links)
- **What it is**: every version of the source file in its history was compared with the database by record id. The database is exactly the version of **2023-12-15**: 395 events, not one difference. Nothing was lost in the import. The author has added events since, in story order:

| Source version | Events | The 395 already here |
|---|---|---|
| 2023-12-15 | 395 | identical: this is the database |
| 2024-03-26 | 402 | identical |
| **2025-04-26** | **416** | **identical** |
| 2025-04-29 | 418 | changed ("Acts date shift, minus 3 years") |
| 2026-11-28 | 501 | 220 differences, six titles corrected; the Last Supper, the crucifixion, the resurrection and Esther exist only from November 2026 |

- **Decision (Martin)**: take only what changes nothing already here, the version of 2025-04-26: 21 events, the middle of the Gospels from the Tradition discourse (Mark 7) to the Light of the World discourse (John 8): Peter's confession, the Transfiguration, the Good Samaritan, the Lord's Prayer, the woman caught in adultery. New script `tools/fix_missing_events.py`, same form as the repairs (preview by default, backup, safe to run twice), pinned to that version so a later change upstream cannot change what it adds; it stops if any existing event differs. Applied to the local database: 21 events, 462 DESCRIBES, 33 PARTICIPATED_IN; run again, "nothing to fix"
- **Measured, local, before and after**: events 395 → 416, reached by walking 388 → 409; verses with no event 17,714 → 17,252; people whose graph has 7 or more nodes 1,034 → 1,035; uneven before/after steps 22 → 25 (more events in the year AD 29, told in parallel). Full check passed, 110 seconds; 135 tests and the 18 page tests pass. Seen by eye: Matthew 17:2 ("And was transfigured before them") now shows the Transfiguration with Jesus, Elijah and Simon Peter as people in the scene, where before it had only cross-references
- **What it does not fix**: Matthew 27:35 still shows no Jesus. The passion, the resurrection, Esther, Ezra and Nehemiah need the November 2026 version, and taking it means accepting its 220 changes to events already here. Titles are the source's own, so one new event is spelled "The Transfiguation"
- **Two small things seen on the way, then fixed**
  - **The underline of a name took in the punctuation after it** ("Nicodemus,", "God:"). The data puts it inside the link. Counted on every link in the text before choosing a rule: 19,605 of 40,710 end in punctuation, and it is only ever one of `, . : ; ? !` (12,335 commas). 18 more end in a curly apostrophe, "Moses’ face": a possessive, part of the name, so it stays underlined. The page now underlines the name and writes those six marks after it. The data is unchanged
  - **An address typed as `#John.3.16` was ignored** and silently opened the last place read: the page knew only `#John.3/verse/John.3.16`. A verse's own id now opens that verse in its chapter
  - Two page tests added, one for each; both fail on the page as it was and pass now. Seen by eye, local: opened at `#John.3.16` with Genesis 1 as the saved place, it shows John 3:16; "Nicodemus" is underlined without its comma, and selecting him still lights all three of his mentions in John 3. Page tests 18 → 20
  - **Deployed** (revision `versenet-00022-ctx`, the second deploy of the day: only the page changed, no data). The site serves exactly the local file (same checksum), with `no-cache`. Seen online in Chrome: with Genesis 1 as the saved place, `#John.3.16` opens John 3:16, and "Nicodemus" and "God" are underlined without their comma and colon. The online full check was not run again: the API is the same code that passed it an hour earlier
- **Online**: the first online full check, started right after the deploy, was void: 427 of its chapters did not load in its first minutes, and the service logged none of those requests, the same sign as the 503s of the morning. It was stopped. Then the 21 events were added to AuraDB with the same script (its preview agreed with the local one exactly; run again, "nothing to fix"); no deploy is needed, the API reads Aura directly. Matthew 17:2 showed the Transfiguration online at once
- **The online full check, run again: all checks passed**, in 1,495 seconds. All 1,189 chapters read, and every count equals the local run: people 228 / 1,797 / 1,035, places 303 / 651 / 263, events 409 reached, 25 uneven steps, 21 names whose first result is another. This is the first online full check since round 2. Online a person's graph takes 0.96 s at the median with six requests at once (0.72 s in round 2); the slowest single request was 7.0 s

**Who wrote it: measured as a node, built as a line**
- **Asked by Martin**: what do I think of the focus graph now? Six graphs were read with their reasons (David, Ruth, Bethlehem, Romans 8:28, Psalm 23:4, David Kills Goliath). The choosing holds up: Romans 8:28 → Genesis 50:20 ("ye thought evil against me; but God meant it unto good"), Genesis 22:2 → John 3:16 and Hebrews 11:17, David → Saul, Jonathan, Jesse, Solomon. The weak points are data: Psalm 23:4 shows six verses and no one; Romans 8:28 shows verses and God; Bethlehem shows Elimelech, Mahlon and Dodo (named twice) but not Rachel or Naomi
- **Found on the way**: the data has `(:Person)-[:WROTE]->(:Chapter)` for **1,132 of the 1,189 chapters** (39 people), and nothing in the reader used it. The 57 chapters without a writer are all psalms with no heading. Mark's writer is the node "John Mark", not the apostle
- **Many are traditions, not statements of the text**: Moses for Genesis to Deuteronomy and for Job; Jeremiah for 1–2 Kings; Samuel for Judges and Ruth; Ezra for 1–2 Chronicles; Mordecai for Esther; Paul for Hebrews; Nathan, Samuel and Gad together for 2 Samuel. I tried to tell automatically which books name their own writer, by looking for the writer in each book's first verses: it does not work, because the text data has no psalm headings ("A Psalm of David" is not in Psalm 23:1) and a name in the first verse is not a claim of authorship (Joshua 1:1)
- **Measured before building**, on every verse through the API (31,089 graphs; 13 requests failed): 12,206 graphs show no person and 4,741 only God. Adding the chapter's writer would give **27,899 graphs (90%)** a new node, 16,011 of them graphs that had no one or only God; 82% have a free place, 7% would push a node out
- **Why it was then not put in the graph**: that 90% is the problem. The writer belongs to a book, not to a verse: all 1,533 verses of Genesis would show the same Moses. The rules rank people rarest first precisely to push down names that are everywhere (God, 8,594 verses); by the same reasoning the writer of a book is the least particular node any of its verses could show. Martin agreed to show it as context instead
- **What was built**
  - Under a chapter's title: *Traditionally attributed to David* (2 Samuel: *Gad, Nathan and Samuel*). The name is a link like any underlined name. The chapter endpoint returns `writers`
  - Under a person's name: *By tradition the writer of Romans, 1 Corinthians, …* (Paul, 14 books), *76 Psalms* (David), *Proverbs 30* (Agur). Each opens the book where the person's part begins, and the person stays in focus. The person endpoint returns `center.wrote`, grouped by `focus.written_books`
  - Every writer is called "traditionally attributed", rather than sorting the books into "stated" and "tradition", which would be deciding questions of interpretation; the "How it works" panel says so, with examples. A first sorting into three groups (the book names its writer; the person is in the book but the writing is tradition; anonymous) was drafted and is kept among the questions for the professor, not in the page
- **Checked**: 3 Python tests (the grouping by book and Bible order; the endpoint gives each writer once, and none for an anonymous psalm) and 2 page tests (both lines, links, escaping). Real answers: Psalm 23 David, Psalm 100 none, Proverbs 30 Agur, Mark John Mark; Paul 14 books, Moses the five books, Job and Psalm 90. The focus graphs are unchanged: the full local check passed in 129 seconds with every count as before (people 228 / 1,797 / 1,035, places 303 / 651 / 263, 409 events), and a person's graph still takes 0.06 s at the median. Seen by eye, local: both lines, at laptop and phone width; selecting "David" under Psalm 23 opens David, and his "76 Psalms" opens Psalm 2 with his name lit under its title. (The data gives Psalm 2, which has no heading, to David, following Acts 4:25)
- **Deployed** on 2026-12-01 (revision `versenet-00023-dw4`). Aura already had the `WROTE` relationships, so no data was copied. The site serves exactly the local page (same checksum), with `no-cache`, and every answer asked online is the local one: Psalm 23 David, Psalm 100 none, Psalm 2 David, Psalm 90 Moses, 2 Samuel 1 Gad, Nathan and Samuel, Proverbs 30 Agur, Mark 1 John Mark, Hebrews 1 Paul; Paul 14 whole books, David 76 of the 150 psalms from Psalm 2, Moses the five books, Job and Psalm 90. Seen online in Chrome: "David" under Psalm 23 opens David, his "76 Psalms" opens Psalm 2 with David still in focus and lit under its title, and Paul's 14 books fit on two lines
- **The online full check, run after the deploy: all checks passed**, in 1,456 seconds. All 1,189 chapters read, and every count is the one of the last online run: people 228 / 1,797 / 1,035, places 303 / 651 / 263, events 409 reached, 25 uneven steps, 21 names whose first result is another. A person's graph still takes 0.96 s at the median online, so the extra line in the person query costs nothing that can be measured. The check does not look at the writers themselves; those were asked by hand, as listed above
- Tests: 135 → 138 in Python; page tests 20 → 22

---

## 2026-11-20 · Looking at the page

**Finishing and checking: the first time the page was looked at as a picture**
- **Why only now**: through rounds 2 to 7 every screenshot of the local page timed out, so each change to the page was checked by reading its structure (which elements exist, what text they hold) and never by eye. Each of those entries says so. Today a screenshot of the deployed site worked, and the views added in those rounds were looked at one by one: a verse, Elijah, the search for "Mary", a line of scripture, a misspelling, a path, the list of David's verses, the help panel, and three phone-sized frames
- **What looked right**: the mark beside key verses, the dashed lines and their legend, the line that says which Mary, the small row of names above a line of scripture, "Did you mean", the cross-reference pairs in a path, the verse list, the help panel
- **What was wrong, and could not have been seen in the structure:**
  - **A label ran off the edge of the picture.** "Matthias replaces Judas", on the right of Mary's graph, was cut by the frame after "J". Labels were cut at 24 letters wherever they stood, but a label at the far right has room for about 14. Measured on the page: letters are 5.2 to 6.7 units wide. Now each label is fitted to the room between its start and the edge; a verse that does not fit is written short ("1Cor 15:55", which keeps chapter and verse) and anything else is cut with a mark. The picture is also 600 units wide instead of 560, which gives the two sides about three letters more
  - **"also called mother".** Under "Mary (Mother of Jesus)". Round 3 had already found that the data's `alsoCalled` holds common nouns and filtered them from the search results; the title of the panel was not filtered. One function now serves both
  - **A path was titled "Elijah → John".** Which John? The ends of a path now use the title when there is one: "John the Baptist"
  - **A misspelling opened a stranger.** "shepard" showed "Did you mean Shepherd?" on the left and, on the right, the graph of Shear-jashub, the first of the close spellings. When there are only close spellings and a suggestion, nothing is opened
  - **The trail kept growing across searches**: "John 3:16 › Elijah › Mary › Psalm 23:1 › Shear-jashub › David" after four unrelated searches. The trail is the way from node to node; a new search now starts it again
  - **On a phone, a search opened the panel over its own results**, because the best match is opened straight away. On a phone it no longer is
  - **Opened straight on a search, the book and chapter boxes said "Genesis" and nothing.** They now always say where the reading is
- **Kept from happening again**: three page tests added (a label never passes the edge and a verse keeps its numbers; only close spellings open nothing; the frame in the HTML and the size the script draws in must agree, since they are written in two places)
- **Seen after deploying**: all seven looked at on the deployed site and right. Mary's label reads "Matthias replaces…" inside the frame; her title no longer says "also called mother"; the path is "Elijah → John the Baptist"; "shepard" opens nothing; the trail starts again; on a phone-sized frame the results of a search are not covered and the boxes say John 3
- **One more, found by that look: the browser showed the old page after the deploy.** The first visit after deploying still drew the picture 560 wide and cut the label, while the title was already corrected: an old page with a new API. The server sent the page with no instruction about keeping it, so the browser decided for itself. The pages are now sent with `Cache-Control: no-cache` (keep a copy, but ask first). The cost is that the page, about 80 KB, is sent on every visit. This one needs one more deploy, and the first load after it may still be the old copy
- **Not verified**: a real phone is still untried: the frames were 390 pixels wide on a laptop
- Tests: 134 -> 135 in Python; the page's own tests 16 -> 18

---

## 2026-11-18 · The people a person is named with

**Using it as a reader would: round 7 (who are the 1,271 people with almost nothing to show?)**
- **The question**: after round 6, 1,271 of the 3,060 people still opened with one or two nodes, and 793 of the 1,217 places. Round 6 guessed why and wrote "that has not been checked". This round checked
- **What they are**: 1,132 of the 1,271 are named in a single verse and 136 in two. 732 showed nothing but their verse; 504 a verse and a relative. All 793 places are named once or twice, and 791 showed only the verse. So the guess was right about who they are
- **But it was wrong that nothing more could be shown.** Of the 621 people with one verse and no family, event or place, 579 are named in that verse beside someone else (a person named once has four others beside them on average). The person graph had never used "named in the same verse". The place graph has had it since the first day (the people who belong to a place); a person did not
- **And that gap was not only in obscure people.** David's graph had no Saul and no Jonathan. Elijah's had no Ahab. Esther's had no Mordecai. Paul's had no Barnabas. They are joined by no family link and often by no shared event, only by standing in the same verses again and again
- **New group for a person: "Named together"**, ranked by the same score as people at a place (the count, weighed by the share of the other person's own verses):

| Person | Named together, best first |
|---|---|
| David | Saul (111 verses), Solomon, Jonathan, Abner, Joab |
| Elijah | Ahab, Elisha, Jesus, Baal, Jezebel |
| Esther | Mordecai, Haman, Hatach, Ahasuerus |
| Paul | Barnabas, Jesus, Silas, Timotheus, Apollos |
| Daniel | Azariah, Shadrach, Meshach, Arioch, Belshazzar |
| Ruth | Naomi, Boaz, Orpah |

- **Once is enough only for a name that appears once.** The floor is two shared verses, because once can be chance. For someone named in a single verse the floor is one, and the reason says "Named in the same verse"
- **Sharing out the nine places changed, and something was given up.** A person now starts from 2 events (it was 3), 2 key verses, 2 relatives, 2 people named together and 1 place. David shows Reign of David, David Kills Goliath, two verses, Jesse, Solomon, Saul, Jonathan and Jerusalem; **Death of David is no longer among the nine** (it is there with "Show more"). The group added in round 6, people joined only by cross-references, now has no place by right and fills what is free: it still appears for Elijah and Esther, and no longer for David. What the text says outright comes before what the cross-references suggest
- **For a place: the places named in the same verses**, only where the graph has room. Accad is named once, with Babel, Erech and Calneh
- **Measured on every person and place linked in the text** (4,277, in the browser, before and after):

| Graphs with | People before | People after | Places before | Places after |
|---|---|---|---|---|
| 1-2 nodes | 1,271 | **228** | 793 | **303** |
| 3-6 nodes | 1,307 | 1,798 | 254 | 651 |
| 7 or more | 482 | 1,034 | 170 | 263 |

  - No graph has fewer nodes than before; no request failed; no graph shows a node twice or its own centre. Slowest request 0.5 s
  - The 228 and 303 that remain are named alone in their verse, or named twice with nobody twice beside them (Potiphar: two verses, and no one else in both)
- **A search for "Jacob" opened the wrong Jacob.** Found while reading the lists: the patriarch is stored with the name "Israel" and the title "Jacob (Israel)", so "Jacob" matched a Jacob named in two verses first. A title that begins with the typed name now counts as that name; "Jacob (Israel)", 1,009 verses, is first. This also means round 5's list of 44 well-known people used the wrong Jacob; its totals were not recomputed
- **Not done**: the full check has not been run online since round 2; drawing and layout are still checked by hand
- Tests: 127 -> 134 (the floor for a name that appears once; David's company on the real counts; how the free places are shared for Elijah and for David; places beside a place)

---

## 2026-11-17 · After the repair: measuring again

**What I did**
- Ran `tools/fix_missing_mentions.py` on the local database and on AuraDB: 1,280 `MENTIONS` relationships restored from the links in the verse text (1,237 to places, 43 to people). Places with at least one verse: 992 -> 1,260 of 1,274
- Deployed, and split the personal notes into their own page ([Personal log](devlog-personal.md))
- Repeated yesterday's measurements, because they had been made on data that lacked 273 places

**Every place and every person again**

| | Before the repair | After |
|---|---|---|
| Places that open empty (of 1,223 linked in the text) | 265 | **0** |
| Places showing 7 or more nodes | 85 | 170 |
| Places with people named alongside them | 204 | 257 |
| People showing 7 or more nodes (of 3,058) | 307 | 377 |
| Events with at least one place (of 395) | 220 | 236 |

- Still "not found": the 4 links in the text that point to a slug with no node (two daughters of Lot, Timna, Vale of Succoth)

**The place score, measured again: same conclusion**
- Places with anyone named alongside them in 2+ verses: 219 -> 273. With more than 5 such people, where the order decides what is shown: 32 -> 38
- The test set did not grow: still 7 places and 38 people, because none of the restored places has anyone recorded as born or buried there

| Ranking | Pairs in the right order | Top 5 |
|---|---|---|
| Count only | 0.60 | 0.75 |
| Share only | 0.58 | 0.44 |
| Count x share^(1/3), +5 (the one used) | 0.66 | 0.77 |

- **A correction to yesterday's table**: it gave 0.80 for "count only, top 5". That number depended on the order in which tied people happened to be listed. With ties broken at random and averaged it is 0.75. The conclusion is unchanged: share alone is clearly worse, and count versus the combined score cannot be told apart on 7 places

**"Slow for common names": there was nothing to fix, and my guess was wrong**
- Yesterday five people with common names (Zechariah, Azariah, Michael...) took about 1.7 s, and I wrote that the likely cause was the check for the best-known bearer of a name
- Measured properly today, one request at a time over all 3,058 people: median 30 ms, 99% under 50 ms, and those five take 25-29 ms like everyone else. The slowest two (about 0.6 s) are unrelated one-off pauses
- What happened yesterday: six requests were running at once and five of them stalled at the same moment, for the same 1.7 s. That was one pause of the server, not five slow queries. The names were common only because the genealogies in Chronicles list them together
- **Lesson**: five slow requests with the same duration are one event, not five. Time things one at a time before explaining them

**The 24 uneven steps between events: looked at, and left as they are**
- Yesterday: for 24 steps, A's "after" is B but B's "before" is not A. (Today's check walked from event to event and reached 261 of the 271 scenes; among those it found 18, so the figures below describe those 18)
- **Cause**: it is not a bug. It happens where two tellings run in parallel and then join. In 3 BC Matthew tells the wise men, the flight to Egypt and the return; Luke tells the birth, the circumcision and the presentation. Both lines lead to the same next event ("Jesus as a child in the Temple"), so that event has two events before it and can show only one. There are 11 such joining points, and they account for 13 of the uneven steps; the rest come from the same cause at a change of year
- **Why not put all events in one line**: that would make every step even, but inside 3 BC the data cannot say whether Matthew's events or Luke's came first. Its own order puts "Joseph and Mary return to Nazareth" directly before "Birth of Jesus". An even walk that states a wrong order is worse than an uneven one that does not
- **Decision**: no change. The trail above the graph already takes the reader back exactly the way they came. Only 9 years have events told mainly in different books (the infancy years, AD 26-29, and AD 49), so this is confined to the Gospels and one step in Acts
- **What would fix it properly**: a harmony of the Gospels, an order of events across the four books made by a person. That is data to add, not a rule to write

**The full check is now one command**
- The four full checks of the last two days were run by hand, in the browser. They are now `tools/check_all.py`: it reads every chapter through the API, collects every name a reader can select, asks for the focus graph of each person, place and event (and, with `--verses`, each verse), and counts
- It fails on things that are always wrong (a name that opens "not found", an empty person or place, a node shown twice, a graph containing its own centre, an event "before" that is later) and prints the rest for a person to judge: how many nodes the graphs show, the slowest requests, the uneven steps
- It needs only Python, no database password, and works on the local API or the deployed site (`--online`). From now on a rule is not "done" until this has been run

**Four names that opened "not found"**
- Four link targets in the verse text are misspelled in the base data, in 14 verses: the two daughters of Lot (`daughter_of_lot_-_older_985` for `daughter_of_lot_older_985`), Timna (`timna_2859` for `timna_2860`) and the valley of Succoth in Psalm 60:6
- Each correct node was checked by hand before writing the fix: same name, and Timna's node was already linked to the same two verses
- `tools/fix_dead_links.py` corrects the 14 texts and adds the one missing relationship. Like the other repair scripts: preview by default, backup first, safe to run twice, local and AuraDB. Applied to both
- **First real runs of `check_all.py`, local and online: all checks passed.** 3,060 people, 1,222 places and 388 of the 395 events, no faults, no empty graph, and the same node counts on both, so the two databases agree. Local: 52 seconds, median 0.04 s per request. Online: about 10 minutes, median 0.7 s per request with six running at once

**Connect to…: the path between two nodes**
- **Why**: the focus graph shows what is around one node. The question only a graph can answer is how two nodes are joined: Ruth to David is Ruth, mother of Obed, father of Jesse, father of David. It is also the first step toward the project's stated goal of questions like "who is connected to David"
- **What it gives**: a line of descent when one person descends from the other; the shortest connection through family and shared events; and the most-cited verses naming both. `GET /api/path?a=person:Ruth&b=person:David`, and **Connect to…** under every title in the reader. Either end can be a person, place, event or verse
- **How**: the story graph without verses is only 4,866 relationships, so it is read once, kept in memory, and searched breadth-first in Python (`paths.py`). About 45 ms a request
- **The first version returned junk, and each rule comes from a case I saw**:
  - Abraham to David came back as 12 steps through "Israel died in Egypt, birthplace of Aaron". Places are hubs (26 kings died in Jerusalem), so a place may end a path but not bridge a long one; two people born in the same town are still shown
  - That 12-step route stood beside the real 13-generation line. A second route is now shown only if it saves at least 2 steps
  - Nothing passes through God, as in the focus graph
- **Then checked on every pair among the 80 most-named people (3,160 pairs)**, before calling it done: no errors, but a third of all pairs were joined only by chains of 11 steps or more (Jesus to Samuel: 29, through genealogies and marriages). True, and meaningless. So chains over 6 steps are not shown; the page says how far apart the two are instead

| Result on 3,160 pairs | |
|---|---|
| A path is shown | 691 (22%), 358 of them a line of descent |
| No chain, but verses name both | 111 |
| Nearest chain longer than 6 steps: said, not shown | 1,080 |
| Nothing recorded | 1,278 (40%) |

- **Reading that honestly**: for most pairs of famous people the answer is "no close connection recorded". The feature is only as good as the family and event data, which is thin outside the genealogies: Rahab to Jesus gives nothing, though Matthew 1:5 puts her in his line
- Tests: 75 -> 91
- Deployed and checked online: Ruth to David and Goliath to Solomon give the same answers as locally
- Finished afterwards: the limits (6 steps, 2 steps saved) are now read by the "How it works" panel from the code, like every other number; and the endpoint has tests through the web server

**The question-answering panel is retired**
- **What it was**: a question box on the old search page, built in April for Milestone 3. It took a free-text question, guessed the names in it, and returned evidence with confidence scores (`POST /api/qa/ask`)
- **Why remove it**: the questions it was best at ("How is Moses connected to Jesus?") are now answered exactly by **Connect to…**: two nodes are chosen, not guessed from a sentence, and the answer is the chain itself. Two answers to the same question, one of them a guess, is worse than one
- **What was removed**: the panel from `search.html` (156 lines), the endpoint and its code from `server.py` (about 690 lines; the file goes from 1,690 to 1,000), and its 5 tests. Nothing else in the server used that code: checked by removing it and looking for names that had become undefined (none), then running the tests
- **What is lost, honestly**: free-text thematic questions ("What does the Bible say about mercy?"). The reader's search finds the verses; nothing composes an answer any more
- The [Q&A page](features/qa.md) is kept as a record of the milestone, marked retired. The introduction, architecture and API pages were brought up to date; they still described the project as it was before the reader
- Tests: 91 -> 89 (5 removed, 3 added: two for the path endpoint, one that the old endpoint is gone)

**The old search page is retired too**
- **What it was**: the dark search page from early November, at `/search`. Once the reader had search built in, nothing linked to it any more
- **Why remove it**: it was a second, older way to do what the reader does, in a different style, and its front page still said 256,648 cross-references (there are 343,555). Anyone opening it would take it for another project
- **What was done**: `/search` now redirects to the reader, and `/search?q=Moses` opens the reader with the results for Moses, so old links still work. `search.html` (951 lines) is deleted
- **What is lost, honestly**: the unfiltered profile of a person (every relationship, where the reader shows about nine), the profile page of a book, and the panel for choosing among people with the same name
- **What was kept on purpose**: the endpoints behind those profiles (`/api/entity/...`) and their tests. Checked first: neither the reader nor the arc diagram calls them. They stay because a "show all" view in the reader would need exactly them; if that is never built, they are the next thing to remove
- Tests: still 89 (one rewritten: the old address must lead to the reader)

**Using it as a reader would: round 1**
- **Method**: no new feature. Open the reader, use it as someone reading the Bible would, and for each thing ask what it is for and whether it serves that person. The reader has two users: me, reading in English with Chinese as my first language, and someone seeing it for the first time
- **The biggest gap found: typing "John 3:16" did not go to John 3:16.** It searched for the words and returned John the Baptist and 3 John. For a Bible reader that is the first thing anyone tries. Now a typed reference goes straight there: `John 3:16`, `Jn 3`, `1 Sam 17:49`, `Psalm 23`, and in Chinese `约翰福音 3:16`, `约 3:16`, `诗篇 23`, `约3章16节`. It also works as the other end of **Connect to…**
  - A name alone ("Ruth", "John") may mean the person, so it is offered as "Go to" in the suggestions and never jumped to
  - Checked on 95 written cases, including ones that must not be read as references ("David", "7 years of plenty", "3rd Tour of Galilee", "John 99")
- **The person or place in focus is highlighted in the text.** Selecting Boaz while reading Ruth 4 now marks every place the chapter names him. Before, the two halves of the screen did not talk to each other
- **Up and down arrows move the selected verse**, so a chapter can be walked verse by verse without the mouse
- **"Waking the server…"** is shown when the first load takes more than a second. Online, the first visit after a pause showed an empty page for several seconds, which is exactly what a first-time visitor sees
- **The browser tab says where you are** ("John 3:16 — VerseNet"), so history and several open tabs are usable
- **"Psalm 23"**, not "Psalms 23"
- **The curved lines among neighbours are lighter**, so the spokes from the centre read first
- **A data finding on the way**: Boaz's graph shows a mother called "Rachab". The data has two people, Rahab (Joshua, Hebrews, James) and Rachab (Matthew 1:5, the King James spelling), with no link between them. That is why Rahab to Jesus gave "nothing recorded" yesterday. Whether to merge them is a question of interpretation, so it is noted here and not changed
- **Not done**: these are all changes to the page, and the page still has no automated tests; the reference parser was tested outside the project. Real phones are still untested
- **Ideas this round raised, not built**: a Chinese text beside the English (the single change that would fit me best as a reader; it needs data the graph does not have); a list of all the verses that name a person, now that the old profile page is gone; a mark in the text on verses with many strong connections, to show where it is worth selecting

**Using it as a reader would: round 2**
- **Method**: the same as round 1, starting from the two ideas that round left unbuilt
- **"Named in 896 verses" can now be opened.** The graph shows about nine connections on purpose, but since the old profile page was removed there was no way to see the rest. The count under a title is now a link: it lists every verse on the left, in Bible order, grouped by book, 150 at a time. It works for a person, a place and an event
  - Selecting a verse in the list shows its graph on the right and keeps the list; **Read in context** opens its chapter
  - The list has its own address (`#verses/person/david_994`), so it can be reloaded, shared, and left with the browser's back button
  - New endpoint: `GET /api/verses/{person|place|event}/{id}`. Order is by the verse's own key in the database, which sorts in Bible order
- **The text now shows where it is worth selecting.** A verse with 64 strong cross-references and one with none looked the same. Up to three verses per chapter are marked with a small `◆` beside the number: the ones with the most cross-references of at least 5 votes, and at least 10 of them. John 3 marks verses 3, 16 and 36
  - Counted on all 1,189 chapters: 2,534 verses are marked, in 977 chapters; 212 chapters mark none, because no verse in them reaches 10. No chapter marks more than three
  - Why a floor of 10 and not simply "the top three": in a chapter where the best verse has two references, a mark would promise something the graph cannot deliver
  - Both numbers are in `focus.py` and are read by the "How it works" panel
- **"Back to reading" returns to the chapter you were reading.** It used to open the chapter of whichever result had been looked at last: reading John 3, searching Bethlehem and selecting one verse in 2 Samuel, then pressing Back, landed in 2 Samuel 23. That was already wrong for search; the list made it obvious
- **Phone layout, checked screen by screen at 390 pixels wide** (the chapter, the panel, the list, a path): nothing runs off the side. One thing was wrong: on a phone the panel covers the page, so opening the list from the panel showed nothing new. The panel now closes when the list opens
- **Full check**: `tools/check_all.py` now also asks for the list of every person, place and event it checks and compares its length with the number shown under the title, and fails if a chapter marks more key verses than the rule allows. Run from the browser on the local database before this entry: all 4,282 people and places linked in the text, list length equal to the number shown for every one
- **Cost**: the chapter request now counts strong cross-references for every verse. Measured locally after the change: 10 to 15 ms for an ordinary chapter, about 25 ms for Psalm 119 (176 verses)
- **Considered and left**: the list of reasons under the graph sits below the fold on a laptop. Each node already shows its reason when the pointer is on it and the list is one scroll away, so the graph keeps the space
- **Not done**: a real phone (this was a narrow window on a laptop); automated tests for the page. A Chinese text beside the English is still the change that would fit me best, and still needs data
- **After deploying** (revision `versenet-00012-mn7`): the full check passed locally (100 seconds) and online (1,016 seconds). It covered 3,060 people, 1,222 places and 388 events, and the list of every one of the 4,670 has the length shown under its title. Online a list answers in 0.52 s at the median (99% under 0.75 s), a little faster than a focus graph (0.72 s)
- Tests: 89 -> 94 (four for the key-verse rule, one for the list endpoint)

**Using it as a reader would: round 3 (search, dictionary, "How it works")**
- **Which Mary?** Seven people are called Mary, and four of them have no description: the results said "Mary, mentioned in 14 verses", "Mary, mentioned in 11 verses", "Mary, mentioned in 8 verses". Each person in a result now says who they are, from what the graph records: another name, one family tie, and the first verse that names them. "Mary · also called Magdalene · first named in Matthew 27:56 · 14 verses"; "Mary · first named in Luke 10:39 · 11 verses" (the sister of Martha: the graph has no tie for her, and the verse is enough). The same line is shown in the suggestions under the search box and in **Connect to…**, where choosing the wrong Mary gives a wrong path
  - One tie only: a parent (the father when both are known), else a spouse, else up to two children. The other names come from the data's `alsoCalled`, which also holds common nouns ("mother"), so only capitalised ones are used
- **A line of scripture finds the verse.** "the Lord is my shepherd" used to open God's graph, with Psalm 23:1 below God, Jesus Christ, "City of the Lord" and five dictionary entries, all of which only share a word with it. Now verses come first when the query has two or more real words, verses contain all of them, and no name holds all of them; the names are kept as a small row above. "Death of Moses" and "Mary Magdalene" are names and still lead
- **"Did you mean Shepherd?"** A single misspelled word now gets one suggestion. Tried on ten: shepard, Jerusalam, glbeah, Bethlahem, Nazereth, Abraam, Golaith all right; pharoah gave "Pharosh" at first (one letter changed, where Pharaoh is two letters swapped), fixed by counting a swap as one slip and preferring the name in more verses
  - **What did not work**: widening the typo match for verse text from one letter to two. "shepard" then reached "shepherd", and with it 799 verses about shearing and stewards. Taken back the same hour; the suggestion does the job and can be refused
- **All the verses of a search.** "The 20 most relevant of 363" had no way to the other 343. **Show 50 more** now continues the same search
- **Verses in results are whole.** They were cut at 200 characters
- **A search in Chinese says why it found nothing**: the text is the King James Version; references can be typed in Chinese
- **Names found only by close spelling are labelled so**, as verses already were
- **The dictionary, measured.** I double-clicked words in John 3 and most had no entry. Counted on the whole text (names left out): 9,677 distinct words, of which 1,966 have an entry, about one in five
  - Tried on paper: also looking up verb forms (loved → Love, blessed → Bless). It would add 237 words, 0.4% of the text, and many of them wrong: hated → Hat, bowed → Bow (the weapon), waxed → Wax, armed → Arm. Not built
  - Built instead: the panel now always offers **Find every verse with "believeth"**, so a word without an entry is no longer a dead end, and the message says how often to expect an entry. One blank entry ("Wilderness" had six, one empty) is no longer shown
- **"How it works" starts with how to use it.** It opened with the voting rules. It now opens with five lines under "Start here" (select a verse, select a name, what search accepts, double-click, keys), and the rules follow
- **Not done** (both done in round 4, below): places that share a name are not told apart yet; the search has no check over all the data like the graphs have. Still open: the page has no automated tests
- Tests: 94 -> 111 (17 new: telling people apart, which group leads, the suggestion, more verses, whole verses, blank dictionary entries)

**Using it as a reader would: round 4 (can every name be found?)**
- **The question**: round 3 fixed the searches I happened to try. This round asked it of all the data: search for the name of every person and place linked in the text, and look for that person or place among the results
- **First run: 97 of 4,282 could not be found by their own name.** 92 were people: search listed at most 10 people, and 17 names are shared by more (26 people are called Zechariah, and the 16 least-mentioned were unreachable). Now everyone whose name is exactly what was typed is listed, up to 40; names that merely contain the word still stop at 10
  - How common shared names are: 1,714 of the 3,069 people share a name with someone else (460 names), and 192 of the 1,274 places (85 names). So the line added in round 3 that says who each person is matters for more than half of all people
- **The other 5 were a fault in the data.** "Jerusalem's", "Egypt's", "Zion's", "Samaria's" and "Ashdod's" are place nodes of their own, linked from 7 verses. Selecting "Jerusalem's" in Isaiah 62:1 opened a place called "Jerusalem's", named in one verse, and not Jerusalem. New repair script, `tools/fix_possessive_places.py`: it points those links at the real place, adds the two relationships that are missing (Zion in Isaiah 62:1, Samaria in Hosea 10:7) and deletes the five extra nodes. Same form as the other repairs: preview by default, backup, safe to run twice
  - This is the fifth fault found in the base data, and again it was found by asking something of every node, not by reading examples
- **Second run, after the limit change: 5 of 4,282 not found**, exactly those five places. After the repair: none (see the last line of this entry)
- **Places that share a name are told apart** by the first verse that names them and the verse count: Gibeah "first named in Joshua 18:28 · 41 verses" and Gibeah "first named in Joshua 15:57 · 2 verses". The graph records nothing else about them (no region, no parent place), so this is all that can honestly be said
- **"David's" is searched as David.** The apostrophe used to leave a stray letter "s" in the query
- **The search check is now part of `tools/check_all.py`**, so it runs every time. A person or place that a search for its own name does not find fails the run. It also prints for how many names the first result is something else with a similar name (1,294 on the browser run: for a shared name the best-known bearer comes first, as intended)
- **Arc diagram, looked at and left.** I expected an old-style page. It already has the reader's look, its arcs open the strongest verse pairs, and each pair opens in the reader. One change: "Psalm 37:4", not "Psalms 37:4"
- **After the repair and deploying** (revision `versenet-00014-ql5`): the script reported the same on the local database and on AuraDB: 7 links corrected, 2 relationships added, 5 nodes deleted. The full check then passed locally in 127 seconds: 1,884 names of people and 1,114 names of places searched, and every one of the 3,060 people and 1,217 places is found by its own name. For 15 names the first result is something else with a similar name. A search answers in 0.05 s at the median locally
- **Not done**: the full check has not been run online since this change; the page still has no automated tests
- Tests: 111 -> 113 (everyone with an exact name is listed; places are told apart; one case added for the apostrophe)

**Using it as a reader would: round 5 (when two people have no connection)**
- **The 15 names from round 4, looked at one by one**: none is a fault. In each, the first result is the best-known person of that name, whose title is longer ("Joseph" gives "Joseph (son of Jacob)" first), which is what a reader wants. No change
- **But one thing in that list was wrong: "Mary" opened Mary Magdalene.** Mary the mother of Jesus is named in more verses (21 against 14) and came fourth, because the search engine scores a short title above a long one. Among people whose name is exactly what was typed, the order is now simply the number of verses naming them
- **Connect to…, measured again.** On every pair among 44 well-known people (946 pairs): a chain 227 (24%), no chain but a shared verse 39, and for 680 pairs (72%) only "too far" or "no connection recorded". Ten of the 44 cannot be reached from any of the others: Elijah, Elisha, Isaiah, Jeremiah, Daniel, Esther, Job, Jonah, Rahab, Pilate. No rule about paths can reach them. (Corrected in round 6: this entry first said they have "no family link and no event at all". Checked in the database, that is true only of Rahab and Pilate. The prophets each have one event, "Prophecies of Elijah" and the like, with no other participant; Job has four events of his own and six relatives; Isaiah has six relatives, Esther two. They are not empty, they lead to nobody else in the list)
- **New: "Joined by cross-references".** The largest thing in the graph is the 343,555 cross-references, and the path view did not use them. It now also shows verses naming one end that are cross-referenced with verses naming the other. Elijah and John the Baptist: Malachi 4:5 with Matthew 11:13, and 2 Kings 1:8 (a hairy man with a leather girdle) with Mark 1:6 (camel's hair and a girdle of skin). Joseph and Daniel: Genesis 39:21 with Daniel 1:9, both given favour by the man set over them
  - Rules: at least 5 votes, the same floor as everywhere; not verses that already name both (those are "Named together"); strongest first; no verse shown twice (Romans 8:29 is tied to both Exodus 33:12 and 33:17, and showing both says one thing twice). The database returns the 40 strongest pairs and Python chooses 3
  - **After**: 433 of the 946 pairs now show something (46%, from 28%): 227 a chain, 39 a shared verse, 167 only cross-references. 513 still show nothing, and the page says so
  - Slowest request in the run: 0.4 s
- **Honest limits**: a pair is "a verse naming A, cross-referenced with a verse naming B", no more. For Isaiah and Jesus the strongest is Mark 7:6 (where Jesus quotes "Esaias") with Luke 11:39: two Gospel verses, not Isaiah's own words, because the book of Isaiah seldom names him. And a pair with 5 or 6 votes is a loose link (Adam and Saul: the deep sleep in Genesis 2:21 and 1 Samuel 26:12); the votes are shown with each pair
- **After deploying** (revision `versenet-00015-m7j`): 116 tests pass and the full check passed locally in 98 seconds. The count of names whose first result is "something else" went from 15 to 20, so the 20 were listed: every one is the best-known bearer of the name under a longer title (Mary gives "Mary (Mother of Jesus)", Simon gives "Simon Peter", Pharaoh gives "Pharaoh of the Exodus", Jesus gives "Jesus Christ"). The five new ones are the change of order doing what it was meant to do
- **Not done**: this was measured on 44 people, not on all; the full check has not been run online since round 2; the page still has no automated tests
- Tests: 113 -> 116 (no verse twice; fewer pairs than the limit; the vote floor and no query for a verse end)

**Using it as a reader would: round 6 (people joined by cross-references; tests for the page)**
- **A correction first.** Round 5 said ten well-known people "have no family link and no event at all". Checked in the database before building on it: true only of Rahab and Pilate. Each prophet has one event with no other participant, Job has four events and six relatives, Isaiah six relatives, Esther two. The conclusion stands (no chain leads from them to anyone else in the list), the reason given was wrong, and the round 5 entry now says so
- **A person's graph now shows who the cross-references join them to.** New group, after family and places: people whose verses are cross-referenced with this person's verses, at least twice, at least 5 votes each, not counting verses that name both
  - Elijah: Jesus, Israel, John the Baptist (next: Enoch, who was also taken up, and Elisha). Daniel: Pharaoh, Jesus, Nebuchadnezzar. Rahab: Rachab, Obed, Salmon, which is the genealogy in Matthew 1:5, and the first place the graph shows that Rahab and "Rachab" belong together
  - Esther has no event in the data, so her graph was five verses and her father. It now adds Hammedatha, Haman and Ahasuerus: the cross-references give back the people of her own story
  - **Ranking**: by count alone Jesus is first for nearly everyone (1,832 verses). The same score as people at a place is used: the count, weighed by the cube root of the share of that person's own verses. For Daniel it puts Pharaoh (8 of his 63 verses) above Israel (8 of 1,009)
  - **Kept small on purpose**: one place by right and at most three, after everything the story records, with a dashed line and the legend "joined by cross-references, not by the story". David's graph changes by one node (Jesus replaces a fourth event)
  - Known weak spot: "Israel" is the patriarch's node, which the data also uses for the nation, so it appears for many people
  - Slowest in the trial: Elijah 0.4 s, Jesus 0.3 s
- **The page has tests at last.** It was written under "Not done" in every round. The page is one file with its script inside, so the tests read the file, take the script out and run it in Node with a stand-in for the browser, then call the page's own functions
  - 16 tests of logic (`tests/page_tests.js`): typed references in English and Chinese (23 that must be read, 11 that must not); the address of every view, read and written back (10 views); the line that says which Mary; the layout of search results (names first, verses first, the small row, "Show 50 more", "Did you mean", the message for a search in Chinese); and that text from the data cannot become markup
  - 6 tests of structure, in Python (`tests/test_page.py`): every element the script asks for exists (24 of them); no id written twice; every API address the page uses is served by the server; every group the rules can return has a title on the page; one file, no outside scripts; nothing left for the console
  - The test about titles was added the same hour, from a real slip: the new group was shown under its code name, "cited", because the page had no title for it. Found by looking at Elijah's panel, fixed, and then turned into a test that fails without the title
  - **Do the tests notice anything?** Checked by breaking the page six ways (Psalms for Psalm, the address of a list, the order of results, a cut verse, the chapter limit, one missing escape): all six were caught
  - `python -m unittest` runs both. Without Node the logic test is skipped with a message that says so, and everything else still runs
  - **What they do not cover**: drawing, clicking, layout, the phone. Those need a real browser, and are still checked by hand
- **After deploying** (revision `versenet-00016-ch9`): Node 22.19 is installed on my computer, so nothing was skipped: 127 tests pass. The full check passed locally in 114 seconds. The new group shows in the count of all 3,060 people: graphs with only one or two nodes went from 1,355 to 1,271, and graphs with seven or more from 379 to 482. So it mostly fills out graphs that already had something; 1,271 people still have one or two nodes. Probably people named in one or two verses, who have few cross-references as well; that has not been checked
- Tests: 116 -> 127 (four for the new ranking, seven for the page; the seven run 22 checks)

**A page for the scripts**
- New page, [Tools](tools.md): what each script in `tools/` is for, and the order to run the repairs in when the database is built again. Until now that was spread over three dated entries of this log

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

The story of this day in my own words, with what was hard and what I got wrong first, is in the [personal log](devlog-personal.md).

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
