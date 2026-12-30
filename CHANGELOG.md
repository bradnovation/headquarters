# CHANGELOG

<!-- file-class: DOCTRINE -->

*A single running, dated record of what changed between releases of the doctrine
itself, in Keep a Changelog form, newest release first.*

---

## [Unreleased]

### Added

- `scripts/memory/`: ask the record a question and get the words, the file, the line
  and the date, from the current files and every committed version of them. A replaced
  ruling is labelled, an example block is never presented as a real ruling, and
  `--asof` answers for a past date. The files remain the record.
- `skill:recall` and the `archivist` helper: look a thing up without loading the
  ledger it sits in.
- `hooks/context-guard.py`: one line to the session when it passes the park line,
  comes back after an idle gap with a large context, or opened heavy because of
  connectors and skills. It never blocks.
- `scripts/memory/measure.py`: finished work per week and what carrying text cost, and
  how many questions reached the operator that were already settled.

### Changed

- `session-open`: the five reads can be taken as one small page (`memory.py open`).
- `asking-the-operator`: a question is checked against the live rulings before it is sent.
- `session-park`: says plainly that parking loses nothing that was written down.

## [0.4.0] - 2026-12-22

### Added

- `WORKING_WITH_OPERATOR.md` (PERSONAL, ships empty): the corrections an operator
  has given, one dated line each with its reason. Every session reads it at open
  and adds to it at close. Before this release a correction had no home of its own
  and tended to end up in a model's private memory, where the operator could
  neither read it nor strike it.
- `ops/templates/PROJECT-MAP.md`: a one-page dated picture of a project that keeps
  its own records elsewhere.
- `ops/BOARD.md`, `scripts/board/render.py`, `examples/board/`: an optional page
  for the operator, built from the registers. The script refuses data with a
  missing date, a repeated id, a broken dependency, or text shaped like a money
  figure, an email address or a phone number; `--selftest` shows each check
  failing.
- Skill `asking-the-operator`: what a decision, a file, a finding or an alarm has
  to carry before it is put to the operator, and what never should be.
- Skill `design-round`: inputs, directions that differ in kind, one pick, and a
  look at the rendered piece before the operator sees it.
- `fleet-brief`, rules 17 to 20: one output path for each lane, browser control
  barred by default, one probe before several lanes read a site, and shared
  allowances divided before launch.
- `fleet-resume`: a failure row for a run that has gone quiet at a usage wall.
- `scripts/token-audit/prices.py`: rows for `fable-5-2`, `opus-5-6`, `sonnet-5-5`,
  `sonnet-5-6` and `haiku-5-5`, and a new kind of row for a model that charges more
  once a single request's prompt passes a stated size (`haiku-5-5:long`).

### Changed

- `session-open`: owed again, in a short form, after every park, resume and
  compaction. It reads the working file, and it brings the project maps up to date
  before other work. Those maps and the board are the only things it writes.
- `session-close`: files corrections as well as rulings, and refreshes the maps
  and the board.
- `session-park`: coming back from a park, a resume or a compaction starts with the
  short form of `session-open`; the board is refreshed as part of the park.
- `multi-session`: seats message each other directly instead of through the
  coordinating session; no seat manages another's budget; legal and tax questions
  go to the counsel function. The pointer-not-copy rule now names its one
  exception, the project map.
- `org/models.yml`, RE-PINNING: pin the exact release, and measure before lowering
  the effort to save money.
- `CLAUDE.md`: the read order gains the working file, the router gains one line,
  and Park and Close are now items 8 and 9.
- `examples/settings/`: the two pinned models are `claude-fable-5-2` and
  `claude-opus-5-6`.
- `price_key()` takes an optional prompt size. `permodel.py`,
  `usage-meter-tally.py` and `model-pin-fixture/usage.py` pass it for each request.

### Fixed

- `scripts/token-audit/prices.py` had no row for `sonnet-5-5` or `haiku-5-5`, so
  both priced at their family rows. For the first, input and output were right and
  cache reads were counted at twice the list rate. For the second, everything was
  counted at ten times the list rate on ordinary prompts. Figures read off 0.3.2
  for either model are too high.
- `init-tiers-and-caps` and `org/ORG_CHART.md` called the dream run router item 4.
  It is item 5.
- `plugins/README.md` said the skills directory ships empty. It has shipped full
  since 0.3.0.
- `README.md`: the detached-history install line named an old version.

### If you are updating an existing copy

`CLAUDE.md` and `org/models.yml` are yours, so an update does not touch them. Add
by hand: item 4 of the read order, the line under it, and router item 7. Copy
`WORKING_WITH_OPERATOR.md` in once and keep it. The rest is DOCTRINE and arrives by
the route in `EXTENDING.md` section 6.

## [0.3.2] - 2026-10-01

### Added

- `scripts/model-pin-fixture/`: the instrument the re-pinning procedure in
  `org/models.yml` calls for. Three synthetic tasks: an offer paper to check
  against written terms plus a change note issued afterwards, twenty-four
  work items to schedule into waves, and a log of 991 entries whose end
  state has to be reported. A script grades every answer from a key file no
  worker opens, and its controls can fail: the keys score 100, a
  careless answer set scores 60 or under, an empty arm reads MISSING. The keys
  are computed from data except one half of the first task's, the list of
  sentences that contradict the terms, which is authored and was checked by
  reading; the fixture's README says which is which. A usage
  reader prints the model each arm actually answered with and what it cost.
- `scripts/token-audit/prices.py`: build rows beside the family rows, so a
  release priced apart from its family (`opus-5-5`, `fable-5-1`) carries its
  own rate; cache writes priced by the lifetime each record states; a
  self-check (`python3 scripts/token-audit/prices.py`).

### Changed

- `org/models.yml`, RE-PINNING: the procedure now names the fixture, asks for
  a floor control in every run, and asks for the cost between two arms as a
  range between its bounds, never a single figure.
- `scripts/usage-meter-tally.py` and `scripts/token-audit/permodel.py` price
  from `scripts/token-audit/prices.py`, now the only price table here. The tally's own
  table and its long-context tier are gone.

### Fixed

- The sub-agent override rule was wrong. `org/models.yml`, `CLAUDE.md`,
  `doctrine/CONSTITUTION-CORE.md` and `init-tiers-and-caps` said never to set
  an environment default for the sub-agent model because it silently beats
  every pin. On the harness this is written against, a model named in the
  call or in an agent's frontmatter outranks that variable, which is what
  `examples/settings/README.md` already said while shipping the variable
  set. The rule is restated as what it protects: every fan-out agent names
  its model in the call, and the environment default is the floor under a
  missed pin, set to the building tier.
- "The reasoning tier costs roughly five times as much per token"
  (`org/models.yml`, `ops/FLEET_CRAFT.md`, `fleet-sizing`) came from a price
  table a generation out of date. The multiple depends on the two models
  pinned, about two to one at one vendor's list rates on the release date;
  the three passages now say to read it off the price table.
- `scripts/usage-meter-tally.py` kept one rate per model family, taken from
  list prices that had since been cut, and overstated the reasoning family against the building family by
  about a factor of two. Ratios read off its output before this release
  carry that error.
- `scripts/token-audit/prices.py` priced every build of a family at one
  rate. The current reasoning-tier release lists below its family row on
  input, output and cache reads, and was overstated.
- `scripts/token-audit/permodel.py` and `scripts/token-audit/token_audit.py`
  understated output tokens. The harness writes one transcript line for each
  content block of a reply, every line repeating the message id with the
  output count as it stood, and both scripts kept the first line. Both now keep the largest count per message,
  as `scripts/usage-meter-tally.py` already did. An output total from an
  older run is lower than the same window read today; input and cache
  figures are unchanged. `permodel.py` also dropped every reply without a
  message id after the first in a session; it now counts each one.
- `docs/CUTOVER-0.3.md` still described the sub-agent rule as a bar on any
  global override. Its map row now carries the rule as restated above.

## [0.3.1] - 2026-09-24

### Changed

- `examples/settings/settings.json`: the worked `modelSettings` block pins
  `claude-opus-5-5` (the current Opus, released 2026-09-22) in place of
  `claude-opus-5`. A newly released model runs at its own vendor default
  effort until it has a row (Opus 5.5 ships at `medium` where Opus 5 shipped
  at `high`), and a saved level for the old model does not carry over.
  `examples/settings/README.md` and the re-fill note in `org/models.yml` now
  say so.

### Fixed

- `fleet-brief` (§2 anti-injection rail) and `resume-guard` (§2a): the
  mechanism behind the "relayed user request" loss was misdescribed. The
  Workflow harness does not inject messages into a running fleet. At the
  moment the seat calls Workflow it hands every agent of that run the latest
  message the operator typed in that turn, fixed for the whole run; nothing
  typed afterwards reaches it, a resume is a fresh capture, and peer-session
  messages are never relayed. The old advice (do not type while a fleet is
  running) guarded the wrong end and cost the operator the console for the
  length of every fleet. It is replaced by a launch guard, rule (c): launch
  only when the latest message the operator typed in the launching turn is
  that fleet's go, or the turn carries no typed message; the launch reply
  says "fleet launched, talk freely" and names the paths held until it lands.
  Re-measured across every Workflow run on one operator's machine.

## [0.3.0] - 2026-09-16

### Added

- `plugins/headquarters-core/`: this template's own operating doctrine,
  repackaged as invoke-loaded skills under `skills/`, a `worker` subagent
  for delegated building-tier work (`agents/worker.md`), and a PreToolUse
  hook (`hooks/agent-cap.sh`) that asks before a session fans out past its
  subagent cap.
- `plugins/local-lane/`: an optional local-model safety lane for Apple
  Silicon - a PreToolUse hook (`hooks/ollama-preflight.sh`) that refuses
  commands which would load a local model until three memory rails are
  confirmed sound (`scripts/check-rails.sh`), plus a `local-model-rails`
  skill documenting the rails and how to restore them. Not enabled by
  default; an operator who doesn't run local models never sees it.
- `plugins/README.md` and `.claude-plugin/marketplace.json`: the three ways
  to enable a plugin from this repo (in-repo `.claude/skills/` symlink under
  workspace trust, a machine-wide `~/.claude/skills/` symlink, or installing
  from this repo as a plugin marketplace), and the marketplace manifest that
  makes the third route work.
- `ops/MULTI-SESSION.md`: six new sections, 14 to 19 - the context ceiling,
  park-before-idle and the cache-window wake rule, wake cadence, a peer's
  advice carried by pointer rather than copied in full, batched durability
  commits for a running record, and the HANDOFF entry template.
- `ops/templates/HANDOFF-ENTRY.md`: the entry template named by
  `ops/MULTI-SESSION.md` §19, factored out so a session fills in one file
  rather than reconstructing the shape from prose.
- `scripts/token-audit/`: four read-only scripts (`token_audit.py`,
  `permodel.py`, `rewarm.py`, `read_audit.py`, with shared helpers in
  `_common.py` and a list-price table in `prices.py`) that measure token
  burn from your own local Claude Code transcripts only - no writes, no
  network calls.
- `docs/TOKEN-ECONOMY.md`: doctrine on where a multi-session staff's token
  spend concentrates (cache writes from a re-warmed idle session, ahead of
  file size or message payload) and ranks the levers that move it by
  structural effect, largest first, naming no dollar figure of its own.
- `examples/settings/`: a worked user-level `settings.json` (effort level,
  per-model effort overrides, subagent-model and fan-out env vars, an
  autocompact window) plus `agents/explore.md`, a small-model lookup
  sub-agent worked example, and a `README.md` walking through each key.
- `docs/CUTOVER-0.3.md`: what moved where in this cutover, what's retained
  this release purely as reference, and how to verify the cutover landed
  cleanly.

### Changed

- `CLAUDE.md`: trimmed to about 6KB - the constitution's five gates, the
  approval doctrine's core premise, no-daemons, state discipline, and the
  security classes now stated in short form directly in this file, and the
  session router now names exact skills under
  `plugins/headquarters-core/skills/` by name instead of pointing at
  `ops/*.md` files and function charters.
- `doctrine/CONSTITUTION-CORE.md`: no longer mandatory reading every
  session - read only when a gate, classification, or approval question is
  actually live. Amended with pairing a stated rule with an automated check
  wherever one is technically possible, spend conservation as a discipline
  rather than an automatic ceiling on effort, a narrower read-only-inspection
  grant for a foreign repository distinct from write or deploy access, a
  brief that commissions foreign-repository work stating the no-version-
  control rule verbatim rather than pointing elsewhere, and shipping a
  capability versus turning it on for live use as two separately gated
  approvals. Kept on disk as the canonical fuller reasoning behind
  `CLAUDE.md`'s short form and as the source text the new skills were drawn
  from.
- The five project skills (`session-open`, `session-close`, `init`,
  `dream-run`, `sister-repo-consent`) moved out of `.claude/skills/` into
  `plugins/headquarters-core/skills/`; `init` split into four topic-ordered
  skills (`init-identity-and-scope`, `init-context-and-work`,
  `init-tiers-and-caps`, `init-close`).
- `README.md`, `docs/GETTING-STARTED.md`, `EXTENDING.md`: each gained a
  pointer paragraph on where the doctrine now lives and how to load it - the
  in-repo `.claude/skills/headquarters-core` symlink this template ships
  with, auto-loaded once the folder is trusted, or a machine-wide symlink
  into `~/.claude/skills/` instead - with both routes detailed in
  `plugins/README.md`, and a note that `local-lane` stays a separate,
  optional add-on.
- `scripts/README.md`: a new section documenting `scripts/token-audit/`
  alongside the existing script coverage.

### Deprecated

- `ops/*.md` doctrine files (`COLD_RESUME.md`, `FLEET_CRAFT.md`,
  `HEARTBEAT.md`, `HIGH-JUDGMENT-BANK.md`, `JUDGMENT_CRAFT.md`,
  `MULTI-SESSION.md`, `MEASUREMENT_CRAFT.md`, `OPERABILITY.md`) are retained
  this release as reference only - no longer a mandatory read from
  `CLAUDE.md`, superseded in practice by the skills shipped this release -
  and are slated for removal in 0.4 once nothing in the repo still points to
  them.

### Notes

- This cutover was made because always-on context had grown to the whole
  constitution plus doctrine reads on every session open; moving that
  content to invoke-loaded skills drops the always-on load to a 6KB entry
  file plus skill descriptions, with the rest loading only when a session
  actually invokes it.

## [0.2.0] - 2026-09-12

### Added

- `ops/MULTI-SESSION.md`: doctrine for peer sessions working in parallel on one
  machine, status asked rather than assumed, and durability across a session wall
  for ordinary, non-mission work.
- `ops/MEASUREMENT_CRAFT.md`: instrument-validity and verification doctrine, on
  proving a test can detect what it claims to, provenance on any number that
  crosses a boundary, and independent re-derivation of expensive-if-wrong claims.
- `scripts/usage-meter-tally.py`: a read-only script that sums recorded API usage
  from your own local transcripts, by model family and by lane, so a meter reading
  can be checked against actual work.
- `scripts/doctrine-diff.sh`: a script that prepares and explains an upstream
  pull's diff, limited to the doctrine paths, so taking a release does not mean
  reviewing the whole tree by hand.

### Changed

- `doctrine/CONSTITUTION-CORE.md`: amended on classifying read access and write
  access to the same thing separately, and item-level detail separately from an
  aggregate built from it.
- `ops/JUDGMENT_CRAFT.md`: amended with new sections on capability defaults,
  fidelity before novelty, naming and cross-referencing a partner's product, and a
  client's or partner's confidentiality surviving the lifting of an internal
  embargo.
- `ops/FLEET_CRAFT.md`: amended with an agent-count cap as a second brake on the
  budget guard, parallel-build namespace hygiene, and a section distinguishing a
  real spend increase from a tier change in what is doing the work.
- `ops/COLD_RESUME.md`: amended with two additions to the trust order: a peer
  session's own handoff outranks another session's account of it, and a session
  re-reads its own live state after any loss of context rather than trusting
  compacted memory.
- `org/models.yml`: comments amended with the building-tier default for fan-out
  roles, the boost line, the notify rule for a mid-work case to escalate tier, and
  short echoes of the tier-drift and cache-weighting notes carried in full
  elsewhere.
- `.claude/skills/session-close/SKILL.md`: amended with an autosave shortcut for
  administrative drafts the operator has said outright they do not read, and a
  scratch-directory sweep at close.
- `.claude/skills/session-open/SKILL.md`: amended to list live peer sessions and
  ask each its status, once, as a step after the read order.
- `README.md`: the old "Your first fifteen minutes" section replaced with an
  install-from-GitHub section a new user can follow cold, plus a short "What
  changed in 0.2" summary near the top.
- `docs/GETTING-STARTED.md`: section 2's narrative aligned with the README's
  install steps, and a new paragraph on re-running the interview against a
  long-lived repository or a template that has since changed shape.
- `EXTENDING.md`: section 6 now points at this changelog and at
  `scripts/doctrine-diff.sh` before taking a release.
- `CLAUDE.md`: repo map's `ops/` block updated to list the two new files above.
- `ops/OPERABILITY.md`: amended with the full-path-on-its-own-line handoff habit, a
  pointer to `ops/MEASUREMENT_CRAFT.md` for time discipline, three additions to the
  park-ritual checklist (mid-task fact promotion, tracking a personal-channel ask,
  checkpointing under context pressure), a name-verification rule, and a new
  fail-mode entry for a tool that rewrites its own leash.
- `org/STAFF_MEETING.md`: amended with scope-reopening on material change, a
  slipped-is-not-cancelled rule for missed sequencing, routing a decision that needs
  both technical and external facts to one convened group, an adversarial-pass
  charge to attack the self-serving conclusion and report a defect count, and
  running the compliance or legal review track in parallel with the build.
- `org/functions/standards-guard/CHARTER.md`: a new "Creative and design passes"
  section requiring hard-rail checklist enforcement over a general read-through.
- `scripts/README.md`: a new section documenting `usage-meter-tally.py` alongside
  the existing `check-invariants.sh` coverage.

### Notes

- This release keeps the standing fact that the doctrine runs fully with the
  reasoning tier at the keyboard; a more capable interactive-only tier stays a
  luxury for particular days, never a pinned duty in any fan-out.

## [0.1.0] - 2026-08-02

Initial release.
