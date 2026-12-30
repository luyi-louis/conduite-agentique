"""
================================================================================
  Copy a table without its secrets, measure what still singles out, attack the copy — anonymity.py
================================================================================

METADATA
────────────────────────────────────────────────────────────────────────────────
Author  : ℓouis
Version : v1.2
Date    : 2026-12-26
License : Apache-2.0

SUMMARY
────────────────────────────────────────────────────────────────────────────────
The manual's ANO-03 to ANO-13, as a program, for a table: an agent runs it and reads its exit code; it never opens the
source. Local, deterministic, no model, no network. Nothing it prints is a value of the table: counts, shares,
column names. An unexpected error gives its type only, since a message could quote a value.

- copy    : writes a copy of a CSV table under a policy a person has filled in. A column the policy does not
            declare is left out (a list of what may go out, never of what may not: ANO-03). The copy is built
            twice and compared, written, then read again by another route, which has a veto: a hidden value
            still there, and the file is removed.
- measure : classes of rows that share the same quasi-identifiers: the smallest one (k), the rows alone in
            theirs, the distinct sensitive values per class (l), and how far a class strays from the whole
            table (t, total variation distance).
- attack  : plays the reader who already knows m true numbers of a column and tries to find the others by a
            factor, a shift, a straight line, or the order of the values. Its score is compared with the guess
            of someone who has no copy: the difference is what the copy gives away.
- register: before a total, a mean or a chart by group goes out: the groups must reach the threshold, and none
            may differ from what the same reader already received by fewer rows than the threshold (two totals
            and a subtraction name someone). Then the publication is written down, in a private file.
- selftest: the same on an invented price list, hidden in five ways, four of them known to be weak: the
            attacks must break those four and fail on the fifth. A test never seen failing measures nothing.

No threshold is built in. Without one, the figures come out with exit code 2: a person sets the bar (ANO-08).

USAGE
────────────────────────────────────────────────────────────────────────────────
python3 -B anonymity.py copy SOURCE.csv COPY.csv --policy POLICY.toml --key KEY.bin [--new-key]
python3 -B anonymity.py measure TABLE.csv --qi COL,COL [--sensitive COL] [--k N] [--l N] [--t X]
python3 -B anonymity.py attack SOURCE.csv COPY.csv --column COL [--policy POLICY.toml --key KEY.bin]
                                 [--known 1,5,20] [--tolerance 0.05] [--max-gain X]
python3 -B anonymity.py register TABLE.csv --by COL,COL --to READER --k N --register FILE.jsonl
python3 -B anonymity.py selftest

Exit codes: 0 the bar is met; 1 it is not, or the copy was refused; 2 not judged (a file, a key, a column or a
threshold is missing). A 2 is never a 0.

The policy, one line per column that may go out:
    shuffle = true                  # the order of the rows says something too (default: true)
    [columns]
    country = "keep"                # as it is
    client  = "code:CLIENT"         # CLIENT_7KQ2M9TX, the same for the same value, by HMAC
    price   = "draw:1:500:2"        # a number drawn between 1 and 500, 2 decimals, unrelated to the true one
    date    = "year"                # the year only
    weight  = "bucket:10"           # the interval of width 10
The bounds of a draw come from common knowledge, never from the table: its true minimum would be a value.

DEPENDENCIES
────────────────────────────────────────────────────────────────────────────────
Standard library only. Read by test_anonymity.py by path.

================================================================================
"""
import argparse
import base64
import csv
import hashlib
import hmac
import io
import itertools
import json
import os
import random
import re
import secrets
import sys
import tomllib
import unicodedata
from bisect import bisect_left
from collections import Counter, defaultdict
from datetime import date
from decimal import ROUND_FLOOR, Decimal, InvalidOperation
from pathlib import Path
from statistics import median

PASS, REFUSED, NOT_JUDGED = 0, 1, 2
TRIALS = 40           # draws of the known values, per number of known values
SAMPLE = 1500         # rows attacked per draw: enough for a share to one point or so
MIN_ROWS = 30         # under this, a share means nothing


class NotJudged(Exception):
    """Something needed is missing. The message names columns and options, never a value."""


class Refused(Exception):
    """The copy must not exist, or the bar is not met. Same rule for the message."""


# ── Reading ────────────────────────────────────────────────────────────────────

def read_table(path):
    """(columns, rows, delimiter) of a CSV file."""
    try:
        raw = Path(path).read_bytes()
    except OSError:
        raise NotJudged("a file cannot be read") from None
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", "replace")
    first = text.split("\n", 1)[0]
    delimiter = max(";,\t", key=first.count)
    lines = [r for r in csv.reader(io.StringIO(text), delimiter=delimiter) if any(c.strip() for c in r)]
    if len(lines) < 2:
        raise NotJudged("the table has no row")
    columns = [c.strip() for c in lines[0]]
    if len(set(columns)) != len(columns):
        raise NotJudged("two columns share a name")
    if any(len(r) != len(columns) for r in lines[1:]):
        raise NotJudged("some rows do not have as many cells as the header")
    return columns, [dict(zip(columns, (c.strip() for c in r))) for r in lines[1:]], delimiter


def need(columns, asked):
    missing = [c for c in asked if c not in columns]
    if missing:
        raise NotJudged("%d column(s) asked for are not in the table" % len(missing))


def number(text):
    """The Decimal of « 1 234,56 », « 1234.56 »…, or None."""
    t = re.sub(r"[\s'\u00a0\u202f]", "", text).replace(",", ".")
    try:
        d = Decimal(t)
        return d if d.is_finite() else None
    except InvalidOperation:
        return None


def fold(text):
    """Case, accents, invisible characters, dashes and spaces made equal (ANO-03)."""
    t = unicodedata.normalize("NFKD", text)
    t = "".join(c for c in t if not unicodedata.combining(c) and unicodedata.category(c) != "Cf")
    t = re.sub(r"[\u2010-\u2015\u2212]", "-", t)
    return re.sub(r"\s+", " ", t).strip().casefold()


# ── The copy ───────────────────────────────────────────────────────────────────

def load_policy(path):
    try:
        policy = tomllib.loads(Path(path).read_text("utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        raise NotJudged("the policy cannot be read") from None
    unknown = set(policy) - {"columns", "shuffle"}
    if unknown or not isinstance(policy.get("columns"), dict) or not policy["columns"]:
        raise NotJudged("the policy needs a [columns] table, and holds nothing else than it and shuffle")
    for rule in policy["columns"].values():
        if not re.fullmatch(r"keep|year|code:[A-Z]+|bucket:\d+(\.\d+)?|draw:-?\d+(\.\d+)?:-?\d+(\.\d+)?:\d", str(rule)):
            raise NotJudged("a rule of the policy is not one of keep, year, code:KIND, bucket:W, draw:LOW:HIGH:DECIMALS")
    return policy


def load_key(path, new=False):
    path = Path(path)
    if new and not path.exists():
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(secrets.token_bytes(32))
    try:
        key = path.read_bytes()
    except OSError:
        raise NotJudged("the key is missing (--new-key makes one, for a new destination)") from None
    if len(key) < 32:
        raise NotJudged("the key is shorter than 32 bytes")
    return key


def digest(key, *parts):
    return hmac.new(key, "\x1f".join(map(str, parts)).encode(), hashlib.sha256).digest()


def transform(key, column, rule, values, avoid=frozenset()):
    """The column's new values. A draw depends on the key and the row's place, never on the value; it only steps
    aside from the true numbers (its column's, and avoid), whatever their sign, so that the second reader can judge."""
    kind, *args = rule.split(":")
    if kind == "keep":
        return list(values)
    if kind == "code":
        codes = {}
        for v in {fold(v) for v in values if v}:
            codes[v] = args[0] + "_" + base64.b32encode(digest(key, "code", args[0], v))[:8].decode()
        if len(set(codes.values())) != len(codes):
            raise Refused("two values share a code: another key is needed")
        return [codes[fold(v)] if v else "" for v in values]
    if kind == "year":
        out = []
        for v in values:
            m = re.fullmatch(r"(\d{4})-\d\d?-\d\d?.*|\d\d?[/.]\d\d?[/.](\d{4}).*", v)
            if v and not m:
                raise NotJudged("a column under « year » holds something else than full dates")
            out.append((m[1] or m[2]) if v else "")
        return out
    numbers = [number(v) for v in values]
    if any(n is None and v for n, v in zip(numbers, values)):
        raise NotJudged("a column under « %s » holds something else than numbers" % kind)
    if kind == "bucket":
        w = Decimal(args[0])
        if w <= 0:
            raise NotJudged("a bucket needs a width above 0")
        lows = [None if n is None else (n / w).to_integral_value(ROUND_FLOOR) * w + 0 for n in numbers]    # + 0: no « -0 »
        return ["" if low is None else "%s-%s" % (low, low + w) for low in lows]
    low, high, places = Decimal(args[0]), Decimal(args[1]), int(args[2])
    unit = Decimal(1).scaleb(-places)
    steps = int((high - low) / unit)
    if steps < 1:
        raise NotJudged("the bounds of a draw leave nothing to draw")
    true, out = {abs(n) for n in avoid} | {abs(n) for n in numbers if n is not None}, []
    for i, n in enumerate(numbers):
        if n is None:
            out.append("")
            continue
        for attempt in range(200):
            d = low + unit * (int.from_bytes(digest(key, "draw", column, i, attempt)[:8], "big") % (steps + 1))
            if abs(d) not in true:
                out.append(str(d.quantize(unit)))
                break
        else:
            raise Refused("the bounds of a draw leave no room beside the true values")
    return out


def build(columns, rows, delimiter, policy, key, shuffle=None):
    """(bytes of the copy, its rows in the source's order)."""
    rules = policy["columns"]
    need(columns, rules)
    kept = [c for c in columns if c in rules]
    avoid = {n for c in columns for r in rows if (n := number(r[c])) is not None}
    new = {c: transform(key, c, rules[c], [r[c] for r in rows], avoid) for c in kept}
    paired = [{c: new[c][i] for c in kept} for i in range(len(rows))]
    order = list(range(len(rows)))
    if policy.get("shuffle", True) if shuffle is None else shuffle:
        order.sort(key=lambda i: digest(key, "order", i))
    out = io.StringIO()
    w = csv.writer(out, delimiter=delimiter, lineterminator="\n")
    w.writerow(kept)
    w.writerows([paired[i][c] for c in kept] for i in order)
    return out.getvalue().encode("utf-8"), paired


DATE = r"(\d{4})-\d\d?-\d\d?|\d\d?[/.]\d\d?[/.](\d{4})"


def leaks(copy_path, columns, rows, rules, delimiter=","):
    """(hidden values still in the written file, hidden values that cannot be judged: too short, or equal to what
    a column says openly). The second reader: it knows nothing of the codes nor of the table's shape, and looks
    for whole words, and for whole numbers however they are written, in the folded text."""
    text = fold(Path(copy_path).read_bytes().decode("utf-8"))
    hidden, shown = set(), set()
    for c in columns:
        kind, _, arg = rules.get(c, "drop").partition(":")
        for v in {fold(r[c]) for r in rows} - {""}:
            if kind == "keep":
                shown |= {v, number(v)}
                continue
            hidden.add(v)
            if kind == "bucket":        # the two bounds of the interval go out
                low = number(v) - number(v) % Decimal(arg)      # % has the sign of the number
                low -= Decimal(arg) if low > number(v) else 0
                shown |= {low, low + Decimal(arg)}
            if kind == "year" and (m := re.match(DATE, v)):
                shown.add(Decimal(m[1] or m[2]))
    judged = {v for v in hidden if v not in shown and (number(v) is None or number(v) not in shown) and (
              re.search(r"[^\W\d]", v) and len(v) >= 3 or len(re.sub(r"\D", "", v)) >= 4)}
    words = {w.strip(".,/-") for cut in (r"[^\w.,/-]+", r"[^\w./-]+", r"[^\w.]+", r"\W+") for w in re.split(cut, text)}
    # A number is read whole: « 314.14 » does not hold 14, nor does a date. A comma cuts where it may part two cells.
    dot, undated = r"(?<!\d)[.]|[.](?!\d)", re.sub(DATE, " ", text)
    cuts = [r"(?:[^\w.,]|%s|(?<!\d),|,(?!\d))+" % dot] + ([r"(?:[^\w.]|%s)+" % dot] if delimiter == "," else [])
    numbers = {number(w) for cut in cuts for w in re.split(cut, undated)} - {None}
    seen = sum(1 for v in judged if (v in words if number(v) is None else abs(number(v)) in numbers) or
               (re.search(r"\W", v) and re.search(r"(?<![\w.,])" + re.escape(v) + r"(?![\w]|[.,]\d)", text)))
    return seen, len(hidden) - len(judged)


def cmd_copy(a):
    if Path(a.copy).exists() and Path(a.copy).samefile(a.source):
        raise Refused("the copy would overwrite the source")
    columns, rows, delimiter = read_table(a.source)
    policy, key = load_policy(a.policy), load_key(a.key, a.new_key)
    data, _ = build(columns, rows, delimiter, policy, key)
    if data != build(*read_table(a.source), policy, load_key(a.key))[0]:
        raise Refused("two runs give two copies")
    Path(a.copy).write_bytes(data)
    seen, short = leaks(a.copy, columns, rows, policy["columns"], delimiter)
    if seen:
        Path(a.copy).unlink()
        raise Refused("%d hidden value(s) still in the copy, which was removed" % seen)
    rules = policy["columns"]
    print("rows %d; columns written %d, of which kept as they are %d; left out %d" % (
        len(rows), len(rules), sum(r == "keep" for r in rules.values()), len(columns) - len(rules)))
    print("hidden values seen by the second reader: 0; too short, or said openly by a column, so not judged: %d" % short)
    print("copy sha256 %s" % hashlib.sha256(data).hexdigest())
    print("This copy is pseudonymised, not anonymous: measure it, attack it, then a person decides.")
    return PASS


# ── The measure ────────────────────────────────────────────────────────────────

def classes(rows, qi):
    groups = defaultdict(list)
    for r in rows:
        groups[tuple(r[c] for c in qi)].append(r)
    return groups


def measures(rows, qi, sensitive=None):
    groups = classes(rows, qi)
    m = {"rows": len(rows), "classes": len(groups), "k": min(map(len, groups.values())),
         "alone": sum(1 for g in groups.values() if len(g) == 1)}
    if sensitive:
        whole = Counter(r[sensitive] for r in rows)
        m["l"], m["t"] = len(whole), 0.0
        for g in groups.values():
            here = Counter(r[sensitive] for r in g)
            m["l"] = min(m["l"], len(here))
            m["t"] = max(m["t"], sum(abs(here[v] / len(g) - n / len(rows)) for v, n in whole.items()) / 2)
    return m


def cmd_measure(a):
    columns, rows, _ = read_table(a.table)
    qi = [c.strip() for c in a.qi.split(",") if c.strip()]
    if not qi:
        raise NotJudged("--qi names no column")
    need(columns, qi + ([a.sensitive] if a.sensitive else []))
    m = measures(rows, qi, a.sensitive)
    print("rows %(rows)d; classes %(classes)d; smallest class k = %(k)d" % m)
    print("rows alone in their class: %d (%.0f %%)" % (m["alone"], 100 * m["alone"] / m["rows"]))
    if a.sensitive:
        print("fewest distinct sensitive values in a class l = %d; furthest class t = %.2f" % (m["l"], m["t"]))
    for size in range(1, min(3, len(qi)) + 1):
        worst = max(itertools.combinations(qi, size), key=lambda c: measures(rows, c)["alone"])
        print("worst %d column(s): %s: %.0f %% of the rows alone" % (
            size, " + ".join(worst), 100 * measures(rows, worst)["alone"] / m["rows"]))
    if a.sensitive is None and (a.l is not None or a.t is not None):
        raise NotJudged("--l and --t need --sensitive")
    if a.k is None and a.l is None and a.t is None:
        raise NotJudged("no threshold given: a person sets it")
    failed = [n for n, bad in (("k", a.k is not None and m["k"] < a.k), ("l", a.l is not None and m["l"] < a.l),
                               ("t", a.t is not None and m["t"] > a.t)) if bad]
    if failed:
        raise Refused("threshold not met: " + ", ".join(failed))
    print("threshold met")
    return PASS


# ── The attack ─────────────────────────────────────────────────────────────────

def guesses(known, ys):
    """{attack: the guessed true values of the ys}, from the known (true, copied) pairs."""
    known = sorted(known, key=lambda p: p[1])
    kx, ky = [p[0] for p in known], [p[1] for p in known]
    out = {"factor": None, "shift": None, "line": None, "order": None}
    ratios = [x / y for x, y in known if y]
    if ratios:
        f = median(ratios)
        out["factor"] = [y * f for y in ys]
    s = median(x - y for x, y in known)
    out["shift"] = [y + s for y in ys]
    mx, my = sum(kx) / len(kx), sum(ky) / len(ky)
    var = sum((y - my) ** 2 for y in ky)
    if var > 0:
        b = sum((x - mx) * (y - my) for x, y in known) / var
        out["line"] = [mx + b * (y - my) for y in ys]
    between = []
    for y in ys:
        i = bisect_left(ky, y)
        if i == 0 or i == len(ky) or ky[i] == ky[i - 1]:
            between.append(kx[min(i, len(kx) - 1)])
        else:
            between.append(kx[i - 1] + (kx[i] - kx[i - 1]) * (y - ky[i - 1]) / (ky[i] - ky[i - 1]))
    out["order"] = between
    return {k: v for k, v in out.items() if v is not None}


def attack(pairs, known_counts, tolerance, seed=0):
    """{m: (share found without the copy, {attack: share found with it})}, a share being the unknown true
    numbers guessed within the tolerance."""
    rng, result = random.Random(seed), {}
    for m in known_counts:
        if m < 1 or m > len(pairs) // 2:
            raise NotJudged("too few rows for %d known values" % m)
        base, found = 0.0, Counter()
        for _ in range(TRIALS):
            order = rng.sample(range(len(pairs)), min(len(pairs), m + SAMPLE))
            known, others = [pairs[i] for i in order[:m]], [pairs[i] for i in order[m:]]

            def share(gs):
                return sum(abs(g - x) <= tolerance * abs(x) for g, (x, _) in zip(gs, others)) / len(others)
            base += share([median(x for x, _ in known)] * len(others)) / TRIALS
            for name, gs in guesses(known, [y for _, y in others]).items():
                found[name] += share(gs) / TRIALS
        result[m] = (base, dict(found))
    return result


def gain(result):
    return max(max(found.values()) - base for base, found in result.values())


def cmd_attack(a):
    if bool(a.policy) != bool(a.key):
        raise NotJudged("--policy and --key go together")
    columns, rows, delimiter = read_table(a.source)
    copy_columns, copy_rows, _ = read_table(a.copy)
    need(columns, [a.column])
    need(copy_columns, [a.column])
    if a.policy:                    # the copy is shuffled: rebuild it, prove it is this one, pair the rows
        data, copy_rows = build(columns, rows, delimiter, load_policy(a.policy), load_key(a.key))
        if data != Path(a.copy).read_bytes():
            raise Refused("this copy does not come from this source, policy and key")
    elif len(rows) != len(copy_rows):
        raise NotJudged("the two tables do not have as many rows")
    pairs = [(number(r[a.column]), number(c[a.column])) for r, c in zip(rows, copy_rows)]
    pairs = [(float(x), float(y)) for x, y in pairs if x is not None and y is not None]
    if len(pairs) < MIN_ROWS:
        raise NotJudged("fewer than %d numbers to attack" % MIN_ROWS)
    try:
        counts = [int(m) for m in a.known.split(",")]
    except ValueError:
        raise NotJudged("--known wants whole numbers") from None
    result = attack(pairs, counts, a.tolerance)
    print("%d numbers; found within %g %%, without the copy, then with it:" % (len(pairs), 100 * a.tolerance))
    for m, (base, found) in result.items():
        best = max(found, key=found.get)
        print("  %3d known: %3.0f %% without; %3.0f %% with (%s)" % (m, 100 * base, 100 * found[best], best))
    g = gain(result)
    print("the copy gives away at most %+.0f points" % (100 * g))
    if a.max_gain is None:
        raise NotJudged("no threshold given: a person sets it")
    if g > a.max_gain:
        raise Refused("threshold not met: gain")
    print("threshold met")
    return PASS


# ── The register of published figures ──────────────────────────────────────────

def cmd_register(a):
    columns, rows, _ = read_table(a.table)
    by = sorted({c.strip() for c in a.by.split(",") if c.strip()})
    if not by:
        raise NotJudged("--by names no column")
    need(columns, by)
    if a.k is None:
        raise NotJudged("no threshold given: a person sets it")
    sizes = {json.dumps(g, ensure_ascii=False): len(m) for g, m in classes(rows, by).items()}
    data = hashlib.sha256(json.dumps(sorted(json.dumps(r, sort_keys=True) for r in rows)).encode()).hexdigest()
    path = Path(a.register)
    if not path.parent.is_dir():
        raise NotJudged("the folder of the register does not exist")
    try:
        past = [json.loads(line) for line in path.read_text("utf-8").splitlines()] if path.exists() else []
        past = [e for e in past if e["to"] == a.to and e["by"] == by]
        close = sum(1 for e in past for g in set(sizes) | set(e["sizes"])
                    if 0 < abs(sizes.get(g, 0) - e["sizes"].get(g, 0)) < a.k)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise NotJudged("the register cannot be read") from None
    small = sum(n < a.k for n in sizes.values())
    print("groups %d; under the threshold %d; earlier figures for this reader %d" % (len(sizes), small, len(past)))
    if small:
        raise Refused("groups smaller than the threshold: merge them")
    if close:
        raise Refused("%d group(s) differ from an earlier figure by fewer rows than the threshold" % close)
    if any(e["data"] == data for e in past):
        print("already registered: give the same figure again, not a new one")
        return PASS
    entry = {"date": date.today().isoformat(), "to": a.to, "by": by, "data": data, "k": a.k, "sizes": sizes}
    new = not path.exists()
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    if new:
        path.chmod(0o600)
    print("registered")
    return PASS


# ── The self-test ──────────────────────────────────────────────────────────────

def invented_prices(n=1200, seed=20261225):
    """A price list no carrier has: a price by weight and zone, with its irregularities."""
    rng = random.Random(seed)
    return [round((6 + 1.7 * (w ** 0.8)) * (1 + 0.28 * z) * rng.uniform(0.93, 1.07), 2)
            for w in range(1, n // 8 + 1) for z in range(8)]


def hidden_five_ways(prices, key=b"\x00" * 32):
    rng, y, steps = random.Random(1), 1.0, {}
    for x in sorted(set(prices)):
        y += rng.expovariate(1) + 0.01
        steps[x] = round(y, 2)
    texts = ["%.2f" % x for x in prices]
    return {"secret factor": [round(x * 0.6180, 2) for x in prices],
            "secret shift": [round(x + 41.37, 2) for x in prices],
            "noise of 3 %": [round(x * (1 + rng.gauss(0, 0.03)), 2) for x in prices],
            "draw keeping the order": [steps[x] for x in prices],
            "draw unrelated to the value": [float(v) for v in transform(key, "price", "draw:1:500:2", texts)]}


def cmd_selftest(_):
    prices, bad = invented_prices(), []
    print("%d invented prices; found within 5 %%, with 1, 5 and 20 known" % len(prices))
    for name, copied in hidden_five_ways(prices).items():
        result = attack(list(zip(prices, copied)), (1, 5, 20), 0.05)
        weak = name != "draw unrelated to the value"
        print("  %-28s %s   gain %+3.0f points" % (name, " ".join(
            "%3.0f %%" % (100 * max(f.values())) for _, f in result.values()), 100 * gain(result)))
        if (gain(result) > 0.10) != weak:
            bad.append(name)
    print("  %-28s %s" % ("no copy at all", " ".join("%3.0f %%" % (100 * b) for b, _ in result.values())))
    if bad:
        raise Refused("the attacks did not behave as expected on: " + ", ".join(bad))
    print("the attacks break the four weak ways and gain nothing on the fifth")
    return PASS


def main(argv=None):
    p = argparse.ArgumentParser(description="Copy a table without its secrets, measure it, attack it.")
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("copy")
    c.add_argument("source"), c.add_argument("copy")
    c.add_argument("--policy", required=True), c.add_argument("--key", required=True)
    c.add_argument("--new-key", action="store_true")
    m = sub.add_parser("measure")
    m.add_argument("table"), m.add_argument("--qi", required=True), m.add_argument("--sensitive")
    m.add_argument("--k", type=int), m.add_argument("--l", type=int), m.add_argument("--t", type=float)
    t = sub.add_parser("attack")
    t.add_argument("source"), t.add_argument("copy"), t.add_argument("--column", required=True)
    t.add_argument("--policy"), t.add_argument("--key"), t.add_argument("--known", default="1,5,20")
    t.add_argument("--tolerance", type=float, default=0.05), t.add_argument("--max-gain", type=float)
    r = sub.add_parser("register")
    r.add_argument("table"), r.add_argument("--by", required=True), r.add_argument("--to", required=True)
    r.add_argument("--k", type=int), r.add_argument("--register", required=True)
    sub.add_parser("selftest")
    a = p.parse_args(argv)
    try:
        return {"copy": cmd_copy, "measure": cmd_measure, "attack": cmd_attack, "register": cmd_register,
                "selftest": cmd_selftest}[a.command](a)
    except NotJudged as e:
        print("NOT JUDGED: %s" % e)
        return NOT_JUDGED
    except Refused as e:
        print("REFUSED: %s" % e)
        return REFUSED
    except Exception as e:                      # never its message: it could quote a value
        print("NOT JUDGED: unexpected %s" % type(e).__name__)
        return NOT_JUDGED


if __name__ == "__main__":
    sys.exit(main())
