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
    stop_reason: str = ""
    partial_root_moves: int = 0
    fallback_used: bool = False


@dataclass(frozen=True)
class TTEntry:
    depth: int
    flag: int
    score: int
    best_move: Triangle | None
    full_width: bool = False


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
        node_limit: int | None = None,
    ) -> None:
        if max_depth < 1 or max_candidates < 1 or max_tt_size < 1:
            raise ValueError("Dubina, broj kandidata i veličina TT-a moraju biti pozitivni.")
        if time_limit_s is not None and time_limit_s < 0:
            raise ValueError("Vremensko ograničenje ne može biti negativno.")
        if node_limit is not None and node_limit < 1:
            raise ValueError("Broj čvorova mora biti pozitivan.")
        self.node_limit = node_limit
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
        self._partial_root: tuple[int, Triangle] | None = None

    def _check_time(self) -> None:
        if self._deadline is not None and time.perf_counter() >= self._deadline:
            self.stats.stop_reason = "time_limit"
            raise _SearchTimeout()

    def _enter_node(self) -> None:
        self._check_time()
        if self.node_limit is not None and self.stats.nodes >= self.node_limit:
            self.stats.stop_reason = "node_limit"
            raise _SearchTimeout()
        self.stats.nodes += 1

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
        leaf: bool = False,
        exact_parent: bool = False,
    ) -> tuple[list[CandidateInfo], bool, bool]:
        # Na listovima izbjegavamo skupu provjeru aktivnih tačaka ako
        # nismo već u potpunoj završnici. Radar ima tačan rezervni test.
        if self.endgame_active_threshold > 0 and (
            not leaf or exact_parent
            or len(board.free_indices()) <= self.endgame_active_threshold
        ):
            is_endgame, active_pts = active_points_within_limit(
                board, self.endgame_active_threshold, self._check_time
            )
            if is_endgame:
                if len(active_pts) < 3:
                    return [], True, True
                moves = generate_all_legal_moves(
                    board, active_pts, check_time=self._check_time
                )
                return [CandidateInfo(m, 0, False, False, 0) for m in moves], not moves, True

        # Na vrhu stabla više kandidata, u dubljim čvorovima manje,
        # a na listovima mali uzorak za heurističku procjenu.
        if leaf:
            count, anchors, rays = min(8, self.max_candidates), 3, 6
        elif ply == 0:
            count, anchors, rays = self.max_candidates, 9, 10
        else:
            count, anchors, rays = min(16, self.max_candidates), 5, 8
        candidates = generate_radar_candidates(
            board, max_moves=count, max_anchors=anchors, max_rays=rays,
            check_time=self._check_time,
        )
        return candidates, not candidates, False

    def _order_moves(
        self,
        board: TribaBoard,
        candidates: list[CandidateInfo],
        tt_move: Triangle | None,
        ply: int,
    ) -> list[CandidateInfo]:
        ordered = list(candidates)
        # TT samo mijenja redoslijed postojećih kandidata; ne mijenja
        # definisani skup poteza u selektivnoj pretrazi.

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
        exact_parent: bool = False,
    ) -> tuple[int, Triangle | None]:
        self._enter_node()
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
                # Skup radar-kandidata zavisi od prethodnog poteza.
                # Zato rezultate selektivne pretrage NE koristimo kao
                # matematički pouzdane granice za odsijecanje.
                if ply > 0 and entry.full_width and entry.depth >= depth:
                    score = _score_from_tt(entry.score, ply)
                    if entry.flag == TT_EXACT:
                        self.stats.tt_cutoffs += 1
                        return score, tt_move
                    if entry.flag == TT_LOWER:
                        alpha = max(alpha, score)
                    elif entry.flag == TT_UPPER:
                        beta = min(beta, score)
                    if alpha >= beta:
                        self.stats.tt_cutoffs += 1
                        return score, tt_move

        # Granice prozora NAKON TT sužavanja.
        orig_alpha, orig_beta = alpha, beta

        if precomputed is not None:
            candidates, is_terminal, is_exact = precomputed
        else:
            candidates, is_terminal, is_exact = self._generate_node_moves(
                board, ply, leaf=depth <= 0, exact_parent=exact_parent
            )
        self._check_time()
        if is_terminal:
            return -MATE_SCORE + ply, None

        # Preostale tačke na jednoj pravoj su dovoljan, ali ne nužan
        # uslov da odabrani potez odmah završi partiju.
        for candidate in candidates:
            if candidate.instant_win:
                score = MATE_SCORE - ply - 1
                if self.use_tt:
                    self.tt[tt_key] = TTEntry(
                        depth, TT_EXACT, _score_to_tt(score, ply),
                        self._move_to_tt(board, candidate.move, sym_idx),
                        True,  # neposredna pobjeda je dokazana, i bez punog skupa
                    )
                return score, candidate.move

        if depth <= 0:
            # Broj legalnih poteza u punoj završnici je invarijantan
            # na simetrije i redoslijed poteza. To je jeftina procjena,
            # ne tvrdnja da su sve završnice matematički riješene.
            score = min(len(candidates), 24) if is_exact else evaluate_position(board, candidates)
            self._check_time()
            return score, None

        ordered = self._order_moves(board, candidates, tt_move, ply)
        best_score = -MATE_SCORE - 1
        best_move = ordered[0].move

        for candidate in ordered:
            self._check_time()
            move = candidate.move
            board.apply_move(*move, validate=False)
            try:
                child_score, _ = self._negamax(
                    board, depth - 1, -beta, -alpha, ply + 1,
                    exact_parent=is_exact,
                )
                score = -child_score
            finally:
                board.undo_move()

            if score > best_score:
                best_score, best_move = score, move
            if ply == 0:
                self._partial_root = (best_score, best_move)
                self.stats.partial_root_moves += 1

            alpha = max(alpha, score)
            if alpha >= beta:
                self.stats.beta_cutoffs += 1
                if self.use_killers_history:
                    self._record_killer(ply, move)
                    self.history[move] = self.history.get(move, 0) + depth * depth
                break

        if self.use_tt and len(self.tt) < self.max_tt_size:
            flag = (
                TT_UPPER if best_score <= orig_alpha
                else TT_LOWER if best_score >= orig_beta
                else TT_EXACT
            )
            # Potpuna završnica ima sve legalne poteze; poslije poteza
            # broj aktivnih tačaka ne može porasti.
            old = self.tt.get(tt_key)
            if old is None or not old.full_width or (is_exact and depth >= old.depth):
                self.tt[tt_key] = TTEntry(
                    depth, flag, _score_to_tt(best_score, ply),
                    self._move_to_tt(board, best_move, sym_idx), is_exact,
                )
        return best_score, best_move

    def choose_move(self, board: TribaBoard) -> tuple[Triangle | None, SearchStats]:
        t0 = time.perf_counter()
        self.stats = SearchStats()
        self.killers.clear()
        self.history.clear()
        self._partial_root = None
        self._deadline = (
            t0 + self.time_limit_s if self.time_limit_s is not None else None
        )

        def finish(move: Triangle | None) -> tuple[Triangle | None, SearchStats]:
            self.stats.elapsed_ms = (time.perf_counter() - t0) * 1000
            return move, self.stats

        sig = (board.width, board.height, board.removed_mask)
        if self._tt_sig != sig or len(self.tt) >= self.max_tt_size:
            self.tt.clear()
            self._tt_sig = sig

        work = board.copy()
        if self.use_mirror:
            result = get_mirror_move(work)
            if result is not None:
                move, axis = result
                self.stats.mirror_used = True
                self.stats.mirror_axis = axis
                self.stats.nodes = 1
                self.stats.stop_reason = "mirror"
                return finish(move)

        try:
            initial = self._generate_node_moves(work, 0)
        except _SearchTimeout:
            # Rok je mekan: uvijek treba vratiti legalan potez ili
            # dokazati da ga nema, čak i ako ova provjera prekorači rok.
            self.stats.fallback_used = True
            fallback = work.first_legal_move()
            if fallback is None:
                self.stats.score = -MATE_SCORE
                self.stats.endgame_solved = True
            return finish(fallback)

        candidates, terminal, is_exact = initial
        self.stats.endgame_exact = is_exact
        if terminal:
            self.stats.endgame_solved = True
            self.stats.score = -MATE_SCORE
            self.stats.stop_reason = "terminal"
            return finish(None)

        best_move = candidates[0].move
        best_score = 0
        for depth in range(1, self.max_depth + 1):
            self._partial_root = None
            self.stats.partial_root_moves = 0
            try:
                score, move = self._negamax(
                    work, depth, -MATE_SCORE - 1, MATE_SCORE + 1,
                    0, precomputed=initial,
                )
            except _SearchTimeout:
                # Ako još nemamo potpunu iteraciju, iskoristi najbolje
                # među stvarno pregledanim korijenskim potezima.
                if self.stats.completed_depth == 0 and self._partial_root is not None:
                    best_score, best_move = self._partial_root
                break
            if move is not None:
                best_move, best_score = move, score
                self.stats.completed_depth = depth
            if (is_exact and abs(best_score) > MATE_THRESHOLD) or best_score == MATE_SCORE - 1:
                self.stats.stop_reason = "mate"
                break

        if not self.stats.stop_reason:
            self.stats.stop_reason = "max_depth"
        self.stats.fallback_used = self.stats.completed_depth == 0 and self._partial_root is None
        self.stats.endgame_solved = bool(
            is_exact and self.stats.completed_depth > 0 and abs(best_score) > MATE_THRESHOLD
        )
        # Visok rezultat iz selektivnog stabla nije dokaz matiranja.
        if not is_exact and best_score != MATE_SCORE - 1:
            best_score = max(-MATE_THRESHOLD + 1, min(MATE_THRESHOLD - 1, best_score))
        self.stats.score = best_score
        return finish(best_move)
