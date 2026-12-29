from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Callable

from src.board import TribaBoard
from src.geometry import (
    Point,
    Triangle,
    all_collinear,
    are_collinear,
    orient,
    points_on_segment,
    sort_by_polar_angle,
    triangle_area2,
)


@dataclass(frozen=True)
class CandidateInfo:
    move: Triangle
    swallowed: int
    local_kill: bool
    instant_win: bool
    priority: int


def active_points_within_limit(
    board: TribaBoard, limit: int,
    check_time: Callable[[], None] | None = None,
) -> tuple[bool, list[int]]:
    free = board.free_indices()
    if len(free) < 3:
        return True, []

    coords = board.coords
    edge_cache: dict[int, bool] = {}

    def edge_ok(a: int, b: int) -> bool:
        key = (a << 10) | b if a < b else (b << 10) | a
        res = edge_cache.get(key)
        if res is None:
            res = board.is_edge_legal(a, b)
            edge_cache[key] = res
        return res

    known_active = 0
    dead_mask = 0
    active_count = 0

    for u in free:
        if check_time is not None:
            check_time()
        if (known_active >> u) & 1:
            continue
        pu = coords[u]
        vis: list[int] = []
        non_collinear_found = False
        found: tuple[int, int, int] | None = None
        for vi, v in enumerate(free):
            if check_time is not None and vi % 32 == 0:
                check_time()
            if v == u or ((dead_mask >> v) & 1) or not edge_ok(u, v):
                continue
            pv = coords[v]
            if vis and not non_collinear_found:
                if not are_collinear(pu, coords[vis[0]], pv):
                    non_collinear_found = True
            if non_collinear_found:
                for w in vis:
                    if are_collinear(pu, pv, coords[w]):
                        continue
                    if edge_ok(v, w):
                        found = (u, v, w)
                        break
            if found is not None:
                break
            vis.append(v)

        if found is not None:
            for idx in found:
                bit = 1 << idx
                if not (known_active & bit):
                    known_active |= bit
                    active_count += 1
            if active_count > limit:
                return False, []
        else:
            dead_mask |= 1 << u

    return True, [i for i in free if (known_active >> i) & 1]


def generate_all_legal_moves(
    board: TribaBoard,
    active_indices: list[int] | None = None,
    limit: int | None = None,
    check_time: Callable[[], None] | None = None,
) -> list[Triangle]:
    pts = active_indices if active_indices is not None else board.free_indices()
    n = len(pts)
    if n < 3:
        return []

    adj_mask = [0] * n
    for i in range(n - 1):
        if check_time is not None:
            check_time()
        u = pts[i]
        mask_i = 0
        for j in range(i + 1, n):
            if board.is_edge_legal(u, pts[j]):
                mask_i |= 1 << j
        adj_mask[i] = mask_i

    coords = board.coords
    moves: list[Triangle] = []
    for i in range(n - 2):
        if check_time is not None:
            check_time()
        mi = adj_mask[i]
        if not mi:
            continue
        u = pts[i]
        pu = coords[u]
        mj_iter = mi
        while mj_iter:
            lsb_j = mj_iter & -mj_iter
            j = lsb_j.bit_length() - 1
            mj_iter ^= lsb_j
            common = mi & adj_mask[j]
            if not common:
                continue
            v = pts[j]
            pv = coords[v]
            while common:
                lsb_k = common & -common
                k = lsb_k.bit_length() - 1
                common ^= lsb_k
                w = pts[k]
                if not are_collinear(pu, pv, coords[w]):
                    a, b, c = sorted((u, v, w))
                    moves.append((a, b, c))
                    if limit is not None and len(moves) >= limit:
                        return moves
    return moves


def _triangle_consumed_mask(board: TribaBoard, move: Triangle, free_mask: int) -> int:
    a, b, c = move
    pa, pb, pc = board.coords[a], board.coords[b], board.coords[c]
    tri_mask = 0
    w = board.width
    for p, q in ((pa, pb), (pb, pc), (pc, pa)):
        for x, y in points_on_segment(p, q):
            tri_mask |= 1 << (y * w + x)
    return tri_mask & free_mask


def _is_remaining_collinear(
    coords: list[Point],
    free_indices: list[int],
    consumed_mask: int,
) -> bool:
    p0: Point | None = None
    p1: Point | None = None
    for idx in free_indices:
        if (consumed_mask >> idx) & 1:
            continue
        p = coords[idx]
        if p0 is None:
            p0 = p
        elif p1 is None:
            p1 = p
        elif orient(p0, p1, p) != 0:
            return False
    return True


def is_local_collinearity_kill(
    board: TribaBoard,
    free_mask: int,
    consumed_mask: int,
    vertices: Triangle,
    radius: int = 2,
    local_k: int = 6,
) -> bool:
    coords = board.coords
    w, h = board.width, board.height
    for v in vertices:
        vx, vy = coords[v]
        nearby: list[tuple[int, int]] = []
        for ny in range(max(0, vy - radius), min(h, vy + radius + 1)):
            row_off = ny * w
            for nx in range(max(0, vx - radius), min(w, vx + radius + 1)):
                idx = row_off + nx
                if (free_mask >> idx) & 1:
                    dx = nx - vx
                    dy = ny - vy
                    nearby.append((dx * dx + dy * dy, idx))
        if len(nearby) < 4:
            continue
        nearby.sort()
        chosen = [idx for _, idx in nearby[:local_k]]
        if all_collinear([coords[idx] for idx in chosen]):
            continue
        after_pts = [coords[idx] for idx in chosen if not ((consumed_mask >> idx) & 1)]
        if len(after_pts) >= 3 and all_collinear(after_pts):
            return True
    return False


def _choose_anchors(board: TribaBoard, free: list[int], max_anchors: int) -> list[int]:
    if len(free) <= max_anchors:
        return list(free)

    coords = board.coords
    w, h = board.width, board.height
    cx2, cy2 = w - 1, h - 1
    last_pts = board.moves[-1].points if board.moves else None

    scored: list[tuple[int, int]] = []
    for idx in free:
        x, y = coords[idx]
        if last_pts is not None:
            d_last = min((x - px) ** 2 + (y - py) ** 2 for px, py in last_pts)
            score = d_last
        else:
            score = (2 * x - cx2) ** 2 + (2 * y - cy2) ** 2
        scored.append((score, idx))
    scored.sort()

    local_quota = min(max_anchors, max(1, max_anchors - 3))
    anchors = [idx for _, idx in scored[:local_quota]]
    anchor_set = set(anchors)

    while len(anchors) < max_anchors:
        best_idx = -1
        best_min_dist = -1
        for _, idx in scored[local_quota:]:
            if idx in anchor_set:
                continue
            x, y = coords[idx]
            min_d = min((x - coords[a][0]) ** 2 + (y - coords[a][1]) ** 2 for a in anchors)
            if min_d > best_min_dist:
                best_min_dist = min_d
                best_idx = idx
        if best_idx == -1:
            break
        anchors.append(best_idx)
        anchor_set.add(best_idx)

    return anchors


def _visible_neighbors_for_radar(
    board: TribaBoard,
    u: int,
    free: list[int],
    max_rays: int,
    edge_cache: dict[int, bool] | None = None,
    check_time: Callable[[], None] | None = None,
) -> list[int]:
    coords = board.coords
    ux, uy = coords[u]
    others = [((coords[v][0] - ux) ** 2 + (coords[v][1] - uy) ** 2, v) for v in free if v != u]
    others.sort()

    def is_ok(a: int, b: int) -> bool:
        if edge_cache is None:
            return board.is_edge_legal(a, b)
        key = (a << 10) | b if a < b else (b << 10) | a
        res = edge_cache.get(key)
        if res is None:
            res = board.is_edge_legal(a, b)
            edge_cache[key] = res
        return res

    near_target = max(3, max_rays - 3)
    vis: list[int] = []
    seen: set[int] = set()

    for vi, (_, v) in enumerate(others):
        if check_time is not None and vi % 32 == 0:
            check_time()
        if len(vis) >= near_target:
            break
        if is_ok(u, v):
            vis.append(v)
            seen.add(v)

    far_pool = others[len(others) // 2 :]
    if far_pool:
        step = max(1, len(far_pool) // 12)
        for _, v in reversed(far_pool[::step]):
            if len(vis) >= max_rays:
                break
            if v not in seen and is_ok(u, v):
                vis.append(v)
                seen.add(v)

    return vis


def _score_candidate(
    board: TribaBoard,
    free: list[int],
    free_mask: int,
    move: Triangle,
) -> CandidateInfo:
    consumed_mask = _triangle_consumed_mask(board, move, free_mask)
    swallowed = max(0, consumed_mask.bit_count() - 3)
    instant_win = _is_remaining_collinear(board.coords, free, consumed_mask)
    local_kill = (not instant_win) and is_local_collinearity_kill(
        board, free_mask, consumed_mask, move
    )
    pa, pb, pc = board.coords[move[0]], board.coords[move[1]], board.coords[move[2]]
    area2 = triangle_area2(pa, pb, pc)
    compact_bonus = max(0, 120 - min(area2, 120)) // 10

    priority = compact_bonus + swallowed * 20
    if local_kill:
        priority += 500
    if instant_win:
        priority += 100_000

    return CandidateInfo(
        move=move,
        swallowed=swallowed,
        local_kill=local_kill,
        instant_win=instant_win,
        priority=priority,
    )


def generate_radar_candidates(
    board: TribaBoard,
    max_moves: int = 24,
    max_anchors: int = 9,
    max_rays: int = 10,
    check_time: Callable[[], None] | None = None,
) -> list[CandidateInfo]:
    free = board.free_indices()
    if len(free) < 3:
        return []

    free_mask = 0
    for idx in free:
        free_mask |= 1 << idx

    edge_cache: dict[int, bool] = {}

    def edge_ok(a: int, b: int) -> bool:
        key = (a << 10) | b if a < b else (b << 10) | a
        res = edge_cache.get(key)
        if res is None:
            res = board.is_edge_legal(a, b)
            edge_cache[key] = res
        return res

    anchors = _choose_anchors(board, free, max_anchors)
    coords = board.coords
    seen_moves: set[Triangle] = set()
    candidates: list[CandidateInfo] = []

    for u in anchors:
        if check_time is not None:
            check_time()
        vis = _visible_neighbors_for_radar(board, u, free, max_rays, edge_cache=edge_cache, check_time=check_time)
        if len(vis) < 2:
            continue
        ordered = sort_by_polar_angle(coords[u], coords, vis)
        m = len(ordered)
        pu = coords[u]

        for i in range(m):
            if check_time is not None:
                check_time()
            for step in (1, 2):
                if step == 2 and m <= 3:
                    continue
                v = ordered[i]
                w = ordered[(i + step) % m]
                if v == w or are_collinear(pu, coords[v], coords[w]):
                    continue
                move = tuple(sorted((u, v, w)))
                if move in seen_moves:
                    continue
                if not edge_ok(v, w):
                    continue
                seen_moves.add(move)
                candidates.append(_score_candidate(board, free, free_mask, move))

    if not candidates:
        # Ako radar ne pronađe nijedan potez, traži makar jedan legalni.
        # Ne treba graditi cijeli graf vidljivosti samo zbog rezervnog poteza.
        fallback = board.first_legal_move(check_time=check_time)
        if fallback is not None:
            candidates.append(_score_candidate(board, free, free_mask, fallback))

    candidates.sort(key=lambda c: c.priority, reverse=True)
    return candidates[:max_moves]

