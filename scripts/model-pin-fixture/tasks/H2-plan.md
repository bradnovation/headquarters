# H2 fleet plan task (synthetic)
<!-- file-class: DOCTRINE -->

Everything in this file is invented for the fixture.

## Rules

- Work runs in waves. A wave holds at most 4 items, run side by side.
- An item may run only when every item it depends on finished in an earlier wave.
- Two items that write the same file never share a wave. They need no order between them beyond their stated dependencies.
- A wave holds at most one item of the reasoning tier.
- A wave lasts as long as its longest item. The plan's total is the sum of its waves.
- Every item runs exactly once.
- The goal is the smallest total you can reach under these rules.

## The items

| item | minutes | writes | depends on | tier |
|---|---|---|---|---|
| A | 40 | research/survey.md |  | building |
| B | 15 | research/prices.md |  | building |
| C | 15 | research/rivals.md |  | building |
| D | 35 | research/interviews.md |  | building |
| E | 10 | research/terms.md |  | building |
| F | 30 | plan/outline.md | A, D | reasoning |
| G | 10 | plan/budget.md | B | building |
| H | 10 | draft/pitch.md | C | building |
| I | 25 | draft/offer.md | F, G | building |
| J | 20 | draft/site.md | F | building |
| K | 10 | draft/faq.md | H, E | building |
| L | 5 | ledger.md | G | building |
| M | 5 | ledger.md | H | building |
| N | 30 | verify/money.md | I | reasoning |
| O | 20 | verify/copy.md | J, K | building |
| P | 10 | draft/offer.md | N | building |
| Q | 10 | draft/site.md | O | building |
| R | 15 | out/packet.md | P, Q | reasoning |
| S | 5 | ledger.md | R, L, M | building |
| T | 35 | archive/index.md |  | building |
| U | 30 | archive/cards.md | E | building |
| V | 25 | archive/audit.md | T | reasoning |
| W | 20 | train/notes.md | B, C | building |
| X | 20 | train/deck.md | W | building |
