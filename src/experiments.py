from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import platform
import random
import sys
import time

from src.agents import NegamaxAgent
from src.board import TribaBoard
from src.geometry import are_collinear

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"


def derive_seed(*parts: object) -> int:
    raw = "|".join(str(p) for p in parts).encode("utf-8")
    return int.from_bytes(hashlib.sha256(raw).digest()[:8], "big")


def wilson_ci_95(wins: int, n: int) -> tuple[float, float]:
    if n <= 0:
        return 0.0, 0.0
    z = 1.959963984540054
    p = wins / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    margin = (z / denom) * math.sqrt((p * (1.0 - p)) / n + z2 / (4.0 * n * n))
    low = max(0.0, center - margin) * 100.0
    high = min(1.0, center + margin) * 100.0
    return low, high


class SeededRandomAgent:
    def __init__(self, seed: int) -> None:
        self.rng = random.Random(seed)

    def choose_move(self, board: TribaBoard) -> tuple[int, int, int] | None:
        free = board.free_indices()
        n = len(free)
        if n < 3:
            return None

        if n > 12:
            for _ in range(400):
                a, b, c = sorted(self.rng.sample(free, 3))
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
                    if self.rng.randrange(count) == 0:
                        chosen = (u, v, w)
        return chosen


def play_ai_vs_random(
    width: int,
    height: int,
    ai_player: int,
    ai_agent: NegamaxAgent,
    random_agent: SeededRandomAgent,
) -> dict:
    board = TribaBoard(width, height)
    ai_agent.clear_tt()

    total_moves = 0
    ai_moves = 0
    ai_time_ms = 0.0
    ai_nodes = 0
    ai_depth_sum = 0

    while True:
        if board.current_player == ai_player:
            move, stats = ai_agent.choose_move(board)
            if move is None:
                winner = 3 - board.current_player
                break
            ai_moves += 1
            ai_time_ms += stats.elapsed_ms
            ai_nodes += stats.nodes
            ai_depth_sum += stats.completed_depth
        else:
            move = random_agent.choose_move(board)
            if move is None:
                winner = 3 - board.current_player
                break

        board.apply_move(move[0], move[1], move[2], validate=False)
        total_moves += 1
        if not board.has_legal_move():
            winner = 3 - board.current_player
            break

    ai_won = 1 if winner == ai_player else 0
    return {
        "winner": winner,
        "ai_won": ai_won,
        "total_moves": total_moves,
        "ai_moves": ai_moves,
        "avg_ai_time_ms": (ai_time_ms / ai_moves) if ai_moves else 0.0,
        "avg_ai_depth": (ai_depth_sum / ai_moves) if ai_moves else 0.0,
        "avg_ai_nodes": (ai_nodes / ai_moves) if ai_moves else 0.0,
    }


def generate_starting_positions(
    width: int,
    height: int,
    count: int,
    opening_moves: int,
    base_seed: int,
) -> list[dict]:
    label = f"{width}x{height}"
    positions: list[dict] = []
    seen_keys: set[int] = set()

    for pos_idx in range(count):
        attempt = 0
        while True:
            pos_seed = derive_seed("exp3_pos", base_seed, label, opening_moves, pos_idx, attempt)
            rng_agent = SeededRandomAgent(pos_seed)
            board = TribaBoard(width, height)
            moves_coords: list[list[list[int]]] = []
            valid = True
            for _ in range(opening_moves):
                move = rng_agent.choose_move(board)
                if move is None:
                    valid = False
                    break
                moves_coords.append([list(board.coords[i]) for i in move])
                board.apply_move(move[0], move[1], move[2], validate=False)

            if valid and board.has_legal_move():
                canon_key = board.canonical_zobrist
                if opening_moves == 0 or attempt >= 50 or canon_key not in seen_keys:
                    seen_keys.add(canon_key)
                    positions.append(
                        {
                            "board": label,
                            "pos_idx": pos_idx,
                            "pos_seed": pos_seed,
                            "opening_moves": moves_coords,
                            "state": board,
                        }
                    )
                    break

            attempt += 1
            if attempt > 100:
                raise RuntimeError(
                    f"Nije moguce generisati validnu pocetnu poziciju za {label} (opening_moves={opening_moves})."
                )
    return positions


def play_exp3_game(
    initial_board: TribaBoard,
    ai_player: int,
    ai_agent: NegamaxAgent,
    random_agent: SeededRandomAgent,
    target_depth: int,
) -> dict:
    board = initial_board.copy()
    ai_agent.clear_tt()

    total_moves = 0
    ai_moves = 0
    ai_time_ms_total = 0.0
    ai_nodes_total = 0
    ai_depth_sum = 0
    full_depth_moves = 0

    while True:
        if board.current_player == ai_player:
            move, stats = ai_agent.choose_move(board)
            if move is None:
                winner = 3 - board.current_player
                break
            ai_moves += 1
            ai_time_ms_total += stats.elapsed_ms
            ai_nodes_total += stats.nodes
            ai_depth_sum += stats.completed_depth
            if stats.completed_depth >= target_depth:
                full_depth_moves += 1
        else:
            move = random_agent.choose_move(board)
            if move is None:
                winner = 3 - board.current_player
                break

        board.apply_move(move[0], move[1], move[2], validate=False)
        total_moves += 1
        if not board.has_legal_move():
            winner = 3 - board.current_player
            break

    ai_won = 1 if winner == ai_player else 0
    return {
        "winner": winner,
        "ai_won": ai_won,
        "total_moves": total_moves,
        "ai_moves": ai_moves,
        "ai_time_ms_total": round(ai_time_ms_total, 4),
        "ai_nodes_total": ai_nodes_total,
        "ai_depth_sum": ai_depth_sum,
        "full_depth_moves": full_depth_moves,
        "avg_ai_time_ms": round((ai_time_ms_total / ai_moves) if ai_moves else 0.0, 3),
        "avg_ai_nodes": round((ai_nodes_total / ai_moves) if ai_moves else 0.0, 2),
        "avg_ai_depth": round((ai_depth_sum / ai_moves) if ai_moves else 0.0, 2),
    }


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def try_import_plt():
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        return plt
    except ImportError:
        print("Upozorenje: matplotlib nije instaliran; CSV i JSON su sacuvani bez PNG grafika.")
        return None


def summarize_role(
    board_label: str,
    role_label: str,
    subset: list[dict],
    time_limit_s: float,
    max_depth: int,
    seed: int,
) -> dict:
    n = len(subset)
    wins = sum(r["ai_won"] for r in subset)
    losses = n - wins
    ci_low, ci_high = wilson_ci_95(wins, n)
    return {
        "board": board_label,
        "role": role_label,
        "games": n,
        "wins": wins,
        "losses": losses,
        "win_rate_pct": round((wins / n) * 100.0, 2) if n else 0.0,
        "ci95_low_pct": round(ci_low, 2),
        "ci95_high_pct": round(ci_high, 2),
        "avg_game_moves": round(sum(r["total_moves"] for r in subset) / n, 2) if n else 0.0,
        "avg_ai_time_ms": round(sum(r["avg_ai_time_ms"] for r in subset) / n, 2) if n else 0.0,
        "avg_ai_depth": round(sum(r["avg_ai_depth"] for r in subset) / n, 2) if n else 0.0,
        "avg_ai_nodes": round(sum(r["avg_ai_nodes"] for r in subset) / n, 2) if n else 0.0,
        "time_limit_s": time_limit_s,
        "max_depth": max_depth,
        "seed": seed,
    }


def run_exp1(games_per_board: int, time_limit_s: float, max_depth: int, base_seed: int) -> None:
    if games_per_board < 2 or games_per_board % 2 != 0:
        raise ValueError("Broj partija za exp1 mora biti paran broj >= 2.")

    boards = [(6, 6), (10, 10), (20, 20)]
    per_role = games_per_board // 2
    game_rows: list[dict] = []
    summary_rows: list[dict] = []

    print(f"\n=== Eksperiment 1: AI vs Slucajni ({games_per_board} partija/tabli, {time_limit_s*1000:.0f} ms/potez, seed={base_seed}) ===")

    for w, h in boards:
        label = f"{w}x{h}"
        board_rows: list[dict] = []
        agent = NegamaxAgent(
            max_depth=max_depth,
            time_limit_s=time_limit_s,
            use_mirror=True,
            use_symmetry=True,
        )

        for ai_player in (1, 2):
            role_label = f"P{ai_player}"
            role_rows: list[dict] = []
            t0 = time.perf_counter()

            for g_idx in range(per_role):
                g_seed = derive_seed("exp1", base_seed, label, role_label, g_idx)
                rng_agent = SeededRandomAgent(g_seed)
                res = play_ai_vs_random(w, h, ai_player, agent, rng_agent)
                row = {
                    "board": label,
                    "ai_role": role_label,
                    "game_idx": g_idx,
                    "game_seed": g_seed,
                    **res,
                }
                role_rows.append(row)
                board_rows.append(row)
                game_rows.append(row)

                done = g_idx + 1
                if done == 1 or done % 50 == 0 or done == per_role:
                    elapsed = time.perf_counter() - t0
                    wins_so_far = sum(r["ai_won"] for r in role_rows)
                    eta = (elapsed / done) * (per_role - done)
                    print(
                        f"  [{label} | {role_label}] {done}/{per_role} "
                        f"pobjeda={wins_so_far} ({wins_so_far / done * 100:.1f}%) "
                        f"proteklo={elapsed:.1f}s ETA={eta:.1f}s"
                    )

            summary_rows.append(
                summarize_role(label, role_label, role_rows, time_limit_s, max_depth, base_seed)
            )

        summary_rows.append(
            summarize_role(label, "TOTAL", board_rows, time_limit_s, max_depth, base_seed)
        )

    write_csv(RESULTS_DIR / "exp1_ai_vs_random_games.csv", game_rows)
    write_csv(RESULTS_DIR / "exp1_ai_vs_random_summary.csv", summary_rows)

    print("\nRezime Eksperimenta 1:")
    for r in summary_rows:
        print(
            f"  {r['board']:5s} {r['role']:5s} | "
            f"{r['wins']}/{r['games']} ({r['win_rate_pct']:.2f}%, 95% CI [{r['ci95_low_pct']:.2f}, {r['ci95_high_pct']:.2f}]) | "
            f"poteza={r['avg_game_moves']:.2f} | ms={r['avg_ai_time_ms']:.2f} | dubina={r['avg_ai_depth']:.2f}"
        )

    plt = try_import_plt()
    if plt is not None:
        labels = [f"{w}x{h}" for w, h in boards]
        p1_map = {r["board"]: r for r in summary_rows if r["role"] == "P1"}
        p2_map = {r["board"]: r for r in summary_rows if r["role"] == "P2"}

        p1_vals = [p1_map[b]["win_rate_pct"] for b in labels]
        p2_vals = [p2_map[b]["win_rate_pct"] for b in labels]
        p1_err = [
            [p1_map[b]["win_rate_pct"] - p1_map[b]["ci95_low_pct"] for b in labels],
            [p1_map[b]["ci95_high_pct"] - p1_map[b]["win_rate_pct"] for b in labels],
        ]
        p2_err = [
            [p2_map[b]["win_rate_pct"] - p2_map[b]["ci95_low_pct"] for b in labels],
            [p2_map[b]["ci95_high_pct"] - p2_map[b]["win_rate_pct"] for b in labels],
        ]

        x = list(range(len(labels)))
        width_bar = 0.36
        fig, ax = plt.subplots(figsize=(8.2, 4.8), facecolor="#f8f4f0")
        ax.set_facecolor("#fffdfb")
        b1 = ax.bar(
            [i - width_bar / 2 for i in x],
            p1_vals,
            width_bar,
            yerr=p1_err,
            capsize=4,
            label="AI kao 1. igrač (P1)",
            color="#1f3a5f",
        )
        b2 = ax.bar(
            [i + width_bar / 2 for i in x],
            p2_vals,
            width_bar,
            yerr=p2_err,
            capsize=4,
            label="AI kao 2. igrač (P2)",
            color="#b84a62",
        )
        ax.set_title(
            f"AI vs Slučajni igrač ({games_per_board} partija/tabli, {time_limit_s*1000:.0f} ms/potez, seed={base_seed})",
            color="#1f3a5f",
            fontsize=11.5,
        )
        ax.set_ylabel("Stopa pobjeda (%)")
        ax.set_xticks(x)
        ax.set_xticklabels(labels)
        ax.set_ylim(0, 108)
        ax.grid(axis="y", alpha=0.25)
        ax.legend(frameon=False)

        for bars in (b1, b2):
            for bar in bars:
                h_val = bar.get_height()
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    h_val + 1.5,
                    f"{h_val:.1f}%",
                    ha="center",
                    va="bottom",
                    fontsize=8.5,
                    color="#52434e",
                )

        fig.tight_layout()
        fig.savefig(RESULTS_DIR / "exp1_ai_vs_random.png", dpi=160)
        plt.close(fig)


def run_exp2(exp2_depth: int, base_seed: int) -> None:
    print(f"\n=== Eksperiment 2: Ablacija simetrijske redukcije u TT-u (max_depth={exp2_depth}, seed={base_seed}) ===")

    cases: list[tuple[str, int, int, int, list[tuple[tuple[int, int], tuple[int, int], tuple[int, int]]]]] = [
        ("4x4_prazna", 4, 4, min(exp2_depth, 4), []),
        ("4x4_ugao", 4, 4, min(exp2_depth, 4), [((0, 0), (1, 0), (0, 1))]),
        ("5x5_prazna", 5, 5, min(exp2_depth, 3), []),
        ("5x5_dva_ugla", 5, 5, min(exp2_depth, 3), [((0, 0), (1, 0), (0, 1)), ((4, 4), (3, 4), (4, 3))]),
        ("6x6_prazna", 6, 6, min(exp2_depth, 3), []),
        ("6x6_ugao", 6, 6, min(exp2_depth, 3), [((0, 0), (2, 0), (0, 2))]),
        ("6x6_centar", 6, 6, min(exp2_depth, 3), [((2, 2), (3, 2), (2, 3))]),
        ("6x6_dva_poteza", 6, 6, min(exp2_depth, 3), [((0, 0), (1, 0), (0, 1)), ((5, 5), (4, 5), (5, 4))]),
        ("8x8_prazna", 8, 8, min(exp2_depth, 2), []),
        ("8x8_dva_poteza", 8, 8, min(exp2_depth, 2), [((0, 0), (2, 0), (0, 2)), ((7, 7), (5, 7), (7, 5))]),
    ]

    rows: list[dict] = []
    for name, w, h, depth, moves in cases:
        board = TribaBoard(w, h)
        for p0, p1, p2 in moves:
            board.apply_move(
                board.index_of(p0[0], p0[1]),
                board.index_of(p1[0], p1[1]),
                board.index_of(p2[0], p2[1]),
                validate=True,
            )

        res_map: dict[bool, dict] = {}
        for use_sym in (False, True):
            agent = NegamaxAgent(
                max_depth=depth,
                time_limit_s=10.0,
                use_mirror=False,
                use_symmetry=use_sym,
            )
            _, st = agent.choose_move(board.copy())
            res_map[use_sym] = {
                "nodes": st.nodes,
                "tt_hits": st.tt_hits,
                "tt_cutoffs": st.tt_cutoffs,
                "beta_cutoffs": st.beta_cutoffs,
                "completed_depth": st.completed_depth,
                "score": st.score,
                "elapsed_ms": st.elapsed_ms,
            }

        no_sym = res_map[False]
        with_sym = res_map[True]
        red_pct = ((no_sym["nodes"] - with_sym["nodes"]) / no_sym["nodes"] * 100.0) if no_sym["nodes"] else 0.0
        speedup = (no_sym["elapsed_ms"] / with_sym["elapsed_ms"]) if with_sym["elapsed_ms"] > 0 else 1.0

        row = {
            "position": name,
            "board": f"{w}x{h}",
            "num_symmetries": board.num_symmetries,
            "depth": depth,
            "nodes_no_sym": no_sym["nodes"],
            "nodes_with_sym": with_sym["nodes"],
            "node_reduction_pct": round(red_pct, 2),
            "tt_hits_no_sym": no_sym["tt_hits"],
            "tt_hits_with_sym": with_sym["tt_hits"],
            "time_ms_no_sym": round(no_sym["elapsed_ms"], 2),
            "time_ms_with_sym": round(with_sym["elapsed_ms"], 2),
            "speedup": round(speedup, 2),
            "score_no_sym": no_sym["score"],
            "score_with_sym": with_sym["score"],
            "seed": base_seed,
        }
        rows.append(row)
        print(
            f"  {name:14s} | dubina={depth} | cvorovi: {no_sym['nodes']:6d} -> {with_sym['nodes']:6d} "
            f"({red_pct:+.1f}%) | ms: {no_sym['elapsed_ms']:.1f} -> {with_sym['elapsed_ms']:.1f}"
        )

    write_csv(RESULTS_DIR / "exp2_symmetry_ablation.csv", rows)

    plt = try_import_plt()
    if plt is not None:
        names = [r["position"] for r in rows]
        n_off = [r["nodes_no_sym"] for r in rows]
        n_on = [r["nodes_with_sym"] for r in rows]
        x = list(range(len(names)))
        w_bar = 0.38

        fig, ax = plt.subplots(figsize=(10.5, 4.9), facecolor="#f8f4f0")
        ax.set_facecolor("#fffdfb")
        ax.bar([i - w_bar / 2 for i in x], n_off, w_bar, label="Bez simetrije", color="#b84a62")
        ax.bar([i + w_bar / 2 for i in x], n_on, w_bar, label="Sa simetrijskom TT", color="#1f3a5f")
        ax.set_title("Broj posjećenih čvorova: bez vs sa simetrijskom redukcijom u TT-u", color="#1f3a5f")
        ax.set_ylabel("Broj čvorova")
        ax.set_xticks(x)
        ax.set_xticklabels(names, rotation=28, ha="right", fontsize=8.5)
        ax.grid(axis="y", alpha=0.25)
        ax.legend(frameon=False)
        fig.tight_layout()
        fig.savefig(RESULTS_DIR / "exp2_symmetry_ablation.png", dpi=160)
        plt.close(fig)


def run_exp3(
    games_per_setting: int,
    time_limit_s: float,
    opening_moves: int,
    base_seed: int,
) -> None:
    if games_per_setting < 2 or games_per_setting % 2 != 0:
        raise ValueError("Broj partija za exp3 mora biti paran broj >= 2.")
    if opening_moves < 0:
        raise ValueError("Broj pocetnih poteza za exp3 mora biti >= 0.")

    boards = [(6, 6), (10, 10)]
    depths = [1, 2, 3, 4]
    positions_per_board = games_per_setting // 2

    pos_rows: list[dict] = []
    game_rows: list[dict] = []
    summary_rows: list[dict] = []

    print(
        f"\n=== Eksperiment 3: Uticaj dubine pretrage (dubine 1-4, {positions_per_board} pozicija x 2 uloge = {games_per_setting} partija/postavci, "
        f"opening_moves={opening_moves}, time_limit={time_limit_s:.2f}s, seed={base_seed}) ==="
    )

    for w, h in boards:
        label = f"{w}x{h}"
        positions = generate_starting_positions(w, h, positions_per_board, opening_moves, base_seed)
        for pos in positions:
            pos_rows.append(
                {
                    "board": label,
                    "pos_idx": pos["pos_idx"],
                    "pos_seed": pos["pos_seed"],
                    "opening_moves": json.dumps(pos["opening_moves"], ensure_ascii=False),
                }
            )

        for depth in depths:
            agent = NegamaxAgent(
                max_depth=depth,
                time_limit_s=time_limit_s,
                use_mirror=True,
                use_symmetry=True,
            )
            subset: list[dict] = []
            t0 = time.perf_counter()
            done = 0

            for pos in positions:
                for ai_player in (1, 2):
                    opp_seed = derive_seed("exp3_opp", base_seed, label, pos["pos_idx"], ai_player)
                    rng_agent = SeededRandomAgent(opp_seed)
                    res = play_exp3_game(pos["state"], ai_player, agent, rng_agent, depth)
                    row = {
                        "board": label,
                        "depth": depth,
                        "pos_idx": pos["pos_idx"],
                        "ai_role": f"P{ai_player}",
                        "opp_seed": opp_seed,
                        **res,
                    }
                    subset.append(row)
                    game_rows.append(row)
                    done += 1

                    if done == 1 or done % 10 == 0 or done == games_per_setting:
                        elapsed = time.perf_counter() - t0
                        wins_so_far = sum(r["ai_won"] for r in subset)
                        eta = (elapsed / done) * (games_per_setting - done)
                        print(
                            f"  [{label} | D{depth}] {done}/{games_per_setting} "
                            f"pobjeda={wins_so_far} ({wins_so_far / done * 100:.1f}%) "
                            f"proteklo={elapsed:.1f}s ETA={eta:.1f}s"
                        )

            wall_s = time.perf_counter() - t0
            wins = sum(r["ai_won"] for r in subset)
            wins_p1 = sum(r["ai_won"] for r in subset if r["ai_role"] == "P1")
            wins_p2 = sum(r["ai_won"] for r in subset if r["ai_role"] == "P2")
            total_ai_moves = sum(r["ai_moves"] for r in subset)
            total_ai_time_ms = sum(r["ai_time_ms_total"] for r in subset)
            total_ai_nodes = sum(r["ai_nodes_total"] for r in subset)
            total_ai_depth = sum(r["ai_depth_sum"] for r in subset)
            total_full_depth = sum(r["full_depth_moves"] for r in subset)
            ci_low, ci_high = wilson_ci_95(wins, games_per_setting)

            summary = {
                "board": label,
                "depth": depth,
                "positions": positions_per_board,
                "games": games_per_setting,
                "wins": wins,
                "losses": games_per_setting - wins,
                "wins_p1": wins_p1,
                "wins_p2": wins_p2,
                "win_rate_pct": round((wins / games_per_setting) * 100.0, 2),
                "ci95_low_pct": round(ci_low, 2),
                "ci95_high_pct": round(ci_high, 2),
                "avg_ai_time_ms": round((total_ai_time_ms / total_ai_moves) if total_ai_moves else 0.0, 2),
                "avg_ai_nodes": round((total_ai_nodes / total_ai_moves) if total_ai_moves else 0.0, 2),
                "total_ai_nodes": total_ai_nodes,
                "avg_ai_depth": round((total_ai_depth / total_ai_moves) if total_ai_moves else 0.0, 2),
                "full_depth_pct": round((total_full_depth / total_ai_moves) * 100.0, 2) if total_ai_moves else 0.0,
                "avg_game_moves": round(sum(r["total_moves"] for r in subset) / games_per_setting, 2),
                "time_limit_s": time_limit_s,
                "opening_moves": opening_moves,
                "wall_time_s": round(wall_s, 2),
                "seed": base_seed,
            }
            summary_rows.append(summary)

    write_csv(RESULTS_DIR / "exp3_starting_positions.csv", pos_rows)
    write_csv(RESULTS_DIR / "exp3_depth_games.csv", game_rows)
    write_csv(RESULTS_DIR / "exp3_depth_summary.csv", summary_rows)

    print("\nRezime Eksperimenta 3:")
    for r in summary_rows:
        print(
            f"  {r['board']:5s} D{r['depth']} | pobjede={r['wins']}/{r['games']} ({r['win_rate_pct']:.2f}%, P1={r['wins_p1']}, P2={r['wins_p2']}) | "
            f"ms/potez={r['avg_ai_time_ms']:.2f} | cvorovi/potez={r['avg_ai_nodes']:.1f} | puna_dubina={r['full_depth_pct']:.1f}%"
        )

    plt = try_import_plt()
    if plt is not None:
        fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(13.2, 4.4), facecolor="#f8f4f0")
        colors = {"6x6": "#1f3a5f", "10x10": "#b84a62"}
        for label in ("6x6", "10x10"):
            sub = [r for r in summary_rows if r["board"] == label]
            xs = [r["depth"] for r in sub]
            ys_wins = [r["wins"] for r in sub]
            ys_ms = [r["avg_ai_time_ms"] for r in sub]
            ys_nodes = [r["avg_ai_nodes"] for r in sub]
            ax1.plot(xs, ys_wins, marker="o", linewidth=2, color=colors[label], label=label)
            ax2.plot(xs, ys_ms, marker="s", linewidth=2, color=colors[label], label=label)
            ax3.plot(xs, ys_nodes, marker="^", linewidth=2, color=colors[label], label=label)

        for ax in (ax1, ax2, ax3):
            ax.set_facecolor("#fffdfb")
            ax.set_xlabel("Dubina pretrage")
            ax.set_xticks(depths)
            ax.grid(alpha=0.25)
            ax.legend(frameon=False)

        ax1.set_title("Broj pobjeda po dubini", color="#1f3a5f")
        ax1.set_ylabel(f"Pobjede (od {games_per_setting})")
        ax1.set_ylim(0, games_per_setting + max(1, int(games_per_setting * 0.08)))
        ax2.set_title("Prosječno vrijeme odluke", color="#1f3a5f")
        ax2.set_ylabel("Vrijeme po potezu (ms)")
        ax3.set_title("Broj pregledanih čvorova", color="#1f3a5f")
        ax3.set_ylabel("Čvorovi po potezu")

        fig.tight_layout()
        fig.savefig(RESULTS_DIR / "exp3_depth_comparison.png", dpi=160)
        plt.close(fig)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ponovljivi eksperimenti za igru Triba")
    parser.add_argument("--only", choices=["all", "exp1", "exp2", "exp3"], default="all")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--exp1-games", type=int, default=1000)
    parser.add_argument("--time-limit", type=float, default=0.02)
    parser.add_argument("--max-depth", type=int, default=4)
    parser.add_argument("--exp2-depth", type=int, default=3)
    parser.add_argument("--exp3-games", type=int, default=40)
    parser.add_argument("--exp3-time-limit", type=float, default=2.0)
    parser.add_argument("--exp3-opening-moves", type=int, default=2)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    t_start = time.perf_counter()

    if args.only in ("all", "exp1"):
        run_exp1(args.exp1_games, args.time_limit, args.max_depth, args.seed)
    if args.only in ("all", "exp2"):
        run_exp2(args.exp2_depth, args.seed)
    if args.only in ("all", "exp3"):
        run_exp3(args.exp3_games, args.exp3_time_limit, args.exp3_opening_moves, args.seed)

    meta = {
        "only": args.only,
        "seed": args.seed,
        "exp1_games": args.exp1_games,
        "time_limit_s": args.time_limit,
        "max_depth": args.max_depth,
        "exp2_depth": args.exp2_depth,
        "exp3_games": args.exp3_games,
        "exp3_depths": [1, 2, 3, 4],
        "exp3_time_limit_s": args.exp3_time_limit,
        "exp3_opening_moves": args.exp3_opening_moves,
        "python_version": sys.version.split()[0],
        "platform": platform.platform(),
        "elapsed_total_s": round(time.perf_counter() - t_start, 2),
        "exact_command": "python -m src.experiments " + " ".join(sys.argv[1:]),
    }
    with (RESULTS_DIR / "run_metadata.json").open("w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)

    print(f"\nZavrseno za {meta['elapsed_total_s']:.2f} s. Fajlovi su u folderu results/.")


if __name__ == "__main__":
    main()
