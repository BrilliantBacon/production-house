<!-- The sheet of the set-up review: the main program's step `review_setup` (plan/operating-new-series.md §2). The reviewer follows it; the producer starts the reviewer with it. -->

# The set-up review: the reviewer's sheet

> **What this is:** the one review of a new series' first set-up. The set-up is written once per series, and everything is made from it: the story plan, every script, the character's drawing, every video. A mistake in it is written, drawn and animated before anybody sees it. So it is read once, cold and carefully, before the first story plan is written.
>
> **Why:** a character page that goes unread to the drawing shows its faults only when he is drawn: a mark whose side is said two ways, parts too small for the jokes that hang on them, a shared rule that speaks of another kind of hero.

## 1. The step, as a function
| | |
|---|---|
| **Name** | `review_setup` (the main program's; once per series) |
| **When** | after the story's order passes its check, before the story brief and the story plan (`plan/operating-new-series.md` §2). Run again only for what was added later: a second setting, a second style |
| **Input** | **the set-up pack:** `python3 src/setupreview.py pack` lists it: the character page, the story canon, the settings, the series' orders, the kit card when a kit is opened; and every page of the shared library those orders name (`python3 src/order.py show <order id>`: the format, the platform fits, the theme and its word lists, the look card, the fixed rules; with a season's order also the style sheet and the engine card). **Not the story's own pages** (a brief, a story plan, a script) and nothing made from the pack (a drawing, a model sheet, the kit's manual): they are what the pack is for. **What was asked for** (`input/character.md`, and "The idea" on the order page) is read last, for question E2 only |
| **Who** | one fresh reviewer (an agent with no part in writing the pack; Opus 5.6, max effort), started by the producer with this sheet and the project folder, and nothing else: no summary of the idea, no intentions. Resumed once, to check the mends |
| **Output** | `components/brands/<code>/setup-review.md`, in the form of §4; and its record, written by `python3 src/setupreview.py approve --by producer` |
| **Done when** | the record is a pass: every finding has the producer's answer, and every finding that must be mended has the reviewer's `ok` |

**The order of work:**
1. The producer: `python3 src/setupreview.py check`. What a program can see is mended first (0 errors; each warning is mended or left for the reviewer).
2. The reviewer, first call: reads the pack cold (§2), then against the questions (§3), and writes the review (§4). It changes no other page.
3. The producer answers every finding in the review's "Answer" column and mends the pages (a mended page gets a new version and a line in its changelog; **then the story's order names the new version**: no story is approved against it yet, so the line is simply written, and `python3 src/setupreview.py check` warns until it is): `fixed: <what changed>`, `kept: <why>`, or `owner: <the question>`. A change of the brand (the character page) or of a fixed rule is the owner's: the producer may mend a slip of words; a change of who he is or how he looks is put to the owner and written in the series' `plan/state.md`.
4. The reviewer, resumed: checks the mend of each finding that must be mended, and writes `ok` or `open: <what is still wrong>` in "Check". It may say there that it was wrong. It reads the mended pages once more as a whole: **what a mend brought in** (a new contradiction) is a new row at the end of the table, and only that; the limit of 25 is for the first call. The producer answers a new row like any other; a new `must` row needs the reviewer's `ok` (one more call), a new `should` or `could` row only the answer.
5. The producer: `python3 src/setupreview.py approve --by producer`. Then the story brief.

**The first season's order** (`plan/operating-new-series.md` §2) is drafted after the story plan. Its production lines (the style sheet, the kit, the engine, the captions, the file) are read against §3 part D by the producer when it is drafted; the reviewer is not started again for them.

## 2. The cold read (before the questions)
Read the character page from top to bottom once, as someone who has never heard of this series. Then, **without looking back at it,** write in the review's "The cold read":
- who he is and what he wants, in two sentences;
- what he looks like, in two sentences: enough for someone to pick him out of ten other cartoon characters;
- what is funny about him, in one sentence;
- the first thing you did not understand or could not picture.

If you cannot write one of these, that is the first finding.

## 3. The questions
Answer each with the page and the line. A question with nothing to say gets no finding.

**A. The character page: can he be written?** (the head of story's eye)
1. Is there one clear want, and one flaw or wrong belief that makes trouble every time? Could you name three different situations it would make funny, that are not on the page?
2. Does he stay one character: does any line of his nature contradict another?
3. His voice: if he makes no sound, what carries his feeling instead (which parts of him)? Is that said?
4. His world and cast: does every person or animal he meets have a reason to come back? Is anything named that the setting does not hold?
5. The rules of the brand (the page's review rules and rules for all content): can each be checked on a finished video? Does any rule stop the jokes the character is built for?

**B. The character page: can he be drawn, and read on a phone?** (the production designer's eye)
1. **His looks in words** are what the builder draws him from. Could two artists read them and draw the same character? Name every word that leaves a choice open (a size, a shape, a colour, a place).
2. **A mark on one side** (one ear, a spot): is it named by his own side, in every place it is named? A character facing screen right shows us his own right side. From the side that does not carry the mark, what is left to know him by?
3. **The parts that carry feeling and jokes** (the eyes, the brows, a hand, a lid: whatever the page's signature moves use): are they said large and clear enough to read when he is small on a phone? A white part on a pale ground, a dark eye on a dark face, a thin arm: say so.
4. **His signature moves and states:** is each one a change big enough to be seen in the widest shot? Is each extreme state (sunburnt, covered in flour) described so that he is still plainly himself?
5. **Against the look card and the style sheet** the order names: does anything in his looks ask for what that look or that style does not do?
6. Does the page name a colour code, a file of a kit or one of its drawings? (It must not: those are the kit card's. The pictures that were given, in `ref/`, it does name, each with what in it counts.)

**C. The setting and the canon**
1. Does the setting hold every place and thing the character page and the canon name, and nothing that contradicts them?
2. Is it one place a viewer can learn in one video? What in it comes back in every video?
3. Does the setting fix a side of the screen? (It must not: the staging sheet does that.)
4. The canon: is every entry something that exists before any story, with a rule that can be kept?

**D. The lines of the orders**
Read the order as a table (`python3 src/order.py show <order id>`) and open every page it names.
1. For each line: is the page it names the right one **for this series**, or only the one the starting order brought? Say which lines were never decided for this series.
2. Does any page the order names speak of a character or a world that is not this series' (a shared rule that names one kind of hero, a theme's example, a word list)? Name the page and the line: the recipe holds no series (`plan/conventions.md`).
3. The theme and its word list, the tone, the format, the platforms: does this character fit them? Is any on-screen word the page uses missing from the word list?
4. The numbers (how many videos, their length, the spares): are they the house's of today, and right for a first season?
5. `purpose`: is the run named as what it is (a test, or real)?
6. The production lines, when the first season's order exists: the style sheet, the kit (this series' own), the engine, the caption styles, the file: each right for this series.

**E. Across the pages**
1. Is any fact said in two places in two ways (a side, a colour, a name, a size, an age)?
2. **Against what was asked for** (`input/character.md`, "The idea" on the order; open them only now): is each of its lines on a page a module reads, and said the same there? Name what was left out or changed. Drawings were given: do the looks in words describe the character in them? Is every idea of the producer's marked `(proposed)`?
3. What will the owner be asked later that could be asked now (a name, a side, whether the series is real)?

## 4. The form of the review
`components/brands/<code>/setup-review.md`:

````markdown
# The set-up review: series <code>

```json
{
  "type": "setup_review",
  "series": "<code>",
  "reviewed_by": "reviewer/<model name>",
  "reviewed_at": "<YYYY-MM-DD>",
  "read": ["<every page read, with its version: components/brands/<code>/brand.md@1.0>"]
}
```

## The cold read
<the four answers of §2, written before the questions>

## Findings
| # | Page | Finding | How bad | Answer | Check |
|---|---|---|---|---|---|
| 1 | <the page, and the line or section> | <what is wrong, and what it would cost later; one finding per row> | must | | |

## What is good (keep it)
<three lines at most: what must not be lost in the mending>
````

- **How bad:** `must` (it would be written, drawn or animated wrong, or two pages disagree), `should` (it would cost a round later), `could` (a better word). No other word.
- **One finding per row,** in plain words, with the page and the line. Write no `|` inside a cell: a program reads the table.
- **"Answer" is the producer's and "Check" is the reviewer's, resumed.** Leave both empty on the first call.
- A review with no finding still has the table's first two lines.
- At most 25 findings: the ones that would cost the most. A taste point that is the owner's (is he likeable; his name) is one finding marked `could`, with "for the owner" in its text.
