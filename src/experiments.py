from __future__ import annotations

import argparse
import csv
import hashlib
from itertools import combinations
import json
import math
from pathlib import Path
import platform
import random
import sys
import time

from src.agents import NegamaxAgent, SearchStats
from src.board import TribaBoard
from src.geometry import are_collinear

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
EXP1_BOARDS = [(6, 6), (10, 10), (20, 20)]
EXP2_SMALL = [(3, 3), (3, 4), (4, 3), (5, 3), (4, 5)]
EXP2_LARGE = [(5, 5), (5, 6), (6, 7), (9, 10), (19, 20)]


def source_fingerprint() -> str:
    """Identitet Python koda; nastavak se ne miješa s drugom verzijom."""
    sha = hashlib.sha256()
    for path in sorted(Path(__file__).resolve().parent.glob("*.py")):
        sha.update(path.name.encode("utf-8"))
        sha.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return sha.hexdigest()


def time_label(limit: float | None) -> str:
    return "bez vremenskog limita" if limit is None else f"{limit * 1000:.0f} ms/potez"


def write_json(path: Path, data: object) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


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


def play_game(
    initial_board: TribaBoard,
    ai_player: int,
    ai_agent: NegamaxAgent,
    opponent: SeededRandomAgent | NegamaxAgent,
    target_depth: int,
) -> dict:
    board = initial_board.copy()
    ai_agent.clear_tt()
    if isinstance(opponent, NegamaxAgent):
        opponent.clear_tt()
    t0 = time.perf_counter()
    initial_moves = len(board.moves)
    ai_moves = ai_nodes = ai_depth_sum = full_depth_moves = 0
    mirror_moves = zero_depth_moves = fallback_moves = partial_depth_moves = 0
    time_limit_moves = node_limit_moves = 0
    ai_time_ms = max_ai_time_ms = 0.0

    while board.has_legal_move():
        if board.current_player == ai_player:
            move, stats = ai_agent.choose_move(board)
            if move is None:
                raise RuntimeError("AI je vratio None iako legalan potez postoji.")
            ai_moves += 1
            ai_time_ms += stats.elapsed_ms
            max_ai_time_ms = max(max_ai_time_ms, stats.elapsed_ms)
            ai_nodes += stats.nodes
            ai_depth_sum += stats.completed_depth
            if stats.mirror_used:
                mirror_moves += 1
            else:
                if stats.completed_depth == 0:
                    zero_depth_moves += 1
                    if stats.partial_root_moves:
                        partial_depth_moves += 1
                full_depth_moves += int(stats.completed_depth >= target_depth)
            fallback_moves += int(stats.fallback_used)
            time_limit_moves += int(stats.stop_reason == "time_limit")
            node_limit_moves += int(stats.stop_reason == "node_limit")
        else:
            if isinstance(opponent, NegamaxAgent):
                move, _ = opponent.choose_move(board)
            else:
                move = opponent.choose_move(board)
            if move is None:
                raise RuntimeError("Protivnik je vratio None iako legalan potez postoji.")
        # Za eksperimente je važnija ispravnost od male uštede vremena.
        board.apply_move(*move, validate=True)

    winner = 3 - board.current_player
    ai_won = int(winner == ai_player)
    search_moves = ai_moves - mirror_moves
    history = [
        {"player": rec.player, "points": rec.points} for rec in board.moves
    ]
    return {
        "winner": winner,
        "ai_won": ai_won,
        "total_moves": len(board.moves) - initial_moves,
        "ai_moves": ai_moves,
        "ai_search_moves": search_moves,
        "mirror_moves": mirror_moves,
        "zero_depth_moves": zero_depth_moves,
        "partial_depth_moves": partial_depth_moves,
        "fallback_moves": fallback_moves,
        "time_limit_moves": time_limit_moves,
        "node_limit_moves": node_limit_moves,
        "ai_time_ms_total": round(ai_time_ms, 4),
        "max_ai_time_ms": round(max_ai_time_ms, 3),
        "ai_nodes_total": ai_nodes,
        "ai_depth_sum": ai_depth_sum,
        "full_depth_moves": full_depth_moves,
        "avg_ai_time_ms": round(ai_time_ms / ai_moves, 3) if ai_moves else 0.0,
        "avg_ai_depth": round(ai_depth_sum / search_moves, 3) if search_moves else 0.0,
        "avg_ai_nodes": round(ai_nodes / ai_moves, 3) if ai_moves else 0.0,
        "game_time_s": round(time.perf_counter() - t0, 4),
        # Gubitničke partije se mogu tačno rekonstruisati (uključujući
        # eventualne početne poteze u eksperimentu 3).
        "move_history": json.dumps(history, ensure_ascii=False) if not ai_won else "",
    }


def play_ai_vs_random(
    width: int, height: int, ai_player: int,
    ai_agent: NegamaxAgent, random_agent: SeededRandomAgent,
) -> dict:
    return play_game(
        TribaBoard(width, height), ai_player, ai_agent,
        random_agent, ai_agent.max_depth,
    )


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
    return play_game(initial_board, ai_player, ai_agent, random_agent, target_depth)


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def append_csv(path: Path, row: dict) -> None:
    """Zapis odmah poslije svake partije; podaci ostaju nakon prekida."""
    empty = not path.exists() or path.stat().st_size == 0
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(row))
        if empty:
            writer.writeheader()
        writer.writerow(row)


def load_exp1_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    int_fields = {
        "game_idx", "game_seed", "winner", "ai_won", "total_moves",
        "ai_moves", "ai_search_moves", "mirror_moves", "zero_depth_moves",
        "partial_depth_moves", "fallback_moves", "time_limit_moves", "node_limit_moves", "ai_nodes_total",
        "ai_depth_sum", "full_depth_moves",
    }
    text_fields = {"board", "ai_role", "move_history"}
    with path.open(newline="", encoding="utf-8") as f:
        return [
            {k: v if k in text_fields else int(v) if k in int_fields else float(v)
             for k, v in row.items()}
            for row in csv.DictReader(f)
        ]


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
    board_label: str, role_label: str, subset: list[dict],
    time_limit_s: float | None, max_depth: int, seed: int,
    node_limit: int | None = None,
) -> dict:
    n = len(subset)
    wins = sum(r["ai_won"] for r in subset)
    ci_low, ci_high = wilson_ci_95(wins, n)
    ai_moves = sum(r["ai_moves"] for r in subset)
    search_moves = sum(r["ai_search_moves"] for r in subset)
    return {
        "board": board_label,
        "role": role_label,
        "games": n,
        "wins": wins,
        "losses": n - wins,
        "win_rate_pct": round(wins / n * 100, 2) if n else 0.0,
        "ci95_low_pct": round(ci_low, 2),
        "ci95_high_pct": round(ci_high, 2),
        "avg_game_moves": round(sum(r["total_moves"] for r in subset) / n, 2) if n else 0.0,
        "avg_ai_time_ms": round(sum(r["ai_time_ms_total"] for r in subset) / ai_moves, 2) if ai_moves else 0.0,
        "max_ai_time_ms": max((r["max_ai_time_ms"] for r in subset), default=0),
        "avg_ai_depth": round(sum(r["ai_depth_sum"] for r in subset) / search_moves, 2) if search_moves else 0.0,
        "avg_ai_nodes": round(sum(r["ai_nodes_total"] for r in subset) / ai_moves, 2) if ai_moves else 0.0,
        "zero_depth_pct": round(sum(r["zero_depth_moves"] for r in subset) / search_moves * 100, 2) if search_moves else 0.0,
        "fallback_moves": sum(r["fallback_moves"] for r in subset),
        "time_limit_moves": sum(r["time_limit_moves"] for r in subset),
        "node_limit_moves": sum(r["node_limit_moves"] for r in subset),
        "mirror_moves": sum(r["mirror_moves"] for r in subset),
        "wall_game_time_s": round(sum(r["game_time_s"] for r in subset), 2),
        "time_limit_s": time_limit_s,
        "node_limit": node_limit,
        "max_depth": max_depth,
        "seed": seed,
    }


def run_exp1(
    games_per_board: int, time_limit_s: float | None, max_depth: int,
    base_seed: int, node_limit: int | None = None,
    boards: list[tuple[int, int]] | None = None, resume: bool = False,
) -> None:
    if games_per_board < 2 or games_per_board % 2:
        raise ValueError("Broj partija za exp1 mora biti paran broj >= 2.")
    boards = boards or EXP1_BOARDS
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    games_path = RESULTS_DIR / "exp1_ai_vs_random_games.csv"
    config_path = RESULTS_DIR / "exp1_config.json"
    config = {
        "games_per_board": games_per_board,
        "boards": [f"{w}x{h}" for w, h in boards],
        "time_limit_s": time_limit_s, "node_limit": node_limit,
        "max_depth": max_depth, "seed": base_seed,
        "source_sha256": source_fingerprint(),
        "python_version": sys.version.split()[0],
        "platform": platform.platform(),
        "use_mirror": True, "use_symmetry": True,
    }
    if resume:
        if not config_path.exists():
            raise ValueError("Nema exp1_config.json za nastavak; pokreni novi eksperiment.")
        if json.loads(config_path.read_text(encoding="utf-8")) != config:
            raise ValueError("Postavke, okruženje ili kod se razlikuju od započetog eksperimenta.")
    else:
        if config_path.exists() or games_path.exists():
            raise FileExistsError("Rezultati već postoje. Koristi --resume ili drugi --output-dir.")
        write_json(config_path, config)

    game_rows = load_exp1_rows(games_path) if resume else []
    saved = {(r["board"], r["ai_role"], r["game_idx"]): r for r in game_rows}
    if len(saved) != len(game_rows):
        raise ValueError("CSV sadrži duplirane partije; provjeri ga prije nastavka.")
    per_role = games_per_board // 2
    summary_rows: list[dict] = []
    print(f"\n=== Eksperiment 1: AI vs slučajni ({games_per_board}/tabli, {time_label(time_limit_s)}, seed={base_seed}) ===")

    for w, h in boards:
        label = f"{w}x{h}"
        board_rows: list[dict] = []
        agent = NegamaxAgent(
            max_depth=max_depth, time_limit_s=time_limit_s, node_limit=node_limit,
            use_mirror=True, use_symmetry=True,
        )
        for ai_player in (1, 2):
            role_label = f"P{ai_player}"
            role_rows = []
            t0 = time.perf_counter()
            new_games = 0
            for g_idx in range(per_role):
                key = (label, role_label, g_idx)
                if key in saved:
                    row = saved[key]
                else:
                    g_seed = derive_seed("exp1", base_seed, label, role_label, g_idx)
                    result = play_ai_vs_random(w, h, ai_player, agent, SeededRandomAgent(g_seed))
                    row = {"board": label, "ai_role": role_label,
                           "game_idx": g_idx, "game_seed": g_seed, **result}
                    append_csv(games_path, row)
                    new_games += 1
                role_rows.append(row)
                board_rows.append(row)
                done = g_idx + 1
                if done == 1 or done % 10 == 0 or done == per_role:
                    elapsed = time.perf_counter() - t0
                    wins = sum(r["ai_won"] for r in role_rows)
                    eta = elapsed / new_games * (per_role - done) if new_games else 0
                    print(f"  [{label} | {role_label}] {done}/{per_role}, pobjede={wins}, "
                          f"proteklo={elapsed:.1f}s, ETA ove grupe={eta:.1f}s", flush=True)
            summary_rows.append(summarize_role(
                label, role_label, role_rows, time_limit_s, max_depth, base_seed, node_limit
            ))
        summary_rows.append(summarize_role(
            label, "TOTAL", board_rows, time_limit_s, max_depth, base_seed, node_limit
        ))
        # Ažurira se nakon svake završene table.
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
            f"AI vs Slučajni igrač ({games_per_board} partija/tabli, {time_label(time_limit_s)}, seed={base_seed})",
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


def exact_can_win(
    board: TribaBoard, memo: dict[tuple[tuple[int, int, int], ...], bool]
) -> bool:
    """Nezavisna potpuna pretraga za MALE table: bez radara, TT heša i heuristike."""
    key = tuple(sorted(rec.move for rec in board.moves))
    if key in memo:
        return memo[key]
    for move in combinations(board.free_indices(), 3):
        if not board.validate_move(*move)[0]:
            continue
        board.apply_move(*move, validate=True)
        try:
            opponent_wins = exact_can_win(board, memo)
        finally:
            board.undo_move()
        if not opponent_wins:
            memo[key] = True
            return True
    memo[key] = False
    return False


def run_exp2(
    exp2_depth: int, base_seed: int,
    games_per_opponent: int = 10, time_limit_s: float | None = 0.1,
    node_limit: int | None = None,
) -> None:
    if games_per_opponent < 1:
        raise ValueError("Broj partija protiv svakog protivnika mora biti pozitivan.")
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    games_path = RESULTS_DIR / "exp2_odd_games.csv"
    if games_path.exists() or (RESULTS_DIR / "exp2_odd_exact.csv").exists():
        raise FileExistsError("Rezultati exp2 već postoje. Izaberi novi --output-dir.")
    print("\n=== Eksperiment 2: table s neparnom dimenzijom ===")
    exact_rows = []
    # A: provjerava se da li je konkretni AI početni potez pobjednički.
    for w, h in EXP2_SMALL:
        board = TribaBoard(w, h)
        ai = NegamaxAgent(
            max_depth=exp2_depth, time_limit_s=time_limit_s,
            node_limit=node_limit, use_mirror=True,
        )
        move, st = ai.choose_move(board)
        if move is None:
            raise RuntimeError("AI nije pronašao početni potez.")
        points = [board.point_of(i) for i in move]
        board.apply_move(*move, validate=True)
        memo = {}
        t0 = time.perf_counter()
        opponent_wins = exact_can_win(board, memo)
        exact_rows.append({
            "board": f"{w}x{h}",
            "opening_points": json.dumps(points),
            "optimal_opening": int(not opponent_wins),
            "opponent_can_force_win": int(opponent_wins),
            "mirror_used": int(st.mirror_used),
            "oracle_positions": len(memo),
            "oracle_time_s": round(time.perf_counter() - t0, 6),
        })
        print(f"  {w}x{h}: optimalan početni potez = {not opponent_wins}", flush=True)
    write_csv(RESULTS_DIR / "exp2_odd_exact.csv", exact_rows)

    # B: empirijski na većim, neparnim tablama bez izbačenih tačaka.
    # AI je uvijek P1; dva različita tipa protivnika testiraju strategiju.
    summary = []
    for w, h in EXP2_LARGE:
        label = f"{w}x{h}"
        for opponent_type in ("random", "negamax_seeded_opening"):
            ai = NegamaxAgent(
                max_depth=exp2_depth, time_limit_s=time_limit_s,
                node_limit=node_limit, use_mirror=True,
            )
            rows = []
            for g in range(games_per_opponent):
                seed = derive_seed("exp2", base_seed, label, opponent_type, g)
                if opponent_type == "random":
                    opponent = SeededRandomAgent(seed)
                else:
                    # Deterministički Negamax može ponoviti istu partiju.
                    # Njegovo otvaranje se razlikuje između seedova preko
                    # slučajnog, legalnog prvog odgovora na ogledalo.
                    # Ostali potezi su rezultat Negamax pretrage.
                    opponent = VariedOpeningNegamax(
                        seed=seed, max_depth=exp2_depth,
                        time_limit_s=time_limit_s, node_limit=node_limit,
                        use_mirror=False,
                    )
                row = {
                    "board": label, "opponent": opponent_type,
                    "game_idx": g, "game_seed": seed,
                    **play_game(TribaBoard(w, h), 1, ai, opponent, exp2_depth),
                }
                append_csv(games_path, row)
                rows.append(row)
                print(f"  [{label} | {opponent_type}] {g+1}/{games_per_opponent} "
                      f"pobjede={sum(r['ai_won'] for r in rows)}", flush=True)
            group = summarize_role(label, "P1", rows, time_limit_s, exp2_depth, base_seed, node_limit)
            summary.append({"opponent": opponent_type, **group,
                            "all_ai_moves_mirrored": int(all(r["mirror_moves"] == r["ai_moves"] for r in rows))})
        write_csv(RESULTS_DIR / "exp2_odd_summary.csv", summary)

    plt = try_import_plt()
    if plt is not None:
        labels = [f"{w}x{h}" for w, h in EXP2_LARGE]
        fig, ax = plt.subplots(figsize=(8.2, 4.8))
        for offset, opponent, color in [(-.19, "random", "#1f3a5f"), (.19, "negamax_seeded_opening", "#b84a62")]:
            rates = [next(r["win_rate_pct"] for r in summary if r["board"] == b and r["opponent"] == opponent) for b in labels]
            ax.bar([i+offset for i in range(len(labels))], rates, .36, color=color, label="Slučajni" if opponent == "random" else "Negamax (slučajno otvaranje)")
        ax.set_xticks(range(len(labels)), labels)
        ax.set_ylim(0, 105)
        ax.set_ylabel("Stopa pobjeda AI kao P1 (%)")
        ax.set_title("Neparne table: AI protiv dva tipa protivnika")
        ax.legend()
        fig.tight_layout()
        fig.savefig(RESULTS_DIR / "exp2_odd_wins.png", dpi=160)
        plt.close(fig)


class VariedOpeningNegamax(NegamaxAgent):
    """Prvi odgovor je slučajan, zatim protivnik koristi Negamax."""
    def __init__(self, seed: int, **kwargs) -> None:
        super().__init__(**kwargs)
        self.opening_random = SeededRandomAgent(seed)

    def choose_move(self, board: TribaBoard):
        if len(board.moves) == 1:
            t0 = time.perf_counter()
            move = self.opening_random.choose_move(board)
            return move, SearchStats(
                elapsed_ms=(time.perf_counter() - t0) * 1000,
                stop_reason="seeded_opening",
            )
        return super().choose_move(board)


def run_exp3(
    games_per_setting: int,
    time_limit_s: float | None,
    opening_moves: int,
    base_seed: int,
    node_limit: int | None = None,
) -> None:
    if games_per_setting < 2 or games_per_setting % 2 != 0:
        raise ValueError("Broj partija za exp3 mora biti paran broj >= 2.")
    if opening_moves < 0:
        raise ValueError("Broj pocetnih poteza za exp3 mora biti >= 0.")
    if (RESULTS_DIR / "exp3_depth_games.csv").exists():
        raise FileExistsError("Rezultati exp3 već postoje. Izaberi novi --output-dir.")

    boards = [(6, 6), (10, 10)]
    depths = [1, 2, 3, 4]
    positions_per_board = games_per_setting // 2

    pos_rows: list[dict] = []
    game_rows: list[dict] = []
    summary_rows: list[dict] = []

    print(
        f"\n=== Eksperiment 3: Uticaj dubine pretrage (dubine 1-4, {positions_per_board} pozicija x 2 uloge = {games_per_setting} partija/postavci, "
        f"opening_moves={opening_moves}, {time_label(time_limit_s)}, seed={base_seed}) ==="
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
                node_limit=node_limit,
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
            total_search_moves = sum(r["ai_search_moves"] for r in subset)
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
                "avg_ai_depth": round((total_ai_depth / total_search_moves) if total_search_moves else 0.0, 2),
                "full_depth_pct": round((total_full_depth / total_search_moves) * 100.0, 2) if total_search_moves else 0.0,
                "avg_game_moves": round(sum(r["total_moves"] for r in subset) / games_per_setting, 2),
                "time_limit_s": time_limit_s,
                "node_limit": node_limit,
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
    parser.add_argument("--output-dir", type=Path, default=RESULTS_DIR)
    parser.add_argument("--resume", action="store_true", help="Nastavi exp1 s istim postavkama.")
    parser.add_argument("--exp1-games", type=int, default=1000)
    parser.add_argument("--exp1-boards", nargs="+", choices=["6x6", "10x10", "20x20"], default=["6x6", "10x10", "20x20"])
    parser.add_argument("--time-limit", type=float, default=0.1, help="Sekunde po potezu; 0 isključuje vremenski limit.")
    parser.add_argument("--node-limit", type=int, default=None, help="Maksimalan broj pregledanih čvorova po AI potezu.")
    parser.add_argument("--max-depth", type=int, default=4)
    parser.add_argument("--exp2-depth", type=int, default=3)
    parser.add_argument("--exp2-games", type=int, default=10, help="Broj partija po velikoj neparnoj tabli i tipu protivnika.")
    parser.add_argument("--exp2-time-limit", type=float, default=0.1)
    parser.add_argument("--exp3-games", type=int, default=40)
    parser.add_argument("--exp3-time-limit", type=float, default=0.25)
    parser.add_argument("--exp3-opening-moves", type=int, default=2)
    args = parser.parse_args()
    if args.resume and args.only != "exp1":
        parser.error("--resume je dostupan samo uz --only exp1.")
    if min(args.time_limit, args.exp2_time_limit, args.exp3_time_limit) < 0:
        parser.error("Vremenski limit mora biti >= 0.")
    if args.node_limit is not None and args.node_limit < 1:
        parser.error("Broj čvorova mora biti pozitivan.")
    if args.max_depth < 1 or args.exp2_depth < 1:
        parser.error("Dubina mora biti pozitivna.")
    if len(set(args.exp1_boards)) != len(args.exp1_boards):
        parser.error("Dimenzije za exp1 ne mogu se ponavljati.")
    return args


def main() -> None:
    global RESULTS_DIR
    args = parse_args()
    RESULTS_DIR = args.output_dir.resolve()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    t_start = time.perf_counter()

    boards = [tuple(map(int, value.split("x"))) for value in args.exp1_boards]
    if args.only in ("all", "exp1"):
        run_exp1(args.exp1_games, args.time_limit or None, args.max_depth, args.seed,
                 args.node_limit, boards, args.resume)
    if args.only in ("all", "exp2"):
        run_exp2(args.exp2_depth, args.seed, args.exp2_games, args.exp2_time_limit or None, args.node_limit)
    if args.only in ("all", "exp3"):
        run_exp3(args.exp3_games, args.exp3_time_limit or None, args.exp3_opening_moves,
                 args.seed, args.node_limit)

    meta = {
        **{k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()},
        "exp3_depths": [1, 2, 3, 4],
        "source_sha256": source_fingerprint(),
        "python_version": sys.version.split()[0],
        "platform": platform.platform(),
        "elapsed_total_s": round(time.perf_counter() - t_start, 2),
        "exact_command": "python -m src.experiments " + " ".join(sys.argv[1:]),
    }
    write_json(RESULTS_DIR / f"run_metadata_{args.only}.json", meta)
    print(f"\nZavršeno za {meta['elapsed_total_s']:.2f} s. Fajlovi: {RESULTS_DIR}")


if __name__ == "__main__":
    main()
