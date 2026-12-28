from src.board import TribaBoard
from src.experiments import (
    SeededRandomAgent,
    derive_seed,
    generate_starting_positions,
    wilson_ci_95,
)


def test_derive_seed_is_deterministic():
    s1 = derive_seed("exp1", 2026, "6x6", "P1", 0)
    s2 = derive_seed("exp1", 2026, "6x6", "P1", 0)
    s3 = derive_seed("exp1", 2026, "6x6", "P2", 0)
    assert s1 == s2
    assert s1 != s3


def test_seeded_random_agent_reproducible():
    b1 = TribaBoard(6, 6)
    b2 = TribaBoard(6, 6)
    a1 = SeededRandomAgent(12345)
    a2 = SeededRandomAgent(12345)
    m1 = a1.choose_move(b1)
    m2 = a2.choose_move(b2)
    assert m1 is not None
    assert m1 == m2
    assert b1.validate_move(*m1)[0]


def test_seeded_random_agent_large_board():
    b = TribaBoard(20, 20)
    a = SeededRandomAgent(42)
    move = a.choose_move(b)
    assert move is not None
    assert b.validate_move(*move)[0]


def test_generate_starting_positions_reproducible():
    p1 = generate_starting_positions(6, 6, 4, 2, 2026)
    p2 = generate_starting_positions(6, 6, 4, 2, 2026)
    assert len(p1) == 4
    for a, b in zip(p1, p2):
        assert a["opening_moves"] == b["opening_moves"]
        assert a["state"].canonical_zobrist == b["state"].canonical_zobrist
        assert a["state"].current_player == 1


def test_wilson_ci_bounds():
    low, high = wilson_ci_95(500, 1000)
    assert 46.0 < low < 50.0 < high < 54.0
    low0, high0 = wilson_ci_95(0, 100)
    assert 0.0 <= low0 < 1e-6 and high0 > 0.0
    low1, high1 = wilson_ci_95(100, 100)
    assert low1 < 100.0 and 100.0 - 1e-6 < high1 <= 100.0
