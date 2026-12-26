from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
import threading
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from src.agents import NegamaxAgent, RandomAgent
from src.board import TribaBoard

STATIC_DIR = Path(__file__).resolve().parent / "static"


class NewGameRequest(BaseModel):
    width: int = Field(default=6, ge=2, le=20)
    height: int = Field(default=6, ge=2, le=20)
    mode: Literal["hva", "ava", "hvh"] = "hva"
    human_player: Literal[1, 2] = 1
    p1_agent: Literal["negamax", "random"] = "negamax"
    p2_agent: Literal["negamax", "random"] = "random"
    ai_depth: int = Field(default=4, ge=1, le=6)
    ai_time_limit: float = Field(default=1.5, ge=0.1, le=15.0)
    use_mirror: bool = True
    use_symmetry: bool = True
    removed: list[tuple[int, int]] | None = None


class ToggleRemovedRequest(BaseModel):
    x: int
    y: int


class MoveRequest(BaseModel):
    points: list[int] = Field(min_length=3, max_length=3)


class UndoRequest(BaseModel):
    steps: int = Field(default=1, ge=1, le=2)


class GameState:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.board = TribaBoard(6, 6)
        self.mode: Literal["hva", "ava", "hvh"] = "hva"
        self.human_player: int = 1
        self.p1_agent: Literal["negamax", "random"] = "negamax"
        self.p2_agent: Literal["negamax", "random"] = "random"
        self.ai_depth: int = 4
        self.ai_time_limit: float = 1.5
        self.use_mirror: bool = True
        self.use_symmetry: bool = True
        self.game_over: bool = False
        self.winner: int | None = None
        self.last_stats: dict | None = None
        self.negamax_agent = self._make_negamax()
        self.random_agent = RandomAgent()

    def _make_negamax(self) -> NegamaxAgent:
        return NegamaxAgent(
            max_depth=self.ai_depth,
            time_limit_s=self.ai_time_limit,
            use_mirror=self.use_mirror,
            use_symmetry=self.use_symmetry,
        )

    def refresh_outcome(self) -> None:
        if self.board.has_legal_move():
            self.game_over = False
            self.winner = None
        else:
            self.game_over = True
            self.winner = 3 - self.board.current_player

    def payload(self) -> dict:
        data = self.board.to_dict()
        data.update(
            {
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
                "last_stats": self.last_stats,
            }
        )
        return data


app = FastAPI(title="Triba AI Studio")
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
        state.last_stats = None
        state.negamax_agent = state._make_negamax()
        state.random_agent = RandomAgent()
        state.refresh_outcome()
        return state.payload()


@app.post("/api/reset")
def reset_game() -> dict:
    with state.lock:
        removed_pts = {
            state.board.coords[i]
            for i in range(state.board.num_points)
            if state.board.is_removed(i)
        }
        state.board = TribaBoard(state.board.width, state.board.height, removed_points=removed_pts)
        state.last_stats = None
        state.negamax_agent.clear_tt()
        state.refresh_outcome()
        return state.payload()


@app.post("/api/toggle-removed")
def toggle_removed(req: ToggleRemovedRequest) -> dict:
    with state.lock:
        try:
            state.board.toggle_removed(req.x, req.y)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        state.last_stats = None
        state.negamax_agent.clear_tt()
        state.refresh_outcome()
        return state.payload()


@app.post("/api/move")
def play_move(req: MoveRequest) -> dict:
    with state.lock:
        if state.game_over:
            raise HTTPException(status_code=400, detail="Partija je već završena.")
        if state.mode == "ava":
            raise HTTPException(status_code=400, detail="U načinu AI vs AI igraju samo agenti.")
        if state.mode == "hva" and state.board.current_player != state.human_player:
            raise HTTPException(status_code=400, detail="Trenutno je računar na potezu.")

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
        if state.game_over:
            raise HTTPException(status_code=400, detail="Partija je već završena.")
        if state.mode == "hvh":
            raise HTTPException(status_code=400, detail="U načinu Čovjek vs Čovjek nema AI igrača.")
        if state.mode == "hva" and state.board.current_player == state.human_player:
            raise HTTPException(status_code=400, detail="Trenutno je čovjek na potezu.")

        if state.mode == "hva":
            kind = "negamax"
        else:
            kind = state.p1_agent if state.board.current_player == 1 else state.p2_agent

        agent = state.negamax_agent if kind == "negamax" else state.random_agent
        move, stats = agent.choose_move(state.board)
        stats_dict = asdict(stats)
        stats_dict["agent"] = kind

        if move is None:
            state.game_over = True
            state.winner = 3 - state.board.current_player
            state.last_stats = stats_dict
            return state.payload()

        state.board.apply_move(move[0], move[1], move[2], validate=False)
        state.last_stats = stats_dict
        state.refresh_outcome()
        return state.payload()


@app.post("/api/undo")
def undo_move(req: UndoRequest) -> dict:
    with state.lock:
        count = min(req.steps, len(state.board.moves))
        for _ in range(count):
            state.board.undo_move()
        state.last_stats = None
        state.refresh_outcome()
        return state.payload()
