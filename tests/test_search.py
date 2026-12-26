from src.agents import MATE_THRESHOLD, NegamaxAgent, RandomAgent
from src.board import TribaBoard
from src.candidates import (
    active_points_within_limit,
    generate_radar_candidates,
    is_local_collinearity_kill,
)
from src.mirror import get_mirror_move


def test_mirror_strategy_odd_and_even_boards():
    b_even = TribaBoard(4, 4)
    assert get_mirror_move(b_even) is None

    b_asym = TribaBoard(5, 5, removed_points={(0, 0)})
    assert get_mirror_move(b_asym) is None

    b_mid_removed = TribaBoard(5, 5, removed_points={(2, 0)})
    res = get_mirror_move(b_mid_removed)
    assert res is not None and res[1] == "vertical"

    b_horiz = TribaBoard(5, 5, removed_points={(1, 0), (3, 0), (1, 4), (3, 4)})
    res_h = get_mirror_move(b_horiz)
    assert res_h is not None and res_h[1] == "horizontal"


def test_mirror_beats_random_on_odd_boards():
    for w, h in ((3, 3), (3, 4), (5, 5), (5, 6)):
        for seed in range(5):
            board = TribaBoard(w, h)
            p1 = NegamaxAgent(max_depth=2, use_mirror=True)
            p2 = RandomAgent(seed=seed)
            while True:
                agent = p1 if board.current_player == 1 else p2
                move, _ = agent.choose_move(board)
                if move is None:
                    winner = 3 - board.current_player
                    break
                board.apply_move(*move)
            assert winner == 1


def test_exact_endgame_switch_counts_active_points_only():
    b_zero = TribaBoard(3, 10)
    b_zero.apply_move(b_zero.index_of(0, 0), b_zero.index_of(2, 0), b_zero.index_of(1, 9))
    assert len(b_zero.free_indices()) == 26
    assert not b_zero.has_legal_move()

    is_end, active = active_points_within_limit(b_zero, 12)
    assert is_end and active == []

    b_nine = TribaBoard(5, 5)
    b_nine.apply_move(b_nine.index_of(1, 0), b_nine.index_of(3, 0), b_nine.index_of(2, 4))
    b_nine.apply_move(b_nine.index_of(0, 0), b_nine.index_of(1, 4), b_nine.index_of(0, 4))
    assert len(b_nine.free_indices()) == 15
    is_end2, active2 = active_points_within_limit(b_nine, 12)
    assert is_end2 and len(active2) == 9


def test_local_collinearity_kill_detection():
    b = TribaBoard(5, 5)
    free_mask = 0
    for idx in (
        b.index_of(0, 0),
        b.index_of(1, 0),
        b.index_of(2, 0),
        b.index_of(0, 1),
    ):
        free_mask |= 1 << idx
    consumed_mask = 1 << b.index_of(0, 1)
    tri = (b.index_of(0, 1), b.index_of(3, 3), b.index_of(4, 1))
    assert is_local_collinearity_kill(b, free_mask, consumed_mask, tri)


def test_radar_generates_only_legal_moves():
    for size in (6, 20):
        b = TribaBoard(size, size)
        cands = generate_radar_candidates(b, max_moves=20)
        assert cands
        for c in cands:
            ok, reason = b.validate_move(*c.move)
            assert ok, reason

        b.apply_move(*cands[0].move)
        cands2 = generate_radar_candidates(b, max_moves=20)
        assert cands2
        for c in cands2:
            ok, reason = b.validate_move(*c.move)
            assert ok, reason


def test_negamax_finds_forced_win_without_mirror():
    b = TribaBoard(3, 3)
    agent = NegamaxAgent(max_depth=3, use_mirror=False, endgame_active_threshold=12)
    move, stats = agent.choose_move(b)
    assert move is not None
    assert stats.score > MATE_THRESHOLD
    assert stats.endgame_exact
    b.apply_move(*move)
    assert not b.has_legal_move()


def test_symmetry_tt_matches_no_symmetry_exact_score():
    b = TribaBoard(3, 4)
    a_sym = NegamaxAgent(max_depth=3, use_mirror=False, use_symmetry=True, endgame_active_threshold=12)
    a_raw = NegamaxAgent(max_depth=3, use_mirror=False, use_symmetry=False, endgame_active_threshold=12)
    m_sym, s_sym = a_sym.choose_move(b)
    m_raw, s_raw = a_raw.choose_move(b)
    assert m_sym is not None and m_raw is not None
    assert s_sym.score == s_raw.score


def test_choose_move_does_not_mutate_board_and_runs_on_20x20():
    b = TribaBoard(20, 20)
    before_z = b.zobrist
    before_mask = b.blocked_mask
    agent = NegamaxAgent(max_depth=2, time_limit_s=1.5, use_mirror=False)
    move, stats = agent.choose_move(b)
    assert move is not None
    assert b.validate_move(*move)[0]
    assert b.zobrist == before_z
    assert b.blocked_mask == before_mask
    assert len(b.moves) == 0
    assert stats.nodes > 0
