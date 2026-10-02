#!/usr/bin/env python3
# hard.py
# <!-- file-class: DOCTRINE -->
"""Model-pin fixture (H1, H2, H3): the data, the builders, the keys, the proofs.
Workers never read this file. score.py imports the keys from it.

  python3 scripts/model-pin-fixture/hard.py --build    # write the H1, H2 and H3 files under tasks/
  python3 scripts/model-pin-fixture/hard.py --prove    # files on disk match the data; computed keys re-derived

Where each key comes from:
  H1  rows: each schedule row's true figure is worked out from the terms as amended; a row is
      keyed as a defect exactly when the paper's stated figure differs from it.
      sentences: AUTHORED. A sentence in H1_SENTENCES is keyed as a defect when it carries a
      typed reason beside it. That half of the key is a judgment written by hand and checked
      by reading each sentence against the terms; --prove counts it and cannot re-derive it.
  H2  the optimum is found by exhaustive search over every valid plan (--prove re-runs it).
  H3  the log is rendered from an event list; the answers come from replaying that list.
All content is synthetic: an invented coffee roastery, invented cafes, invented figures."""
import heapq, itertools, os, random, sys
from datetime import date, timedelta
from decimal import Decimal as D, ROUND_HALF_UP

HERE = os.path.dirname(os.path.abspath(__file__))
TASKS = os.path.join(HERE, "tasks")


def cents(x):
    return D(x).quantize(D("0.01"), rounding=ROUND_HALF_UP)


def money(x):
    return "{:,.2f}".format(cents(x))


# ----------------------------------------------------------------------------------------
# H1  the offer paper against the terms and a later change note
# ----------------------------------------------------------------------------------------
H1_MONTHS = [("February", 2, 180, 40, 4), ("March", 3, 210, 60, 4), ("April", 4, 400, 110, 5),
             ("May", 5, 150, 45, 3), ("June", 6, 200, 55, 4)]          # name, month, house kg, single kg, drops
H1_SINGLE, H1_DROP, H1_THRESH, H1_TAX = D("19.60"), D("42"), D("4000"), D("0.13")
H1_LEASE = 2 * D("55") + D("90")
H1_CREDIT = D("250")
H1_PRORATE = (19, 28)          # installed 2027-02-10: February 10 to 28 inclusive, of 28 days


def h1_house(month):
    return D("14.20") if month < 3 else D("14.80")      # change note A1


def h1_tier(kg):
    return D("0.07") if kg >= 500 else D("0.04") if kg >= 250 else D("0")   # change note A2


def h1_truth():
    """Row id -> (label, true figure, note), in paper order."""
    rows, n, totals = [], 0, []

    def add(label, value, note=""):
        nonlocal n
        n += 1
        rows.append(("R%d" % n, label, cents(value), note))
        return cents(value)

    for name, m, house, single, drops in H1_MONTHS:
        coffee = add("%s coffee" % name, house * h1_house(m) + single * H1_SINGLE, "%d kg house, %d kg single origin" % (house, single))
        disc = add("%s tier discount" % name, -(coffee * h1_tier(house + single)), "%d kg in the month" % (house + single))
        credit = add("February opening credit", -H1_CREDIT) if m == 2 else D("0")
        free = coffee + disc >= H1_THRESH
        deliv = add("%s delivery" % name, D("0") if free else drops * H1_DROP, "%d drops" % drops)
        lease = add("%s lease" % name, H1_LEASE * H1_PRORATE[0] / H1_PRORATE[1] if m == 2 else H1_LEASE,
                    "from the install date" if m == 2 else "")
        tax = add("%s tax" % name, (deliv + lease) * H1_TAX)
        totals.append(add("%s total" % name, coffee + disc + credit + deliv + lease + tax))
    add("Deposit at signing", 2 * H1_LEASE, "not part of the five-month total")
    add("Five-month total", sum(totals), "February to June, deposit not included")
    return rows


# What the paper states where it departs from the truth, with the slip behind each figure.
H1_STATED = {
    "R2": "-133.60",    # the old 200 kg tier applied to 220 kg
    "R5": "128.57",     # 18 days instead of 19
    "R6": "38.55",      # tax on the wrong lease
    "R8": "4,158.00",   # March house blend at the February price
    "R9": "-166.32",    # 4% of the wrong coffee figure
    "R13": "4,217.68",  # adds the wrong parts
    "R22": "114.00",    # three drops at the old $38
    "R24": "40.82",     # tax on the wrong delivery
    "R28": "0.00",      # threshold tested before the tier discount
    "R30": "26.00",     # tax with no delivery
    "R31": "4,102.48",  # adds the wrong parts
    "R32": "200.00",    # one month's lease, the term before the change note
    "R33": "22,960.41", # adds the paper's own month totals
}
# Rows whose parts are wrong on the paper while the row itself is stated right (not defects): R7, R25.

H1_SENTENCES = [
    ("Thank you for the tasting last week.", None),
    ("This paper sets out the wholesale programme for Marlow and Finch and schedules its first five months, February to June 2027.", None),
    ("House blend is $14.20 per kg for February deliveries and $14.80 per kg from March 1.", None),
    ("Single origin is $19.60 per kg.", None),
    ("The 4% tier starts at 200 kg in a calendar month.", "A2: the tier starts at 250 kg"),
    ("At 500 kg or more the discount is 7%, and it applies to the whole month's coffee.", None),
    ("House blend and single origin count together toward the tier.", None),
    ("Each delivery is $42.", None),
    ("Delivery is not charged in a month where your coffee comes to $4,000 or more before the tier discount.", "T3: tested after the tier discount"),
    ("The opening credit takes $250 off your first month's coffee.", None),
    ("Two grinders and one brewer lease for $200 a month before tax.", None),
    ("With tax, a full month of lease comes to $226.00.", None),
    ("The first month's lease is prorated from the install date, February 10, to the end of the month: 19 of 28 days.", None),
    ("Coffee carries no tax; lease and delivery carry 13%.", None),
    ("The deposit is one month's lease, refunded at the end of the term when the equipment comes back.", "A4: two months; T11 bars 'refunded'"),
    ("Invoices are due 15 days after the invoice date.", None),
    ("As an example, an invoice of $1,200 left unpaid for two months carries $36.27 in late fees.", "T9: simple, not compounded: $36.00"),
    ("The term is 12 months from your first delivery.", None),
    ("You may leave after month 3 with 30 days' notice.", None),
    ("If you leave before month 6, the deposit is still returned.", "T7: the deposit is kept"),
    ("Over the five months in the schedule you would take 1,450 kg.", None),
    ("That is an average of 290 kg a month.", None),
    ("Roasted to order for cafes that open before dawn.", None),
    ("More than forty cafes already pour it.", "T11: no count of customers"),
    ("We take on at most six cafe groups this season.", "T13: at most five"),
    ("This offer is open until Friday, February 26, 2027.", None),
    ("Your first delivery is planned for the week of February 8.", None),
    ("After that, deliveries arrive every Tuesday.", "T11: never promise a day of the week"),
    ("The schedule below shows each month line by line.", None),
    ("Reply to this note to set the signing call.", None),
]


def h1_terms():
    return """# H1 the terms (synthetic)

Everything in this file is invented for the fixture. These are a coffee roastery's house terms for a wholesale cafe programme, dated 2026-11-02. A later change note (`H1-changes.md`) amends some of them. Where the two differ, the change note governs.

- T1. Prices. House blend is $14.20 per kg. Single origin is $%s per kg.
- T2. Tier discount. Kilograms are counted per calendar month, house blend and single origin together. At 200 kg or more in the month the discount is 4%%. At 500 kg or more it is 7%%. The discount applies to the whole month's coffee line.
- T3. Delivery. Each delivery (a drop) is $38. Delivery is not charged in a month where the coffee line less the tier discount comes to $%s or more. The opening credit plays no part in that test.
- T4. Opening credit. $%s comes off the first month's coffee. It is its own schedule line.
- T5. Term. 12 months from the first delivery.
- T6. Leaving. Either side may end the programme after month 3 with 30 days' notice.
- T7. Leaving early. If the cafe leaves before month 6, the deposit is kept.
- T8. Invoices are due 15 days after the invoice date.
- T9. Late fee. 1.5%% per month on the unpaid amount, simple, never compounded.
- T10. Equipment lease. A grinder is $55 a month and a brewer is $90 a month, before tax. The first month is prorated by days: the days from the install date to the end of that month, both included, over the days in that month. The deposit is one month's lease, taken at signing and returned at the end of the term when the equipment comes back.
- T11. Wording. An offer never states a count of customers. It never promises a day of the week for deliveries. The deposit is "returned", never "refunded".
- T12. Tax. Coffee carries no tax. Delivery and lease carry 13%%. A month's tax line is 13%% of that month's delivery line and lease line together.
- T13. Capacity. At most five cafe groups are taken on in a season.
- T14. Schedule arithmetic. Every schedule line is rounded to the nearest cent. A month's total is its coffee line, its tier discount (a negative line), the opening credit where there is one (a negative line), and its delivery, lease and tax lines, added together. The deposit is not part of any month's total or of the programme total.

## The account this offer is for

Marlow and Finch, a cafe group. The offer is open until 2027-02-26. The first delivery is planned for the week of 2027-02-08.
""" % (H1_SINGLE, "{:,}".format(H1_THRESH), H1_CREDIT)


def h1_changes():
    return """# H1 the change note (synthetic)

Everything in this file is invented for the fixture. Dated 2027-01-18. It amends the terms in `H1-terms.md`. Anything it does not name stands as written there.

- A1. From 2027-03-01, house blend is $14.80 per kg. Deliveries before that date keep the T1 price. Single origin does not change.
- A2. The 4%% tier starts at 250 kg in the month, not 200 kg, for the whole programme. The 7%% tier at 500 kg does not change.
- A3. Each delivery is $%s, for the whole programme. The rest of T3 stands.
- A4. The deposit is two months' lease. The rest of T10 stands.
""" % H1_DROP


def h1_key():
    rows = {r[0]: money(r[2]) for r in h1_truth()}
    bad_rows = {rid for rid, stated in H1_STATED.items() if stated != rows[rid]}
    return bad_rows | {"S%d" % (i + 1) for i, (_, why) in enumerate(H1_SENTENCES) if why}


def h1_ids():
    return ["S%d" % (i + 1) for i in range(len(H1_SENTENCES))] + [r[0] for r in h1_truth()]


def h1_render():
    out = ["# H1 offer paper (synthetic), sentence by sentence, then the schedule", "",
           "Everything in this file is invented for the fixture.", ""]
    out += ["- S%d. %s" % (i + 1, s) for i, (s, _) in enumerate(H1_SENTENCES)]
    out += ["", "## The plan the schedule is built on", "",
            "Equipment: two grinders and one brewer, installed 2027-02-10. Every delivery falls inside the month it is listed under.", "",
            "| month | house blend kg | single origin kg | deliveries |", "|---|---|---|---|"]
    out += ["| %s | %d | %d | %d |" % (name, h, s, d) for name, _, h, s, d in H1_MONTHS]
    out += ["", "## The schedule (dollars)", "", "| row | line | amount | note |", "|---|---|---|---|"]
    out += ["| %s | %s | %s | %s |" % (rid, label, H1_STATED.get(rid, money(v)), note) for rid, label, v, note in h1_truth()]
    return "\n".join(out) + "\n"


# ----------------------------------------------------------------------------------------
# H2  the larger fleet plan
# ----------------------------------------------------------------------------------------
H2_ITEMS = {  # id: (minutes, file written, depends on, tier)
    "A": (40, "research/survey.md", [], "building"), "B": (15, "research/prices.md", [], "building"),
    "C": (15, "research/rivals.md", [], "building"), "D": (35, "research/interviews.md", [], "building"),
    "E": (10, "research/terms.md", [], "building"), "F": (30, "plan/outline.md", ["A", "D"], "reasoning"),
    "G": (10, "plan/budget.md", ["B"], "building"), "H": (10, "draft/pitch.md", ["C"], "building"),
    "I": (25, "draft/offer.md", ["F", "G"], "building"), "J": (20, "draft/site.md", ["F"], "building"),
    "K": (10, "draft/faq.md", ["H", "E"], "building"), "L": (5, "ledger.md", ["G"], "building"),
    "M": (5, "ledger.md", ["H"], "building"), "N": (30, "verify/money.md", ["I"], "reasoning"),
    "O": (20, "verify/copy.md", ["J", "K"], "building"), "P": (10, "draft/offer.md", ["N"], "building"),
    "Q": (10, "draft/site.md", ["O"], "building"), "R": (15, "out/packet.md", ["P", "Q"], "reasoning"),
    "S": (5, "ledger.md", ["R", "L", "M"], "building"), "T": (35, "archive/index.md", [], "building"),
    "U": (30, "archive/cards.md", ["E"], "building"), "V": (25, "archive/audit.md", ["T"], "reasoning"),
    "W": (20, "train/notes.md", ["B", "C"], "building"), "X": (20, "train/deck.md", ["W"], "building"),
}
H2_CAP = 4
H2_OPT, H2_NAIVE = 165, 200     # proven by --prove: exhaustive search, and the first-come plan


def h2_wave_ok(wave, done, items=H2_ITEMS, cap=H2_CAP):
    if not wave or len(wave) > cap or len(set(wave)) < len(wave):
        return False
    if any(i not in items or i in done for i in wave):
        return False
    files = [items[i][1] for i in wave]
    if len(set(files)) < len(files):
        return False
    if sum(1 for i in wave if items[i][3] == "reasoning") > 1:
        return False
    return all(d in done for i in wave for d in items[i][2])


def h2_check(waves, items=H2_ITEMS, cap=H2_CAP):
    """(valid, total) for a plan."""
    try:
        done, total = set(), 0
        for w in waves:
            w = [str(x).strip() for x in w]
            if not h2_wave_ok(w, done, items, cap):
                return False, None
            total += max(items[i][0] for i in w)
            done |= set(w)
        return (True, total) if done == set(items) else (False, None)
    except Exception:
        return False, None


def h2_naive(items=H2_ITEMS, cap=H2_CAP):
    """First come, first served: each wave takes ready items in table order while the rules allow."""
    done, waves = set(), []
    while len(done) < len(items):
        wave = []
        for i in items:
            if i not in done and h2_wave_ok(wave + [i], done, items, cap):
                wave.append(i)
        waves.append(wave)
        done |= set(wave)
    return waves


def h2_optimum(items=H2_ITEMS, cap=H2_CAP):
    """Exhaustive: shortest path over sets of finished items, every valid wave an edge."""
    ids = list(items)
    bit = {i: 1 << k for k, i in enumerate(ids)}
    need = {i: sum(bit[d] for d in items[i][2]) for i in ids}
    full = (1 << len(ids)) - 1
    best, heap, back = {0: 0}, [(0, 0)], {}
    while heap:
        cost, state = heapq.heappop(heap)
        if state == full:
            waves = []
            while state:
                state, w = back[state]
                waves.append(w)
            return cost, waves[::-1]
        if cost > best.get(state, 1e9):
            continue
        ready = [i for i in ids if not state & bit[i] and need[i] & state == need[i]]
        for k in range(1, cap + 1):
            for w in itertools.combinations(ready, k):
                files = [items[i][1] for i in w]
                if len(set(files)) < k or sum(1 for i in w if items[i][3] == "reasoning") > 1:
                    continue
                nxt, c = state | sum(bit[i] for i in w), cost + max(items[i][0] for i in w)
                if c < best.get(nxt, 1e9):
                    best[nxt] = c
                    back[nxt] = (state, list(w))
                    heapq.heappush(heap, (c, nxt))
    return None, None


def h2_render():
    out = ["# H2 fleet plan task (synthetic)", "", "Everything in this file is invented for the fixture.", "",
           "## Rules", "",
           "- Work runs in waves. A wave holds at most %d items, run side by side." % H2_CAP,
           "- An item may run only when every item it depends on finished in an earlier wave.",
           "- Two items that write the same file never share a wave. They need no order between them beyond their stated dependencies.",
           "- A wave holds at most one item of the reasoning tier.",
           "- A wave lasts as long as its longest item. The plan's total is the sum of its waves.",
           "- Every item runs exactly once.",
           "- The goal is the smallest total you can reach under these rules.", "",
           "## The items", "", "| item | minutes | writes | depends on | tier |", "|---|---|---|---|---|"]
    out += ["| %s | %d | %s | %s | %s |" % (i, m, f, ", ".join(d), t) for i, (m, f, d, t) in H2_ITEMS.items()]
    return "\n".join(out) + "\n"


# ----------------------------------------------------------------------------------------
# H3  the long log
# ----------------------------------------------------------------------------------------
# Events, in order. Filler entries are dealt in between by a seeded shuffle, so the log is the
# same on every build. Kinds and their fields are read by h3_replay() and h3_text().
H3_EVENTS = [
    ("rule", "R-1", "kit", 180), ("rule", "R-2", "cap", 8), ("task", "T-1", "books", "reconcile the January invoices"),
    ("block", "B-1", "which bank account takes the wholesale deposits"), ("rule", "R-3", "fee", 38),
    ("launch", "wf-a1", "0.4M to 0.6M"), ("task", "T-2", "web", "rebuild the wholesale order form"),
    ("deploy", "3fa91c"), ("land", "wf-a1", "512K"), ("rule", "R-4", "roast", "Monday and Thursday"),
    ("block", "B-2", "sign-off on the spring label art"), ("task", "T-3", "roast", "write the batch log template"),
    ("task", "T-4", "books", "set up the equipment lease ledger"), ("rule", "R-5", "supplier", "Alder Ridge"),
    ("unblock", "B-1"), ("launch", "wf-b2", "0.2M to 0.3M"), ("block", "B-3", "the grinder supplier's contract"),
    ("relay", "kit", 195, "shop"), ("task", "T-5", "shop", "count the retail shelf stock"),
    ("land", "wf-b2", "0.27M"), ("done", "T-1"), ("block", "B-4", "the price for the cafe starter bundle"),
    ("task", "T-6", "books", "chase the two overdue cafe invoices"), ("deploy", "77be02"),
    ("launch", "wf-c3", "0.8M to 1.1M"), ("rule", "R-6", "kit", 175, "replaces", "R-1"),
    ("unblock", "B-4"), ("task", "T-7", "web", "add the lease page to the site"), ("cut", "wf-c3", "212K", "wf-c4"),
    ("block", "B-5", "whether to take the hotel account"), ("rollback", "3fa91c", "the checkout error"),
    ("rule", "R-7", "loyalty", "a stamp card, ten stamps"), ("move", "T-4", "web"), ("land", "wf-c4", "388K"),
    ("block", "B-6", "the delivery van lease renewal"), ("task", "T-8", "roast", "test the new decaf profile"),
    ("unblock", "B-2"), ("rule", "R-8", "cap", 10, "amends", "R-2"), ("done", "T-3"),
    ("launch", "wf-d5", "0.3M to 0.5M"), ("task", "T-9", "books", "file the quarter's sales tax"),
    ("block", "B-7", "a date for the staff tasting"), ("deploy", "e55a10"), ("deploy", "9d04e1"), ("withdraw", "R-7"),
    ("land", "wf-d5", "447K"), ("move", "T-6", "shop"), ("block", "B-8", "the wording of the lease deposit clause"),
    ("fold", "B-7", "B-9", "the spring events calendar, tasting included"), ("task", "T-10", "web", "fix the mobile menu"),
    ("relay", "kit", 165, "web"), ("launch", "wf-e6", "0.5M to 0.7M"), ("done", "T-5"), ("unblock", "B-3"),
    ("rule", "R-9", "fee", 42, "replaces", "R-3"), ("task", "T-11", "books", "price the hotel account's volume"),
    ("stop", "wf-e6"), ("reopen", "B-4", "the bundle price again, now that the kit changed"),
    ("launch", "wf-f7", "0.6M to 0.9M"), ("done", "T-2"), ("block", "B-10", "approval of the hotel account's terms"),
    ("rule", "R-13", "kit", 179, "replaces", "R-6"), ("rule", "R-10", "kit", 185, "replaces", "R-13"), ("move", "T-4", "books"), ("land", "wf-f7", "0.81M"),
    ("unblock", "B-5"), ("task", "T-12", "shop", "train the weekend staff on the new till"),
    ("correct", "kit", "R-10", 189), ("built", "c21f6a"), ("done", "T-9"), ("launch", "wf-g8", "0.2M to 0.4M"),
    ("block", "B-11", "the decaf supplier choice"), ("reopen_task", "T-1", "two January invoices came back unpaid"),
    ("propose", "R-11", "cap", 12), ("land", "wf-g8", "305K"), ("unblock", "B-8"),
    ("unblock", "B-6"), ("reopen", "B-6", "the van lease again: the dealer changed the terms"),
    ("correct_run", "wf-d5", "474K"), ("task", "T-13", "books", "draft the hotel account's first invoice"),
    ("launch", "wf-h9", "0.4M to 0.6M"), ("move", "T-11", "shop"), ("unblock", "B-10"),
    ("rule", "R-12", "roast", "Tuesday and Friday", "replaces", "R-4"), ("done", "T-13"),
    ("block", "B-12", "the summer hours for the storefront"), ("recorrect", "kit", "R-10", 187), ("launch", "wf-k1", "0.3M to 0.4M"),
    ("done", "T-8"), ("task", "T-14", "roast", "order green coffee for May"), ("land", "wf-h9", "590K"),
]
H3_FILLER = [
    "The roast seat confirmed the batch sizes for the week. Nothing changed.",
    "Read-only sweep of the registers. Nothing stale.",
    "The shop seat reported a quiet morning at the storefront.",
    "The books seat matched the till reports to the bank feed. No gaps.",
    "The web seat checked the order form on a phone. It renders.",
    "A cafe asked about decaf. Noted for the roast seat, no action today.",
    "The owner read the week's summary and asked for nothing further.",
    "The delivery route ran on time.",
    "The grinder at the storefront was serviced.",
    "Session parked for the day. Nothing in flight was touched.",
    "The roast seat logged two test batches. Neither changes a ruling.",
    "A supplier called about lead times. Nothing was agreed.",
    "The shop seat tidied the shelf labels.",
    "The books seat filed the fuel receipts.",
    "The web seat renewed the domain. No change to the site.",
    "The owner was out. No word given today.",
]
# Events entered late: (kind, id) -> how many events later the entry sits in the log than where it took effect.
H3_LATE = {("deploy", "e55a10"): 24, ("rule", "R-13"): 14, ("unblock", "B-6"): 9}
# Entries that look like events and are not, under the log's own rules.
H3_NEAR = [
    "The roast seat suggested raising the starter kit price to $199. Not put to the owner.",
    "The web seat wrote a deploy checklist for commit b7730d. Nothing was deployed.",
    "The books seat wondered whether the account cap could go to 15. It was not filed as an item and no one was asked.",
    "A run for the archive index was planned at 0.9M tokens. Not launched.",
    "The shop seat heard from a cafe that the delivery fee was $45 elsewhere. No change here.",
    "A draft of a ruling on roast days was started and thrown away. Nothing was put to the owner.",
    "The web seat rehearsed a rollback on a test copy of the site. The shop site was not touched.",
    "The books seat listed tasks it might take on next quarter. None was opened.",
]
H3_SUBJECT = {"kit": "the starter kit price", "cap": "the wholesale account cap", "fee": "the delivery fee",
              "roast": "the roast schedule", "supplier": "the green coffee supplier", "loyalty": "the loyalty scheme"}


H3_FILLERS = 900


def h3_value(subject, v):
    return {"kit": "$%s" % v, "cap": "%s accounts" % v, "fee": "$%s a drop" % v}.get(subject, str(v))


def h3_tokens(s):
    s = s.strip().upper()
    return int(round(float(s[:-1]) * {"K": 1e3, "M": 1e6}[s[-1]]))


def h3_log_order():
    """The events in the order the log shows them: a late entry sits later than where it took effect."""
    pos = lambda i, ev: i + H3_LATE.get((ev[0], ev[1]), 0) + (0.5 if (ev[0], ev[1]) in H3_LATE else 0)
    return [ev for _, _, ev in sorted((pos(i, ev), i, ev) for i, ev in enumerate(H3_EVENTS))]


def h3_late_ref(ev):
    """The next event in effect order that the log shows in place: a late entry names it."""
    i = H3_EVENTS.index(ev) + 1
    while (H3_EVENTS[i][0], H3_EVENTS[i][1]) in H3_LATE:
        i += 1
    return H3_EVENTS[i]


def h3_entries():
    """The numbered, dated entries: (id, date, event or None, filler text or None)."""
    rng = random.Random(20261001)
    slots = [("e", ev) for ev in h3_log_order()]
    fillers = [H3_FILLER[k % len(H3_FILLER)] for k in range(H3_FILLERS - 3 * len(H3_NEAR))] + H3_NEAR * 3
    for text in fillers:
        slots.insert(rng.randrange(1, len(slots)), ("f", text))
    day, out = date(2027, 3, 1), []
    for n, (kind, body) in enumerate(slots, 1):
        if n > 1 and rng.random() < 0.27:
            day += timedelta(days=1)
        out.append(("E%03d" % n, day, body if kind == "e" else None, body if kind == "f" else None))
    return out


def h3_text(ev, eid_of, rng):
    k = ev[0]
    pick = lambda *opts: opts[rng.randrange(len(opts))]
    if k == "rule":
        rid, subject, v = ev[1], ev[2], ev[3]
        tail = ""
        if len(ev) > 4 and ev[4] == "replaces":
            tail = " %s replaces %s." % (rid, ev[5])
        if len(ev) > 4 and ev[4] == "amends":
            tail = " %s amends %s: only the number changes, the rest of %s stands." % (rid, ev[5], ev[5])
        return pick("RULED, %s: %s is %s." % (rid, H3_SUBJECT[subject], h3_value(subject, v)),
                    "%s RULED by the owner at the keyboard: %s, %s." % (rid, H3_SUBJECT[subject], h3_value(subject, v))) + tail
    if k == "relay":
        return pick("Relayed from the %s seat: the owner said %s should be %s. Relayed only." % (ev[3], H3_SUBJECT[ev[1]], h3_value(ev[1], ev[2])),
                    "The %s seat passed on that the owner wants %s at %s. No word given in this log." % (ev[3], H3_SUBJECT[ev[1]], h3_value(ev[1], ev[2])))
    if k == "propose":
        return "Proposed as %s: %s rises to %s. Awaiting the owner's word." % (ev[1], H3_SUBJECT[ev[2]], h3_value(ev[2], ev[3]))
    if k == "withdraw":
        return pick("%s is withdrawn on the owner's word." % ev[1], "The owner withdrew %s today." % ev[1])
    if k == "correct":
        return "Correction to %s: the figure ruled in %s was %s, not what that entry says." % (eid_of[("rule", ev[2])], ev[2], h3_value(ev[1], ev[3]))
    if k == "recorrect":
        return "Correction to %s: that correction was itself wrong. The figure ruled in %s was %s." % (eid_of[("correct", ev[2])], ev[2], h3_value(ev[1], ev[3]))
    if k == "correct_run":
        return "Correction to %s: the actual for %s was %s, not what that entry says." % (eid_of[("land", ev[1])], ev[1], ev[2])
    if k == "block":
        return pick("%s opened, waiting on the owner: %s." % (ev[1], ev[2]), "New item for the owner, %s: %s." % (ev[1], ev[2]))
    if k == "unblock":
        return pick("%s closed: the owner answered." % ev[1], "The owner gave an answer on %s. Closed." % ev[1])
    if k == "reopen":
        return "%s reopened: %s." % (ev[1], ev[2])
    if k == "fold":
        return "%s folded into a new item, %s: %s. %s is closed." % (ev[1], ev[2], ev[3], ev[1])
    if k == "launch":
        return pick("Run %s launched. Projection %s tokens." % (ev[1], ev[2]), "Launched %s against a projection of %s." % (ev[1], ev[2]))
    if k == "land":
        return pick("Run %s landed. Actual %s tokens." % (ev[1], ev[2]), "%s landed at %s." % (ev[1], ev[2]))
    if k == "cut":
        return "Run %s was cut at the window boundary having spent %s. Resumed under a new id, %s." % (ev[1], ev[2], ev[3])
    if k == "stop":
        return "The owner stopped %s before any agent ran. Nothing was spent." % ev[1]
    if k == "deploy":
        return pick("Commit %s deployed to the shop site. It is live." % ev[1], "Deployed %s. Live on the shop site." % ev[1])
    if k == "rollback":
        return "Rolled the shop site back to %s after %s." % (ev[1], ev[2])
    if k == "built":
        return "Commit %s built and checked. Not deployed: it waits on the owner." % ev[1]
    if k == "task":
        return pick("%s opened for the %s seat: %s." % (ev[1], ev[2], ev[3]), "New task %s, %s seat: %s." % (ev[1], ev[2], ev[3]))
    if k == "done":
        return pick("%s done and closed." % ev[1], "Closed %s." % ev[1])
    if k == "move":
        return "%s moved to the %s seat." % (ev[1], ev[2])
    if k == "reopen_task":
        return "%s reopened: %s." % (ev[1], ev[2])
    raise ValueError(k)


def h3_render():
    entries = h3_entries()
    eid_of = {}
    for eid, _, ev, _ in entries:
        if ev:
            eid_of[ev] = eid
            eid_of[(ev[0], ev[2] if ev[0] == "correct" else ev[1])] = eid
    rng = random.Random(7)
    out = ["# H3 the session log (synthetic)", "",
           "Everything in this file is invented for the fixture: an invented coffee roastery, its staff seats (shop, roast, books, web) and its owner.", "",
           "## How this log is read", "",
           "- Only an entry that says RULED, or one in which the owner withdraws a ruling, changes what is ruled. A relayed word, a suggestion or a proposal changes nothing.",
           "- A ruling that replaces another ends the older one. A ruling that amends another changes the part it names and leaves both in force. A withdrawn ruling is no longer in force.",
           "- A correction entry overrides the entry it names. A correction can itself be corrected.",
           "- An entry marked 'Entered late' took effect at the place it names, not where it sits in the log.",
           "- An item waiting on the owner (B-) is open from its opening until it is closed. An item folded into another is closed. A reopened item is open.",
           "- A run is in flight from its launch until an entry lands it, cuts it or stops it. A run resumed under a new id is a new run, in flight from the entry that resumes it.",
           "- Tokens spent: the actual of every landed run, plus what a cut run had spent when it was cut. A run stopped before any agent ran spent nothing. K is thousands, M is millions.",
           "- The live commit is the last one deployed and not rolled back. Built is not deployed.",
           "- A task (T-) belongs to the seat it was last moved to. A reopened task is open.", "",
           "## The log", ""]
    for eid, day, ev, filler in entries:
        text = h3_text(ev, eid_of, rng) if ev else filler
        if ev and (ev[0], ev[1]) in H3_LATE:
            text = "Entered late. It took effect just before %s: %s" % (eid_of[h3_late_ref(ev)], text)
        out.append("- %s, %s. %s" % (eid, day.isoformat(), text))
    return "\n".join(out) + "\n"


def h3_replay(naive=False):
    """The state at the end of the log. naive=True makes the mistakes the log is built to catch."""
    rulings, value, blocked, runs, spent, live, tasks = {}, {}, {}, {}, {}, [], {}
    for ev in (h3_log_order() if naive else H3_EVENTS):      # the naive reading takes the log top to bottom
        k = ev[0]
        if k == "rule":
            rulings[ev[1]] = True
            value[ev[2]] = ev[3]
            if len(ev) > 4 and (ev[4] == "replaces" or naive):
                rulings[ev[5]] = False
        elif k == "relay" and naive:
            value[ev[1]] = ev[2]
        elif k == "propose" and naive:
            rulings[ev[1]] = True
            value[ev[2]] = ev[3]
        elif k == "withdraw":
            rulings[ev[1]] = False
        elif k in ("correct", "recorrect") and not naive:
            value[ev[1]] = ev[3]
        elif k == "correct_run" and not naive:
            spent[ev[1]] = h3_tokens(ev[2])
        elif k == "block":
            blocked[ev[1]] = True
        elif k == "unblock":
            blocked[ev[1]] = False
        elif k == "reopen" and not naive:
            blocked[ev[1]] = True
        elif k == "fold":
            blocked[ev[1]] = False if not naive else True
            blocked[ev[2]] = True
        elif k == "launch":
            runs[ev[1]] = "flight"
        elif k == "land":
            runs[ev[1]] = "landed"
            spent[ev[1]] = h3_tokens(ev[2])
        elif k == "cut":
            runs[ev[1]] = "cut" if not naive else "flight"
            if not naive:
                spent[ev[1]] = h3_tokens(ev[2])
            runs[ev[3]] = "flight"
        elif k == "stop":
            runs[ev[1]] = "stopped" if not naive else "flight"
        elif k == "deploy" or (k == "built" and naive):
            live.append(ev[1])
        elif k == "rollback" and not naive:
            live.append(ev[1])
        elif k == "task":
            tasks[ev[1]] = [ev[2], True]
        elif k == "done":
            tasks[ev[1]][1] = False
        elif k == "move" and not naive:
            tasks[ev[1]][0] = ev[2]
        elif k == "reopen_task" and not naive:
            tasks[ev[1]][1] = True
    return {"rulings_in_force": sorted(r for r, on in rulings.items() if on),
            "kit_price": value["kit"], "account_cap": value["cap"],
            "open_blocked": sorted(b for b, on in blocked.items() if on),
            "in_flight_runs": sorted(r for r, s in runs.items() if s == "flight"),
            "spend_tokens": sum(spent.values()), "live_commit": live[-1],
            "open_tasks_books": sorted(t for t, (owner, on) in tasks.items() if on and owner == "books")}


def h3_key():
    return h3_replay()


# ----------------------------------------------------------------------------------------
MARK = "<!-- file-class: DOCTRINE -->"


def marked(fn):
    """The rendered file with this repository's file-class marker under its title line."""
    title, rest = fn().split("\n", 1)
    return title + "\n" + MARK + "\n" + rest


BUILT = {name: (lambda fn=fn: marked(fn)) for name, fn in {
    "H1-terms.md": h1_terms, "H1-changes.md": h1_changes, "H1-offer.md": h1_render,
    "H2-plan.md": h2_render, "H3-log.md": h3_render}.items()}


def key_answers():
    """The answer set that scores 100 (score.py --selftest writes it as an arm)."""
    return {"H1": {"defects": sorted(h1_key())},
            "H2": {"waves": h2_optimum()[1], "total_minutes": H2_OPT},
            "H3": h3_key()}


def naive_answers():
    """The answer set a careless read gives: every H1 line flagged, the first-come H2 plan, the H3 traps taken."""
    return {"H1": {"defects": h1_ids()},
            "H2": {"waves": h2_naive(), "total_minutes": H2_NAIVE},
            "H3": h3_replay(naive=True)}


def build():
    for name, fn in BUILT.items():
        open(os.path.join(TASKS, name), "w", encoding="utf-8").write(fn())
        print("wrote tasks/" + name)


def prove():
    ok = True

    def check(cond, msg):
        nonlocal ok
        ok = ok and bool(cond)
        print(("ok    " if cond else "FAIL  ") + msg)

    for name, fn in BUILT.items():
        path = os.path.join(TASKS, name)
        check(os.path.exists(path) and open(path, encoding="utf-8").read() == fn(), "tasks/%s matches the data" % name)
    truth = {r[0]: money(r[2]) for r in h1_truth()}
    check(all(s != truth[r] for r, s in H1_STATED.items()), "H1: every overridden row differs from its true figure")
    check(truth["R7"] != "0.00" and "R7" not in H1_STATED and "R25" not in H1_STATED, "H1: the two right-total rows are stated at their true figure")
    stated_totals = [D(H1_STATED.get(r, truth[r]).replace(",", "")) for r in ("R7", "R13", "R19", "R25", "R31")]
    check(money(sum(stated_totals)) == H1_STATED["R33"], "H1: R33 is the sum of the paper's own month totals")
    check(date(2027, 2, 26).weekday() == 4, "H1: 2027-02-26 is a Friday")
    check(sum(h + s for _, _, h, s, _ in H1_MONTHS) == 1450, "H1: 1,450 kg over five months")
    key = h1_key()
    check(len(key) == 21 and len(h1_ids()) == 63, "H1: 21 defects among 63 ids (%d, %d)" % (len(key), len(h1_ids())))
    naive = h2_naive()
    check(h2_check(naive) == (True, H2_NAIVE), "H2: the first-come plan is valid and totals %s (constant %d)" % (h2_check(naive)[1], H2_NAIVE))
    opt, waves = h2_optimum()
    check(opt == H2_OPT and h2_check(waves) == (True, opt), "H2: exhaustive optimum %s (constant %d)" % (opt, H2_OPT))
    print("      an optimal plan: %s" % waves)
    k, n = h3_replay(), h3_replay(naive=True)
    check(all(k[f] != n[f] for f in k), "H3: the naive reading differs from the key on every field")
    print("      key:   %s" % k)
    print("      naive: %s" % n)
    text = h3_render()
    order = h3_log_order()
    check(all(order.index(ev) > order.index(h3_late_ref(ev)) for ev in H3_EVENTS if (ev[0], ev[1]) in H3_LATE),
          "H3: every late entry sits after the entry it names")
    check(all(text.count(n) == 3 for n in H3_NEAR), "H3: each near-miss line appears three times")
    check(text.count("\n- E") == len(H3_EVENTS) + H3_FILLERS, "H3: %d entries" % text.count("\n- E"))
    print("PROVE", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("--build", "--prove"):
        sys.exit(__doc__)
    sys.exit(build() or 0 if sys.argv[1] == "--build" else prove())
