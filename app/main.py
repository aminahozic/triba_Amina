from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
import random
import threading
import time
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from src.agents import NegamaxAgent
from src.board import TribaBoard
from src.geometry import are_collinear

STATIC_DIR = Path(__file__).resolve().parent / "static"


class NewGameRequest(BaseModel):
    width: int = Field(default=6, ge=2, le=20)
    height: int = Field(default=6, ge=2, le=20)
    mode: Literal["hva", "ava", "hvh"] = "hva"
    human_player: Literal[1, 2] = 1
    p1_agent: Literal["negamax", "random"] = "negamax"
    p2_agent: Literal["negamax", "random"] = "random"
    ai_depth: int = Field(default=4, ge=1, le=6)
    ai_time_limit: float = Field(default=0.8, ge=0.05, le=10.0)
    use_mirror: bool = True
    use_symmetry: bool = True
    removed: list[tuple[int, int]] | None = None
    seed: int | None = None


class StartGameRequest(BaseModel):
    width: int = Field(default=6, ge=2, le=20)
    height: int = Field(default=6, ge=2, le=20)
    mode: Literal["hva", "ava", "hvh"] = "hva"
    human_player: Literal[1, 2] = 1
    p1_agent: Literal["negamax", "random"] = "negamax"
    p2_agent: Literal["negamax", "random"] = "random"
    ai_depth: int = Field(default=4, ge=1, le=6)
    ai_time_limit: float = Field(default=0.8, ge=0.05, le=10.0)
    use_mirror: bool = True
    use_symmetry: bool = True
    seed: int | None = None


class ToggleRemovedRequest(BaseModel):
    x: int
    y: int


class MoveRequest(BaseModel):
    points: list[int] = Field(min_length=3, max_length=3)


def _choose_random_legal_move(
    board: TribaBoard,
    rng: random.Random,
) -> tuple[int, int, int] | None:
    free = board.free_indices()
    n = len(free)
    if n < 3:
        return None

    if n > 12:
        for _ in range(400):
            a, b, c = sorted(rng.sample(free, 3))
            if board.validate_move(a, b, c)[0]:
                return (a, b, c)

    coords = board.coords
    adj_mask = [0] * n
    for i in range(n - 1):
        u = free[i]
        mask_i = 0
        for j in range(i + 1, n):
            if board.is_edge_legal(u, free[j]):
                mask_i |= 1 << j
        adj_mask[i] = mask_i

    chosen: tuple[int, int, int] | None = None
    count = 0
    for i in range(n - 2):
        mi = adj_mask[i]
        if not mi:
            continue
        u = free[i]
        pu = coords[u]
        mj_iter = mi
        while mj_iter:
            lsb_j = mj_iter & -mj_iter
            j = lsb_j.bit_length() - 1
            mj_iter ^= lsb_j
            common = mi & adj_mask[j]
            if not common:
                continue
            v = free[j]
            pv = coords[v]
            while common:
                lsb_k = common & -common
                k = lsb_k.bit_length() - 1
                common ^= lsb_k
                w = free[k]
                if are_collinear(pu, pv, coords[w]):
                    continue
                count += 1
                if rng.randrange(count) == 0:
                    chosen = (u, v, w)
    return chosen


def _effective_ai_params(
    width: int,
    height: int,
    depth: int,
    time_limit: float,
) -> tuple[int, float]:
    if max(width, height) > 12:
        return min(depth, 3), min(time_limit, 0.5)
    return depth, time_limit


def _pick_opening_variant(
    board: TribaBoard,
    primary_move: tuple[int, int, int],
    primary_score: int,
    rng: random.Random,
    depth: int,
    use_mirror: bool,
    use_symmetry: bool,
) -> tuple[int, int, int]:
    if abs(primary_score) > 90000:
        return primary_move

    free = board.free_indices()
    if len(free) < 3:
        return primary_move

    first = tuple(sorted(primary_move))
    candidates: list[tuple[int, int, int]] = [(first[0], first[1], first[2])]
    seen = set(candidates)

    large_board = max(board.width, board.height) > 10
    target_candidates = 5 if large_board else 8
    probe_depth = 1 if large_board else min(depth, 2)
    probe_time = 0.04 if large_board else 0.06

    for _ in range(60):
        if len(candidates) >= target_candidates:
            break
        a, b, c = sorted(rng.sample(free, 3))
        cand = (a, b, c)
        if cand in seen:
            continue
        if board.validate_move(a, b, c)[0]:
            seen.add(cand)
            candidates.append(cand)

    if len(candidates) <= 1:
        return primary_move

    probe = NegamaxAgent(
        max_depth=probe_depth,
        time_limit_s=probe_time,
        use_mirror=use_mirror,
        use_symmetry=use_symmetry,
    )
    t_start = time.perf_counter()
    scored: list[tuple[int, tuple[int, int, int]]] = []
    for cand in candidates:
        if scored and time.perf_counter() - t_start > 0.35:
            break
        tmp = board.copy()
        tmp.apply_move(cand[0], cand[1], cand[2], validate=False)
        if not tmp.has_legal_move():
            score = 999999
        else:
            probe.clear_tt()
            _, opp_stats = probe.choose_move(tmp)
            score = -opp_stats.score
        scored.append((score, cand))

    scored.sort(key=lambda item: item[0], reverse=True)
    if scored[0][0] >= 999999:
        winners = [cand for score, cand in scored if score >= 999999]
        return rng.choice(winners)

    safe = [item for item in scored if item[0] > -90000]
    pool = safe if safe else scored
    top_choices = [cand for _, cand in pool[:3]]
    return rng.choice(top_choices)


class GameState:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.sys_rng = random.SystemRandom()
        self.game_id = 1
        self.active_ai_game_id: int | None = None
        self.started = False
        self.seed = self.sys_rng.randrange(1_000_000_000)
        self.rng = random.Random(self.seed)
        self.board = TribaBoard(6, 6)
        self.mode: Literal["hva", "ava", "hvh"] = "hva"
        self.human_player = 1
        self.p1_agent: Literal["negamax", "random"] = "negamax"
        self.p2_agent: Literal["negamax", "random"] = "random"
        self.ai_depth = 4
        self.ai_time_limit = 0.8
        self.use_mirror = True
        self.use_symmetry = True
        self.game_over = False
        self.winner: int | None = None
        self.resigned_by: int | None = None
        self.last_stats: dict | None = None
        self.p1_negamax = self._make_negamax()
        self.p2_negamax = self._make_negamax()

    def _make_negamax(self) -> NegamaxAgent:
        eff_depth, eff_time = _effective_ai_params(
            self.board.width,
            self.board.height,
            self.ai_depth,
            self.ai_time_limit,
        )
        return NegamaxAgent(
            max_depth=eff_depth,
            time_limit_s=eff_time,
            use_mirror=self.use_mirror,
            use_symmetry=self.use_symmetry,
        )

    def _reset_agents(self) -> None:
        self.p1_negamax = self._make_negamax()
        self.p2_negamax = self._make_negamax()

    def refresh_outcome(self) -> None:
        if self.board.has_legal_move():
            self.game_over = False
            self.winner = None
            self.resigned_by = None
        else:
            self.game_over = True
            self.winner = 3 - self.board.current_player
            self.resigned_by = None

    def payload(self) -> dict:
        data = self.board.to_dict()
        data.update(
            {
                "game_id": self.game_id,
                "started": self.started,
                "seed": self.seed,
                "mode": self.mode,
                "human_player": self.human_player,
                "p1_agent": self.p1_agent,
                "p2_agent": self.p2_agent,
                "ai_depth": self.ai_depth,
                "ai_time_limit": self.ai_time_limit,
                "use_mirror": self.use_mirror,
                "use_symmetry": self.use_symmetry,
                "game_over": self.game_over,
                "winner": self.winner,
                "resigned_by": self.resigned_by,
                "last_stats": self.last_stats,
            }
        )
        return data


app = FastAPI(title="Triba")
state = GameState()


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/state")
def get_state() -> dict:
    with state.lock:
        return state.payload()


@app.post("/api/new")
def new_game(req: NewGameRequest) -> dict:
    with state.lock:
        state.game_id += 1
        state.active_ai_game_id = None
        state.started = False
        state.seed = req.seed if req.seed is not None else state.sys_rng.randrange(1_000_000_000)
        state.rng = random.Random(state.seed)
        removed_set = set(req.removed) if req.removed else None
        state.board = TribaBoard(req.width, req.height, removed_points=removed_set)
        state.mode = req.mode
        state.human_player = req.human_player
        state.p1_agent = req.p1_agent
        state.p2_agent = req.p2_agent
        state.ai_depth = req.ai_depth
        state.ai_time_limit = req.ai_time_limit
        state.use_mirror = req.use_mirror
        state.use_symmetry = req.use_symmetry
        state.resigned_by = None
        state.last_stats = None
        state._reset_agents()
        state.refresh_outcome()
        return state.payload()


@app.post("/api/start")
def start_game(req: StartGameRequest) -> dict:
    with state.lock:
        if state.started:
            raise HTTPException(status_code=400, detail="Partija je već započeta.")
        same_size = state.board.width == req.width and state.board.height == req.height
        if not same_size or state.board.moves:
            state.board = TribaBoard(req.width, req.height)
        state.game_id += 1
        state.active_ai_game_id = None
        if req.seed is not None:
            state.seed = req.seed
            state.rng = random.Random(state.seed)
        state.mode = req.mode
        state.human_player = req.human_player
        state.p1_agent = req.p1_agent
        state.p2_agent = req.p2_agent
        state.ai_depth = req.ai_depth
        state.ai_time_limit = req.ai_time_limit
        state.use_mirror = req.use_mirror
        state.use_symmetry = req.use_symmetry
        state.resigned_by = None
        state.last_stats = None
        state.started = True
        state._reset_agents()
        state.refresh_outcome()
        return state.payload()


@app.post("/api/resign")
def resign_game() -> dict:
    with state.lock:
        if not state.started or state.game_over:
            raise HTTPException(status_code=400, detail="Trenutno nema aktivne partije za predaju.")
        state.game_id += 1
        state.active_ai_game_id = None
        state.game_over = True
        state.last_stats = None
        if state.mode == "hva":
            state.resigned_by = state.human_player
            state.winner = 3 - state.human_player
        elif state.mode == "hvh":
            state.resigned_by = state.board.current_player
            state.winner = 3 - state.board.current_player
        else:
            state.resigned_by = None
            state.winner = None
        return state.payload()


@app.post("/api/toggle-removed")
def toggle_removed(req: ToggleRemovedRequest) -> dict:
    with state.lock:
        if state.started:
            raise HTTPException(status_code=400, detail="Tačke se mogu mijenjati samo prije početka igre.")
        try:
            state.board.toggle_removed(req.x, req.y)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        state.last_stats = None
        state._reset_agents()
        state.refresh_outcome()
        return state.payload()


@app.post("/api/move")
def play_move(req: MoveRequest) -> dict:
    with state.lock:
        if not state.started:
            raise HTTPException(status_code=400, detail="Prvo klikni 'Započni igru'.")
        if state.game_over:
            raise HTTPException(status_code=400, detail="Partija je već završena.")
        if state.mode == "ava":
            raise HTTPException(status_code=400, detail="U načinu AI vs AI igraju samo agenti.")
        if state.mode == "hva" and state.board.current_player != state.human_player:
            raise HTTPException(status_code=400, detail="Trenutno je AI na potezu.")

        a, b, c = req.points
        ok, reason = state.board.validate_move(a, b, c)
        if not ok:
            raise HTTPException(status_code=400, detail=reason)

        state.board.apply_move(a, b, c, validate=False)
        state.last_stats = None
        state.refresh_outcome()
        return state.payload()


@app.post("/api/ai-move")
def ai_move() -> dict:
    with state.lock:
        if not state.started:
            raise HTTPException(status_code=400, detail="Prvo klikni 'Započni igru'.")
        if state.game_over:
            raise HTTPException(status_code=400, detail="Partija je već završena.")
        if state.mode == "hvh":
            raise HTTPException(status_code=400, detail="U načinu Čovjek vs Čovjek nema AI igrača.")
        if state.mode == "hva" and state.board.current_player == state.human_player:
            raise HTTPException(status_code=400, detail="Trenutno je čovjek na potezu.")
        if state.active_ai_game_id == state.game_id:
            raise HTTPException(status_code=409, detail="AI već računa potez.")

        my_game_id = state.game_id
        expected_moves = len(state.board.moves)
        board_copy = state.board.copy()
        mode = state.mode
        kind = (
            "negamax"
            if mode == "hva"
            else (state.p1_agent if board_copy.current_player == 1 else state.p2_agent)
        )
        agent = state.p1_negamax if board_copy.current_player == 1 else state.p2_negamax
        eff_depth, _ = _effective_ai_params(
            board_copy.width,
            board_copy.height,
            state.ai_depth,
            state.ai_time_limit,
        )
        use_mirror = state.use_mirror
        use_symmetry = state.use_symmetry
        move_rng = random.Random(state.rng.randrange(1_000_000_000))
        state.active_ai_game_id = my_game_id

    try:
        t0 = time.perf_counter()
        if kind == "negamax":
            move, stats = agent.choose_move(board_copy)
            stats_dict = asdict(stats)
            stats_dict["agent"] = kind
            if (
                move is not None
                and mode == "ava"
                and expected_moves < 2
                and not stats_dict.get("mirror_used")
            ):
                move = _pick_opening_variant(
                    board_copy,
                    move,
                    int(stats_dict.get("score", 0)),
                    move_rng,
                    eff_depth,
                    use_mirror,
                    use_symmetry,
                )
                stats_dict["elapsed_ms"] = (time.perf_counter() - t0) * 1000.0
        else:
            move = _choose_random_legal_move(board_copy, move_rng)
            stats_dict = {
                "agent": "random",
                "nodes": 1 if move is not None else 0,
                "completed_depth": 0,
                "tt_hits": 0,
                "tt_cutoffs": 0,
                "beta_cutoffs": 0,
                "score": 0,
                "elapsed_ms": (time.perf_counter() - t0) * 1000.0,
            }
    finally:
        with state.lock:
            if state.active_ai_game_id == my_game_id:
                state.active_ai_game_id = None

    with state.lock:
        if state.game_id != my_game_id or len(state.board.moves) != expected_moves or state.game_over:
            raise HTTPException(status_code=409, detail="Partija je promijenjena tokom proračuna.")

        if move is None:
            state.game_over = True
            state.winner = 3 - state.board.current_player
            state.resigned_by = None
            state.last_stats = stats_dict
            return state.payload()

        state.board.apply_move(move[0], move[1], move[2], validate=False)
        state.last_stats = stats_dict
        state.refresh_outcome()
        return state.payload()

