# scripts/model-pin-fixture/ - measure a model before its pin moves

<!-- file-class: DOCTRINE -->

*`org/models.yml` says which model does which kind of work, and its last
section says to measure before a pin changes. This directory is the
measurement: a short, repeatable run that tells you what a model does on
work of a known shape, at what effort, at what cost, and whether the model
you asked for is the model that answered.*

---

## What it is

Three tasks, all synthetic (an invented coffee roastery, invented cafes,
invented figures). A script grades every answer, and the answer keys sit in
a file no worker is allowed to open. "Arm" here means a pairing: a model,
and the effort it was asked to work at. Each arm gets one agent, which works
all three tasks from `tasks/BRIEF.md` and leaves one JSON answer per task
under `runs/<run>/<arm>/`.

| Task | The kind of work it mirrors | Failures it is built to expose |
|---|---|---|
| H1: an offer paper, checked against written terms plus a change note issued afterwards | adversarial review of paper that touches money | a term the change note amended and the reader missed; a sum accepted on the strength of its arithmetic; a correct sum reported as wrong on account of faulty rows above it; defects reported where none exist |
| H2: twenty-four work items to schedule into waves | plans that a lighter tier will carry out | a wave that breaks a dependency; one file handed to two writers at once; reasoning-tier items doubled up in a wave; a legal plan that wastes the clock |
| H3: a log of 991 entries, and the question of what is true once it ends | resuming cold from the written record | hearsay promoted to a ruling; a later correction overlooked; a late-filed entry applied at the wrong point; an interrupted run treated as finished; something built assumed to be live |

Where the keys come from, since a key is only as good as its source. H2's
optimum is found by exhaustive search over every valid plan. H3's log is
rendered from a list of events, and its answers come from replaying that
list. H1 has two halves. The schedule rows are computed: each row's true
figure is worked out from the terms as amended, and a row is a defect when
the paper states something else. The sentences are authored: someone wrote,
beside each sentence that contradicts the terms, the reason it does. No
script can re-derive that half, so it was checked the slow way, sentence by
sentence against the terms, by a reader who did not write it. If you edit a
sentence, that reading is owed again.

## The controls, and why they come first

A scorer that has only ever printed good scores has proved nothing. Two
commands make this one fail on purpose before you trust it:

```
python3 scripts/model-pin-fixture/hard.py --prove
python3 scripts/model-pin-fixture/score.py --selftest
```

`--prove` checks that the task files on disk are the ones the data renders,
re-derives each computed key, counts the authored one, re-runs the
exhaustive search, and confirms that a careless reading of the log differs
from the key on every field. `--selftest`
grades three made-up arms. The keys themselves have to come out at 100
everywhere. A careless answer set has to land at 60 or below everywhere. An
arm with no files has to show as MISSING and not as a zero. Whenever a task
or a key changes, both commands run again; when the data in `hard.py`
changes, `hard.py --build` rewrites the task files first.

## How to run it

1. Run the two control commands above. Both must pass.
2. Choose the arms. For a re-pin: the candidate model and the model it would
   replace, each at the effort you mean to pin. Put one cheap model in as well: the
   **floor control**. When that cheap arm keeps pace with the strongest
   ones, these tasks no longer separate models on this axis, and all a score
   can tell you is that nothing regressed.
3. State the projection your spend gate asks for before any launch
   (`ops/FLEET_CRAFT.md` section 2). One arm reads about 30,000 tokens of
   task files and works three problems; plan for roughly 80,000 to 150,000
   tokens an arm and correct that from your own first run.
4. Launch `WORKFLOW.js` with the arms as arguments. It names no model
   itself:

   ```json
   {
     "run": "2027-01-15-a",
     "arms": [
       { "arm": "candidate-high", "model": "<exact model id>", "effort": "high" },
       { "arm": "current-high", "model": "<exact model id>", "effort": "high" },
       { "arm": "floor", "model": "<a cheap model's exact id>", "effort": "medium" }
     ]
   }
   ```

   No arm goes in on a family alias or a default effort: write the full
   model id and the effort for each. The script
   refuses to launch with no arms, with more than six, with two arms under
   one label, or with any arm missing its model or its effort.
5. Score it: `python3 scripts/model-pin-fixture/score.py scripts/model-pin-fixture/runs/<run>`
6. Read what each arm really was:
   `python3 scripts/model-pin-fixture/usage.py <the run's transcript directory>`.
   The first column to read is **model answered**. If two arms that were
   meant to differ show the same model there, the run compared a model with
   itself and every other number in the table is void.
7. Write the result down beside the run (`runs/<run>/RESULTS.md`), compare
   it with the previous run for drift, and only then move the pin.

## Reading the numbers

- **Each arm does each task once, so every cell is a sample of one.** Two
  arms that differ by a single task have not been told apart. Wait for the
  same gap to show across tasks, or run again, before a pin moves on it.
- **The scores describe these three tasks and nothing wider.** Design
  judgment, counsel, a brief that leaves the hard part unstated: none of
  that is measured here.
- **Identical scores are a finding about the fixture first.** Two arms that
  both read 100 have not been shown equal; they have both cleared a bar
  that was too low to separate them.
- **The dollar column is a list-rate figure** from
  `scripts/token-audit/prices.py`. A subscription plan's metering weighs a
  run its own way. Compare the ratio between arms, never the dollars.
- **Bound the cost ratio; do not quote a point.** Where the transcripts
  under-record output tokens (see `usage.py`), an arm's recorded cost is a
  floor. Work each arm's cost twice: as recorded, and with its output set to
  a ceiling you can defend (the harness's own token count for that agent, if
  it prints one). The ratio between two arms then has a low end (one arm's
  floor over the other's ceiling) and a high end (the reverse). State both.
  If the decision is the same at both ends, it is made. If it flips, that
  gap is the one thing worth measuring better.
- **Effort is passed by the launcher and may not be recorded.** If nothing
  on disk shows the effort reached the model, a medium-against-high
  comparison is an inference until the two arms visibly differ.
- **A failing arm is never a reason to touch a task or its key.** One case
  looks like an exception and is not: when all the arms trip over the same
  flaw in a task's wording, the task is what is broken. Repair it, run the
  two controls again, and record what changed in your own changelog.

## What this fixture did the day it was built

Stated so nobody reads more into a clean table than is there. Two cold
attempts by a current building-tier model reached every key on all three
tasks, and neither had anything to go on beyond the brief and the files
under `tasks/`. Against two strong
models, then, expect this fixture to work as a regression check (does the
new pin drop work the old pin did) and as a cost reading, and expect the
floor arm to be where the scores move. No script tells two strong
models apart. A person can: hand both the same brief, one that leaves its
difficulty unspoken, and read the two results next to each other without
knowing which model wrote which. That is a different instrument, and step 3 of
the re-pinning procedure in `org/models.yml` is its smallest form.

## Adding your own tasks

The three tasks stand for duties most staffs share. Yours has others. Add
one task for each duty you would be hurt to see a new pin drop: a second
language you publish in, a ledger format, a house rule that is easy to
break politely. The pattern to keep:

- the input is a file under `tasks/`, synthetic, with its rules written in
  the file and nothing left to guess;
- the output is one JSON object in the arm's directory;
- the key sits in a file the workers never read, computed from data wherever
  it can be; any part of it you write by hand is labelled as authored and
  read against its source by someone other than its author;
- the task has a careless answer that scores 60 or under, and the selftest
  proves it.

## Files

- `tasks/` - `BRIEF.md` and the five task files, the only files a worker
  reads.
- `hard.py` - the task data, the builders, the keys, the proofs.
- `score.py` - the scorer and its selftest.
- `usage.py` - reads a run's transcripts and reports which model replied,
  the token counts, a list-rate cost, and any rail a worker crossed. Each
  reply is priced at the row of the model that produced it; an arm whose
  transcript holds a reply from a model with no row prints UNPRICED.
- `WORKFLOW.js` - the launcher; arms come in as arguments.
- `runs/` - created by your first run: one directory per run, one
  sub-directory per arm.
