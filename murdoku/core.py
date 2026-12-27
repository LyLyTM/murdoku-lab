"""Exact (Fraction) simulation of transcription fidelity in floor-plan logic
puzzles, inspired by MurdokuBench (arXiv:2612.41301, abstract only).

Model
-----
An n x n board is partitioned into n rooms.  n people are placed one per row
and one per column (a permutation).  The clue set states the room of every
person.  A puzzle is *valid* when its clues admit exactly one placement.

A multimodal agent sees a screenshot.  It may instead transcribe the board to
text and solve the transcription.  Transcription errors are enumerated
exactly:

- ``misread``    one person's room clue is read as another room;
- ``swap_clues`` two people's room clues are exchanged;
- ``drop``       one clue is omitted;
- ``wall``       one cell is assigned to a neighbouring room in the
                 transcribed floor plan (clues unchanged);
- ``label_swap`` two room labels are exchanged throughout the clues
                 (the plan keeps the original labels).

Every (puzzle, single error) pair is classified by what a solver checking
the transcribed board would find:

- ``preserved``     unique solution, still the original placement;
- ``silent_wrong``  unique solution, a different placement (undetectable
                    by a uniqueness check);
- ``ambiguous_in``  several solutions, original among them;
- ``ambiguous_out`` several solutions, original excluded;
- ``unsat``         no solution (detectable; fall back to the screenshot).

Solver behaviour is parametric: a text solver solves a correctly
transcribed unique board with probability ``tau``; on an ambiguous board it
picks uniformly among the solutions and then succeeds with probability
``tau``; on an unsat board it falls back to the screenshot success rate
``sigma``.  All expectations are exact ``Fraction`` values.
"""

from collections import Counter
from fractions import Fraction
from itertools import permutations
import random

OUTCOMES = ("preserved", "silent_wrong", "ambiguous_in", "ambiguous_out",
            "unsat")


_PLACEMENTS = {}


def placements(n):
    if n not in _PLACEMENTS:
        _PLACEMENTS[n] = list(permutations(range(n)))
    return _PLACEMENTS[n]


def room_clues(partition, placement):
    return tuple(partition[r][placement[r]] for r in range(len(placement)))


def solutions(partition, clues):
    """All placements consistent with room clues (None = dropped clue)."""
    n = len(partition)
    out = []
    for p in placements(n):
        if all(clues[r] is None or partition[r][p[r]] == clues[r]
               for r in range(n)):
            out.append(p)
    return out


def make_partitions(n, count, seed):
    """Deterministic family of partitions into n rooms of n cells each."""
    rng = random.Random(seed)
    parts, seen = [], set()
    while len(parts) < count:
        cells = [room for room in range(n) for _ in range(n)]
        rng.shuffle(cells)
        part = tuple(tuple(cells[r * n:(r + 1) * n]) for r in range(n))
        if part in seen:
            continue
        seen.add(part)
        parts.append(part)
    return parts


def all_partitions_3():
    """Every 3x3 partition into 3 rooms of 3 cells (full census)."""
    cells = [0, 0, 0, 1, 1, 1, 2, 2, 2]
    seen = set()
    for perm in set(permutations(cells)):
        part = tuple(tuple(perm[r * 3:(r + 1) * 3]) for r in range(3))
        if part not in seen:
            seen.add(part)
            yield part


def valid_puzzles(partition):
    """Placements whose room clues determine them uniquely."""
    n = len(partition)
    by_clue = {}
    for p in placements(n):
        by_clue.setdefault(room_clues(partition, p), []).append(p)
    return [v[0] for v in by_clue.values() if len(v) == 1]


def classify(partition, clues, original):
    sols = solutions(partition, clues)
    if not sols:
        return "unsat", sols
    if len(sols) == 1:
        return ("preserved" if sols[0] == original else "silent_wrong"), sols
    return ("ambiguous_in" if original in sols else "ambiguous_out"), sols


def single_errors(partition, clues):
    """Yield (error_type, new_partition, new_clues) for every single error."""
    n = len(partition)
    for r in range(n):
        for room in range(n):
            if room != clues[r]:
                c = list(clues)
                c[r] = room
                yield "misread", partition, tuple(c)
    for a in range(n):
        for b in range(a + 1, n):
            if clues[a] != clues[b]:
                c = list(clues)
                c[a], c[b] = c[b], c[a]
                yield "swap_clues", partition, tuple(c)
    for r in range(n):
        c = list(clues)
        c[r] = None
        yield "drop", partition, tuple(c)
    for r in range(n):
        for col in range(n):
            here = partition[r][col]
            neigh = set()
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                rr, cc = r + dr, col + dc
                if 0 <= rr < n and 0 <= cc < n:
                    neigh.add(partition[rr][cc])
            for room in sorted(neigh - {here}):
                rows = [list(row) for row in partition]
                rows[r][col] = room
                yield "wall", tuple(tuple(row) for row in rows), clues
    for a in range(n):
        for b in range(a + 1, n):
            swap = {a: b, b: a}
            yield ("label_swap", partition,
                   tuple(swap.get(c, c) for c in clues))


def error_census(partitions):
    """Counter[(error_type, outcome)] over all valid puzzles x errors,
    plus the number of valid puzzles."""
    counter = Counter()
    puzzles = 0
    for part in partitions:
        for original in valid_puzzles(part):
            puzzles += 1
            clues = room_clues(part, original)
            for kind, new_part, new_clues in single_errors(part, clues):
                outcome, _ = classify(new_part, new_clues, original)
                counter[(kind, outcome)] += 1
    return counter, puzzles


def outcome_shares(counter, kind=None):
    total = sum(v for (k, _), v in counter.items() if kind is None or k == kind)
    return {o: Fraction(sum(v for (k, oo), v in counter.items()
                             if oo == o and (kind is None or k == kind)),
                         total)
            for o in OUTCOMES}


def solve_probability(outcome, n_solutions, tau, sigma):
    """Expected success of solving the transcribed board."""
    if outcome == "preserved":
        return tau
    if outcome == "silent_wrong":
        return Fraction(0)
    if outcome == "ambiguous_in":
        return tau / n_solutions
    if outcome == "ambiguous_out":
        return Fraction(0)
    return sigma  # unsat: fall back to the screenshot


def expected_solve(counter_with_sols, tau, sigma):
    """counter_with_sols: Counter[(outcome, n_solutions)] -> exact mean."""
    total = sum(counter_with_sols.values())
    return sum(Fraction(count) * solve_probability(o, s, tau, sigma)
               for (o, s), count in counter_with_sols.items()) / total


def census_with_sols(partitions, kinds=None):
    counter = Counter()
    for part in partitions:
        for original in valid_puzzles(part):
            clues = room_clues(part, original)
            for kind, new_part, new_clues in single_errors(part, clues):
                if kinds is not None and kind not in kinds:
                    continue
                outcome, sols = classify(new_part, new_clues, original)
                counter[(outcome, len(sols))] += 1
    return counter


def transcription_mixture(counter, eps, tau, sigma):
    """With probability 1-eps the transcription is exact; with probability
    eps exactly one uniformly chosen single error occurs."""
    err = expected_solve(counter, tau, sigma)
    return (1 - eps) * tau + eps * err, err


def breakeven_eps(counter, tau, sigma):
    """Error probability at which own transcription stops beating the
    screenshot baseline sigma.  Returns None if it never hurts."""
    _, err = transcription_mixture(counter, Fraction(1), tau, sigma)
    if err >= sigma:
        return None
    return (tau - sigma) / (tau - err)


def uniqueness_gate(counter, eps, tau, sigma, retries):
    """Accept a transcription only if it has a unique solution; otherwise
    re-transcribe, up to ``retries`` extra attempts, then fall back to the
    screenshot.  Exact expectation over the single-error mixture.

    Per attempt: exact w.p. 1-eps (unique, correct); one error w.p. eps.
    """
    total = sum(counter.values())
    # Per-attempt probabilities / conditional success.
    p_unique_correct = (1 - eps) + eps * Fraction(
        counter[("preserved", 1)], total)
    p_unique_wrong = eps * Fraction(counter[("silent_wrong", 1)], total)
    p_reject = 1 - p_unique_correct - p_unique_wrong
    # Success if accepted on an attempt, else continue; after last attempt
    # a rejection falls back to sigma.  Geometric series, exact.
    accept_success = p_unique_correct * tau  # wrong-unique contributes 0
    attempts = retries + 1
    result = Fraction(0)
    reach = Fraction(1)
    for i in range(attempts):
        result += reach * accept_success
        if i == attempts - 1:
            result += reach * p_reject * sigma
        reach *= p_reject
    return result


def majority_vote(counter, eps, tau, sigma, k):
    """k independent transcriptions; solve each unique one and take a
    majority of placements (ties / no unique -> screenshot fallback).

    Exact via per-attempt outcome probabilities: correct-unique, wrong-
    unique (all wrong placements treated as one bloc -- an upper bound on
    harm, since distinct wrong answers split), reject.
    """
    total = sum(counter.values())
    p_c = (1 - eps) + eps * Fraction(counter[("preserved", 1)], total)
    p_w = eps * Fraction(counter[("silent_wrong", 1)], total)
    p_r = 1 - p_c - p_w
    from math import comb
    result = Fraction(0)
    for c in range(k + 1):
        for w in range(k + 1 - c):
            r = k - c - w
            prob = (Fraction(comb(k, c) * comb(k - c, w))
                    * p_c ** c * p_w ** w * p_r ** r)
            if c > w:
                result += prob * tau
            elif c == 0 and w == 0:
                result += prob * sigma
            # w >= c > 0 or w > 0 == c: wrong majority / tie -> fail
    return result


def redundant_clue_census(partitions):
    """Add one extra clue: column parity of person 0.  Census of single
    room-clue misreads against the augmented clue set."""
    counter = Counter()
    puzzles = 0
    for part in partitions:
        n = len(part)
        for original in valid_puzzles(part):
            puzzles += 1
            clues = room_clues(part, original)
            parity = original[0] % 2
            for r in range(n):
                for room in range(n):
                    if room == clues[r]:
                        continue
                    c = list(clues)
                    c[r] = room
                    sols = [p for p in solutions(part, tuple(c))
                            if p[0] % 2 == parity]
                    if not sols:
                        outcome = "unsat"
                    elif len(sols) == 1:
                        outcome = ("preserved" if sols[0] == original
                                   else "silent_wrong")
                    else:
                        outcome = ("ambiguous_in" if original in sols
                                   else "ambiguous_out")
                    counter[(outcome, len(sols))] += 1
    return counter, puzzles


def culprit(partition, placement, victim_cell):
    """Person alone in the victim's room, or None if not exactly one."""
    vr, vc = victim_cell
    room = partition[vr][vc]
    inside = [r for r in range(len(placement))
              if partition[r][placement[r]] == room]
    return inside[0] if len(inside) == 1 else None


def culprit_census(partitions):
    """Over valid puzzles and victim cells where a culprit exists, and
    single misread errors: how often the transcribed board's unique
    solution keeps the placement but changes the culprit, etc."""
    counter = Counter()
    for part in partitions:
        n = len(part)
        for original in valid_puzzles(part):
            clues = room_clues(part, original)
            for vr in range(n):
                for vc in range(n):
                    true_culprit = culprit(part, original, (vr, vc))
                    if true_culprit is None:
                        continue
                    for r in range(n):
                        for room in range(n):
                            if room == clues[r]:
                                continue
                            c = list(clues)
                            c[r] = room
                            outcome, sols = classify(part, tuple(c), original)
                            if outcome == "silent_wrong":
                                got = culprit(part, sols[0], (vr, vc))
                                counter[("silent_wrong",
                                         got == true_culprit)] += 1
                            else:
                                counter[(outcome, None)] += 1
    return counter


def clue_minimality(partitions):
    """For valid puzzles, how many single clues can be dropped while the
    solution stays unique (redundancy already present in the clue set)."""
    counter = Counter()
    for part in partitions:
        n = len(part)
        for original in valid_puzzles(part):
            clues = room_clues(part, original)
            droppable = 0
            for r in range(n):
                c = list(clues)
                c[r] = None
                if solutions(part, tuple(c)) == [original]:
                    droppable += 1
            counter[droppable] += 1
    return counter


def two_error_census(partitions):
    """Pairs of independent misread errors (ordered, distinct persons):
    outcome census, to measure compounding vs single errors."""
    counter = Counter()
    for part in partitions:
        n = len(part)
        for original in valid_puzzles(part):
            clues = room_clues(part, original)
            singles = []
            for r in range(n):
                for room in range(n):
                    if room != clues[r]:
                        singles.append((r, room))
            for r1, room1 in singles:
                for r2, room2 in singles:
                    if r2 <= r1:
                        continue
                    c = list(clues)
                    c[r1], c[r2] = room1, room2
                    outcome, sols = classify(part, tuple(c), original)
                    counter[(outcome, len(sols))] += 1
    return counter
