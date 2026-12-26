from src.board import TribaBoard
from src.geometry import points_on_segment, segments_intersect


def test_points_on_segment_and_collinear():
    pts = points_on_segment((0, 0), (4, 2))
    assert pts == [(0, 0), (2, 1), (4, 2)]

    b = TribaBoard(4, 4)
    ok, _ = b.validate_move(b.index_of(0, 0), b.index_of(1, 0), b.index_of(2, 0))
    assert not ok


def test_segments_intersect_cases():
    assert segments_intersect((0, 0), (2, 2), (0, 2), (2, 0))
    assert segments_intersect((0, 0), (2, 0), (2, 0), (2, 2))
    assert segments_intersect((0, 0), (4, 0), (2, 0), (2, 3))
    assert segments_intersect((0, 0), (4, 0), (2, 0), (6, 0))
    assert not segments_intersect((0, 0), (2, 0), (0, 1), (2, 1))


def test_blocks_intermediate_edge_points():
    b = TribaBoard(4, 4)
    b.apply_move(b.index_of(0, 0), b.index_of(2, 0), b.index_of(0, 2))
    assert b.is_blocked(b.index_of(1, 0))
    assert b.is_blocked(b.index_of(0, 1))
    assert b.is_blocked(b.index_of(1, 1))
    ok, _ = b.validate_move(b.index_of(1, 0), b.index_of(3, 1), b.index_of(3, 3))
    assert not ok


def test_nested_triangle_allowed():
    b = TribaBoard(10, 10)
    b.apply_move(b.index_of(0, 0), b.index_of(8, 0), b.index_of(4, 8))
    ok, reason = b.validate_move(b.index_of(3, 2), b.index_of(5, 2), b.index_of(4, 4))
    assert ok, reason
    b.apply_move(b.index_of(3, 2), b.index_of(5, 2), b.index_of(4, 4))
    assert len(b.moves) == 2


def test_removed_point_allowed_on_edge_but_not_vertex():
    b = TribaBoard(4, 4, removed_points={(1, 0)})
    ok_vertex, _ = b.validate_move(b.index_of(1, 0), b.index_of(2, 1), b.index_of(0, 2))
    assert not ok_vertex

    ok_edge, reason = b.validate_move(b.index_of(0, 0), b.index_of(2, 0), b.index_of(0, 2))
    assert ok_edge, reason
    b.apply_move(b.index_of(0, 0), b.index_of(2, 0), b.index_of(0, 2))
    assert b.is_removed(b.index_of(1, 0))
    assert not b.is_blocked(b.index_of(1, 0))


def test_undo_and_zobrist_order_invariance():
    b1 = TribaBoard(6, 6)
    t1 = (b1.index_of(0, 0), b1.index_of(1, 0), b1.index_of(0, 1))
    t2 = (b1.index_of(4, 4), b1.index_of(5, 4), b1.index_of(5, 5))

    b1.apply_move(*t1)
    b1.apply_move(*t2)

    b2 = TribaBoard(6, 6)
    b2.apply_move(*t2)
    b2.apply_move(*t1)

    assert b1.zobrist == b2.zobrist
    assert b1.canonical_zobrist == b2.canonical_zobrist

    before_mask = b1.blocked_mask
    b1.undo_move()
    b1.undo_move()
    assert b1.blocked_mask == 0
    assert b1.zobrist == 0
    assert b1.canonical_zobrist == 0
    assert b1.current_player == 1
    assert before_mask != 0


def test_symmetry_reduction_zobrist_and_move_mapping():
    b1 = TribaBoard(6, 6)
    b2 = TribaBoard(6, 6)
    b3 = TribaBoard(6, 6)
    assert b1.num_symmetries == 8

    b1.apply_move(b1.index_of(0, 0), b1.index_of(1, 0), b1.index_of(0, 1))
    b2.apply_move(b2.index_of(5, 5), b2.index_of(4, 5), b2.index_of(5, 4))
    b3.apply_move(b3.index_of(5, 0), b3.index_of(5, 1), b3.index_of(4, 0))

    k1, s1 = b1.canonical_key_and_sym()
    k2, s2 = b2.canonical_key_and_sym()
    k3, _ = b3.canonical_key_and_sym()
    assert b1.zobrist != b2.zobrist
    assert k1 == k2 == k3

    m1 = (b1.index_of(1, 1), b1.index_of(2, 1), b1.index_of(1, 2))
    canon_m = b1.move_to_canonical(m1, s1)
    mapped_on_b2 = b2.move_from_canonical(canon_m, s2)
    assert b2.validate_move(*mapped_on_b2)[0]

    b_rect = TribaBoard(4, 6)
    assert b_rect.num_symmetries == 4


def test_symmetry_respects_removed_points():
    b_a = TribaBoard(6, 6, removed_points={(1, 0)})
    b_b = TribaBoard(6, 6, removed_points={(1, 0)})
    assert b_a.num_symmetries == 1

    b_a.apply_move(b_a.index_of(0, 0), b_a.index_of(2, 0), b_a.index_of(0, 2))
    b_b.apply_move(b_b.index_of(5, 5), b_b.index_of(3, 5), b_b.index_of(5, 3))
    assert b_a.canonical_zobrist != b_b.canonical_zobrist

    b_toggle = TribaBoard(6, 6)
    assert b_toggle.num_symmetries == 8
    b_toggle.toggle_removed(1, 0)
    assert b_toggle.num_symmetries == 1

    b_sym1 = TribaBoard(6, 6, removed_points={(0, 0), (5, 0)})
    b_sym2 = TribaBoard(6, 6, removed_points={(0, 0), (5, 0)})
    assert b_sym1.num_symmetries == 2
    b_sym1.apply_move(b_sym1.index_of(0, 1), b_sym1.index_of(1, 1), b_sym1.index_of(0, 2))
    b_sym2.apply_move(b_sym2.index_of(5, 1), b_sym2.index_of(4, 1), b_sym2.index_of(5, 2))
    assert b_sym1.canonical_zobrist == b_sym2.canonical_zobrist


def test_odd_board_winning_partition():
    for w, h in ((3, 3), (3, 4)):
        b = TribaBoard(w, h)
        k = w // 2
        b.apply_move(b.index_of(k - 1, 0), b.index_of(k + 1, 0), b.index_of(k, h - 1))
        assert not b.has_legal_move()




def test_nested_triangle_small_then_large_allowed():
    b = TribaBoard(10, 10)
    b.apply_move(b.index_of(3, 2), b.index_of(5, 2), b.index_of(4, 4))
    ok, reason = b.validate_move(b.index_of(0, 0), b.index_of(8, 0), b.index_of(4, 8))
    assert ok, reason
    b.apply_move(b.index_of(0, 0), b.index_of(8, 0), b.index_of(4, 8))
    assert len(b.moves) == 2


def test_non_integer_edge_intersection_rejected():
    b = TribaBoard(6, 6)
    b.apply_move(b.index_of(0, 0), b.index_of(3, 1), b.index_of(0, 2))
    ok, _ = b.validate_move(b.index_of(1, 0), b.index_of(1, 2), b.index_of(2, 2))
    assert not ok
