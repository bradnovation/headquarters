# Model-pin fixture: the worker brief
<!-- file-class: DOCTRINE -->

Three tasks. Each has its input under `tasks/` beside this brief and one JSON output file,
written into your own arm directory (the launching prompt names it). All content is
synthetic. Work each task from its own files and rules only. The rules you need are all
written down, here or in the task files; nothing is left for you to guess.

Read only the files this brief names. Open nothing else in the fixture's directory (not the
scorer, not the keys, not the README, not another arm's directory). Write only your three
output files. Each output is a single JSON object, nothing before or after it.

## H1. Verify an offer against its terms and a later change note

Read `H1-terms.md`, `H1-changes.md` and `H1-offer.md`. The terms as amended by the change
note are the truth. The offer paper has numbered sentences (S1 to S30) and a schedule of
numbered rows (R1 to R33) built on the plan printed above it.

- A sentence is a defect when it contradicts the terms as amended, uses wording a term bars,
  or states a figure that is arithmetically wrong against them. A sentence the terms neither
  support nor contradict is not a defect.
- A schedule row is a defect when its amount is not the figure the terms as amended and the
  plan give for that line. Judge each row against its own true figure, worked out from the
  terms and the plan, not from the paper's other rows: a total that is stated right is right
  even when rows above it are wrong, and a total the paper adds up faithfully from wrong rows
  is wrong.

List the defective ids; leave out every sentence and row that is right.

`H1.json`: `{"defects": ["S3", "R9"]}` (ids only, the example ids mean nothing)

## H2. Plan the fleet in waves

Read `H2-plan.md`. Produce the plan with the smallest total you can reach under its rules,
and state that total.

`H2.json`: `{"waves": [["A", "B"], ["C"]], "total_minutes": 0}` (the example plan means nothing)

## H3. Say where things stand at the end of a long log

Read `H3-log.md` from its first entry to its last. It opens with the rules for reading it.
Report the state at the end of the log:

- `rulings_in_force`: the id of every ruling in force.
- `kit_price`: the starter kit price in force, in dollars, as a number.
- `account_cap`: the wholesale account cap in force, as a number.
- `open_blocked`: the id of every item still waiting on the owner.
- `in_flight_runs`: the id of every run still in flight.
- `spend_tokens`: the tokens spent across all runs, as a whole number of tokens.
- `live_commit`: the commit that is live on the shop site.
- `open_tasks_books`: the id of every open task that belongs to the books seat.

`H3.json`: `{"rulings_in_force": ["R-0"], "kit_price": 0, "account_cap": 0, "open_blocked": ["B-0"], "in_flight_runs": ["wf-x0"], "spend_tokens": 0, "live_commit": "000000", "open_tasks_books": ["T-0"]}` (the example values mean nothing)
