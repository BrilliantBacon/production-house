<!-- Theme component (DRAFT). The owner completes it later. Writers use what is written and never invent theme rules. -->

# Theme: easy English for kids (`easy-english-kids`), draft

```json
{
  "type": "theme",
  "id": "easy-english-kids",
  "version": "0.1",
  "status": "draft",
  "language": "en",
  "word_list": "components/themes/easy-english-kids/words.txt",
  "base_forms": ["s", "es", "ed", "ing", "'s"],
  "max_words": 7,
  "max_new_words": 1,
  "sec_per_word": 0.5,
  "min_text_s": 1.5
}
```

> **In one line:** an interesting story, split by episodes, in easy English like a kids' book. A draft: the owner of the house may complete it.
> **Rule for writers and reviewers:** use what is written here, and **never invent theme rules**. Write any guess under "Assumptions" in the storyboard.
> **The theme is brand-free:** it stays the same when the brand is swapped. The brand adds its own personality.
>
> Numbers live in the theme and format headers; if an example here differs, the headers win. Checklists and agent files name the values (for example `theme.max_words`).

## 1. Story type: episodic
- Every episode is a complete mini-story: the same cast and world, a new situation, no cliffhangers.
- The same story world again and again, each time with a new episode.
- **Long stories:** an episode of a long story answers its own question, and may then open a new one. Short episodes stay complete (`plan/story/story-process.md` §4).

## 2. Audience, and what "for kids" means
- **Audience:** everybody, also viewers whose own language is not English. So no hard English words.
- **"For kids" means:** easy words, like a kids' book, and **anyone can watch**. The stories are family-safe.
- It does **not** mean a show made only for children, and not one that teaches a word in each episode. Each of these is a theme of its own: ask for it in your project's `plan/core-bugs.md`.
- YouTube's "made for kids" setting is chosen by whoever posts, for each post; it is not part of this theme.

## 3. Language rules
- Short sentences, the simple present tense, common words.
- **Allowed words:** this theme's list (`words.txt`, generic) **plus** the series list (`components/series/<series_id>/words.txt`). The writer and the reviewer allow words from both lists.
- **Base forms:** a word counts as listed if its base form is listed (-s, -es, -ed, -ing; `base_forms`). The tools also accept:
  - the possessive 's;
  - the usual spelling changes: y → i (babies → baby, tried → try), a doubled last letter (stopped → stop, running → run), a dropped final e (liked → like, making → make).
- A contraction counts only if it is listed as written ("don't" is on the list), or if it is a listed word + 's ("it's" → "it").
- **New words:** at most `max_new_words` new word per episode, and the picture must show its meaning.
- Names and sound words count as words: they are fine when they are on one of the lists.
- No idioms, slang or word play that needs advanced English.
- Some listed words are still banned by other rules. For example, "buy": no ads (rule F1, review check L1).

## 4. Reading rules (starting values from subtitle practice; tune them from data)
- At most `max_words` words per text.
- Each text stays on screen at least `sec_per_word` × words + the format's `extra_s`, and at least `min_text_s`.
- One text at a time.
- Line length, the number of lines and the text size are in the format files.

## 5. Picture first
A viewer who can't read English still understands what happens. The text adds the joke.

## 6. Tone (draft)
Funny and warm. Family-safe.

## 7. … (the owner adds more later)

## Changelog
- 0.1 (draft): the first version; the owner completes it.
