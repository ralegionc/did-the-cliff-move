import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gen import check_model, generate, n_clauses, to_dimacs  # noqa: E402
from solvers import BY_NAME, SOLVERS, parse  # noqa: E402

BIN_OK = all(Path(s.exe).exists() for s in SOLVERS)


def test_generator_is_deterministic_and_seed_sensitive():
    assert generate(50, 4.26, 1) == generate(50, 4.26, 1)
    assert generate(50, 4.26, 1) != generate(50, 4.26, 2)


def test_clause_shape():
    cl = generate(100, 4.26, 3)
    assert len(cl) == n_clauses(100, 4.26) == 426
    for c in cl:
        assert len(c) == 3 and len({abs(x) for x in c}) == 3
        assert all(1 <= abs(x) <= 100 for x in c)


def test_signs_and_variables_are_uniform():
    cl = [lit for seed in range(20) for c in generate(200, 5.0, seed) for lit in c]
    pos = sum(x > 0 for x in cl) / len(cl)
    assert abs(pos - 0.5) < 0.01
    counts = [0] * 201
    for x in cl:
        counts[abs(x)] += 1
    mean = len(cl) / 200
    assert max(counts[1:]) < 1.4 * mean and min(counts[1:]) > 0.6 * mean


def test_dimacs_header():
    cl = generate(20, 4.0, 1)
    text = to_dimacs(20, cl)
    assert "p cnf 20 80\n" in text and text.count(" 0\n") == 80


def test_check_model_catches_a_wrong_model():
    cl = [(1, 2, 3), (-1, 2, -3), (1, -2, 3)]
    assert check_model(cl, {1: True, 2: True, 3: False})
    assert not check_model(cl, {1: False, 2: False, 3: False})
    assert not check_model(cl, {1: True})  # clause 2 has no true literal among assigned vars


def test_parsers_on_canned_outputs():
    z01 = "Verify Solution successful. Instance satisfiable\n1 -2 3\nMax Decision Level\t3\nRESULT:\tx.cnf SAT RunTime: 0\n"
    assert parse(BY_NAME["zchaff-2001.2.17"], 0, z01, None) == ("SAT", {1: True, 2: False, 3: True})
    assert parse(BY_NAME["zchaff-2001.2.17"], 0, "RESULT:\tx.cnf UNSAT RunTime: 0\n", None)[0] == "UNSAT"
    z07 = "Instance Satisfiable\n1 -2 3 Random Seed Used\t0\nRESULT:\tSAT\n"
    assert parse(BY_NAME["zchaff-2007.3.12"], 0, z07, None) == ("SAT", {1: True, 2: False, 3: True})
    assert parse(BY_NAME["zchaff-2007.3.12"], 0, "RESULT:\tUNSAT\n", None)[0] == "UNSAT"
    # a file name containing SAT must not fool the zChaff parser
    assert parse(BY_NAME["zchaff-2001.2.17"], 0, "RESULT:\tSAT_UNSAT.cnf UNSAT RunTime: 0\n", None)[0] == "UNSAT"
    assert parse(BY_NAME["minisat-2.2.0"], 10, "", "SAT\n1 -2 0\n") == ("SAT", {1: True, 2: False})
    assert parse(BY_NAME["glucose-3.0"], 10, "", "1 -2 0\n") == ("SAT", {1: True, 2: False})
    assert parse(BY_NAME["glucose-3.0"], 20, "", "UNSAT\n")[0] == "UNSAT"
    assert parse(BY_NAME["kissat-4.0.1"], 10, "s SATISFIABLE\nv 1 -2\nv 0\n", None) == ("SAT", {1: True, 2: False})
    assert parse(BY_NAME["cadical-2.1.0"], 20, "s UNSATISFIABLE\n", None)[0] == "UNSAT"
    assert parse(BY_NAME["kissat-4.0.1"], 0, "c crashed\n", None)[0] == "UNKNOWN"


@pytest.mark.skipif(not BIN_OK, reason="solvers not built")
def test_all_solvers_agree_and_models_verify():
    from runner import random_job
    for seed in (1, 2):
        for ratio in (3.6, 5.6):
            answers = set()
            for s in SOLVERS:
                r = random_job({"solver": s.name, "n": 70, "ratio": ratio, "seed": seed}, timeout=60)
                assert r["status"] in ("SAT", "UNSAT"), (s.name, r)
                if r["status"] == "SAT":
                    assert r["model_ok"], s.name
                answers.add(r["status"])
            assert len(answers) == 1


@pytest.mark.skipif(not BIN_OK, reason="solvers not built")
def test_long_clause_lines_are_read_whole(tmp_path):
    """zChaff 2001 shipped with a 4096-byte line buffer and stopped reading at the first longer line,
    answering SAT on UNSAT formulas. One 2000-literal clause plus units negating every literal is UNSAT."""
    from runner import run_one
    n = 2000
    lines = [f"p cnf {n} {n + 1}", " ".join(str(v) for v in range(1, n + 1)) + " 0"]
    lines += [f"-{v} 0" for v in range(1, n + 1)]
    assert len(lines[1]) > 4096
    f = tmp_path / "long.cnf"
    f.write_bytes(("\n".join(lines) + "\n").encode())
    for s in SOLVERS:
        assert run_one(s.name, str(f), 60)["status"] == "UNSAT", s.name
