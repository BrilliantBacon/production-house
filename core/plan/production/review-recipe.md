<!-- Working rules of Video production (functions VP8, VP16, VP18, VP24a, VP24b): how a picture or a film is looked at. v1.4. For every series and every format. -->

# The review recipe

*How a video is looked at before it goes out. This is the last gate: after it the video stands in the output, and nobody has watched it but us. In a studio nobody shows the client a film that was only checked for "is it what we planned?". It is screened on the big screen, somebody searches it picture by picture, the small things go on a list, and one last round mends them. This page says how we do that, so that the same review comes out whoever does it.*

**The order of the page:** §1 the rules of every look, large or small. §2 which look uses what. **§3 the film review, step by step.** §4 the polish round. §5 what the owner is told. §6 how we know that it works.

## 1. The rules of every look
1. **Who made it never passes it.** Whoever made it looks at it first and says what they saw; the verdict is somebody else's. (Where really nobody else can look, the pass says that it is the maker's own: `accept.py … --own-work "<why>"`. It is never signed with the name of somebody who did not look.)
2. **The cold look comes first, and is written down before anything is read.** Whoever has read the storyboard sees what was meant. After hours with a drawing nobody sees it any more.
3. **Look at the real thing:** the finished file's own pictures, or the film's own frame. A proof on a white ground is not what the viewer gets.
4. **Large first, phone size last.** A bad drawing hides in a small picture; a weak idea hides in a large one.
5. **A program looks at everything; the eyes look at what it names** and at the fixed samples of this page. Nobody finds one wrong picture among thousands, and no program knows whether a gag is funny.
6. **Look at what touches what:** a push and what moves, a drop and what it hits, a foot and the ground, a hand and what it holds. One picture before, at, and after.
7. **Look at the neighbours.** One picture of a fast move says nothing; five in a row say everything.
8. **A finding is a sentence a mender can work with:** the second, what a viewer sees (not how to mend it), how heavy it is, and the function it goes back to.
   - **must:** a viewer sees it and it hurts: a wrong drawing, a flicker, a thing that acts without a cause, a sound the story needs and nobody hears.
   - **should:** a viewer who looks there sees it. It is mended in the polish round.
   - **small:** only we see it. It is mended in the round with the others (§4). When nothing else sends the film back, it may stay, and its line says so.
9. **The mend is looked at by the one who found it,** in the film, large, old beside new.
10. **A verdict belongs to the picture it was given on.** The picture or the file changed: look again.
11. **The producer's verdict comes last,** after the reviewer's is on the record, and **nothing is told to the owner before it.**

## 2. Which look uses what
| Look | Its own page | From this page |
|---|---|---|
| A new view of a character (VP8) | `hero-drawing.md` §5, §6 | rules 1 to 11 |
| The build and the scene kit (VP8) | `video-production.md` §5a | rules 6 and 7. The drawer runs `filmcheck.py --brand <brand> --loop <name> --out <folder> --desk <season>/<lot>` on its loop before it hands in |
| The blocked film (VP16) | `video-production.md` §5b | the same two rules, on the film's own frame. Before the director looks, the producer runs `filmcheck.py <content_id> --frames <the drawn pictures>` (the search needs a drawn film) and `seecheck.py <content_id>` (can one see him, the others, and what must be seen?); for a film longer than a minute also `stays.py <content_id>` (how long it stays in one picture) |
| The movement (VP17, VP18) | the same | rule 7 for every move the director's motion points name. **The film maker searches the drawn frames before the sound and the finish** (`filmcheck.py <content_id> --frames <the frames' folder>`) and looks at every row, **the sheets `first` and `cuts` before the others:** a wrong picture costs a few frames then, and the whole finish later |
| **The finished film (VP24a)** | **§3 below** | everything |

## 3. The film review (VP24a `review_film`), step by step
**In:** the finished file. **Out:** `<piece>/review.md`, with its findings and a verdict on the record.

**Who:** one who made nothing of this film. For a format whose rules say so (`"fresh_review"`: the long one) that is the film reviewer (the agent `reviewer`, the same one for the whole season), and the producer reads the page, looks at every finding large, and gives the last verdict. For a short it is the producer alone, who draws nothing (a producer who made the film himself: first the director, `--by director`, then his own pass; `producer.md` §1c). **A film reviewer who has already looked at this film's drawings one by one** (the on-model look) knows them: the cold look of step 1 is then still theirs, but what they passed there they look at again as a viewer does.

**One command makes everything there is to look at and drafts the page;** the reviewer looks and answers:
1. `python3 src/prod/review.py <content_id>`: the cold sheets and step 1 of the page. Then start `… --make` in the background: it runs the programs of the later steps.
2. Write step 1. Then the same command again: the other steps are on the page, with their pictures and numbers.
3. `… --check` names what is not answered. `… --seen pass|revise --by <who> --note "<what was seen, in a sentence>"` is the verdict.
- **Closer at any time:** `… --close r12,m31` gives rows of the search large (r: a sudden place, m: a fast move, f: one of the first, c: the two pictures of a cut); `--close 12.5@600x400` cuts five neighbouring pictures round a point of the canvas; `--close #300` gives the whole frame.

| | Step | You look at | You write down |
|---|---|---|---|
| 1 | **Cold.** Open nothing else yet | one picture of every second (a video under a minute: every half second; one of a few seconds: twenty-four of them, or a few more), in order | the story as you saw it, in five sentences; the strongest moment and the weakest; the second at which you would swipe away; what you did not understand |
| 2 | **Every picture searched** (`filmcheck.py`) | **first the few that the scene itself finds odd** (`first`): a thing that lay there and is gone, one that is in another hand and elsewhere, a strip of somebody who stands at the side, a blow of which no picture shows the touch; **and, of a film whose player starts it again, the seam:** its last two pictures and its first three, in one row. **Then the cuts** (`cuts`): the last picture before each and the first after it. Then its rows: five neighbouring pictures round each place where something is there, gone or elsewhere from one picture to the next, the strongest of each minute. **And its fast moves:** five pictures of every move in which something goes 30 px or more from one picture to the next | of each of the first rows, whether it is meant. Of the seam: does the film run on into its beginning, or does one see a jump? Of the cuts: is he the same on both sides, with the same things on him, in his hands and beside him, in the same look and light? Of the others only the faults: the row, and what a viewer sees. Most of these are meant: an eye that shuts, a splash, a light that goes on. Of a fast move: is every picture whole (no body without its head), can one tell who is who when two of them are in front of each other, does anything go through anything. (A search of one stretch, `--from`, `--to`, or of the pictures alone, `--no-engine`, is a help while something is mended: it is written beside the film's own search, `filmcheck-part.json`, and does not count as it) |
| 3 | **Him, large** (`screening.py`, `seecheck.py`) | about ten whole frames at full size, one of each part of the film | the questions of `hero-drawing.md` §5. And **can one see him?** The program has looked in every shot: how large he is against the staging sheet, whether weather or a line lies across his face, whether his outline stands off the ground. **And can one see the others:** the cast's other characters in every shot, and each thing a claim wants seen, at its second (figures in the colour of their ground hold every claim, and so does a thing that is a dot on a phone). Each place it names is meant so, or a fault |
| 4 | **Cause and effect** | every hit of the soundtrack as three pictures: before, at, after. **And what changes without a sound:** each moment of the storyboard that no hit shows, as five pictures round the place that changes most | what answers without being touched, too early or too late; a picture that is not the picture of its sound. Of a silent change: who or what makes it happen, and does one see it? A thing that is there, grows, opens or goes out by itself is a finding |
| 5 | **The sound** (`hitcheck.py`) | nobody here can hear: how far every hit stands by itself over everything else at its moment, as a phone plays it, and what covers a weak one | for each hit that is lost or faint: does the story need it? Whether the loudest moment of the film is the loudest of the story; whether the quiet places are quiet; a sound without a picture, a hit without a sound |
| 6 | **The pace** | where he does not move at all, the shots that are twice as long as the others, the longest time without a new beat; in a film longer than a minute, where it stays in one place at one size, over its cuts too (`stays.py`) | each one earns its time (he laughs, he waits, one reads his face) or it drags |
| 7 | **The owner's last word** | the last notes of the owner on this episode and season, one row each. A film that was made again: the older one beside it (`--beside <its content id>`) | what one sees now, honestly: answered, better, or not. And where the new film is worse than the older one |
| 8 | **The door** | the first second; the thumbnail as small as in a list | what one sees first, and why one would stay |
| 9 | **The findings** | everything above | one table: the second, what a viewer sees, how heavy, which function it goes back to, its state: `open`, `mended`, or `stays: <why>` |

**The verdict** is `pass` when no *must* is open, else `revise`. The program refuses a pass while a place is not answered (a question that was cut out, or answered with a dash, is not answered) or a *must* is open, and it ties the verdict to the file: another file needs another look, also when nobody had given a verdict yet: `--again` shows what changed, and the answers stay. `accept.py piece` asks for the producer's pass (and for the film reviewer's record, when the format wants one).

**What no step of this page can say:** whether it is funny, whether it sounds right to an ear, whether the movement feels alive at full speed. Those are the owner's (§5).

## 4. The polish round (VP24b `polish`)
**In:** the findings that are open. **Out:** the mended film, and the same page with every finding `mended` or `stays`.
1. **Every finding goes to the function that owns it,** never to whoever is near: a drawing to the kit (VP29), a contact or a moment to the storyboard (VP10), a move to the scene (VP17), a level to the sound (VP19), the file to the finish (VP21).
2. **All of one round go out together,** to the film maker: the frames are made again once. A mend of the sound alone needs no frames: `finish.py <content_id> --sound-round` lays it, finishes it alone and measures it, and the numbers are the finished film's.
3. **After the mends:** the checks of every function that ran again, the finish, and then `review.py <content_id> --again`, all with one command, in the background: `python3 src/prod/closing.py <content_id>`. The program lays the mended film beside the one that was looked at, names every place where the two differ, and asks. **A place that changed and was not meant to is a finding.** The one who found a thing looks at its mend (rule 9): when the format wants the film reviewer, their pass is asked for on the mended file, or the producer's sentence why it is not needed (a level of the sound: `--without-eye "<why>"`).
4. **What stays, stays with a reason:** "it cannot be drawn that way", "it would cost the rhythm". "No time" is none. "Small" is one only when nothing else sends the film back (§1).
5. **Two rounds at most.** What is still open then is a *must*, and the video goes back to its blocking or its kit; or it stays, and the owner is told.
6. **When a finding comes up in a second video** it is no finding any more but a fault of a function: one row in `plan/core-bugs.md`.
7. **A round after the film is finished** (what the owner sends back; small things that were named and stayed, or that the owner names beside an OK; a fault that we find later) makes the next version of the film; the finished file is never changed. The version begins as that film, with this page in it (`video-production.md` §5b step 1), so the round goes on where the last one ended: each thing is a row of §9 with who found it, the mends go to their functions, one command closes the film, and it is laid beside the very file that went out. **Only the places that were meant may differ.** The same eyes look once more, at these places alone. When it is accepted, it takes the older one's place in the output.

## 5. What the owner is told
The video is in the output, and the owner watches and listens there when they like; everything else is our work. The message is short, asks for no OK, and is written after the producer's own pass:
- where the video is (its path in `output/`), what it is, how long, and what is new in it since the owner's last word, in two or three sentences;
- **what we cannot judge ourselves:** the sound by ear, the movement at full speed, whether it is funny. At most three questions, each with its minute and second;
- what stays although we saw it, and why. The video list (`storypack.py --videos`) takes it from the page's findings. Nothing is hidden: a fault the owner finds and we had seen is worse than the fault;
- never a verdict before it is on the record, and never "it is finished" while a *must* is open.

## 6. How we know that this works
It is measured like every other review (`video-production.md` §7): what it caught, what it missed, what it cost. **A fault the owner names and the review did not is a hole in this page:** one more line in a step of §3, or one more thing a program measures, before the next film.
