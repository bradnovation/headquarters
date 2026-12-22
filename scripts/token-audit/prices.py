#!/usr/bin/env python3
# prices.py
# <!-- file-class: DOCTRINE -->
"""The one price table this repository keeps, and the functions that read it.

Three scripts price from here: permodel.py beside this file,
../usage-meter-tally.py, and ../model-pin-fixture/usage.py. Change a rate in
this file and nowhere else. Two tables that drift apart are how one script
ends up reporting a tier as five times the price of another while a second
script, reading the same transcripts, reports two and a half.

A row is keyed by a short string matched as a substring of the model name.
There are three kinds of row:

- a FAMILY row ("opus", "sonnet", ...) prices every build of that family that
  has no row of its own;
- a BUILD row ("opus-5-5", ...) prices one release whose list rate differs
  from its family's. price_key() picks the longest key the model name
  contains, so a build row always wins over its family row.
- a LONG-PROMPT row ("haiku-5-5:long") prices the requests of a build that
  charges more once one request's whole prompt (ordinary input, cache writes
  and cache reads together) passes the row's over_prompt_tokens. price_key()
  returns it only when it is told the prompt size and the size is over the
  line. The test is per request: ask it about each usage record on its own,
  never about a sum of records, or a busy day of short requests prices as
  one long one.

Add a build row the day a release is priced differently from the family row
above it. A family row left to stand for a newer, cheaper release overstates
that release quietly, and every ratio read off the output moves with it.

The default table holds list rates, in US dollars per million tokens, read
on 2026-12-22. Each row carries:

- input: price per million ordinary input tokens.
- output: price per million output tokens.
- cache_write_multiplier: a cache write with the 1-hour lifetime is priced at
  the input rate times this (2x at list).
- cache_write_5m_multiplier: a cache write with the 5-minute lifetime is
  priced at the input rate times this (1.25x at list). A transcript's usage
  record says which lifetime each write used; split_cache_writes() reads it.
- cache_read_multiplier: a cache hit is priced at the input rate times this.
  It is well under 1, and it is NOT the same for every build: check it per
  release, because a wrong read multiplier moves a cache-heavy total more
  than a wrong output rate does.

One build here has a long-prompt row. No other model priced here charges
more for a large prompt at list.

These are constants you maintain, not a live price feed: nothing here is
fetched from a network. Use --prices on permodel.py to point at your own
JSON file instead of editing this one - see README.md for the file shape.
"""

import json

MODEL_FAMILIES = ("fable", "opus", "sonnet", "haiku")

DEFAULT_PRICE_TABLE = {
    # ---- family rows ------------------------------------------------------
    "fable": {
        "input": 10.0,
        "output": 50.0,
        "cache_write_multiplier": 2.0,
        "cache_write_5m_multiplier": 1.25,
        "cache_read_multiplier": 0.1,
    },
    "opus": {
        "input": 5.0,
        "output": 25.0,
        "cache_write_multiplier": 2.0,
        "cache_write_5m_multiplier": 1.25,
        "cache_read_multiplier": 0.1,
    },
    "sonnet": {
        "input": 2.0,
        "output": 10.0,
        "cache_write_multiplier": 2.0,
        "cache_write_5m_multiplier": 1.25,
        "cache_read_multiplier": 0.1,
    },
    "haiku": {
        "input": 1.0,
        "output": 5.0,
        "cache_write_multiplier": 2.0,
        "cache_write_5m_multiplier": 1.25,
        "cache_read_multiplier": 0.1,
    },
    # ---- build rows: a release priced differently from its family ----------
    "fable-5-1": {
        "input": 10.0,
        "output": 50.0,
        "cache_write_multiplier": 2.0,
        "cache_write_5m_multiplier": 1.25,
        "cache_read_multiplier": 0.025,
    },
    "fable-5-2": {
        "input": 8.0,
        "output": 40.0,
        "cache_write_multiplier": 2.0,
        "cache_write_5m_multiplier": 1.25,
        "cache_read_multiplier": 0.025,
    },
    "opus-5-5": {
        "input": 4.0,
        "output": 20.0,
        "cache_write_multiplier": 2.0,
        "cache_write_5m_multiplier": 1.25,
        "cache_read_multiplier": 0.05,
    },
    "opus-5-6": {
        "input": 4.0,
        "output": 20.0,
        "cache_write_multiplier": 2.0,
        "cache_write_5m_multiplier": 1.25,
        "cache_read_multiplier": 0.05,
    },
    "sonnet-5-5": {
        "input": 2.0,
        "output": 10.0,
        "cache_write_multiplier": 2.0,
        "cache_write_5m_multiplier": 1.25,
        "cache_read_multiplier": 0.05,
    },
    "sonnet-5-6": {
        "input": 2.0,
        "output": 10.0,
        "cache_write_multiplier": 2.0,
        "cache_write_5m_multiplier": 1.25,
        "cache_read_multiplier": 0.05,
    },
    "haiku-5-5": {
        "input": 0.1,
        "output": 0.5,
        "cache_write_multiplier": 2.0,
        "cache_write_5m_multiplier": 1.25,
        "cache_read_multiplier": 0.1,
    },
    # ---- long-prompt rows: one request over the line, priced whole ---------
    "haiku-5-5:long": {
        "over_prompt_tokens": 100000,
        "input": 0.5,
        "output": 2.5,
        "cache_write_multiplier": 2.0,
        "cache_write_5m_multiplier": 1.25,
        "cache_read_multiplier": 0.1,
    },
}

# A model name that contains no key of the table prices here and is reported
# as unpriced by every script that uses it. The default guesses the most
# expensive family's input and output rate (an over- rather than under-count)
# with the ordinary 0.1x cache-read multiplier.
OTHER_PRICE = {
    "input": 10.0,
    "output": 50.0,
    "cache_write_multiplier": 2.0,
    "cache_write_5m_multiplier": 1.25,
    "cache_read_multiplier": 0.1,
}


def model_bucket(model_name):
    """Sort a model name into one of MODEL_FAMILIES, or "other".

    This is the display grouping (one row per family). It is not the pricing
    key: two builds of one family can carry different rates. Price with
    price_key().
    """
    m = (model_name or "").lower()
    for family in MODEL_FAMILIES:
        if family in m:
            return family
    return "other"


def prompt_tokens(usage):
    """The size of one request's prompt, cached tokens included."""
    usage = usage or {}
    return sum(int(usage.get(field, 0) or 0) for field in (
        "input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))


def price_key(model_name, table=None, prompt=0):
    """The table row a model name prices at: the longest key it contains.

    `prompt` is one request's prompt_tokens(). It matters only for a build
    with a long-prompt row, and only when the prompt is over that row's line.

    Returns "other" when the name contains no key, so an unknown model is
    never priced as a model it is not.
    """
    m = (model_name or "").lower()
    keys = table if table is not None else DEFAULT_PRICE_TABLE
    best = ""
    for key in keys:
        if key in m and len(key) > len(best):
            best = key
    long_row = keys.get(best + ":long") if best else None
    if long_row and prompt > long_row.get("over_prompt_tokens", float("inf")):
        return best + ":long"
    return best or "other"


def split_cache_writes(usage):
    """Return (five_minute_tokens, one_hour_tokens) for one usage record.

    A record carries the total under cache_creation_input_tokens and, on
    current harness builds, the split by lifetime under cache_creation. A
    record with no split, or one whose split does not add up to the total,
    is counted whole at the 1-hour rate: the higher of the two, and the rate
    this table used for every write before it could tell them apart.
    """
    usage = usage or {}
    total = int(usage.get("cache_creation_input_tokens", 0) or 0)
    split = usage.get("cache_creation")
    if not isinstance(split, dict):
        return 0, total
    five = int(split.get("ephemeral_5m_input_tokens", 0) or 0)
    hour = int(split.get("ephemeral_1h_input_tokens", 0) or 0)
    if five + hour != total:
        return 0, total
    return five, hour


def load_price_table(path=None):
    """Return (table, other_price) with any overrides from a JSON file applied.

    The JSON file, if given, is a dict of {key: {field: value, ...}, ...},
    where a key is a family or a build as described at the top of this file.
    A key present in the file replaces its fields over the default for that
    key (missing fields keep the default); a key not mentioned is untouched.
    A new key is accepted as-is and starts from the OTHER_PRICE fields, so a
    release this file has not heard of can be priced from the override file
    alone. The key "other" overrides OTHER_PRICE the same way.
    """
    table = {key: dict(fields) for key, fields in DEFAULT_PRICE_TABLE.items()}
    other = dict(OTHER_PRICE)
    if not path:
        return table, other

    with open(path, "r") as fh:
        overrides = json.load(fh)
    if not isinstance(overrides, dict):
        raise ValueError("price override file must contain a JSON object")

    other_override = overrides.pop("other", None)
    if other_override:
        other.update(other_override)
    for key, fields in overrides.items():
        table.setdefault(key, dict(OTHER_PRICE))
        table[key].update(fields)
    return table, other


def price_turn(bucket, input_tokens, cache_creation_tokens, cache_read_tokens,
               output_tokens, table, other, cache_creation_5m_tokens=0):
    """Price token counts against one row of a price table.

    `bucket` is a price_key() result. `cache_creation_tokens` are the writes
    priced at the 1-hour rate (including any write whose lifetime the record
    did not state); `cache_creation_5m_tokens` are the writes the record
    marked as 5-minute.

    Returns (input_$, cache_write_$, cache_read_$, output_$, known) where
    known is False if bucket fell back to `other`.
    """
    rates = table.get(bucket)
    known = rates is not None
    if rates is None:
        rates = other
    pin = rates["input"]
    pout = rates["output"]
    wmul = rates["cache_write_multiplier"]
    wmul_5m = rates.get("cache_write_5m_multiplier", 1.25)
    rmul = rates["cache_read_multiplier"]
    d_in = input_tokens / 1e6 * pin
    d_cc = cache_creation_tokens / 1e6 * pin * wmul + cache_creation_5m_tokens / 1e6 * pin * wmul_5m
    d_cr = cache_read_tokens / 1e6 * pin * rmul
    d_out = output_tokens / 1e6 * pout
    return d_in, d_cc, d_cr, d_out, known


def selfcheck():
    """Controls that can fail: run `python3 prices.py`."""
    table, other = load_price_table()
    ok = True
    for name, want in (("claude-opus-5-5", "opus-5-5"), ("claude-opus-5", "opus"),
                       ("claude-opus-4-8", "opus"), ("claude-sonnet-5-5", "sonnet-5-5"),
                       ("claude-opus-5-6", "opus-5-6"), ("claude-sonnet-5-6", "sonnet-5-6"),
                       ("claude-sonnet-5", "sonnet"), ("claude-haiku-5-5", "haiku-5-5"),
                       ("claude-fable-5-2[1m]", "fable-5-2"),
                       ("claude-fable-5-1", "fable-5-1"), ("claude-fable-5", "fable"),
                       ("claude-haiku-4-5-20251001", "haiku"), ("some-new-model-9", "other")):
        if price_key(name, table) != want:
            ok = False
            print("FAIL price_key(%s) = %s, want %s" % (name, price_key(name, table), want))
    # one million tokens of each kind on the opus-5-5 row: 4 + 8 + 5 + 0.20 + 20
    parts = price_turn("opus-5-5", 1e6, 1e6, 1e6, 1e6, table, other, cache_creation_5m_tokens=1e6)
    if abs(sum(parts[:4]) - 37.20) > 1e-9 or not parts[4]:
        ok = False
        print("FAIL the opus-5-5 arithmetic: %s" % (parts,))
    # the long-prompt line: at it, the ordinary row; one token over, the long one
    at = {"input_tokens": 100000}
    over = {"input_tokens": 1, "cache_read_input_tokens": 100000}
    if (price_key("claude-haiku-5-5", table, prompt_tokens(at)) != "haiku-5-5"
            or price_key("claude-haiku-5-5", table, prompt_tokens(over)) != "haiku-5-5:long"
            or price_key("claude-opus-5-6", table, 900000) != "opus-5-6"):
        ok = False
        print("FAIL the long-prompt line")
    # that second request: (1 x 0.50 + 100,000 x 0.05) per million
    long_parts = price_turn("haiku-5-5:long", 1, 0, 100000, 0, table, other)
    if abs(sum(long_parts[:4]) - (0.5 + 5000.0) / 1e6) > 1e-12:
        ok = False
        print("FAIL the long-prompt arithmetic: %s" % (long_parts,))
    if price_turn("other", 1, 1, 1, 1, table, other)[4]:
        ok = False
        print("FAIL an unknown model was reported as priced")
    split = {"cache_creation_input_tokens": 300,
             "cache_creation": {"ephemeral_5m_input_tokens": 100, "ephemeral_1h_input_tokens": 200}}
    if split_cache_writes(split) != (100, 200) or split_cache_writes({"cache_creation_input_tokens": 300}) != (0, 300):
        ok = False
        print("FAIL the cache-write lifetime split")
    print("SELFCHECK", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    import sys

    print("%-14s %7s %7s %10s %10s %10s   ($ per million tokens)" % (
        "row", "input", "output", "cache read", "5m write", "1h write"))
    for _key, _r in DEFAULT_PRICE_TABLE.items():
        print("%-14s %7g %7g %10g %10g %10g" % (
            _key, _r["input"], _r["output"], _r["input"] * _r["cache_read_multiplier"],
            _r["input"] * _r["cache_write_5m_multiplier"], _r["input"] * _r["cache_write_multiplier"]))
    sys.exit(selfcheck())
