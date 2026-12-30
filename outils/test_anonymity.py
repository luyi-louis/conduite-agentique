"""
================================================================================
  Tests of the table copy, its measure and its attacks — test_anonymity.py
================================================================================

METADATA
────────────────────────────────────────────────────────────────────────────────
Author  : ℓouis
Version : v1.2
Date    : 2026-12-26
License : Apache-2.0

SUMMARY
────────────────────────────────────────────────────────────────────────────────
anonymity.py on invented tables, in temporary folders. Each guard is seen refusing its
counter-example for the reason expected (the manual's AUD-07): the second reader on a name left in a free
text, the threshold on a weak copy, the self-test on attacks made blind. What is printed is checked too: no
value of the table, not even from an unexpected error.

USAGE
────────────────────────────────────────────────────────────────────────────────
python3 -B -m unittest test_anonymity

================================================================================
"""
import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_SPEC = importlib.util.spec_from_file_location(
    "anonymity", Path(__file__).resolve().parent / "anonymity.py")
A = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(A)

CLIENTS = ["Zorblax Optique", "Quimperlé Verre", "Ondine & Fils"]
POLICY = """[columns]
country = "keep"
client = "code:CLIENT"
price = "draw:1000:9000:2"
date = "year"
weight = "bucket:10"
"""


def table(delimiter=";", note="rien à dire", n=60):
    prices = A.invented_prices(8 * n)[:n]
    rows = [delimiter.join(["country", "client", "price", "date", "weight", "note"])]
    for i in range(n):
        rows.append(delimiter.join([["France", "Italie"][i % 2], CLIENTS[i % 3], "%.2f" % (1000 + prices[i]),
                                    "2026-0%d-17" % (1 + i % 9), str(3 + i), note]))
    return "\n".join(rows) + "\n"


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)

    def put(self, name, text):
        (self.dir / name).write_text(text, "utf-8")
        return str(self.dir / name)

    def run_it(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = A.main([str(a) for a in argv])
        return code, out.getvalue()

    def copy(self, source, policy=POLICY, name="copy.csv", key="key.bin"):
        code, said = self.run_it("copy", source, self.dir / name, "--policy", self.put("policy.toml", policy),
                                 "--key", self.dir / key, "--new-key")
        return code, said, self.dir / name


class TestCopy(Case):
    def test_the_copy_holds_no_hidden_value_and_the_report_quotes_none(self):
        source = self.put("source.csv", table())
        code, said, copy = self.copy(source)
        self.assertEqual(code, A.PASS, said)
        text = copy.read_text("utf-8")
        for secret in CLIENTS + ["2026-0", "rien à dire", "note"]:
            self.assertNotIn(secret, text)
            self.assertNotIn(secret, said)
        self.assertEqual((self.dir / "key.bin").stat().st_mode & 0o777, 0o600)

    def test_same_entries_same_bytes_and_another_key_another_copy(self):
        source = self.put("source.csv", table())
        first = self.copy(source, name="a.csv")[2].read_bytes()
        self.assertEqual(first, self.copy(source, name="b.csv")[2].read_bytes())
        self.assertNotEqual(first, self.copy(source, name="c.csv", key="other.bin")[2].read_bytes())

    def test_the_draw_does_not_depend_on_the_true_value(self):
        key = b"k" * 32
        self.assertEqual(A.transform(key, "price", "draw:1:9:2", ["100", "200"]),
                         A.transform(key, "price", "draw:1:9:2", ["300", "300"]))

    def test_a_drawn_number_is_never_a_true_one(self):
        self.assertEqual(A.transform(b"k" * 32, "n", "draw:1:3:0", ["1", "2"] * 20), ["3"] * 40)
        with self.assertRaises(A.Refused):
            A.transform(b"k" * 32, "n", "draw:1:2:0", ["1", "2"])

    def test_the_second_reader_removes_a_copy_where_a_kept_text_names_a_client(self):
        for delimiter in ";,\t":
            for note in ("vu chez zorblax  OPTIQUE.", "prix d'avant : 1010.51"):
                with self.subTest(delimiter=delimiter, note=note):
                    text = table(delimiter, note=note)
                    if "1010.51" in note:
                        text += delimiter.join(["France", CLIENTS[0], "1010,51" if delimiter != "," else "1010.51",
                                                "2026-01-17", "3", "x"]) + "\n"
                    code, said, copy = self.copy(self.put("source.csv", text), POLICY + 'note = "keep"\n')
                    self.assertEqual(code, A.REFUSED, said)
                    self.assertIn("still in the copy", said)
                    self.assertFalse(copy.exists())

    def test_a_piece_of_a_number_or_of_a_date_is_not_a_leak(self):
        """14.00 is hidden: « 314.14 », the day of a kept date and the bound of an interval do not give it away."""
        cells = [["A%d" % i, "%d.00" % (10 + i), str(3 + i), "2026-03-%02d" % (10 + i)] for i in range(20)]
        policy = '[columns]\nprice = "draw:100:900:2"\nweight = "bucket:10"\nday = "keep"\n'
        for delimiter in ";,\t":
            for seed in range(6):
                with self.subTest(delimiter=delimiter, seed=seed):
                    text = "\n".join(delimiter.join(r) for r in [["ref", "price", "weight", "day"]] + cells) + "\n"
                    (self.dir / "key.bin").write_bytes(bytes([seed]) * 32)
                    code, said, copy = self.copy(self.put("source.csv", text), policy)
                    self.assertEqual(code, A.PASS, said)
                    copy.write_text(copy.read_text("utf-8") + delimiter.join(["14.00", "x", "y"]) + "\n", "utf-8")
                    columns, rows, _ = A.read_table(self.dir / "source.csv")
                    rules = {"price": "draw:100:900:2", "weight": "bucket:10", "day": "keep"}
                    self.assertEqual(A.leaks(copy, columns, rows, rules, delimiter)[0], 1)

    def test_a_draw_steps_aside_from_the_true_numbers_of_every_column(self):
        text = "a;b\n" + "".join("%d;%d\n" % (1000 + i, 1020 + i) for i in range(20))
        code, said, _ = self.copy(self.put("source.csv", text), '[columns]\na = "draw:1000:1060:0"\n')
        self.assertEqual(code, A.PASS, said)

    def test_a_draw_steps_aside_from_a_true_number_of_the_other_sign(self):
        """The second reader ignores the sign: 1020 drawn while -1020 is hidden would refuse a sound copy."""
        self.assertEqual(A.transform(b"k" * 32, "n", "draw:1:3:0", ["-1", "-2"] * 20), ["3"] * 40)
        text = "a;b\n" + "".join("%d;%d\n" % (1000 + i, -1020 - i) for i in range(20))
        for seed in range(6):
            with self.subTest(seed=seed):
                (self.dir / "key.bin").write_bytes(bytes([seed]) * 32)
                code, said, _ = self.copy(self.put("source.csv", text), '[columns]\na = "draw:1000:1060:0"\n')
                self.assertEqual(code, A.PASS, said)

    def test_the_interval_of_a_negative_number_holds_it(self):
        """Decimal's // rounds towards zero: -15 went out as « -10-0 », an interval that does not hold it, and the second
        reader, which computed the same way, said nothing."""
        numbers = ["-15", "-20", "-5", "0", "5", "15", "-0.5"]
        self.assertEqual(A.transform(b"k" * 32, "n", "bucket:10", numbers),
                         ["-20--10", "-20--10", "-10-0", "0-10", "0-10", "10-20", "-10-0"])

    def test_what_is_missing_is_not_judged_and_nothing_is_written(self):
        source = self.put("source.csv", table())
        policy = self.put("policy.toml", POLICY)
        self.assertEqual(self.run_it("copy", source, self.dir / "c.csv", "--policy", policy,
                                     "--key", self.dir / "no.bin")[0], A.NOT_JUDGED)
        for wrong in (POLICY + 'nothere = "keep"\n', POLICY.replace("year", "yeer"), "", POLICY.replace("year", "bucket:5")):
            with self.subTest(policy=wrong[-30:]):
                code, said, copy = self.copy(source, wrong)
                self.assertEqual(code, A.NOT_JUDGED, said)
                self.assertFalse(copy.exists())

    def test_the_source_is_never_overwritten(self):
        source = self.put("source.csv", table())
        before = Path(source).read_bytes()
        self.assertEqual(self.copy(source, name="source.csv")[0], A.REFUSED)
        self.assertEqual(Path(source).read_bytes(), before)

    def test_two_values_under_one_code_are_refused(self):
        with mock.patch.object(A, "digest", return_value=b"\0" * 32):
            with self.assertRaises(A.Refused):
                A.transform(b"", "client", "code:CLIENT", CLIENTS)

    def test_an_unexpected_error_gives_its_type_only(self):
        with mock.patch.object(A, "read_table", side_effect=ValueError(CLIENTS[0])):
            code, said = self.run_it("measure", "x.csv", "--qi", "country")
        self.assertEqual(code, A.NOT_JUDGED)
        self.assertIn("ValueError", said)
        self.assertNotIn(CLIENTS[0], said)


class TestMeasure(Case):
    # Three men of one area share one illness: 3-anonymous, and the illness is known all the same.
    TEXT = "area;age;ill\n" + "02138;30-40;flu\n" * 3 + "02139;30-40;flu\n02139;30-40;cold\n02139;30-40;none\n"

    def test_k_l_and_t_by_hand(self):
        rows = A.read_table(self.put("t.csv", self.TEXT))[1]
        m = A.measures(rows, ["area", "age"], "ill")
        self.assertEqual((m["k"], m["alone"], m["l"]), (3, 0, 1))
        self.assertAlmostEqual(m["t"], 1 / 3)           # flu: 1 in the class, 4/6 in the table

    def test_k_passes_where_l_refuses(self):
        path = self.put("t.csv", self.TEXT)
        self.assertEqual(self.run_it("measure", path, "--qi", "area,age", "--k", 3)[0], A.PASS)
        code, said = self.run_it("measure", path, "--qi", "area,age", "--k", 3, "--sensitive", "ill", "--l", 2)
        self.assertEqual(code, A.REFUSED)
        self.assertIn("not met: l", said)

    def test_no_threshold_no_file_or_no_column_is_not_a_pass(self):
        path = self.put("t.csv", self.TEXT)
        for argv in ((path, "--qi", "area"), (path, "--qi", "nothere", "--k", 2), (path, "--qi", "area", "--l", 2),
                     (self.dir / "no.csv", "--qi", "area", "--k", 2), (path, "--qi", ",", "--k", 2)):
            with self.subTest(argv=argv[1:]):
                self.assertEqual(self.run_it("measure", *argv)[0], A.NOT_JUDGED)

    def test_the_worst_pair_is_found(self):
        path = self.put("t.csv", "a;b;c\n" + "".join("%d;%d;0\n" % (i // 4, i % 4) for i in range(16)))
        said = self.run_it("measure", path, "--qi", "a,b,c", "--k", 1)[1]
        self.assertIn("worst 1 column(s): a: 0 %", said)
        self.assertIn("worst 2 column(s): a + b: 100 %", said)


class TestAttack(Case):
    def pair(self, way):
        prices = A.invented_prices()
        copied = A.hidden_five_ways(prices)[way]
        return (self.put("s.csv", "price\n" + "\n".join(map(str, prices)) + "\n"),
                self.put("c.csv", "price\n" + "\n".join(map(str, copied)) + "\n"))

    def test_a_secret_factor_is_refused_and_a_draw_accepted(self):
        code, said = self.run_it("attack", *self.pair("secret factor"), "--column", "price", "--max-gain", 0.05)
        self.assertEqual(code, A.REFUSED, said)
        code, said = self.run_it("attack", *self.pair("draw unrelated to the value"), "--column", "price",
                                 "--max-gain", 0.05)
        self.assertEqual(code, A.PASS, said)

    def test_no_threshold_or_too_few_numbers_is_not_judged(self):
        self.assertEqual(self.run_it("attack", *self.pair("secret shift"), "--column", "price")[0], A.NOT_JUDGED)
        few = self.put("few.csv", "price\n1\n2\n3\n")
        self.assertEqual(self.run_it("attack", few, few, "--column", "price", "--max-gain", 1)[0], A.NOT_JUDGED)

    def test_a_shuffled_copy_is_rebuilt_paired_and_recognised(self):
        source = self.put("source.csv", table(n=200))
        copy = self.copy(source)[2]
        argv = ("attack", source, copy, "--column", "price", "--policy", self.dir / "policy.toml",
                "--key", self.dir / "key.bin", "--max-gain", 0.10)
        code, said = self.run_it(*argv)
        self.assertEqual(code, A.PASS, said)
        copy.write_text(copy.read_text("utf-8") + "\n", "utf-8")
        code, said = self.run_it(*argv)
        self.assertEqual(code, A.REFUSED)
        self.assertIn("does not come from", said)

    def test_the_selftest_passes_and_fails_when_the_attacks_are_blind(self):
        self.assertEqual(self.run_it("selftest")[0], A.PASS)
        blind = lambda known, ys: {"order": [A.median(x for x, _ in known)] * len(ys)}
        with mock.patch.object(A, "guesses", blind):
            code, said = self.run_it("selftest")
        self.assertEqual(code, A.REFUSED)
        self.assertIn("secret factor", said)


class TestRegister(Case):
    def ask(self, sizes, to="audit", k=5, by="team"):
        text = "team;name\n" + "".join("%s;p%d\n" % (t, i) for t, n in sizes.items() for i in range(n))
        return self.run_it("register", self.put("t.csv", text), "--by", by, "--to", to, "--k", k,
                           "--register", self.dir / "register.jsonl")

    def test_a_small_group_and_a_difference_of_one_are_refused(self):
        self.assertEqual(self.ask({"north": 9, "south": 4})[0], A.REFUSED)
        self.assertFalse((self.dir / "register.jsonl").exists())
        self.assertEqual(self.ask({"north": 9, "south": 8})[0], A.PASS)
        code, said = self.ask({"north": 9, "south": 9})
        self.assertEqual(code, A.REFUSED)
        self.assertIn("differ from an earlier figure", said)
        self.assertNotIn("south", said)
        self.assertEqual(len((self.dir / "register.jsonl").read_text("utf-8").splitlines()), 1)

    def test_a_far_enough_change_or_another_reader_passes(self):
        self.assertEqual(self.ask({"north": 9, "south": 8})[0], A.PASS)
        self.assertEqual(self.ask({"north": 9, "south": 13})[0], A.PASS)
        self.assertEqual(self.ask({"north": 10, "south": 8}, to="board")[0], A.PASS)

    def test_the_same_data_twice_is_written_once(self):
        self.ask({"north": 9})
        code, said = self.ask({"north": 9})
        self.assertEqual(code, A.PASS)
        self.assertIn("already registered", said)
        self.assertEqual(len((self.dir / "register.jsonl").read_text("utf-8").splitlines()), 1)

    def test_a_group_that_appears_counts_from_zero(self):
        self.ask({"north": 9})
        self.assertEqual(self.ask({"north": 9, "south": 6})[0], A.PASS)
        self.assertEqual(self.ask({"north": 9, "south": 6}, k=7)[0], A.REFUSED)

    def test_a_broken_register_or_a_missing_folder_is_not_judged(self):
        (self.dir / "register.jsonl").write_text("not json\n", "utf-8")
        self.assertEqual(self.ask({"north": 9})[0], A.NOT_JUDGED)
        self.assertEqual(self.run_it("register", self.put("t.csv", "a\n1\n"), "--by", "a", "--to", "x", "--k", 1,
                                     "--register", self.dir / "nowhere" / "r.jsonl")[0], A.NOT_JUDGED)


if __name__ == "__main__":
    unittest.main()
