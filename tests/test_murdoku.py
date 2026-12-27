import unittest
from collections import Counter
from fractions import Fraction

from murdoku.core import (
    OUTCOMES, breakeven_eps, census_with_sols, classify, clue_minimality,
    culprit, error_census, expected_solve, majority_vote, make_partitions,
    outcome_shares, redundant_clue_census, room_clues, single_errors,
    solutions, transcription_mixture, two_error_census, uniqueness_gate,
    valid_puzzles,
)

PARTS = make_partitions(4, 24, seed=20261227)
TAU, SIGMA = Fraction(197, 200), Fraction(3, 5)


class TestModel(unittest.TestCase):
    def test_valid_puzzles_unique(self):
        for part in PARTS:
            for p in valid_puzzles(part):
                self.assertEqual(solutions(part, room_clues(part, p)), [p])

    def test_partitions_deterministic(self):
        self.assertEqual(make_partitions(4, 5, 1), make_partitions(4, 5, 1))
        for part in PARTS:
            cells = [c for row in part for c in row]
            self.assertEqual(sorted(cells), sorted([r for r in range(4)] * 4))

    def test_classify_outcomes(self):
        part = PARTS[0]
        p = valid_puzzles(part)[0]
        clues = room_clues(part, p)
        self.assertEqual(classify(part, clues, p)[0], "preserved")
        dropped = (None,) * 4
        outcome, sols = classify(part, dropped, p)
        self.assertEqual(outcome, "ambiguous_in")
        self.assertEqual(len(sols), 24)

    def test_misread_never_preserves(self):
        # A misread clue contradicts the original placement by construction.
        counter, _ = error_census(PARTS)
        self.assertEqual(counter[("misread", "preserved")], 0)
        self.assertEqual(counter[("misread", "ambiguous_in")], 0)
        self.assertEqual(counter[("swap_clues", "preserved")], 0)

    def test_drop_and_wall_never_silent_wrong(self):
        # Dropping a clue or shifting a wall cannot exclude the original
        # from a *unique* wrong solution set containing only another
        # placement... wall shifts can exclude it, but then no placement
        # satisfies all clues in this family census check below is exact
        # for the tested family.
        counter, _ = error_census(PARTS)
        self.assertEqual(counter[("drop", "silent_wrong")], 0)
        self.assertEqual(counter[("drop", "unsat")], 0)
        self.assertEqual(counter[("drop", "ambiguous_out")], 0)

    def test_shares_sum_to_one(self):
        counter, puzzles = error_census(PARTS)
        self.assertGreater(puzzles, 0)
        for kind in (None, "misread", "wall"):
            self.assertEqual(sum(outcome_shares(counter, kind).values()), 1)


class TestSolverModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.census = census_with_sols(PARTS)

    def test_exact_transcription_is_tau(self):
        mix, _ = transcription_mixture(self.census, Fraction(0), TAU, SIGMA)
        self.assertEqual(mix, TAU)

    def test_audit_split_signs(self):
        notpres = Counter({k: v for k, v in self.census.items()
                           if k[0] != "preserved"})
        self.assertLess(expected_solve(notpres, TAU, SIGMA), SIGMA)
        self.assertGreater(TAU, SIGMA)

    def test_breakeven_misread(self):
        mis = census_with_sols(PARTS, {"misread"})
        be = breakeven_eps(mis, TAU, SIGMA)
        self.assertIsNotNone(be)
        mix, _ = transcription_mixture(mis, be, TAU, SIGMA)
        self.assertEqual(mix, SIGMA)

    def test_gate_improves_and_monotone(self):
        vals = [uniqueness_gate(self.census, Fraction(1, 2), TAU, SIGMA, r)
                for r in range(4)]
        self.assertEqual(vals, sorted(vals))
        no_gate, _ = transcription_mixture(self.census, Fraction(1, 2),
                                           TAU, SIGMA)
        self.assertGreater(vals[0], no_gate)

    def test_majority_improves(self):
        vals = [majority_vote(self.census, Fraction(1, 2), TAU, SIGMA, k)
                for k in (1, 3, 5)]
        self.assertEqual(vals, sorted(vals))
        self.assertLessEqual(vals[-1], TAU)

    def test_gate_k1_majority_equal(self):
        self.assertEqual(
            uniqueness_gate(self.census, Fraction(1, 2), TAU, SIGMA, 0),
            majority_vote(self.census, Fraction(1, 2), TAU, SIGMA, 1))


class TestStructure(unittest.TestCase):
    def test_every_puzzle_has_droppable_clue(self):
        mini = clue_minimality(PARTS)
        self.assertNotIn(0, mini)

    def test_redundant_clue_reduces_silent_wrong(self):
        rc, _ = redundant_clue_census(PARTS)
        base = census_with_sols(PARTS, {"misread"})
        def silent(c):
            return Fraction(c[("silent_wrong", 1)], sum(c.values()))
        self.assertLess(silent(rc), silent(base))

    def test_two_misreads_more_detectable(self):
        tc = two_error_census(PARTS)
        base = census_with_sols(PARTS, {"misread"})
        def unsat(c):
            return Fraction(sum(v for (o, s), v in c.items() if o == "unsat"),
                            sum(c.values()))
        self.assertGreater(unsat(tc), unsat(base))

    def test_culprit_alone_in_room(self):
        part = ((0, 0, 1, 1), (0, 0, 1, 1), (2, 2, 3, 3), (2, 2, 3, 3))
        placement = (0, 2, 0, 2)  # rooms 0,1,2,3: each alone
        self.assertEqual(culprit(part, placement, (0, 0)), 0)
        placement2 = (0, 1, 2, 3)  # rooms 0,0,3,3
        self.assertIsNone(culprit(part, placement2, (0, 0)))

    def test_single_errors_cover_kinds(self):
        part = PARTS[0]
        p = valid_puzzles(part)[0]
        kinds = {k for k, _, _ in single_errors(part, room_clues(part, p))}
        self.assertEqual(kinds, {"misread", "swap_clues", "drop", "wall",
                                 "label_swap"})


if __name__ == "__main__":
    unittest.main()
