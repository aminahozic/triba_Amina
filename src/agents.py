from __future__ import annotations

from dataclasses import dataclass
import random
import time

from src.board import TribaBoard
from src.candidates import (
    CandidateInfo,
    active_points_within_limit,
    generate_all_legal_moves,
    generate_radar_candidates,
)
from src.evaluator import evaluate_position
from src.geometry import Triangle
from src.mirror import get_mirror_move

MATE_SCORE = 100_000
MATE_THRESHOLD = 90_000

TT_EXACT = 0
TT_LOWER = 1
TT_UPPER = 2


@dataclass
class SearchStats:
    nodes: int = 0
    tt_hits: int = 0
    tt_cutoffs: int = 0
    beta_cutoffs: int = 0
    completed_depth: int = 0
    score: int = 0
    endgame_exact: bool = False
    endgame_solved: bool = False
    mirror_used: bool = False
    mirror_axis: str | None = None
    elapsed_ms: float = 0.0


@dataclass(frozen=True)
class TTEntry:
    depth: int
    flag: int
    score: int
    best_move: Triangle | None


class _SearchTimeout(Exception):
    pass


def _score_to_tt(score: int, ply: int) -> int:
    if score > MATE_THRESHOLD:
        return score + ply
    if score < -MATE_THRESHOLD:
        return score - ply
    return score


def _score_from_tt(score: int, ply: int) -> int:
    if score > MATE_THRESHOLD:
        return score - ply
    if score < -MATE_THRESHOLD:
        return score + ply
    return score


class RandomAgent:
    def __init__(self, seed: int | None = None) -> None:
        self.rng = random.Random(seed)

    def choose_move(self, board: TribaBoard) -> tuple[Triangle | None, SearchStats]:
        t0 = time.perf_counter()
        free = board.free_indices()
        if len(free) < 3:
            return None, SearchStats(elapsed_ms=(time.perf_counter() - t0) * 1000.0)

        for _ in range(400):
            a, b, c = sorted(self.rng.sample(free, 3))
            if board.validate_move(a, b, c)[0]:
                return (a, b, c), SearchStats(
                    nodes=1, elapsed_ms=(time.perf_counter() - t0) * 1000.0
                )

        all_moves = generate_all_legal_moves(board, free)
        if not all_moves:
            return None, SearchStats(elapsed_ms=(time.perf_counter() - t0) * 1000.0)
        return self.rng.choice(all_moves), SearchStats(
            nodes=len(all_moves), elapsed_ms=(time.perf_counter() - t0) * 1000.0
        )


class NegamaxAgent:
    def __init__(
        self,
        max_depth: int = 4,
        time_limit_s: float | None = 2.0,
        use_tt: bool = True,
        use_symmetry: bool = True,
        use_killers_history: bool = True,
        use_mirror: bool = True,
        endgame_active_threshold: int = 12,
        max_candidates: int = 24,
        max_tt_size: int = 200_000,
    ) -> None:
        self.max_depth = max_depth
        self.time_limit_s = time_limit_s
        self.use_tt = use_tt
        self.use_symmetry = use_symmetry
        self.use_killers_history = use_killers_history
        self.use_mirror = use_mirror
        self.endgame_active_threshold = endgame_active_threshold
        self.max_candidates = max_candidates
        self.max_tt_size = max_tt_size

        self.tt: dict[int, TTEntry] = {}
        self._tt_sig: tuple[int, int, int] | None = None
        self.killers: dict[int, list[Triangle]] = {}
        self.history: dict[Triangle, int] = {}
        self.stats = SearchStats()
        self._deadline: float | None = None

    def clear_tt(self) -> None:
        self.tt.clear()
        self._tt_sig = None

    def _tt_key_and_sym(self, board: TribaBoard) -> tuple[int, int]:
        if self.use_symmetry:
            return board.canonical_key_and_sym()
        return board.zobrist, 0

    def _move_to_tt(self, board: TribaBoard, move: Triangle, sym_idx: int) -> Triangle:
        if self.use_symmetry:
            return board.move_to_canonical(move, sym_idx)
        return move

    def _move_from_tt(self, board: TribaBoard, move: Triangle, sym_idx: int) -> Triangle:
        if self.use_symmetry:
            return board.move_from_canonical(move, sym_idx)
        return move

    def _record_killer(self, ply: int, move: Triangle) -> None:
        slots = self.killers.setdefault(ply, [])
        if move in slots:
            return
        slots.insert(0, move)
        if len(slots) > 2:
            slots.pop()

    def _generate_node_moves(
        self,
        board: TribaBoard,
        ply: int,
    ) -> tuple[list[CandidateInfo], bool, bool]:
        if self.endgame_active_threshold > 0:
            is_endgame, active_pts = active_points_within_limit(
                board, self.endgame_active_threshold
            )
            if is_endgame:
                if len(active_pts) < 3:
                    return [], True, True
                all_moves = generate_all_legal_moves(board, active_pts)
                if not all_moves:
                    return [], True, True
                return (
                    [CandidateInfo(m, 0, False, False, 0) for m in all_moves],
                    False,
                    True,
                )
        elif not board.has_legal_move():
            return [], True, False

        candidates = generate_radar_candidates(board, max_moves=self.max_candidates)
        if not candidates:
            return [], True, False
        if ply == 0:
            return candidates, False, False
        return candidates, False, False

    def _order_moves(
        self,
        board: TribaBoard,
        candidates: list[CandidateInfo],
        tt_move: Triangle | None,
        ply: int,
    ) -> list[CandidateInfo]:
        ordered = list(candidates)
        if tt_move is not None and board.validate_move(*tt_move)[0]:
            if all(c.move != tt_move for c in ordered):
                ordered.insert(0, CandidateInfo(tt_move, 0, False, False, 0))

        killer_list = self.killers.get(ply, ()) if self.use_killers_history else ()

        def sort_key(c: CandidateInfo) -> tuple[int, int, int, int]:
            m = c.move
            is_tt = 1 if (tt_move is not None and m == tt_move) else 0
            is_killer = 1 if (m in killer_list) else 0
            hist = self.history.get(m, 0) if self.use_killers_history else 0
            return (is_tt, is_killer, hist, c.priority)

        ordered.sort(key=sort_key, reverse=True)
        return ordered

    def _negamax(
        self,
        board: TribaBoard,
        depth: int,
        alpha: int,
        beta: int,
        ply: int,
        precomputed: tuple[list[CandidateInfo], bool, bool] | None = None,
    ) -> tuple[int, Triangle | None]:
        self.stats.nodes += 1
        if self._deadline is not None and (ply > 0 or depth > 1):
            if time.perf_counter() >= self._deadline:
                raise _SearchTimeout()

        orig_alpha = alpha
        tt_move: Triangle | None = None
        tt_key = 0
        sym_idx = 0

        if self.use_tt:
            tt_key, sym_idx = self._tt_key_and_sym(board)
            entry = self.tt.get(tt_key)
            if entry is not None:
                self.stats.tt_hits += 1
                if entry.best_move is not None:
                    tt_move = self._move_from_tt(board, entry.best_move, sym_idx)
                if ply > 0 and entry.depth >= depth:
                    tt_score = _score_from_tt(entry.score, ply)
                    if entry.flag == TT_EXACT:
                        self.stats.tt_cutoffs += 1
                        return tt_score, tt_move
                    if entry.flag == TT_LOWER:
                        if tt_score > alpha:
                            alpha = tt_score
                    elif entry.flag == TT_UPPER:
                        if tt_score < beta:
                            beta = tt_score
                    if alpha >= beta:
                        self.stats.tt_cutoffs += 1
                        return tt_score, tt_move

        if precomputed is not None:
            candidates, is_terminal, is_exact = precomputed
        else:
            candidates, is_terminal, is_exact = self._generate_node_moves(board, ply)
        if ply == 0 and is_exact:
            self.stats.endgame_exact = True

        if is_terminal:
            return -MATE_SCORE + ply, None

        for c in candidates:
            if c.instant_win:
                win_score = MATE_SCORE - (ply + 1)
                if self.use_tt:
                    self.tt[tt_key] = TTEntry(
                        depth=depth,
                        flag=TT_EXACT,
                        score=_score_to_tt(win_score, ply),
                        best_move=self._move_to_tt(board, c.move, sym_idx),
                    )
                return win_score, c.move

        if depth <= 0:
            return evaluate_position(board, candidates), None

        ordered = self._order_moves(board, candidates, tt_move, ply)
        best_score = -MATE_SCORE - 10
        best_move = ordered[0].move

        for c in ordered:
            move = c.move
            board.apply_move(move[0], move[1], move[2], validate=False)
            try:
                child_score, _ = self._negamax(board, depth - 1, -beta, -alpha, ply + 1)
                score = -child_score
            finally:
                board.undo_move()

            if score > best_score:
                best_score = score
                best_move = move

            if score > alpha:
                alpha = score
                if alpha >= beta:
                    self.stats.beta_cutoffs += 1
                    if self.use_killers_history:
                        self._record_killer(ply, move)
                        self.history[move] = self.history.get(move, 0) + depth * depth
                    break

        if self.use_tt:
            if best_score <= orig_alpha:
                flag = TT_UPPER
            elif best_score >= beta:
                flag = TT_LOWER
            else:
                flag = TT_EXACT
            self.tt[tt_key] = TTEntry(
                depth=depth,
                flag=flag,
                score=_score_to_tt(best_score, ply),
                best_move=self._move_to_tt(board, best_move, sym_idx),
            )

        return best_score, best_move

    def choose_move(self, board: TribaBoard) -> tuple[Triangle | None, SearchStats]:
        t0 = time.perf_counter()
        self.stats = SearchStats()
        self.killers.clear()
        self.history.clear()

        sig = (board.width, board.height, board.removed_mask)
        if self._tt_sig != sig or len(self.tt) > self.max_tt_size:
            self.tt.clear()
            self._tt_sig = sig

        work = board.copy()

        if self.use_mirror:
            mirror_res = get_mirror_move(work)
            if mirror_res is not None:
                m_move, m_axis = mirror_res
                self.stats.mirror_used = True
                self.stats.mirror_axis = m_axis
                self.stats.nodes = 1
                self.stats.elapsed_ms = (time.perf_counter() - t0) * 1000.0
                return m_move, self.stats

        init_candidates, is_terminal, is_exact = self._generate_node_moves(work, 0)
        if is_terminal:
            self.stats.endgame_exact = is_exact
            self.stats.endgame_solved = True
            self.stats.score = -MATE_SCORE
            self.stats.elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return None, self.stats

        self.stats.endgame_exact = is_exact
        best_move = init_candidates[0].move
        best_score = 0
        root_info = (init_candidates, False, is_exact)
        self._deadline = (t0 + self.time_limit_s) if self.time_limit_s is not None else None

        for depth in range(1, self.max_depth + 1):
            try:
                score, move = self._negamax(
                    work,
                    depth,
                    -MATE_SCORE - 1,
                    MATE_SCORE + 1,
                    0,
                    precomputed=root_info,
                )
            except _SearchTimeout:
                break
            if move is not None:
                best_move = move
                best_score = score
                self.stats.completed_depth = depth
                self.stats.score = score
            if abs(best_score) > MATE_THRESHOLD:
                break

        self.stats.endgame_solved = bool(is_exact and abs(best_score) > MATE_THRESHOLD)
        self.stats.elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return best_move, self.stats
