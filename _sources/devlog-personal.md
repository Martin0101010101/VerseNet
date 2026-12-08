# Personal log

My own notes on the project: what was hard, what I got wrong first, and how the project got from one idea to the next. The [dev log](devlog.md) is the formal record, with the numbers.

I write these notes in Chinese mixed with English, the way I actually think. This page is an English translation; the original is the [Chinese version](devlog-personal-zh.md). Newest first.

---

## 2026-12-08 · The arc diagram's button is now "New → Old"

I asked: why is the button "Old → New"? The New Testament is the newer one. It turned out the arrow isn't time, it's **the direction of the cross-reference**: the button only showed references listed under Old Testament verses that point to the New (42,954), and the 29,917 that point from the New back to the Old couldn't be seen on their own, like Matthew 27:35 → Psalm 22:18 in the demo.

I chose to **change it to New → Old only**: now the button shows just the New pointing back to the Old. Seen locally: at 300+ votes, 167 book pairs are drawn, exactly the New → Old ones. The full check passed (129 s) and it was deployed (revision `versenet-00031-tn5`). Online it draws 157 pairs, all New → Old; fewer than locally because the online copy keeps only references with 3+ votes.

---

## 2026-12-08 · The final presentation: the talk first, then seven slides

The 9-slide deck was too busy. I asked Claude to **write the talk first, no slides yet**, in the seven parts the course asks for: title, vision, demo, what I accomplished, design norms, problems, future work, about 7 minutes. The talk is in `slides/script.md`, and at the end there is a section of **how things work, for the questions**: how `check_all.py` opens every node, how the nine are chosen, what AI did and did not do.

I changed a few things:
- **The vision**: the heart of the project is the Bible turned into a **graph database**; the reader is one way of looking at it
- **68** is said only about John 3:16. Other verses don't have 68
- **Trust**: a name is easy to judge, a cross-reference is a judgment, so it needs trust. The data comes from **OpenBible.info**, where readers vote on each pair of verses; the ones voted wrong are left out, the rest ranked by votes
- **Problems**: how the nine are chosen, and how God, Jesus and Moses are kept from being everywhere; and how AI helped me write checks that ask the same question of **every node**

Then the slides were rebuilt from the talk as **seven**, same style, fewer words. The demo slide is just a link that opens John 3:16 on the live site. **The speaker notes are now read straight from `script.md`**, so there is one copy of the talk. The design norms use the names on Calvin's sheet, and the citation is now the one the sheet gives, Schuurman and VanderLeest.

On the demo slide I added a sentence and a picture: **every verse is linked to the people and places it names and the event it describes, people to their family and their events, and verses to each other by cross-references**. Each line carries its count from the database. The talk gained about 20 seconds; it now runs about 7:25. Then I took the typo-forgiving search out of the talk and slide 4: I don't need to talk about it. Now about 7:10.

I scanned the QR code with my phone: it works. No backup video.

**Not done yet:** the report's norms (Accuracy, Privacy) are not on Calvin's sheet and need bringing in line; `check_all.py --online` still hasn't been run after the deploy.

---

## 2026-12-07 · The final presentation, made with code; no Chinese on the search box

Tuesday is the 8-minute final presentation. I asked that **everything in the slides come from code**, no AI-generated pictures, so they are easy to change later. Claude explained the difference between a PowerPoint file and web slides: both can be made by code, but PowerPoint can be changed either in the code and rebuilt, or directly with the mouse, so we chose PowerPoint.

- `slides/fetch_data.py`: takes **real data** from the local API (the graph of John 3:16, Matthew 27:35, Ruth to David) and keeps it in `data.json`
- `slides/build_slides.py`: draws all 9 slides with `python-pptx`. The graphs are PowerPoint's own circles and lines, the results a native chart, the QR code small squares. The numbers are all in `NUMBERS` at the top, what to say in the speaker notes. **Careful: changes made by hand in PowerPoint are overwritten when it is rebuilt**

**A number corrected on the way:** at first the slides said John 3:16 had "hundreds" of connections. Counted, it is **84 candidates** (80 verses, 3 people, 1 event), and 9 are shown.

The talk is all in English, so every bit of Chinese came out of the slides. The search box's hint used to say "约 3:16"; now it says "Psalm 23". Going to a reference typed in Chinese still works (added in round 1); it just isn't in the hint.

**Not done yet:** the QR code hasn't been scanned with a phone; the backup demo video isn't recorded; Schuurman (2013) needs checking against the book; after deploying I found that **online, John 3:16 shows "9 of 68"**, not 84: the online Aura copy keeps only cross-references with 3+ votes. The nine chosen are the same, but the slides say 84 and the audience would see 68 in the demo; that evening I chose to **rebuild them from the live data**: `fetch_data.py --online` fetched it again, every 84 typed into the code now comes from the data, and the slides say 68, as the demo does.

That evening the full check passed and it was deployed (revision `versenet-00030-6ts`).

---

## 2026-12-06 · Feedback sends a real email for the first time

I meant to send through Gmail, but the app-password page said "not available for your account", because my account has no 2-Step Verification. I didn't want to turn that on just for this, so I switched to **Resend**: sign up, get an API key starting with `re_`, and not one line of code changes.

**A trap I nearly fell into:** with Resend, `SMTP_USER` is the word `resend`, and when `FEEDBACK_FROM` is not set the code takes the sender from `SMTP_USER`, so every message would have been refused. The deployment guide didn't say this; now it does. Also, Resend's free plan **sends only to the address the account was made with**, which suits me, since it only ever goes to me.

The lines in `.env` that aren't secrets were changed by Claude, without a single value shown; my address and the key I typed myself. I sent a test locally, and **I received it**. The first email that went through a real mail server.

The same day `cloudrun.env.yaml` was changed the same way (I typed the key), the full check passed, and it was deployed. A test sent online answered `sent: true`, and **Feedback** is in the site's header.

**Not done yet:** sending with a picture hasn't been tried for real.

---

## 2026-12-04 · Send feedback

Partway into the range graph, I decided to set it aside for now ("let's not do this for now") and get **send feedback** in first. The range graph was finished and checked on all 1,255 chapters and books, but not committed, so Claude put the whole of it in a **git stash**; `git stash pop` brings it back later.

**What I wanted is simple:** a reader fills in their email, writes a few lines, can add pictures (a screenshot, say), and it goes to my private email. But my address **must not be written in the page or the repository**, because both are public.

**How it was done:**
- My address and the account that sends are kept in **environment variables** (`.env` and `cloudrun.env.yaml`), like the database password. When they are not set, the form says "Feedback is not set up on this server yet" instead of failing.
- Replying is easy: the email's **Reply-To** is the reader's address, so answering it answers them.
- A public form draws robots, so the server checks everything: the email's form, the length, at most 3 pictures, at most 3 MB each, each picture judged a real PNG/JPEG/GIF/WebP by **its first bytes** (a program renamed `.png` is refused), at most 5 an hour from one address, and a hidden field that people cannot see and only robots fill in. Nothing is stored: sent and forgotten.
- In the page: **Feedback** is in the header; on a phone it is at the end of **How it works**, because in the header it took a line of its own and pushed the search box down. A screenshot can be chosen as a file or simply **pasted with Ctrl+V**. A picture over 3 MB is made smaller in the browser rather than leaving the reader to shrink it, because a large screenshot is the usual case. The email carries a link to the page the reader was on, which I can open with one click.

**Checked:** 13 new tests (with a stand-in mail server), 164 tests in all, 28 page checks. In the browser, against a local server that "sends" by writing the email to a file, the whole path was walked: the pasted screenshot, To, Reply-To and the page link were all right; a 24 MB picture went out as 1.45 MB; at phone width the form fits.

**Not done yet:** **no real email has been sent.** That needs me to choose the sending account (Gmail with an app password, or a service like Resend), and I type the password in myself. Until then the site says "not set up".

---

## 2026-12-04 · A graph for a passage, a chapter, a book: measured first, not built yet

Talking with my professor yesterday, he raised the idea of something like a private workspace: the reader chooses a passage, or a chapter, or even a whole book (all of Genesis, say), and sees the nodes and connections in it. But showing all of them is too much, so an algorithm still has to choose. Later I want everyone to be able to have their own account. I think this is a very big piece of work. I also want a Send feedback form (email, a message, pictures that can be attached); that one is on the to-do list for now.

**Claude said these are really two things, very different in size.** "The graph of a range" needs no account, and it is the same kind of thing that has been done four times already (verses, people, places and events each have their own rules); accounts and the workspace are the big part, and mostly engineering. It also said the centre should not be "a chapter" but "a set of verses": a verse, a passage, a chapter and a book are only different sizes, and one rule can serve them all.

**What the counting showed:**
- The middle chapter: 24 verses, 3 people, 2 places, 0 events, and yet **118 cross-references** reaching 74 other chapters. Drawing them one by one is impossible.
- But **a chapter as a whole does point somewhere**: in 87% of chapters, three or more verses point at the same other chapter. The examples look good: Matthew 27 points at Mark 15 (22 verses), Luke 23 (19), John 19 (16) and Isaiah 53 (10), exactly the parallel accounts plus the prophecy; Leviticus 11 points at Deuteronomy 14, the same laws given again.
- **For people, the score already used for places is enough.** Matthew 27 by count alone gives Jesus, Pilate, Barabbas, Elijah, Mary; by the score, Pilate comes first and Joseph of Arimathea comes in. In Ruth, by the score, Mahlon replaces Moab (that Moab is a person wrongly linked in the data).

**What does not work:** a whole book is joined to nearly every other book, and the ones it points at most are just the largest (Psalms, Isaiah); it only means something once size is taken into account. Chapters like Psalm 23 and Isaiah 53 have no people at all besides God.

**Not measured yet:** a "passage" shorter than a chapter; and whether "three verses point at the same chapter" would happen at random too. So 87% is only a number for now, not yet a pattern.

**The comparison with chance was added, and most of the 87% is what chance gives too.** Claude shuffled the same links (each verse keeps its number of links, each chapter is pointed at as often as before, only which goes where is random) and counted again:

- "Three or more verses point at the same chapter": 87% as it is, and **54% by chance**, because some chapters are cited from everywhere. So that number says nothing.
- "Five or more": 51% as it is, 16% by chance. "Ten or more": 14% against 0%. **That is the real pattern**, but only about a third of the chapters have it.
- Two of its examples do not stand: John 3 points at 1 John 5 with 8 verses, but shuffled, the most can be 9; Romans 8 is much the same. The ones that stand are Matthew 27 → Mark 15 (22 verses, only 4 by chance) and Leviticus 11 → Deuteronomy 14.
- A "passage" (about 8 verses): three or more verses point at one chapter in 44%, against 14% by chance. So for a passage, three already counts.

**Conclusion:** "how many verses point there" cannot be used directly to choose; it has to be compared with "how often that chapter would be pointed at anyway". Then a passage, a chapter and a book can share one rule. Also, many ranges have no direction that stands out, and the page should say so honestly instead of filling the space.

- This is the second time: a good-looking number (last time Psalm 23:1, this time 87%) shrank once a random comparison was added.

**Then a rule was tried.** A range (a passage, a chapter, a book) is shown as pointing at a chapter only when it points there far more than that chapter would be pointed at anyway, **and at least 3 different verses of the range point there**.

- "Far more" alone is not enough: the expected number is often below 1, so one or two links already look striking, and a third of chapters pass even at random. **With "at least 3 verses" added, only 6% pass at random, while 86% do as it is.**
- What it chooses looks very good to me: Matthew 27 → Mark 15, Luke 23, John 19, Psalm 22; Genesis 1 → Psalms 148, 104, 8, and Job 38, all about creation; for whole books, Revelation → Daniel, Ezekiel, Zechariah; 2 Peter → Jude. Genesis no longer points first at Psalms just because Psalms is large.

**What is not good yet:**
- Near and far are mixed: John 3 points first at John 1, 6, 5 and 8, all in its own book. "Within this book" and "other books" should be shown apart.
- A short range loses its best link: Psalm 23 has only 6 verses, and John 10 (the good shepherd) is reached from only 2 of them, so with "at least 3 verses" it is not shown. Perhaps the number of verses should depend on the size of the range; not tried yet.

**Then I found it had measured the wrong thing.** What I want is: given a chapter, or a whole book, draw all the connections **inside that chapter**; what it measured was where the chapter points **outward** (Matthew 27 → Mark 15, Psalm 22). I said to do only "inside" for now. It admitted it had misunderstood; the outward numbers stay in the log because they are correct and may be useful later (Psalm 23, for example, has nothing inside, only links outward).

**Measuring "inside" again:**
- **Most chapters can be drawn whole**: 85% of chapters have 20 or fewer people, places and events inside, two thirds 10 or fewer. 116 chapters have nothing inside.
- **A whole book must be chosen from**: half the books have more than 30, Genesis has 584. Keeping the top 15 by the place score, what is left stays connected and does not fall apart into lone dots. For Genesis what remains is Abraham, Joseph, Jacob, Isaac, Pharaoh, Esau, Laban, Sarah, Rachel, Egypt, and the famine, the flood, Sodom.
- **Each chapter is held together by something different**: Matthew 27 by people named together, John 3 by its events and by its own verses citing each other, Ruth 1 by family. So all three kinds of line are needed, and the layout can change with them: a chapter held together by family can be laid out by generation.
- It drew a sketch of Ruth 1: Elimelech and Naomi, below them their two sons Mahlon and Chilion, married to Ruth and Orpah, and below that Moab and Bethlehem.

- I wanted "inside" and it did "outside". A misunderstanding like that only shows when I see the result, so from now on, when it takes up a new request, it should first check with me using one concrete example.

**The sketch of Genesis as a whole, thinking first about what the user wants.** I asked it to ask at every step: is this of use to the user, do they need it, what does it solve, is it the friendliest way. Its answer: the people who open a whole book are someone starting to read Genesis, or a pastor preparing a series; what they need first is **who the main people are, how they are related, in which chapters, and where the story goes**. A network of 15 dots and 36 lines answers none of that at a glance. So it drew **a chart along the chapters**: chapters 1 to 50 across, one bar per person, ordered by generation downward (Noah, Abraham and Sarah, Isaac, Esau and Jacob, Leah, Rachel and their father Laban, Joseph, Pharaoh), the main events above, and Haran, Sodom and Egypt below. People, places and events each get their own share, so events no longer crowd out people. Whether readers actually find it useful is not yet known.

**I liked this chart very much and wanted to keep it, like an exhibition.** A new Gallery page was added to the documentation site, and this is its first picture, with what question it answers, how it was made, what it leaves out and what is not yet known.

**But I said that at heart this is a database of nodes and connections.** That chart hides the connections; family is only written beside the names. Claude drew another version: the same people, in the style of the current focus graph (dots and lines), but with every dot standing somewhere meaningful: one row per generation, and left to right roughly the chapter where their story starts; and the connections are drawn back in: family as a family tree, a curve between Joseph and Pharaoh (26 verses naming both), and the thickest green line from Joseph to Egypt (29 verses).

---

## 2026-12-02 · Hints for the first visit

Something occurred to me: when someone opens this site for the first time, nothing tells them that a verse can be selected, that names can be opened, or that Connect to exists. My first idea was something like Clash of Clans: a little figure, a speech bubble, Next, Next, Next, going through five features. The figure must not be a cartoon; it should look like a scholar, and its skin tone should be selectable, the way Apple's emoji are.

**Claude first drew a five-step mockup, and then overturned it itself.** I asked it to think hard from the user's side, from what real users do. It looked it up: research by the Nielsen Norman Group says tutorials shown on arrival are often skipped; in an experiment with 70 people, those who read the tutorial did no better at the tasks than those who skipped it (91% against 94%), and found them harder. Another company counted a great many product tours: three or four steps are finished about seven times in ten, five steps about two in ten. It said its own five steps fell into exactly these traps: they explained Connect to before the reader had opened a single person, and they covered the page they were explaining.

It also said something I think is right: **the Clash of Clans tutorial works because it has you do things yourself, not because of what the little figure says.**

**What was built in the end is three sentences, not a tour.** Each appears once, and only when it is of use, with the page left uncovered:
- On opening: "Select any verse to see what Scripture says elsewhere about it."
- After I select a verse myself: "These are the few that matter most, out of 84. Marked words are what the two verses share." (84 is that verse's own number)
- After the first time a person is opened: a hint about Connect to, with Ruth to David as the example, and a pulsing outline round the button.

The scholar stands beside each sentence; select him and the skin tone of his face and hands changes, six in all, and it is remembered. "How it works" has a link to see the hints again. The full tour and a Chinese version are left for later.

**Still not known:** whether these hints actually help. Only having people open the page for the first time can show that.

**Then I noticed that "Connect to…" showed nothing at all.** I was looking at that button on John 1:12: a bare "Connect to…", with no idea what it does. Claude measured, and the problem was much worse than a button without an explanation: trying ten well-known people from John 1:12, Psalm 23:1, Romans 8:28 and Matthew 27:35, **not one of the ten could be reached**. The reason is that a verse is joined through "the people named in it", and the rules never go through God; a verse that names only God has nowhere to start. Counted, there are **10,332 such verses, a third of all**. On those the button led nowhere, and the hints we had just built were sending people straight to it.

**Three changes:** the button is no longer shown on verses that cannot be joined; a line beside the button says what it is for; and opened, it is no longer empty but lists at once a few people who are **confirmed to be reachable**, for example on Ruth: David (3 generations), Jesus Christ, Mary. Choosing David shows the path straight away.

**Not done:** letting a verse be joined through its cross-references (John 1:12 through Galatians 3:26 and Romans 8:14), which would give that third of the verses a way out. But that changes a rule and has to be measured on all the data first.

The hints and the Connect to changes were deployed together the same day (`versenet-00027-l7j`); the answers online match the local ones.

**Then D was built: letting a verse be joined through its cross-references.** Claude did not make a new rule; it carried an existing answer, "Joined by cross-references" (until now only between two people), over to verses: John 1:12, "as many as received him", names no one, but it is cross-referenced with 16 verses that name Jesus, Galatians 3:26 first (165 votes). Measured first: of the 10,332 verses that had no button, **7,201 now have an answer**, and 3,131 are left (Leviticus 11:5, for example).

It stops there on purpose: once Jesus is reached, it does not go on to "Jesus, son of Mary…". Otherwise every verse could be joined to everyone, and it would mean nothing.

**An unexpected gain:** round 8 found that Matthew 27:35, "And they crucified him", has no Jesus in its graph. Now Connect to offers Jesus there (through John 19:23). The graph itself has not changed, but the reader has somewhere to go. Deployed the same day too (`versenet-00028-4kh`); the answers online match the local ones.

**After the deploy it was checked online again.** The full online check passed (24 minutes), with not one number changed. Claude went through the online page in Chrome as a first-time visitor: the three hints came at the right moments, Connect to on John 1:12 offered three people, and choosing Jesus showed three verses; phone width (a 400-pixel frame) was looked at too, which had not been done before. No errors the whole way.

- The full check cannot find this kind of problem: it only looks at "does it open", not "does pressing it mean anything". I found this one myself by looking at the picture.

**Takeaway**:

- What I wanted was to "teach the user", but the research says that if you teach on arrival, users don't read it, and reading it doesn't help. **One sentence at the moment it is needed** works better than five at the start.
- Asked to stand in the user's place, Claude overturned its own plan from the round before. That is more useful than it agreeing with me.

---

## 2026-12-01 · Is the graph decoration?

After the writers were deployed, I told Claude something I had been thinking about for a while: VerseNet was meant to help people who read the Bible, or study it, or even pastors, get some insight from the graph beside the text. But the more I look at it, the more the graph **feels like it is there for show**. Does it really do anything? A friend of mine said the picture doesn't have to be a circle with points placed evenly around it; thickness can show how strong a connection is, so could the **length** of a line stand for something too? And Logos is too expensive: is there even a slight chance of making something that could replace part of it? I asked it not to change any code yet and to treat this as a research question.

**Its answer: the choosing is useful, the drawing is decoration.** The test is simple: "replace the graph with a list; what does the reader lose?" Right now, almost nothing, because where a point sits on the circle doesn't mean anything. Its example made sense to me at once: in David's graph, Jesse (father), Solomon (son), Saul and Jonathan are four points at the same distance in the same colour, and **you cannot tell the father from the son in the picture**.

**About the length of a line:** it said the point is not to "give lines a length" but to **give the picture an axis**. Without an axis, long and short are an accident of the layout; with one, length means something by itself. And each kind of node should have its own axis: verses in the order of the Bible, events by time, places on a map, people by generations. That is the same thing I have always said, "each kind of node has its own rules", only carried from choosing over to drawing. It checked whether the data is there: all 416 events have a date, 1,246 of the 1,269 places have coordinates, 2,035 of the 3,069 people have a family relationship; but only 75 people have a year of birth, so people cannot be put on a time line.

**About Logos:** it can't be replaced, and it shouldn't be the target. What protects it is tens of thousands of licensed books and the original-language tools, not an algorithm. What can be done is to be better than it, and free, at **one step**: "where else in the whole Bible does this verse echo".

**It drew a sketch:** the six cross-references of Psalm 23:1, laid out at their real places in the Bible. All six point later: Isaiah, Jesus saying "I am the good shepherd", Peter, Revelation. And something I had not expected: the one with the most votes (Philippians 4:19, 429 votes) has **not a single line** to the others in the data, because it is about the second half of the verse, "I shall not want", not about the shepherd.

**I chose "measure first".** It wrote a script that read the graphs of all 31,102 verses (288 seconds, not one failed), and added a comparison: the same number of verses, drawn at random from the whole Bible. The result was good and bad:

- **Good: it would not be a blob.** Only 4.4% of the graphs have all their verses within 5% of the Bible.
- **Bad: Psalm 23:1 is not typical.** Only 28% of the graphs point one way; 72% have verses on both sides. A random draw points one way more often (40%). It said so itself: that example was a good-looking one it had picked.
- **The pattern that really is in the data is "near and far".** Cross-references that stay in the verse's own book are 7 times what chance gives; those that cross the testaments are half of chance. So a typical graph is a few verses close by, plus one or two very far away. Half of the graphs have at least one that crosses the testaments. Matthew 27:35 is like this: two long lines back to Psalm 22 (the prophecy), three short ones to Mark, Luke and John (the same moment told in parallel). **The length separates two kinds of connection.**
- **Grouping only helps for verses with many cross-references.** Of the graphs with six, 57.6% split into "a group plus something outside it"; of those with only three, half have not one line between them.
- 23.5% of the verses (7,304) show fewer than three cross-references, and there is nothing to draw whichever way it is drawn.

**What is still not known:** these numbers only say "there is something to see on an axis", not "the reader will learn more from it". That needs people to try it. One more thing to be careful about: earlier and later in the Bible is not earlier and later in time (the Psalms and the prophets are not arranged by when they were written); only the step from the Old Testament to the New is.

**Found on the way:** 45 cross-references in the data lead from a verse to itself (for example Luke 6:20 → 6:20–24). The graph never shows them; nothing was changed.

Nothing is decided yet, and not one line of the page has changed.

**Takeaway**:

- How to tell whether a picture is decoration: "replace it with a list; what is lost?"
- The database being a graph does not mean the picture has to be a graph.
- A good-looking example is not a typical one. Psalm 23:1 is beautiful, but 72% of the verses are not like it. You only know after measuring.
- Only with a random comparison can you tell "there really is a pattern" from "any set of verses would look like this".

**Then sketches, and the first change: the words two verses share.**

Claude drew two sketches (only in the conversation, not built into the site). One is Matthew 27:35: a line for the whole Bible above, and below it the four Gospels enlarged and side by side. What I find most interesting: that side-by-side arrangement is the "synopsis of the Gospels" scholars have used for centuries, yet nobody laid it out here; it grew out of readers voting one link at a time. The other is Romans 8:28: one story far away (Joseph), and nearby a group of letters that cite each other.

Then we thought of several directions: shared words, a strip beside the chapter, an axis for each kind of node, drawing the path walked on the Bible, saying where each connection comes from. I chose **shared words** first. The reason: 82% of cross-references have no person, place or event in common on both sides, so the graph only says "429 votes" and not why. And real learning happens when you compare two passages, while the page used to send you off to the other verse.

**Measure first.** All 343,510 cross-references against as many random pairs of verses: counting every content word, 69% of cross-references share one, and so do 15% of random pairs, mostly Lord and God. Leaving out the 17 common words used in more than 1,000 verses, it becomes 60% against 5.6%: of the words marked, roughly nine in ten are a real link.

**What it looks like:** under each cross-reference, the words it shares with the selected verse are marked, with a line "Same words: parted, garments, cast, lots"; if there are none, "No words in common: the link is in the meaning". Pointing at it marks the same words in the verse at the top.

**A test caught a mistake:** at first "loveth" did not match "love", because the rule wanted at least 4 letters left after cutting the ending. After the fix the measurement was run again with the new rule; the numbers above are from the second run.

**Claude corrected itself once:** drawing Romans 8:28, it said the verse about Joseph (Genesis 50:20) had "no words in common, a link of meaning". Run through the program, it does share one: **good**. "God meant it unto good" and "work together for good", which is exactly why the two are linked.

**Not done yet:** a phone has no "pointing", so only the marks in the list show; once the list is scrolled down, the verse at the top is out of sight. Deployed that evening (`versenet-00024-jtz`); the answers online match the local ones word for word.

**Then the "verse out of sight" problem was fixed.** Pointing at a cross-reference used to mark the shared words in the verse at the top; but as soon as the list was scrolled down, that verse scrolled away, so the two could not be read together, which is the whole point of the feature. Now, once the list is scrolled down, the selected verse **sticks to the top of the panel**, and the shared words are marked there too. Scroll back up, open a person, or open a path or a search, and it goes away. A phone has no pointing, but at least you can read the marked words in the cards and still see the verse. Looked at at laptop width and at the narrow width. Deployed that evening too (`versenet-00025-hsb`).

**Then I had Claude go through the whole web page in the browser.** I said to leave the phone aside for now, but the web version at least must have no problems at all. It opened the online site in Chrome and clicked through step by step like a reader: choosing verses, the arrow keys, turning chapters, a person, a place, an event, search (a name, a line of scripture, a misspelled word), the list of every verse, Connect to, How it works, a double-click for the dictionary, the arc diagram. Most of it worked. It found six problems, and all are fixed:

1. **The most serious one:** on a narrow screen (a phone or a narrow window), opening the address of a list of every verse, such as `#verses/person/david_994`, made the page fail with an error and the list never came. The reason: on a narrow screen the list opens with nothing selected, and the next line asked "what type is the selected thing". At laptop width it cannot happen, so it was never noticed. In other words, reloading such an address on a phone, or opening one someone had shared, used to fail.
2. **The address bar was empty:** opened from the last place, the page showed Psalm 2 and David, but the address had no `#…`, so it could not be copied and shared.
3. **The search box kept old words:** after searching "shepard" and going on to David's verses, the box still said "shepard".
4. **"art" counted as a shared word:** the "art" in "Thou art my Son" is just "are", a small word. The old KJV forms like it (wast, wilt, dost, didst…) were added to the words that are never marked. Measured again; the numbers did not change.
5. **People's introductions started in mid-sentence:** David's began "beloved, the eighth and youngest son of Jesse". It was not cut short: Easton's dictionary writes "DAVID, beloved, …", and the name at the front was taken off at import. There are 172 like this (88 people, 84 places). The name is now put back when they are shown.
6. **The arc diagram's slider showed the wrong number:** verse level uses a fifth of the slider (300 → 60); the line under it said 60, but beside the slider it still said 300.

**Number 1 was only found in the narrow browser pane.** I had said to leave the phone aside, and the most serious problem turned out to happen only on a narrow screen. A test was added, and it was first checked to fail on the old page. The full local check passed, with not one number changed. Deployed that evening (`versenet-00026-7qj`).

**After the deploy it was checked online again.** The full online check passed (24 minutes), with every number the same as locally and as the last online run. Claude went through the online page in Chrome again, this time not only by script but also with real clicks on verses, on nodes in the graph and on cards in the list, and by typing in the search box. Chrome's window could not be made narrower, so it put a 400-pixel frame inside the page and loaded the online site in it, as a phone width: the "every verse" address that used to stop the page now opens, the verse is pinned at the top, and the shared words are marked. Not one error the whole way. But a frame is not a real phone; touch has still not been tried.

**Last, the repository was tidied.** The structure itself was fine; what was messy was what had gone out of date. The clearest case was the README: it is the first thing anyone sees on GitHub, yet five of its links did not open, it still described the search page and the Q&A feature removed on November 17, and it said nothing at all about the reader or the focus graph. It is now rewritten as one page. An unused old code file was also removed (with `git rm`, so it is still in the history), along with a few loose things on my computer (a build folder in the wrong place, an empty notebooks folder, a note from April). In the documentation contents, the removed Q&A page moved to the "Retired and experimental" group. Splitting `tools/` into folders and renaming the package: Claude advised against both, since they touch too many places for little gain.

**Then the project report was rewritten.** `report.md` was still the October version, describing Milestone 3: a search page that no longer exists, a Q&A feature since removed, everything running on one computer. Not a word about the reader, the focus graph, Connect to…, going online or the rounds of checking. The rewrite keeps the course's format and my professors' names, and **the four success criteria agreed with my professor are unchanged, word for word**, with only their results updated; what was built later, like the reader, has a section of its own rather than new criteria added after the fact. The evaluation now has real numbers, each traceable to the log. The question "is the graph decoration?" is written in the report honestly as still open.

**Claude found a reference that may be wrong:** the course book was cited as "Croegaert, A. (2011)". It says the book is by Derek C. Schuurman (IVP Academic, 2013), but that is from its own knowledge, not checked against a library record, so I need to check it against the book used in class. After writing, it read the report back and narrowed three sentences that claimed too much.

- "Leave the phone aside" does not mean "a narrow screen cannot break". A fault that only shows on a narrow screen can hide on a laptop for a long time.


- Where a person thinks there is "no link", the program sometimes sees more clearly (good); where the program cannot see (raiment and garments mean the same), a person sees it at once. So the page only marks the words and draws no conclusion.

---

## 2026-11-30 · The site was down

Back after nine days, I opened the site and every address answered **503**. This was the first time I worked on the project in Claude Code, where it can run commands on my computer and read the Google Cloud logs itself, so finding the cause was much faster than before.

**There were two causes, one on top of the other:**

1. **The Google Cloud billing account had been closed.** The log said "billing is disabled for this project". I don't know why it closed. I reopened it.
2. **Aura had paused.** Nobody had used it for nine days, and Aura Free stopped by itself.

**After billing was back, the site still answered 503.** Claude asked every 5 seconds, 12 times: all 503, each refused in 0.1 seconds, and not one of them in the service's log. Its explanation: the requests were stopped at Google's layer and never reached my code. What fixed it was having Cloud Run start a new revision with the same image and the same settings (only a label added, 20 seconds), and it worked at once: 12 out of 12 failing became 6 out of 6 passing. I had asked whether it needed "a restart", and this was it.

**Claude got one thing wrong this time.** Aura's address could not be found in DNS at all, and it said "this looks like the instance was deleted". I opened the console: VerseNet was still there, only paused. It turns out that while paused, even the address is taken away. It corrected this straight away and pointed out a consequence: it had said earlier that "if the instance was deleted, the leaked password no longer matters", and that no longer held, so the password still had to be changed. No data was lost: 43,891 nodes, exactly the 43,896 copied on 11-16, less the 5 places like "Jerusalem's" removed in round 4.

**How to stop it happening again: a keep-alive.** At first I didn't understand what that was. Claude's comparison: Aura is like a library that turns off the lights and locks the door when nobody comes, and after 30 days with nobody looking after it, it gets torn down. A keep-alive is hiring someone to go and look up one book every morning. Concretely, GitHub opens `/api/health` once a day, and that address really does query the database. One detail I think matters: `/api/health` answers 200 even when the database cannot be reached, so 200 alone is not enough; it has to look for "connected" in the answer, or it would report success while Aura was stopped. Whether it really keeps Aura from pausing is not known yet; that takes a week to see.

**The password is finally changed.** On 11-16 I pasted the Aura password into the chat, and that chat was later turned into a share link. I expected this to be simple, but the Aura console has no "reset password" button at all. "Recover Database Credentials" only opens a page of instructions telling you to create a new user or clone the instance. I typed the change-password command straight into the console's Query tab, and it was refused (access denied). Claude's guess is that the console connects as my website login, not as the database user, and that identity has no database password to change.

In the end it wrote a small script, `change_aura_password.py`, which I ran in my own terminal: it connects as the database user, asks me for the new password twice (nothing shows on the screen while typing), changes it, connects again with the new one to confirm it works, and only then changes the password line in the two files. It got stuck once on the way: I had forgotten to activate `.venv` and got "No module named neo4j". After activating it, it worked the first time. Claude never saw the new password at any point.

**And a baseline check.** Before changing anything, the full check was run locally: everything passed, and every number was exactly what was written on 11-18. Only one went from 20 to 21. It looked into it: it comes from round 7's fix for Jacob. The minor Jacob named in two verses now comes after the real Jacob, which is what was wanted; it just wasn't recounted at the time.

**Round 8: using it the way my professor would open it the first time.** The home page was fine. Then I opened Matthew 27:35, "And they crucified him": the graph had **no Jesus, no Golgotha, no event**, only six verses. This verse says "him", and the rule that adds "the people in the scene" can only find them through an event. Counting showed that whole stretches of the second half of the Gospels have no event at all: Matthew 15–28, Mark 7–16, Luke 10–24, John 7–21, and none in Ruth or Esther.

**Claude guessed wrong once first.** It found where the data comes from: the Theographic Bible Metadata by Robert Rouse, the data behind viz.bible, on GitHub. The current version has 501 events, we have only 395, and the missing ones are exactly numbers 398 to 511. It said "the import was cut off, like the 1,000 places before". Then the repair script it wrote stopped itself: the script first checks "are our 395 exactly the same as the source?", and found 220 differences.

So it downloaded every past version of that file on GitHub and compared them one by one. The answer: **our database is exactly the version of December 15, 2023, without a single difference.** Nothing was wrong with the import; the author kept adding events afterwards, and the crucifixion, the Last Supper and the resurrection were only added in November 2026. But from April 29, 2025 he also started changing old events, for example moving the dates of Acts three years earlier.

**I chose B:** add only the part that changes no old data, that is, the 21 extra events of the 2025-04-26 version, the middle of the Gospels: Peter's confession, the Transfiguration, the Good Samaritan, the Lord's Prayer, the woman caught in adultery... After adding them, Matthew 17:2 "and was transfigured before them" shows The Transfiguration, with Jesus, Elijah and Peter. But Matthew 27 still has no Jesus. That waits until I decide whether to accept the new version's 220 changes to old events.

**Two small problems fixed along the way in this round.** One was that the underline of a name also covered the punctuation after it, "Nicodemus,", "God:", because the links in the data wrap the punctuation inside them. Before changing anything, Claude counted: of 40,710 links, 19,605 include punctuation, and it is only ever one of six marks, `, . : ; ? !`. Another 18 end in a curly apostrophe, "Moses’ face"; that is a possessive, part of the name itself, so it stays underlined. The other was the address: typing `#John.3.16` was not understood, and the page quietly went back to the last place I had been reading. Both are fixed now, each with a test, and it first checked that both tests fail on the old page.

**Writers: the plan changed after measuring.** I asked Claude what it thinks of the graph now. It read six graphs: what is chosen well is very good, for example Romans 8:28 joined to Genesis 50:20 (Joseph saying "ye thought evil against me; but God meant it unto good"); the weak points are the data, for example Psalm 23:4 shows only six verses and not a single person.

Then it found that the database actually has "who wrote this chapter" (`WROTE`): 1,132 of the 1,189 chapters have a writer, and the page did not use it at all. Its first idea was to put the writer into every verse's graph, so Psalm 23:4 would show David. Following the rule, it first measured on every verse: 90% of the graphs would gain a person, sixteen thousand of them graphs that had been empty. The numbers looked great.

**But it saw the problem in that 90% itself:** the writer belongs to a whole book, not to one verse. Genesis has 1,533 verses, and every one of them would show the same Moses. Our rules rank people by "rarity" precisely to push down names that are everywhere, like God; by the same reasoning, "the writer of this book" is the least informative node any verse could have. So the plan became: show it under the chapter's title ("Traditionally attributed to David") and under a person's title in the graph (Paul: "By tradition the writer of Romans, 1 Corinthians…", 14 books), and both can be clicked.

One more thing to be careful about: many of the writers are **tradition**, not something the text itself says. Job is given to Moses, Kings to Jeremiah, Hebrews to Paul. So the page says "traditionally attributed" for all of them and does not decide for any book. Claude drafted a sorting into three groups and put it among the questions for my professor.

**Deployed on 1 December.** Aura already had `WROTE`, so no data had to be copied. More than a dozen answers asked online were exactly the local ones. Claude clicked through it in Chrome: David under Psalm 23 opens David, his "76 Psalms" opens Psalm 2, and David stays on the right with his name lit under the title. After that the full online check was run as well (24 minutes): everything passed, and not one number changed.

**Takeaway**:

- Measuring first is not only for deciding "whether to build it" but also "where to put it". The 90% showed that it is background, not a connection.
- How to tell whether something belongs in the graph: does it change with the verse I select? What changes is a connection; what does not is context.
- "Looks cut off" and "is actually an old version" look exactly the same from inside the database. Looking only at the latest version gives the wrong conclusion.
- The repair script's rule, "first check that the existing data matches the source, and stop if not", saved us this time: otherwise 2026 events would have been attached to 2023 dates.
- "The address can't be found" and "it was deleted" are two different things. Before seeing the console, all one can say is "maybe".
- Online is not finished once it is deployed. Billing and the database can both stop by themselves, and a site nobody uses quietly breaks.
- Run a baseline before changing anything; then whenever a number moves, you know which change did it.

---

## 2026-11-20 · Really seeing the page for the first time

Back after two days. I chose "finishing and checking", not more features.

**Something I had not taken in before:** from round 2 to round 7, every screenshot Claude tried timed out, so every change it made to the page was confirmed by reading the page's structure (which element is there, what text is in it). **Not once did it actually see the picture.** It wrote "I have not seen how the page looks" in its report every round; that sentence appeared six rounds in a row.

Today it opened the deployed site in a new tab and the screenshot worked. Claude went through everything added in those rounds, one view at a time.

**What looked fine:** the ◆ marks, the dashed lines and their legend, the "which Mary" line, the small row of names above a verse search, Did you mean, the cross-references in a path, the verse list, the help panel.

**Problems that could only be found by looking:**

1. **Text ran out of the picture.** On the right of Mary's graph there is an event called "Matthias replaces Judas"; the picture showed only "Matthias replaces J", the rest cut off by the frame. The cause: labels were cut at 24 letters wherever they were, but that rightmost position has room for only about 14.
2. **"also called mother".** Under the title of the panel for the mother of Jesus. Round 3 had in fact found that this field in the data contains common nouns, but filtered it only in the search results; the panel title was not filtered.
3. **A path was titled "Elijah → John".** Which John? Now it says "John the Baptist".
4. **Searching shepard, the left side said "Did you mean Shepherd?" while the right side opened someone called Shear-jashub.**
5. **The trail kept getting longer**: after four unrelated searches it read "John 3:16 › Elijah › Mary › Psalm 23:1 › Shear-jashub › David".
6. **On a phone, a search made the panel cover the search results.**
7. **Opening a search link directly, the book box at the top showed "Genesis" and a blank.**

All seven are fixed, with three tests added.

**One thing Claude was clear about:** my local server was not running while it fixed these, so these seven fixes are **again confirmed only by tests, not yet by eye**. The first thing after deploying is to look again.

**After deploying, it really was looked at:** all seven, one by one on the deployed site, and all right. The label on Mary's graph now reads "Matthias replaces…", inside the frame; "also called mother" is gone from under her title; the path says "Elijah → John the Baptist"; searching shepard opens nothing on the right; the trail starts again; at phone width the search results are not covered, and the boxes at the top say John 3. A real phone is still untried; what was looked at is a 390-pixel-wide frame on a laptop.

**And that look turned up an eighth: after the deploy, the browser still gave me the old page.** On the first visit after deploying, the picture was still 560 wide and that label was still cut off, yet the title was already corrected. That is, **an old page together with the new API**. The cause: when the server sent the page it did not tell the browser how long the page could be kept, so the browser decided for itself, and an hour later it was still showing the page from before the deploy. The pages now carry `Cache-Control: no-cache`. The name is easy to misread: it does not mean "do not keep it", it means "you may keep a copy, but ask the server whether it has changed before using it each time". The cost is that the page, about 80 KB, is sent again on every visit. This change needs one more deploy to take effect, and the first visit after that deploy may still be the old page.

**Takeaway**: "the structure is right" and "it looks right" are two different things. With 134 tests passing and the full check passing, a label still ran outside the frame. And the sentence that kept coming back in the reports, "I have not verified X", is not politeness; it is an IOU. And paying this IOU back brought out a new problem: without going back for that look, I would not have known that the browser was giving readers the old page.

---

## 2026-11-17 · After fixing the data, measuring again

In the morning I ran `fix_missing_mentions.py` on the local and the online database, which restored 1,280 relationships, deployed, and sent the site to my professor. In the evening I had Claude do the three things left over from yesterday. The result was interesting: only one of the three was really "doing something"; for the other two the conclusion was **no change needed**.

### 1. Measuring again: empty places went from 265 to 0

Everything measured last night was measured on data missing 273 places, so all of it was run again.

- Places that open empty: 265 → **0**.
- Places with 7 or more nodes: 85 → 170, double.
- Events that have a place: 220 → 236.

The place ranking formula was measured again and the conclusion didn't change: it still can't be decided. But Claude noticed along the way that one number in yesterday's table was off: "count only, top 5 = 0.80" actually depended on how tied people happened to be ordered; calculated fairly (ties in random order, averaged) it is 0.75. It pointed that out itself and corrected it.

### 2. "Slow queries for common names": there was no such thing

Yesterday's record said that common names like Zechariah and Azariah took 1.7 seconds, and Claude's guess at the time was that the query deciding "who is the best-known bearer of this name" was too slow.

Today it was measured properly: 3,058 people requested one at a time, median 30 ms, 99% within 50 ms, and the five "slow" people also take 25–29 ms, the same as everyone else.

So what happened yesterday? Six requests were running at the same time, and five of them stalled at the same moment for the same 1.7 seconds. The server paused once; those were not five slow queries. As for why they all happened to be common names: the genealogies in Chronicles list those names together, so they happened to be requested together.

**Takeaway**: five requests that are slow by exactly the same amount are one event, not five. Measure one at a time first, then explain the cause. Yesterday's log said "likely cause, not yet confirmed"; luckily it wasn't written down as a conclusion, and luckily no code was changed on the strength of that guess.

### 3. Uneven steps between events: understood, and decided not to fix

Yesterday we found places where A's next is B but B's previous isn't A. I asked Claude to see whether it could be fixed.

After looking, it said this isn't a bug; it is the shape of the data. Take 3 BC: Matthew tells the visit of the wise men, the flight to Egypt and the return; Luke tells the birth, the circumcision and the presentation in the temple. The two lines are parallel and both end at the same event (Jesus in the temple at twelve). That event has two "previous" events and can show only one. There are 11 such "joining points", almost all in the Gospels.

Could all the events be put in one line? Yes, and then every step would be even. But the price is having to say which came first, Matthew's events or Luke's, and the data doesn't know. In the data's own order, "return to Nazareth" comes right **before** "Birth of Jesus".

So the conclusion is no change. A graph whose steps aren't perfectly even but which says nothing false is better than a tidy one with a wrong order. And the trail above the graph already lets you go back the way you came. Really solving it would take a "harmony of the four Gospels" (someone having put the events of the four books in order); that is data to add, not a rule that can be written. It can be discussed with my professor together with "there are no events for Passion week".

**Takeaway**:

- "Looked at it, no change needed" is also a result, and the reason for not changing should be written down clearly.
- Some "untidiness" is real: the four Gospels are parallel to begin with, and forcing them into one line would be the distortion.

### 4. Turning the check into a script, and fixing 4 dead links along the way

The four full checks of these two days were all run by Claude in the browser, on the spot; I couldn't repeat them myself. Now it is `tools/check_all.py`: one command requests the graph of every person, place and event. 52 seconds locally, 10 minutes online, "all checks passed" on both, and the node counts are exactly the same, which means the local and the online database agree.

The 4 names that gave "not found" (the two daughters of Lot, Timna, the valley of Succoth) were also sorted out: the links in the verse text were misspelled, and the nodes were there all along. `fix_dead_links.py` fixes them. The online run didn't connect the first time; running it again worked.

I also had Claude add a Tools page, because I asked it "did you say what the scripts are for?": it had, but spread over three days of the log, where I'd never find it later. Now one page lists what each script does and the order to run them in when rebuilding the database.

### 5. Today's big feature: the path between two nodes

I asked Claude what else could be improved, and it put this first: enter two names and see how they are connected in the graph. For example Ruth and David:

> Ruth — Mother of → Obed — Father of → Jesse — Father of → David

A list or an ordinary Bible app can't do this, and it is the kind of question in my project goals ("who is connected to David"). There is now a **Connect to…** button under every title.

The method was simpler than I expected: without the verses, the "story graph" (parents, spouses, who took part in which event, birth and death places) is only 4,866 relationships, so it is read into memory and searched breadth-first in Python, 45 ms a request.

But the first version produced exactly the kind of junk I fear most:

- Abraham to David came out as 12 steps: "…Israel died in Egypt, Egypt is the birthplace of Aaron…". Technically true, but who would connect two people that way? Places are hubs (26 kings died in Jerusalem). So the rule: a place can be the end of a path, but not a bridge in the middle of a long chain. Two people born in the same town (two steps) are still shown.
- Nothing through God, for the same reason as in the focus graph.
- When there is a direct line of descent (13 generations), putting a detour beside it that is only 1 step shorter means nothing, so a second route is shown only if it is at least 2 steps shorter.

Then Claude did what these two days taught: **run it on everything before calling it done**. The 80 most-named people, every pair, 3,160 pairs. No errors, but a third of the pairs could only be joined by chains of 11 steps or more; Jesus to Samuel takes 29, winding through genealogies and marriages. So one more rule: nothing over 6 steps is shown, and the page just says "the nearest chain is 29 steps long, too far, not shown".

The final numbers should be recorded honestly: of the 3,160 pairs, **only 22% show a path**, and 40% have nothing at all. Rahab to Jesus is empty, even though Matthew 1:5 plainly puts her in Jesus's genealogy. So how good this feature is depends entirely on how completely family relationships and events are recorded in the data, and right now little is recorded outside the genealogies.

**Takeaway**:

- This was the first time the full run came before saying "done", not after. Looking only at Ruth → David, I would have thought the feature was perfect.
- The idea behind the filter is the same as in the focus graph: true is not the same as meaningful. A 29-step chain is true, and it is junk.
- The page has to tell "nothing recorded" apart from "there is something, but too far"; both can't just be blank.
- The feature also exposes the next data worth adding: relationships outside the genealogies.

### 6. Deleting the old question-answering panel

Once Connect to… was online, I felt the old question-answering panel really wasn't needed any more, and had Claude remove it. It was built in April for Milestone 3: type a sentence, it guesses the names in it, and returns a pile of "evidence" with confidence scores. The questions it was best at ("how are Moses and Jesus connected") are now answered more exactly by Connect to…: I choose the two nodes myself instead of having them guessed from a sentence, and the answer is the chain itself.

More was deleted than I expected: `server.py` went from 1,690 lines to 1,000, 690 lines fewer, about forty percent. Before deleting, Claude first made sure no other code used that part (after removing it, checking whether any name had become undefined; none had), and then ran the tests.

It also said clearly what was lost: for a thematic question in natural language ("what does the Bible say about mercy"), nothing composes an answer any more; you can only search the verses. The page in the docs wasn't deleted; it is marked retired and kept as a record, because that was something handed in for Milestone 3.

**Takeaway**: deleting code is progress too. Two answers to the same question, one of them a guess, is worse than keeping only the exact one. But when deleting, write down clearly what was lost.

### 7. The old search page went too

After the question-answering panel was gone I opened `/search`, looked at it, and asked Claude: so what is this page still for? The answer was: almost nothing. It was the dark search page from early November; once the reader had search, nothing linked to it any more, the cross-reference figure on its front page was still the old one (256,648; it is really 343,555), and its style was nothing like the rest.

Claude gave three options: remove the whole page, keep it but fix it, or leave it alone. I chose to remove it. `/search` now goes straight to the reader, so old links don't break.

What is lost is the "unfiltered, list everything" profile page of a person. Claude didn't delete the endpoints behind it, on the grounds that a "show all" in the reader, if it is ever added, would use exactly those.

**Takeaway**: two things were deleted today, and both times it was only when I opened the thing and looked at it that I thought "what is this still for?". After building something new, go back and ask whether the old thing should stay.

### 8. Round 2: turning "896 verses" into something that can be opened

I asked Claude to go into "endless iteration": for every feature, ask what it is for, whether it could be better, and whether it fits the user. It said this has to go in rounds: it checks, changes, verifies and writes the log; I deploy and say continue. This is round 2.

**The two things done this round were both ideas left over from the last one:**

1. **"Named in 896 verses" used to be only a number.** The graph on the right shows about nine on purpose, but once the old profile page was deleted there was nowhere to see the other eight hundred. Now the number can be selected, and the left side lists every verse in Bible order, 150 at a time. It works for people, places and events.
2. **The text gave no sign of which verse was worth selecting.** John 3:16 has 64 strong cross-references and the verse beside it may have none, yet they looked exactly the same. Now up to three verses per chapter have a small ◆ beside the number. The rule: the three with the most strong references, and at least 10 of them.

In the second one, I think the "at least 10" matters a lot. With only "the top three of each chapter", a chapter whose best verse has two references would get a mark too, and the graph behind it would be empty. That is exactly what I was most afraid of at the start: a mark that leads to junk. Claude counted on all 1,189 chapters: 977 have marks and 212 have none, because no verse in those chapters reaches 10.

**An old problem found on the way:** I was reading John 3, searched for Bethlehem, selected a verse in 2 Samuel, and pressed "Back to reading". It took me to 2 Samuel 23, not John 3. This had been there since the day search went in; nobody had noticed. Now it goes back to the chapter I was reading.

**Phone layout:** Claude went through it screen by screen in a window 390 pixels wide, and nothing ran off the screen. One thing was wrong: on a phone the panel on the right lies on top of the text, so after selecting "896 verses" inside the panel, the list was behind the panel and could not be seen. Now the panel closes by itself. I still haven't tried a real phone.

**Takeaway**: a number that can't be opened is decoration. And before giving the reader a mark that says "look here", make sure there really is something there.

### 9. Round 3: search, the dictionary, "How it works"

No idea for a new feature this round: just using the search, the word lookup and the help panel the way a reader would.

**Searching "Mary" gave three identical Marys.** "Mary, 14 verses", "Mary, 11 verses", "Mary, 8 verses". The data has seven Marys and four of them have no description at all; I could not tell which one was Mary Magdalene myself. Now each person says who they are: another name, one family tie, and the first verse that names them. For example "also called Magdalene · first named in Matthew 27:56 · 14 verses". The Mary who is Martha's sister has no tie in the graph, but "first named in Luke 10:39" is enough to recognise her. This matters even more in Connect to…, because choosing the wrong Mary gives a wrong path.

**Searching "the Lord is my shepherd" opened God.** Psalm 23:1 sat below God, Jesus Christ, "City of the Lord" and five dictionary entries, which only happen to share a word. Now, when what is typed is a line of scripture, the verses come first and those names shrink to a small row above. But something like "Death of Moses", which is itself a name, still puts names first.

**The thing that went wrong this round:** the typo "shepard" found no verses at all. Claude first widened the typo tolerance for verses from one letter to two. Shepherd was found, and so were 799 verses about shearing and stewards. It was taken back on the spot and replaced by "Did you mean Shepherd?". Then that was wrong once too: pharoah was offered "Pharosh" (someone nobody knows), because letter by letter it is closer than Pharaoh. The final rule: two swapped letters count as one mistake, and between equally close words the one that appears in more verses wins.

**The dictionary: I double-clicked around and most words had no entry.** Claude counted the whole Bible: 9,677 different words, 1,966 with an entry, about one in five. It also worked out how much would be gained by looking up "loved" as "love": only 0.4% more, and many of those wrong (hated found Hat, bowed found Bow the weapon). So that was not built. Instead, with or without an entry, the panel now has "Find every verse with …" at the bottom, so I can at least see where the word is used.

**"How it works" used to open with the voting rules.** Now the top is five lines of "Start here" about how to use it, and the rules come after.

A few small ones: verses in search results used to be cut off at 200 characters and are now whole; "the 20 most relevant of 363" can now be continued; a search in Chinese (耶稣) tells me the text is in English, where it used to say only "check the spelling".

**Takeaway**: loosen the tolerance a little and a pile of junk comes in. This is the same problem as top-K on the first day. Giving the reader a suggestion they can refuse (Did you mean) is safer than quietly changing what they typed. And before "improving something while I'm there", count first: without the count I might have built the verb forms.

### 10. Round 4: can every name be found?

Round 3 fixed the searches I happened to try. This round Claude asked it differently: take all 4,282 people and places linked in the text, search for each one by its own name, and see whether it is among the results.

**First run: 97 could not find themselves.** 92 of them were people. The reason is simple: search listed at most 10 people, and there are 26 called Zechariah, so the last 16 never came up. Now everyone with exactly that name is listed.

A number came out on the way that I had not expected: 1,714 of the 3,069 people share a name with someone else. More than half. So the "who is she" line added last round is not for a rare case.

**The other 5 were a problem in the data.** The data has five places called "Jerusalem's", "Egypt's", "Zion's", "Samaria's" and "Ashdod's", as separate nodes. Selecting "Jerusalem's" in Isaiah 62:1 did not open Jerusalem; it opened a place called "Jerusalem's" that appears once. Claude wrote a fifth repair script, `fix_possessive_places.py`, like the earlier ones: preview by default, backup first, safe to run again.

**Arc diagram:** Claude had assumed it was still in the old style. On opening it, it already looks like the reader and works; only one word changed (Psalms 37:4 became Psalm 37:4). It said its guess had been wrong.

**Takeaway**: this is the fifth problem found in the source data, and all five were found by asking the same question of every node; not one by looking at examples. Also, a limit like "show at most 10" seems reasonable when written, but it quietly made 16 Zechariahs disappear. A limit has to be checked against all the data.

### 11. Round 5: when two people have "no connection"

I knew from the first day that Connect to… had a problem: only about a fifth of pairs of well-known people could be joined. This round Claude measured it again: 44 people everyone knows, 946 pairs. 24% could be joined, and 72% saw only "too far" or "No connection recorded".

It also found why: Elijah, Elisha, Isaiah, Jeremiah, Daniel, Esther, Job, Jonah, Rahab and Pilate cannot be reached from anyone else in the list. No change to the path rules could reach them. (Corrected the next round: Claude first told me they have "no family link and no event at all". It checked the database and that was true only of Rahab and Pilate. The prophets each have one event with nobody else in it, and a few have relatives nobody has heard of.)

**Then came what I think is the best idea of this round.** The largest thing in this graph is the 340 thousand cross-references, and Connect to… had never used them. Now it looks for a verse that names A and a verse that names B with a cross-reference between them.

- Elijah and John the Baptist: Malachi 4:5 ("I will send you Elijah") with Matthew 11:13; 2 Kings 1:8 (a hairy man with a leather girdle) with Mark 1:6 (camel's hair and a girdle of skin).
- Joseph and Daniel: Genesis 39:21 with Daniel 1:9; both were shown favour, in a foreign land, by the man set over them.

I knew these two from reading the Bible myself, but nothing in the graph showed them before. With this added, the pairs that show something went from 28% to 46% of the 946.

**The weaknesses, as Claude put them:** this is only a reference between "a verse that names A" and "a verse that names B", nothing more. For Isaiah and Jesus the first pair is two Gospel verses (the one where Jesus quotes Isaiah), not the book of Isaiah itself, because that book seldom writes his name. And the ones with 5 or 6 votes are a stretch. So every pair shows its votes.

**Fixed on the way:** searching "Mary" gave Mary Magdalene first, and the mother of Jesus fourth. People with the same name are now ordered by number of verses, so the mother of Jesus (21 verses) is first.

**Takeaway**: on the first day, to keep junk out, we kept the cross-references inside the graph of a verse. But they are the most valuable data in the whole project, and a path feature that goes around them wastes it. Also, "cannot be joined" is not always the algorithm's fault; the person may simply be isolated in the data. Look at the data before changing the rules.

### 12. Round 6: both A and B

Claude offered two options and I said do both.

**First a correction.** Last round it told me those ten people have "no family link and no event at all". This round, before building on that, it went and checked the database and found it had been wrong: that is true only of Rahab and Pilate. The prophets each have one event ("Prophecies of Elijah" and so on), only nobody else is in it. The conclusion is the same (nothing leads from them to anyone else in the list), but the reason was wrong, and it corrected last round's log too.

**B: a person's graph now shows "people whose verses cite each other".**

- Elijah: Jesus, Israel, John the Baptist, and next Enoch (who was also taken up) and Elisha.
- Daniel: Pharaoh, Jesus, Nebuchadnezzar. Pharaoh is there because of the dreams.
- Esther has no event at all in the data, so her graph used to be five verses and her father. Now it adds Haman and Ahasuerus. The cross-references found the people of her own story.
- Rahab: what comes up is Rachab, Obed, Salmon, the genealogy in Matthew 1:5. This is the first time the graph puts Rahab and "Rachab" side by side (in the data they are two nodes).

The ranking is the one used for places; otherwise everybody's first would be Jesus (he has 1,832 verses). The group is kept small on purpose: at least one, at most three, after family and places, drawn with a dashed line, and the legend says "joined by cross-references, not by the story".

**A: the page finally has tests.** This has been under "Not done" in every round since the first. The difficulty is that the page is a single HTML file with the code inside it, so nothing can be imported. Claude's way: the test reads the file, takes the script out, runs it in Node with a fake browser standing in, and then calls the page's own functions directly.

The question I asked myself was: can these tests really find a mistake? Claude did something I think is right: it broke the page on purpose in six places (changing Psalm back to Psalms, leaving out one escape, and so on) to see whether the tests would complain. All six were caught.

What they cannot test: drawing, clicking, layout, the phone. Those still need a real browser.

**Takeaway**: before building on a conclusion, go back and verify it. If "no event at all" had not been checked, this round's help text would have repeated the mistake. And once tests are written, ask "can they catch an error?"; the way to find out is to break something on purpose.

### 13. Round 7: David's graph had no Saul in it (already past midnight)

When the last round ended, 1,271 people still had graphs with only one or two nodes. Claude had written "probably people who appear once or twice, but that has not been checked". This round it checked.

**It had guessed half right.** Of those 1,271 people, 1,132 really do appear in only one verse. But "so there is nothing to show" was wrong: most of them appear in that verse together with others, four other people on average. A person's graph had never used the information "people in the same verse". A place's graph had it from the first day ("the people who belong to this place"); a person's never did.

**Only then did it turn out this was not just about minor people.** David's graph had no Saul and no Jonathan. Elijah's had no Ahab. Esther's had no Mordecai. Paul's had no Barnabas. These people have no family link, and often no shared event; they simply appear in the same verses again and again. Nobody had noticed until now.

Now a person has one more group, "Named together":

- David: Saul, Solomon, Jonathan, Abner, Joab
- Elijah: Ahab, Elisha, Jesus, Baal, Jezebel
- Esther: Mordecai, Haman
- Paul: Barnabas, Silas, Timothy

**This time there was a cost, and Claude told me straight:** the nine places are fixed, so adding this group took events from 3 down to 2. "Death of David" is no longer among David's first nine (it is still there under Show more). The group added last round, "people joined by cross-references", also dropped a level and appears only when the graph has room. Its reason: what the text says outright comes before what the cross-references suggest. I agree.

**The result on all the data:** people with only one or two nodes went from 1,271 to 228, places from 793 to 303. Not one graph has fewer nodes than before.

**One more caught on the way:** searching "Jacob" gave, first, a Jacob who appears twice. The real Jacob is stored under the name "Israel"; only his title is "Jacob (Israel)". Fixed now. It also means the "Jacob" among the 44 well-known people in round 5 was the wrong man, and Claude said it did not recompute that round's totals.

**Takeaway**: the biggest gap was not found at the edges. It came from working backwards from a dull question, "why do these 1,271 people have nothing?", and then finding David was missing something too. And writing down "not checked" was useful: it became the next round's question.

---

## 2026-11-16 · The first complete version

Today was the longest day of the project so far, from four in the afternoon until past midnight. In the morning it was still a search page running on my laptop; by night it was an online reader with a filtered graph. I did it together with Claude: I set the direction, found the problems and ran the commands on my computer; Claude wrote the code, queried the database and tested in the browser. The notes below are in time order and focus on **where I got stuck** and **what I first got wrong**, because that is how the project really iterated.

### 1. The starting point: one sentence from my professor

The conclusion of our last meeting was really one sentence: build a search whose results are a visualization of the related nodes, **but it must be filtered**. A node can have hundreds of connections, and drawing them all is useless. Seven, eight or nine is enough.

I added an idea of my own: could it be a Bible reader like WeDevote (微读圣经), but with a graph database behind it? My first plan was to "call the nodes once for every verse". Claude suggested **once per chapter** instead, and querying a verse's connections only when it is selected. The reason was practical: a chapter has twenty-some verses on average, so one request per verse means dozens of requests to read one chapter, which would be slow online. I accepted that.

There was also a pleasant surprise: besides `verseText`, every verse in the database has an `mdText` in which the names are already marked as links. So the data for "names you can click" already existed, and I did not need to do NER myself.

### 2. Top-K: my biggest worry was a filter that returns a pile of junk

This is the most important part of the whole project. What I actually said at the time was "you can't give me a filter that returns a pile of junk".

At first I didn't follow Claude's explanation of the idea. I only understood when it **calculated it on real data** for me. John 3:16 has 80 candidate cross-references. Ranked by votes alone, 4 of the top 8 come from John's Gospel, and one of them is the verse just before. That is why votes alone are not enough and rules are needed:

- a bonus when two verses cite each other (A cites B and B cites A, so it is not a one-sided, loose association)
- at most 2 from the same book (otherwise a whole screen comes from one book)
- skip the verses right next to it (the reader can already see them)
- don't show references with too few votes; **if there aren't enough, show fewer rather than padding**

The last one is the rule I agree with most. 1 Samuel 17:49 (David strikes Goliath with a stone) has only 16 candidates, and the best has only 6 votes. Forcing it up to 9 would make the last 6 junk.

### 3. A pushback of mine: each kind of node should be different

All of Claude's examples were verses. I asked "is this Top-K only for verses?", and then said "each kind of node should be different, shouldn't it?"

That was the right question. The database has 11 kinds of node, and the 4 that really need their own focus graph are Verse, Person, Place and Event. They connect to completely different things, so the rules have to differ too. For example, David is named in 896 verses: which few should his graph show? That is a completely different problem from a verse's cross-references.

### 4. The first thing we really got wrong: a person's key verses

For a person's "key verses", the first version took, among all the verses naming them, the ones whose cross-references had the most votes in total. That sounds reasonable.

David got 1 Samuel 23:16 (Jonathan going to see David; the main character is really Jonathan) and several prophecies about "the house of David". Moses got Joshua 1:5. All of them popular verses that **mention the name in passing**, not verses about the person.

Interestingly, lesser-known people were fine: Melchisedec got Psalm 110:4, Hebrews 6:20 and Genesis 14:18, which are spot on. The problem was only with famous people, because so many popular verses mention them in passing.

The fix: for people with events, take from **each event they took part in** the highest-voted verse that names them. David then got 2 Samuel 7:18 and 1 Samuel 17:45 ("I come to thee in the name of the LORD of hosts"). That is right.

**Takeaway**: a scoring method that looks right on 20 examples is not necessarily right. Try it on purpose on the extreme cases: famous people, obscure people, genealogies.

### 5. A surprise: every death place in the database was wrong

We didn't find this while looking for bugs. While checking the person rules, the data just looked wrong: Moses born in Egypt and died in Egypt? Jesus died in Bethlehem?

Digging in: for 73 people the "death place" was **exactly the same** as the birth place. It was an error from the original data import.

Better still, the real death places were still in the database, only in the wrong place: there were 16 empty `Year` nodes with no year, only an id, and **every one of those 16 ids matches a Place**. In other words, the import had stored the death places as years by mistake. Following that, we restored the real death places of 45 people: Moses → Mount Nebo, Jesus → Jerusalem, Aaron → Mount Hor, Saul → Mount Gilboa.

A small episode: Claude wanted to change the database directly, but its own safety mechanism stopped it (because it was a delete). So instead it wrote a script for me to run: preview only by default, backup first, safe to run again. Looking back, that was better, because the online database can use the same script later.

**Takeaway**: don't assume a database someone else gave you is correct. This bug must have been there a long time; nobody noticed because no feature had ever actually used the "death place" field.

### 6. A second bug: David disappeared from Jerusalem's graph

When the endpoint was written, all 45 tests passed. Then Claude looked at the real output in the browser and found **no David** in Jerusalem's graph.

The reason is convoluted: David both "died in Jerusalem" and is the person most often named with Jerusalem, so he was in two groups at once. The de-duplication kept him in the "died here" group, but that group has only one slot, and Jesus took it. So David appeared in neither.

**Takeaway**: all tests passing does not mean the feature is right. Mock data could not catch this bug; it only shows when real data goes through the whole chain. Since then we actually click through it in the browser after every change.

### 7. A problem I found from a screenshot: God's children are Adam and Eve

After the first version of the reader I used it myself, selected God, and the family list said "Adam · Child", "Eve · Child". My feeling at the time: is this family part really necessary? It seemed a bit pointless, but I didn't know how to change it.

There were really three problems stacked together: in the data God is indeed recorded as Adam's parent, which looks strange in the graph; "Child" is ambiguous and doesn't say whose child; and family came first and took 3 slots, while for most people events and verses are more useful.

In the end we didn't remove family, we changed it: no family for God; labels say Father / Son / Wife; it moves after events and verses; and it takes only 2 slots by default. I think keeping it was right: David → Solomon and Ruth → Boaz are exactly the relationships a reader wants to follow.

### 8. The dictionary: I had this all along and never used it

When I read the Bible I often don't know what a word means, so I asked whether its definition could go on the right. The database actually has 6,519 Dictionary nodes, but they are isolated and connected to nothing (I had already wanted to discuss this with my professor).

Looking into it, it is a Bible encyclopedia, not an old-English dictionary: *coney*, *ephod* and *publican* are in it; *verily* and *begotten* are not. It also has entries for 1,143 people and 724 places, while only 121 Person nodes have their own description, so the dictionary fills that gap.

We did two things: people and places show an introduction above the graph, and while reading you can **double-click any word** to look it up. One detail I think was handled well: many people share a name (26 Zechariahs), and the dictionary entry goes only to the best-known one; otherwise the prophet's description would be attached to the other 25.

### 9. Garbled characters: only half fixed the first time

David's description had garbled text like "2�Samuel". Claude said it was fixed the first time; I looked at Aaron's page, it was still there, and I pointed it out.

The first fix only replaced it when rendering the "description" section. The second time it was handled at **the single exit that every piece of text on the page passes through**, and then a script fixed the source in the database as well (25 descriptions, 105 bad characters).

**Takeaway**: if a problem can appear in several places, fix it at the single exit or at the source, not by patching one of the places where it shows up.

### 10. Deployment: the most painful part of the day

My goal all along was to put everything online. This part took longer than writing the features, and almost all of it was environment problems; not one was a code problem.

**(a) Aura had been paused.** The online database had not been used for two weeks and the free tier pauses automatically, so I had to click Resume in the console.

**(b) It wouldn't connect, and Claude's first diagnosis was wrong.** The error was `Unable to retrieve routing information`, with nothing else. Claude wrote a diagnostic script, saw that certificate verification failed, saw that my IP was in the school's range, and concluded that **the campus network was intercepting encrypted connections**. It told me to switch to my phone's hotspot.

I switched to the hotspot and **it was the same**. So that conclusion was wrong.

A second version of the script printed who had issued the certificate, and only then did the truth show: the certificate was signed by SSL.com and entirely legitimate; **the Windows on my computer didn't have that root certificate**. Windows downloads root certificates on demand; browsers fill them in automatically, Python doesn't. It had nothing to do with the network. The fix was to make Python use the certificate list that comes with `certifi`, which was later built into the project's scripts and API so it doesn't need setting by hand each time.

**Takeaway**: "try another network" is a very good way to rule things out; it disproved the first hypothesis at once. When diagnosing, if you can look at the evidence directly (who signed the certificate), don't rely on inference (the IP is the school's, so it must be the school's problem).

**(c) I pasted the password into the conversation.** When asking "which one is the password", I pasted the whole `.env.aura`. Next time I ask something like that I should replace the values with xxxx first. The database is only a copy of public data, so the risk is small, but the password should be changed afterwards.

**(d) Google Cloud or something else.** I had asked whether it could be completely free, without another system. Render is free and needs no card, but after being idle the first visit takes about a minute; Cloud Run needs a card but wakes up in a few seconds. In the end I chose Cloud Run.

**(e) PATH fights in PowerShell.** After installing gcloud, the old window didn't recognise `gcloud`. Claude gave a command to refresh PATH, which pushed out `.venv` (the prompt still showed `(.venv)`, but python had become the system one, and the tests said fastapi was missing). Activating again pushed gcloud out. Back and forth twice. The cleanest fix is really just to close the terminal and open a new one.

**(f) Cloud Run's first deploy gave `PERMISSION_DENIED`.** The new project's default service account had no build permission; adding `roles/run.builder` fixed it.

The second deploy succeeded and I got the address. Opening it was quite a moment.

### 11. A bug found right after going live: every book appeared twice

On the online version I opened the book list: Genesis, Genesis, Exodus, Exodus… every book twice.

This was an old bug in `/api/books`, not something the deployment caused. A Testament reaches a Book by two paths: directly, and through a Division (groups such as the Law or the Gospels). The query followed both, so each book came back twice: 132 rows instead of 66.

It had a hidden side effect too: at the last chapter of a book, "next chapter" went back to chapter 1 of the same book, because the next item in the list was the same book again.

The bug had always been there, but nobody noticed, because the old search page didn't use the book list, and in the arc diagram the duplicate books happened to sit on top of each other.

### 12. From "20 examples" to "the whole Bible"

I said the day wasn't over and there was still a lot to do. So Claude measured the 5-vote floor across **all 31,102 verses**, and the result was telling: half of all cross-references in the database have 3 votes or fewer. With a hard 5-vote floor, 5% of verses showed nothing and 22% showed only one or two nodes. **More than a quarter of the Bible opened almost empty.**

There was no way to see that from 20 examples, because the examples we had picked were all famous verses.

Then we looked at whether the 3–4 vote references were any good. Many are: Joshua 6:20 (the walls of Jericho fall) → Judges 7:22 (Gideon's trumpets); Mark 6:41 (five loaves and two fish) → Matthew 15:36 (feeding the four thousand). Some are loose.

So the rule became "strong first, then fill": references with 5 or more votes always come first; only when a verse has fewer than 3 strong ones is it topped up to 3 with 3–4 vote ones, and those are **drawn with a dashed line and labelled weaker link**. That way no junk is added and there are no large areas of empty graphs. Empty graphs fell from 5% to 2%, and graphs with only one or two nodes from 22% to 8.5%.

**Takeaway**: of everything today, this is the step that felt most like "research" to me. Start from a guessed number, measure its consequences on the full data, read samples to judge quality, and finally change the rule while telling the user honestly about the uncertainty (the dashed line).

### 13. What got filled in during the evening

- **Trail**: above the graph, the path walked so far, `John 3:16 › Jesus › Bethlehem`, and you can click back along it. Without it you get lost after three steps.
- **Search results**: press Enter in the search box and the left side shows all the results, the right side the graph of the best match. This is the complete "search → visualization" flow my professor described.
- **One style**: the arc diagram was dark and the reader light, so they looked like two projects. They now share one palette.
- **Psalms set line by line, arrow keys to turn the page, a phone layout, a legend.**
- **How it works**: a page explaining how each kind of node chooses its connections. There's one design here I really like: the numbers in the explanation (5 votes, 2 per book…) aren't typed into the page; they are read from the constants in `focus.py` on the backend. If a rule is tuned later, the explanation changes with it, and the text can never disagree with the actual algorithm.

### 14. Looking back: how the project grew today

- **The direction was drawn out one question at a time.** My professor gave "it must filter", I added "it should be a reader", and then came "each kind of node is different", "is family necessary?", "what if I don't know a word?". Almost every feature started from something feeling wrong while I was using it.
- **The data is dirtier than I thought.** Death places all wrong, garbled characters, spouse relationships stored twice, books returned twice. None of these were made by us; they were always there, only no feature had touched them before.
- **"Looks right" and "is right" are far apart.** Key verses, David disappearing, the 5-vote floor: all three looked right on the examples and were wrong when we zoomed out.
- **Environment problems cost more time than code problems**, and they are the easiest to misdiagnose.

### 15. The last step of the night: from a "star" to a real graph

I asked Claude what could still be improved, and its first answer surprised me a little, because it was about a weakness in what we had built: the graph was really only a **star**. The centre was connected to 9 nodes, but the 9 had no lines between them. Strictly speaking it was a list drawn radially, and my professor would quite likely ask "how is this different from a list?"

That is right. I keep saying this project "presents the Bible as a graph", but what was drawn was not yet a graph in its structure.

The change wasn't complicated: after choosing the 9 nodes, ask the database once more what relationships those 9 have among themselves, and draw them as arcs. John 3:16 suddenly gained 11: Romans 5:8 and 1 John 4:9 cite each other (92 votes), Jesus is named in 5 of the 6 verses, and Jesus took part in the event "Jesus and Nicodemus". You can see at a glance that 1 John 4:9 is the hub of that group of verses, which is something a list can't tell you at all.

Two trade-offs:

- **No lines to God.** God is named in 8,587 verses and would connect to nearly every one; there would be so many lines they would mean nothing. Same reasoning as "no family for God": something that common carries no information.
- **More lines get messy.** Eleven arcs on top of each other are a bit dense. The answer: pointing at a node fades the other lines and highlights its own, and below the graph a text list, "Between these nodes", says what each line is.

**Takeaway**: after building something, the most valuable question is "what will my professor ask when he sees it?" I used it all evening without noticing this weakness, because I knew there was a graph database behind it and assumed what was drawn was a graph too.

### 16. What I know is not good enough yet

- People not named in a verse don't appear in its graph (1 Samuel 17:49 says "the Philistine", so there's no Goliath). **→ Fixed the same night, see section 17.**
- There are no automated front-end tests; it all relies on clicking by hand.
- On a phone it has only been checked in a simulated narrow window, never on a real device.
- Whether the choices are "right": still too few examples have been checked by a person. Only I can find that out, by reading with it.

### 17. Not done yet: fixing two known weaknesses of the filter

I told Claude I wasn't planning to demo it to my professor yet; I was still building. So it went on to fix the two items in section 16 that concern the quality of the filter.

**(a) People a verse doesn't name.** 1 Samuel 17:49 is entirely about David killing Goliath, but the KJV says "the Philistine", so the graph had only David. The fix borrows from the event: this verse belongs to the event "David Kills Goliath", whose participants include Goliath, so he is added, drawn with a dashed line and labelled "Not named in this verse".

But doing that directly produces junk. There were three traps, all seen only after checking the data first:

- The verse also belongs to "Reign of Saul" (593 verses). Adding the participants of every event would put Saul in every verse of his reign. So **only the smallest event** is used.
- For some verses the smallest event is itself large ("Prophecies of Daniel", 357 verses). Claude counted first: of the 11,417 verses that could gain someone, 8,021 would gain them from an event of more than 100 verses. Without a limit, most of the people added would come from "a period", not "a scene". So a limit of 200 verses was added.
- In the data, "Creation of all things" lists Jesus as a participant, but no verse of that event names him. So a person must **be named in at least one verse of the event**.

Result: 1 Sam 17:49 has Goliath; John 3:16 gains Nicodemus (the words were spoken to him); Genesis 3:6 says "the woman" and "her husband", and now shows Adam and Eve.

**(b) Place pages favouring famous people.** Ranking by "number of verses together" put Moses and Israel ahead of Rahab at Jericho, and Moses never even entered Jericho.

My first reaction was to rank by **share** instead (of the verses naming the person, how many are with this place). Claude tried it on real data first, and it was worse: the top of Jerusalem became Hamutal, Shammua and Shobab, people named only 3 times, all 3 with Jerusalem. Pure count favours the famous; pure share favours nobodies.

In the end the two are multiplied: `count × cube root of share`, plus a smoothing term. The count still leads; the share only pushes down a little the names that appear everywhere. Jericho becomes Moab, Joshua, **Rahab**, Moses, Israel.

Claude was very direct about this one: Jericho got better, Jerusalem stayed about the same, and **Bethlehem did not necessarily get better** (Joab was replaced by Dodo, someone named only twice). And the cube root and the smoothing were tuned by looking at five places, which is the same mistake as "the 5-vote floor was checked on only 20 examples"; it had not been measured on every place.

**Takeaway**:

- Check the data before changing a rule: two of the three traps were found by counting, not by thinking.
- A measure that "sounds more reasonable" (share) can be worse than the original. Only after trying both extremes do you know why a compromise is needed.
- A fix doesn't necessarily improve every example. Writing that down honestly is more useful than reporting only the good examples.
- Rules can't fix errors in the data itself: Jericho's "Moab" is really the data linking "the plains of Moab" to the person Moab.

### 18. Measured it, and the conclusion was "the data can't decide"

The last section ended by saying the place formula hadn't been measured on every place. I said fine, measure it. The result was very different from the 5-vote floor: that time the data gave a very clear answer; this time **the data couldn't give one**.

First, an unexpected fact: the rule affects very little. Of 1,274 places, only 219 have "people named with them twice or more", and only 32 have more than 5 such candidates. For every other place all the candidates are shown anyway, whatever the order. So what we were tuning decides the result for only a few dozen places.

Then, what counts as "ranked right"? There's no answer key, so Claude used one already in the database: people born at a place or who died there certainly belong to it, and a good ranking should put them first. But only 7 places and 38 people could be used for this test, and 26 of the 38 are at Jerusalem, mostly kings of Judah.

Results:

- Share alone is clearly the worst (top-5 hit rate 0.49, the others 0.77–0.80). That conclusion holds.
- Between pure count and the formula now used, one measure is a little better (0.59 → 0.66) and the other a little worse (0.80 → 0.77). With a sample of 7 places, that difference is noise.

Claude's verdict: the formula **is proven neither better nor worse**. It recommended keeping it, not because of the numbers, but because it removes the cases a reader sees at once as wrong (Moses at Jericho), and every node shows its count and share. But the cube root is a judgement, not a measured optimum. Going back to pure count is one line.

**Takeaway**:

- "Measure it" doesn't guarantee an answer. Sometimes the conclusion is that the sample is too small to decide, and that is also a result to write down honestly.
- First ask "how much does this rule affect?" Something that concerns 32 places isn't worth much time spent tuning parameters.
- What would really settle it is a hand-made list of "who belongs to these 30 places". That is reading work, not coding work.

### 19. The event graph: adding "the event before, the event after" (already past midnight)

Of the four kinds of node, the event graph was the thinnest: participants, verses and the larger event. Claude proposed adding two things: places, and the events just before and just after on the timeline. I said do that.

It sounds like just "sort by time and take the two neighbours", but the data had two traps:

**Trap one: scenes and periods mixed together.** Of 395 events, 124 are "periods" (Reign of Saul, 40 years; Lifetime of Adam, 930 years); the rest are "scenes" of a day or two. Sorting by time directly, "David Kills Goliath" is preceded by "Reign of Saul" and followed by "Reign of David", which is not the "next thing that happened" a reader wants. The rule: scenes next to scenes, periods next to periods.

**Trap two: the data's sort field is wrong within a year.** Claude found this while looking at what comes before and after "Birth of Jesus": by `sortKey`, "Herod slays male children" came **before** the birth of Jesus. Digging in: the years in `sortKey` are right (in 270 pairs of neighbouring scenes the year never goes backwards), but within one year it sorts by **book**, not by time: all of Matthew's events come before Luke's.

The fix is quite neat: within one year, use only the other events from the book that tells this event, in that book's own chapter order. Birth of Jesus is mainly in Luke, so the next one is the circumcision in Luke 2:21; Herod's massacre is in Matthew, so it sits between the flight to Egypt and the return from Egypt. The cost: two events of the same year told in different books are never put before and after each other, because the data itself doesn't know which came first.

Places were simpler: there are no direct lines between events and places, so they come from the places named in the event's verses. Saul's conversion → Damascus; The Fall → Eden.

Not good enough yet:

- Only 10 events looked at, not run on all 395. **→ Ran it right away, see section 20.**
- David Kills Goliath shows Gath (Goliath's home town) as its place, not the Valley of Elah, because the Valley of Elah isn't marked as a link in those verses.
- Reign of David shows no Reign of Saul before it, because in the data Reign of Saul isn't placed under United Kingdom.

**Takeaway**: even something that looks as simple as "sort by time" should first be checked on an example whose answer I know for sure (everyone knows what comes before and after the birth of Jesus). Looking only at David Kills Goliath, this sorting bug would never have been found.

### 20. Ran it on all 395 events, and it found a bug straight away

In the last section I wrote "only 10 events looked at". Claude asked whether to run all of them, and I said ok. The method was simple: request the graph of each of the 395 events from the local API, one by one, and count.

First run: **27 scenes had no event before or after at all.** The list was all from Acts (Pentecost, Paul's missionary journeys). The cause: start dates in the data are written in two ways, 366 events as a year like `-1066` and the other 29 as a full date like `0033-05-15`. The code only understood the first, so those 29 events were treated as having no year: they couldn't find neighbours, and nothing could find them. The page title had the same problem and would have shown "AD 0033-05-15".

**Not one** of the 10 examples we had looked at had a date like that. Without a full run this bug would have gone online and stayed there until someone opened an event in Acts.

After the fix, a second run:

- Of 271 scenes, 270 have an event before and 270 one after (only the first and the last don't, which is correct).
- No "before" is later than its event, and no "after" is earlier.
- Of 124 periods, only 46 have a neighbouring period and 78 don't. Most Lifetimes and Reigns have no parent event in the data, so there are no "siblings" to work from.
- **24 steps are not symmetric**: A's next is B, but B's previous isn't A. All of them are where the book or the year changes. So one step forward and one step back may not bring you back where you were. Not fixed; written down as it is.

And one more thing, not counted but seen while reading the list of events: **the data has no events for the Last Supper, the crucifixion or the resurrection.** The gospel events stop at "Bread of Life Sermon", and the next one is Acts chapter 1. The most central part of the Bible is empty. Whether and how to fill it should be discussed with my professor.

**Takeaway**:

- The third time tonight: the 5-vote floor, the place formula, events before and after; all three were right on the examples and wrong on the full data. We pick the examples, we pick famous ones, and the famous ones happen to be the tidiest part of the data.
- A full run costs very little (395 requests, under 20 seconds). From now on, run it before calling a new rule "done".
- One field can have more than one format in the data. Before writing a parser, look at the forms the field actually takes.

### 21. Clicking every person and every place: the biggest discovery of the night

Claude suggested using the same full check on people and places. At first I didn't understand what it meant, so it explained again: let a program click every clickable name in the text once for me, and count. 3,061 people and 1,223 places in all, done in a few minutes.

**Result one: 265 places opened empty.** And not obscure ones: **Zion, Samaria, Sodom, Sinai, Tyre, Sidon, Shiloh and Rome** all showed "named in 0 verses". Zion appears more than a hundred times in the Bible; my database said zero.

The cause was clean: in the verses' `mdText` these place names are links, but the graph has no matching `MENTIONS` relationship. Places are numbered alphabetically, and of the places numbered 1000 and up, 268 have no relationship and only 8 have one. So the original import **handled only the first 1,000 places and stopped**, and every place from "Ri" to "Z" was left out. This bug had been in the database from day one.

Why was it never found? Because the places we had tested were Jerusalem, Bethlehem, Jericho, Egypt, Babylon and Hebron, **all starting with letters before R**. Pure bad luck (or rather, too much good luck).

The fix is like the one for death places: a script (`tools/fix_missing_mentions.py`) that restores the 1,237 missing relationships from the links in the text, preview-only by default, run by me.

The finding has a knock-on effect: what we measured earlier tonight (the place formula, the places of events) was measured on data missing these 273 places, and should be run again after the fix.

**Result two: famous people with almost empty graphs.** Elijah is named in 92 verses, and his graph had only 2 nodes. Daniel (72 verses) also had 2. 34 people like that in all.

The cause was the rule we had set ourselves that afternoon (section 4): key verses = one verse per event. David has 3 events, so he was fine, but the prophets each have only one long event ("Prophecies of Elijah"), so only one verse was chosen. We changed that rule to fix David; it fixed David and broke Elijah, and we only went back to look at David.

The fix: first one verse from each event, then, if slots remain, the next-best verses from those events. Elijah and Daniel now show 7 nodes, and David is unchanged.

**What was fine should be written down too**: no node pointing at itself, no duplicates, no errors. 45% of people show only 1–2 nodes, which sounds terrible, but on checking, nearly all of them are named only once or twice (names in genealogies), and everything they have is shown. That is the data, not the rule.

**Takeaway**:

- This was the fourth full check of the night, and it found the most serious problem. 273 places had lost all their verses, Zion and Rome among them, and I had been using this database for most of a year.
- If the test examples share something (all famous, all early in the alphabet), they will all miss the same kind of problem together.
- When fixing one example (David), go back and check whether it broke another (Elijah). The most reliable way is still a full run.
- "The import handled only the first 1,000" is a very typical mistake. After importing data, count how much each kind of relationship actually covers.
