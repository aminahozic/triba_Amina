from __future__ import annotations

from src.board import TribaBoard
from src.candidates import CandidateInfo
from src.geometry import Point, triangle_bbox, triangles_touch_or_intersect


def count_greedy_disjoint_moves(board: TribaBoard, candidates: list[CandidateInfo]) -> int:
    """Pohlepno broji međusobno kompatibilne trouglove, ne optimalno pakovanje."""
    chosen: list[tuple[tuple[Point, Point, Point], tuple[int, int, int, int]]] = []
    coords = board.coords
    for candidate in candidates:
        a, b, c = candidate.move
        points = (coords[a], coords[b], coords[c])
        bbox = triangle_bbox(*points)
        if all(
            not triangles_touch_or_intersect(points, previous, bbox, previous_bbox)
            for previous, previous_bbox in chosen
        ):
            chosen.append((points, bbox))
    return len(chosen)


def evaluate_position(board: TribaBoard, candidates: list[CandidateInfo]) -> int:
    """Heuristička procjena iz ugla igrača na potezu."""
    if not candidates:
        return -450

    disjoint_count = count_greedy_disjoint_moves(board, candidates)
    parity_bonus = 25 if disjoint_count % 2 == 1 else -25
    kill_bonus = min(sum(1 for c in candidates if c.local_kill), 4) * 12
    swallow_bonus = min(max(c.swallowed for c in candidates), 4) * 8
    mobility_bonus = min(len(candidates), 24)

    return parity_bonus + kill_bonus + swallow_bonus + mobility_bonus
