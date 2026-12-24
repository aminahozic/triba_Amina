from __future__ import annotations

from src.board import TribaBoard
from src.candidates import CandidateInfo
from src.geometry import triangle_bbox, triangles_touch_or_intersect


def count_greedy_disjoint_moves(board: TribaBoard, candidates: list[CandidateInfo]) -> int:
    chosen: list[tuple[tuple, tuple[int, int, int, int]]] = []
    coords = board.coords
    for c in candidates:
        a, b, d = c.move
        pts = (coords[a], coords[b], coords[d])
        bb = triangle_bbox(*pts)
        if all(not triangles_touch_or_intersect(pts, prev_pts, bb, prev_bb) for prev_pts, prev_bb in chosen):
            chosen.append((pts, bb))
    return len(chosen)


def evaluate_position(board: TribaBoard, candidates: list[CandidateInfo]) -> int:
    if not candidates:
        return -450

    disjoint_count = count_greedy_disjoint_moves(board, candidates)
    parity_bonus = 25 if (disjoint_count % 2 == 1) else -25
    kill_bonus = min(sum(1 for c in candidates if c.local_kill), 4) * 12
    swallow_bonus = min(max(c.swallowed for c in candidates), 4) * 8
    mobility_bonus = min(len(candidates), 24)

    return parity_bonus + kill_bonus + swallow_bonus + mobility_bonus
