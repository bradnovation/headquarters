---
name: recall
description: Any fact, price, promise, past ruling or "what did we decide" about this organization, and before ANY question goes to the operator: ask the record, answer with file and line, or say "not recorded".
---

# recall - ask the record, do not carry it
<!-- file-class: DOCTRINE -->

Context is the expensive place to keep a fact. The record already holds it, and
one question costs about a thousand tokens once, instead of a whole file on every
later turn. So: start small, ask, answer, forget.

## 1. Ask

```bash
python3 scripts/memory/memory.py ask "the question" --also "the same in the record's words" --also "a third wording"
```

Always give two or three wordings in the first call: the operator's words, then the
words a file would use ("helpers" is "subagents", "lawyer" is "general counsel").
Add `--asof YYYY-MM-DD` for how things stood at the end of a date. `memory.py history "subject"`
shows older values with the dates they held.

Weak or off-target results: ask once or twice more with different words. When a
result is clearly the right place but is cut short, open that file at those lines
and no more.

## 2. Answer

- **Only from the words returned,** with the path and line. Copy figures and
  conditions exactly; a cap that applies "per week, not per run" loses its meaning
  without the second half.
- **`current` beats `replaced`.** Never give a replaced value as today's. If the
  question is about the past, say the date it stopped being true.
- **`example` is not ours.** It is invented to show a shape. If only an example
  has the value, the answer about this organization is "not recorded", unless the
  question asks about the example itself.
- **`blank` means nobody filled it in.** That is also "not recorded", or "not set".
- **Related is not an answer.** A passage on the same subject that does not state
  the thing asked is "not recorded". Say that, and name the wordings tried. Never
  fill the gap from general knowledge.
- **Raised but never answered is its own answer.** If the record says a question
  was asked and left open, or reserved for the operator, say "left open" and cite
  that line. "Not recorded" is for things nobody wrote down at all.
- **Unclear stays unclear.** "Keep it at 99 for now", "until spring", two live
  records that disagree: report the words and the condition, and say it is not
  settled. Do not round it up to a ruling.
- Before a quote goes into anything durable, prove it:
  `memory.py check PATH "the exact words"`.

## 3. Before any question to the operator

```bash
python3 scripts/memory/memory.py settled "the question" --also "other wording"
```

If a live ruling answers it, act on the ruling and cite it. Do not ask. If a ruling
half-answers it, ask only the open half and quote the ruling in the question.

**A remembered yes is not a new yes.** A ruling can settle what to do. It never
approves a new send, payment, deploy, publication, contact or change to a gate:
those need the operator's word each time (`CLAUDE.md`, section d).

## 4. When something is decided

Write it the same session, in the operator's words, in `DECISIONS.md` in its format.
What it replaces gets its *Superseded by R-n* line. The index picks both up on the
next question; nothing else has to be updated. A decision with a condition keeps the
condition in the entry. `vault/` is never indexed and never quoted (G5).
