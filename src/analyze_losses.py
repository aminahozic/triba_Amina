"""Pregled i ograničena tačna analiza poraza iz eksperimenta 1."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from src.board import TribaBoard
from src.candidates import active_points_within_limit, generate_all_legal_moves


def can_win_small(board: TribaBoard, active: list[int], memo: dict) -> bool:
    """Potpuna pretraga nad tačno utvrđenim aktivnim tačkama."""
    key = tuple(sorted(rec.move for rec in board.moves))
    if key in memo:
        return memo[key]
    moves = generate_all_legal_moves(board, [i for i in active if board.is_free(i)])
    for move in moves:
        board.apply_move(*move)
        try:
            opponent_wins = can_win_small(board, active, memo)
        finally:
            board.undo_move()
        if not opponent_wins:
            memo[key] = True
            return True
    memo[key] = False
    return False


def main() -> None:
    parser = argparse.ArgumentParser(description="Pregled poraza iz exp1")
    parser.add_argument("csv", type=Path)
    parser.add_argument("--board", choices=["6x6", "10x10", "20x20"])
    parser.add_argument("--role", choices=["P1", "P2"])
    parser.add_argument("--game-idx", type=int)
    parser.add_argument("--max-active", type=int, default=9,
                        help="Tačna analiza AI poteza kad ima najviše ovoliko aktivnih tačaka.")
    args = parser.parse_args()
    if not 0 <= args.max_active <= 12:
        parser.error("--max-active mora biti između 0 (preskoči analizu) i 12.")
    with args.csv.open(newline="", encoding="utf-8") as f:
        losses = [
            r for r in csv.DictReader(f)
            if r["ai_won"] == "0"
            and (args.board is None or args.board == r["board"])
            and (args.role is None or args.role == r["ai_role"])
            and (args.game_idx is None or args.game_idx == int(r["game_idx"]))
        ]
    if not losses:
        print("Nema poraza za zadate filtere.")
        return
    if args.game_idx is None:
        print(f"Pronađeno poraza: {len(losses)}. Prvih 30:")
        for r in losses[:30]:
            print(r["board"], r["ai_role"], "game_idx=" + r["game_idx"],
                  "seed=" + r["game_seed"])
        print("Za pregled izaberi --board, --role i --game-idx.")
        return
    if len(losses) != 1:
        parser.error("Izaberi tačno jednu partiju pomoću --board, --role i --game-idx.")
    row = losses[0]
    w, h = map(int, row["board"].split("x"))
    board = TribaBoard(w, h)
    ai_player = int(row["ai_role"][1])
    history = json.loads(row["move_history"])
    missed = checked = 0

    print(f"Tabla {w}x{h}; AI=P{ai_player}; seed={row['game_seed']}")
    for i, rec in enumerate(history, 1):
        move = tuple(sorted(board.index_of(*point) for point in rec["points"]))
        if board.current_player != rec["player"]:
            raise ValueError("Nekonzistentan redoslijed igrača u zapisu.")
        print(f"{i:3}. P{rec['player']} {rec['points']}")
        active = None
        before_won = None
        memo = {}
        if board.current_player == ai_player and args.max_active:
            small, points = active_points_within_limit(board, args.max_active)
            if small:
                active = points
                before_won = can_win_small(board, active, memo)
                checked += 1
        board.apply_move(*move, validate=True)
        if active is not None:
            opponent_wins = can_win_small(board, active, memo)
            if before_won and opponent_wins:
                missed += 1
                print("     DOKAZAN propušten pobjednički potez u maloj završnici.")
            elif before_won:
                print("     Potez zadržava pobjedničku poziciju.")
            else:
                print("     Pozicija prije poteza već je bila gubitnička uz optimalnu igru.")
    if board.has_legal_move() or 3 - board.current_player != int(row["winner"]):
        raise ValueError("Završno stanje zapisa nije u skladu s rezultatom.")
    print(f"Pobjednik: P{row['winner']}; tačno analizirano AI poteza: {checked}; dokazanih grešaka: {missed}")
    if checked == 0 or missed == 0:
        print("Ova analiza ne dokazuje da ranije nije bilo grešaka; veće pozicije nisu potpuno pretražene.")


if __name__ == "__main__":
    main()
