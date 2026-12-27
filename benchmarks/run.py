"""Benchmark tables for murdoku-lab (exact Fraction arithmetic)."""

from collections import Counter
from fractions import Fraction

from murdoku.core import (
    OUTCOMES, all_partitions_3, breakeven_eps, census_with_sols,
    clue_minimality, culprit_census, error_census, expected_solve,
    majority_vote, make_partitions, outcome_shares, redundant_clue_census,
    transcription_mixture, two_error_census, uniqueness_gate,
)

TAU = Fraction(197, 200)   # text-interface solve rate (abstract midpoint)
SIGMA = Fraction(3, 5)     # screenshot solve rate (abstract midpoint)


def fmt(x):
    return f"{float(x):.4f}"


def main():
    parts = make_partitions(4, 160, seed=20261227)
    counter, puzzles = error_census(parts)
    census = census_with_sols(parts)

    print(f"== 1. Single-error census (4x4, 160 partitions, {puzzles} valid "
          f"puzzles) ==")
    print("error        " + "  ".join(f"{o:>13}" for o in OUTCOMES))
    for kind in ("misread", "swap_clues", "drop", "wall", "label_swap", None):
        sh = outcome_shares(counter, kind)
        print(f"{str(kind or 'ALL'):12} " +
              "  ".join(f"{fmt(sh[o]):>13}" for o in OUTCOMES))

    print("\n== 2. Interface rates and own transcription (eps = P(one error)) ==")
    print(f"screenshot sigma={fmt(SIGMA)}  text tau={fmt(TAU)}  "
          f"accurate description={fmt(TAU)}  padding (no info)={fmt(SIGMA)}")
    for eps in (Fraction(1, 10), Fraction(1, 4), Fraction(1, 2),
                Fraction(3, 4), Fraction(1)):
        mix, err = transcription_mixture(census, eps, TAU, SIGMA)
        print(f"eps={fmt(eps)}  own-transcription solve={fmt(mix)}  "
              f"(error-only boards {fmt(err)})")

    print("\n== 3. Break-even error rate by error type ==")
    for kind in ("misread", "swap_clues", "drop", "wall", "label_swap", None):
        be = breakeven_eps(census if kind is None
                           else census_with_sols(parts, {kind}), TAU, SIGMA)
        print(f"{str(kind or 'ALL'):12} breakeven eps = "
              f"{'never hurts' if be is None else fmt(be)}")

    print("\n== 4. Audit split: preserved vs not (single error occurred) ==")
    pres = sum(v for (o, s), v in census.items() if o == "preserved")
    tot = sum(census.values())
    notpres = Counter({k: v for k, v in census.items()
                       if k[0] != "preserved"})
    print(f"P(preserved | error) = {fmt(Fraction(pres, tot))}")
    print(f"solve | preserved     = {fmt(TAU)}  (vs screenshot "
          f"{float(TAU - SIGMA):+.4f} )")
    print(f"solve | not preserved = "
          f"{fmt(expected_solve(notpres, TAU, SIGMA))}  (vs screenshot "
          f"{float(expected_solve(notpres, TAU, SIGMA) - SIGMA):+.4f} )")

    print("\n== 5. Uniqueness gate + re-transcribe (eps=1/2) ==")
    for retries in range(5):
        print(f"retries={retries}  solve="
              f"{fmt(uniqueness_gate(census, Fraction(1,2), TAU, SIGMA, retries))}")
    print("no gate       solve="
          f"{fmt(transcription_mixture(census, Fraction(1,2), TAU, SIGMA)[0])}")

    print("\n== 6. Majority vote over k transcriptions (eps=1/2) ==")
    for k in (1, 3, 5, 7, 9):
        print(f"k={k}  solve={fmt(majority_vote(census, Fraction(1,2), TAU, SIGMA, k))}")

    print("\n== 7. Clue redundancy already in the puzzle ==")
    mini = clue_minimality(parts)
    total_p = sum(mini.values())
    for d in sorted(mini):
        print(f"droppable clues={d}: {fmt(Fraction(mini[d], total_p))} of puzzles")

    print("\n== 8. One redundant clue (person-0 column parity) vs misreads ==")
    rc, _ = redundant_clue_census(parts)
    base = census_with_sols(parts, {"misread"})
    for name, c in (("room clues only", base), ("+ parity clue", rc)):
        t = sum(c.values())
        shares = {o: Fraction(sum(v for (oo, s), v in c.items() if oo == o), t)
                  for o in OUTCOMES}
        print(f"{name:16} " + "  ".join(f"{o}={fmt(shares[o])}"
                                        for o in OUTCOMES) +
              f"  err-solve={fmt(expected_solve(c, TAU, SIGMA))}")

    print("\n== 9. Culprit identification under misreads ==")
    cc = culprit_census(parts)
    t = sum(cc.values())
    for key in sorted(cc, key=str):
        print(f"{str(key):28} {fmt(Fraction(cc[key], t))}")

    print("\n== 10. Two compounding misreads vs one ==")
    tc = two_error_census(parts)
    for name, c in (("one misread", base), ("two misreads", tc)):
        t = sum(c.values())
        shares = {o: Fraction(sum(v for (oo, s), v in c.items() if oo == o), t)
                  for o in OUTCOMES}
        print(f"{name:14} " + "  ".join(f"{o}={fmt(shares[o])}"
                                        for o in OUTCOMES) +
              f"  err-solve={fmt(expected_solve(c, TAU, SIGMA))}")

    print("\n== 11. Board size scaling ==")
    c3, p3 = error_census(list(all_partitions_3()))
    sh3 = outcome_shares(c3)
    print(f"n=3 full census ({p3} puzzles): " +
          "  ".join(f"{o}={fmt(sh3[o])}" for o in OUTCOMES))
    sh4 = outcome_shares(counter)
    print(f"n=4 family ({puzzles} puzzles): " +
          "  ".join(f"{o}={fmt(sh4[o])}" for o in OUTCOMES))
    parts5 = make_partitions(5, 60, seed=20261227)
    c5, p5 = error_census(parts5)
    sh5 = outcome_shares(c5)
    print(f"n=5 family ({p5} puzzles): " +
          "  ".join(f"{o}={fmt(sh5[o])}" for o in OUTCOMES))


if __name__ == "__main__":
    main()
