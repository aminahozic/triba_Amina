from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import median
import time

from src.board import TribaBoard
from src.candidates import active_points_within_limit, generate_all_legal_moves
from src.analyze_losses import can_win_small


def points_json(board, move):
    return json.dumps([board.point_of(i) for i in move], ensure_ascii=False)


def alternative(board, active, memo):
    """Pronalazi konkretan pobjednički potez u tačno analiziranoj poziciji."""
    for move in generate_all_legal_moves(board, [i for i in active if board.is_free(i)]):
        board.apply_move(*move, validate=True)
        try:
            opponent_wins = can_win_small(board, active, memo)
        finally:
            board.undo_move()
        if not opponent_wins:
            return points_json(board, move)
    return ""


def examine_loss(row, max_active, lookback):
    width, height = map(int, row["board"].split("x"))
    board = TribaBoard(width, height)
    ai = int(row["ai_role"][1])
    history = json.loads(row["move_history"])
    assert len(history) == int(row["total_moves"]), "Pogrešan broj poteza."
    ai_turns = [i for i, rec in enumerate(history, 1) if rec["player"] == ai]
    assert len(ai_turns) == int(row["ai_moves"]), "Pogrešan broj AI poteza."
    examined = set(ai_turns if lookback == 0 else ai_turns[-lookback:])
    key = {k: row[k] for k in ("board", "ai_role", "game_idx", "game_seed")}
    details = []

    for number, rec in enumerate(history, 1):
        if board.current_player != rec["player"]:
            raise ValueError(f"Neispravan redoslijed igrača, potez {number}.")
        if any(not (0 <= x < width and 0 <= y < height) for x, y in rec["points"]):
            raise ValueError(f"Koordinate izvan table, potez {number}.")
        move = tuple(sorted(board.index_of(x, y) for x, y in rec["points"]))
        before_wins = None
        active = []
        memo = {}
        free_count = len(board.free_indices()) if number in examined else None
        small = False
        if number in examined:
            small, active = active_points_within_limit(board, max_active)
            if small:
                before_wins = can_win_small(board, active, memo)

        board.apply_move(*move, validate=True)
        if number not in examined:
            continue

        status = "PREVELIKA_ZA_TACNU_PRETRAGU"
        winning_alternative = ""
        opponent_wins = None
        if small:
            opponent_wins = can_win_small(board, active, memo)
            if before_wins and opponent_wins:
                status = "PROPUSTEN_POBJEDNICKI_POTEZ"
                board.undo_move()
                winning_alternative = alternative(board, active, memo)
                if not winning_alternative:
                    raise RuntimeError("Oracle nije pronašao očekivanu pobjedničku alternativu.")
                board.apply_move(*move, validate=True)
            elif before_wins:
                status = "ZADRZANA_POBJEDNICKA_POZICIJA"
            else:
                if not opponent_wins:
                    raise RuntimeError("Nekonzistentan rezultat potpune pretrage.")
                status = "VEC_GUBITNICKA_POZICIJA"

        details.append({
            **key,
            "move_number": number,
            "free_points": free_count,
            "active_points": len(active) if small else "",
            "ai_can_win_before": int(before_wins) if before_wins is not None else "",
            "opponent_can_win_after": int(opponent_wins) if opponent_wins is not None else "",
            "status": status,
            "played_move": points_json(board, move),
            "winning_alternative": winning_alternative,
        })

    if board.has_legal_move() or 3 - board.current_player != int(row["winner"]):
        raise ValueError("Konačno stanje nije u skladu s evidentiranim pobjednikom.")
    if board.current_player != ai:
        raise ValueError("Evidentirani poraz ne odgovara igraču na potezu.")

    exact = [d for d in details if d["status"] != "PREVELIKA_ZA_TACNU_PRETRAGU"]
    missed = [d for d in exact if d["status"] == "PROPUSTEN_POBJEDNICKI_POTEZ"]
    last = details[-1] if details else None
    if missed:
        diagnosis = "DOKAZAN_PROPUST_POBJEDNICKOG_POTEZA"
        description = (
            "Potpuna pretraga pokazuje da je AI imao pobjednički potez, "
            "ali je odabrao potez koji protivniku daje pobjedničku strategiju."
        )
    elif not exact:
        diagnosis = "UZROK_NIJE_DOKAZAN"
        description = "U pregledanim potezima nije bilo dovoljno male pozicije za tačnu pretragu."
    elif last and last["status"] == "VEC_GUBITNICKA_POZICIJA":
        diagnosis = "ZAVRSNICA_VEC_GUBITNICKA"
        description = (
            "Posljednji AI potez je odigran iz matematički gubitničke pozicije; "
            "raniji uzrok nije dokazan."
        )
    else:
        diagnosis = "UZROK_NIJE_DOKAZAN"
        description = "U tačno analiziranom dijelu nije potvrđen propušten pobjednički potez."

    result = {
        **key,
        "winner": row["winner"],
        "total_moves": len(history),
        "ai_moves": row["ai_moves"],
        "avg_ai_depth": row["avg_ai_depth"],
        "zero_depth_moves": row["zero_depth_moves"],
        "fallback_moves": row["fallback_moves"],
        "max_ai_time_ms": row["max_ai_time_ms"],
        "history_validated": 1,
        "final_free_points": len(board.free_indices()),
        "last_opponent_move": json.dumps(history[-1]["points"]) if history else "",
        "ai_moves_selected": len(details),
        "ai_moves_exactly_checked": len(exact),
        "proven_missed_wins": len(missed),
        "first_proven_missed_move_number": missed[0]["move_number"] if missed else "",
        "winning_alternative": missed[0]["winning_alternative"] if missed else "",
        "diagnosis": diagnosis,
        "description": description,
    }
    return result, details


def write_rows(path, rows, fields):
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_timing_and_search(out, rows, budget_ms):
    groups = defaultdict(list)
    for row in rows:
        groups[(row["board"], row["ai_role"], row["ai_won"])].append(row)
    summary = []
    for (board, role, won), subset in sorted(groups.items()):
        ai_moves = sum(int(r["ai_moves"]) for r in subset)
        searches = sum(int(r["ai_search_moves"]) for r in subset)
        seconds = sum(float(r["game_time_s"]) for r in subset)
        summary.append({
            "board": board, "ai_role": role, "outcome": "win" if won == "1" else "loss",
            "games": len(subset),
            "avg_completed_depth": round(sum(int(r["ai_depth_sum"]) for r in subset) / searches, 3) if searches else "",
            "zero_depth_pct": round(sum(int(r["zero_depth_moves"]) for r in subset) / searches * 100, 2) if searches else "",
            "fallback_pct": round(sum(int(r["fallback_moves"]) for r in subset) / ai_moves * 100, 2) if ai_moves else "",
            "avg_ai_time_ms": round(sum(float(r["ai_time_ms_total"]) for r in subset) / ai_moves, 2) if ai_moves else "",
            "median_game_avg_ai_ms": round(median(float(r["avg_ai_time_ms"]) for r in subset), 2),
            "wall_game_time_s": round(seconds, 2),
        })
    write_rows(out / "win_loss_search.csv", summary, [
        "board", "ai_role", "outcome", "games", "avg_completed_depth",
        "zero_depth_pct", "fallback_pct", "avg_ai_time_ms", "median_game_avg_ai_ms", "wall_game_time_s",
    ])
    # 10x budžet je indikativni prag, ne dokaz uspavljivanja ili greške.
    fields = ["board", "ai_role", "game_idx", "game_seed", "ai_won", "game_time_s", "max_ai_time_ms"]
    outliers = [{k: r[k] for k in fields} for r in rows if float(r["max_ai_time_ms"]) > 10 * budget_ms]
    outliers.sort(key=lambda r: float(r["max_ai_time_ms"]), reverse=True)
    write_rows(out / "timing_outliers.csv", outliers, fields)
    return len(outliers)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--output-dir", type=Path, default=None)
    parser.add_argument("--max-active", type=int, default=9)
    parser.add_argument("--lookback", type=int, default=3,
                        help="Broj posljednjih AI poteza za tačnu pretragu; 0 = svi AI potezi.")
    parser.add_argument("--limit-per-group", type=int, default=None,
                        help="Probni režim: analiziraj samo N poraza po tabli i ulozi.")
    parser.add_argument("--budget-ms", type=float, default=250)
    args = parser.parse_args()
    if not 3 <= args.max_active <= 12 or args.lookback < 0 or args.budget_ms <= 0:
        parser.error("max-active mora biti 3–12, lookback >= 0 i budget-ms > 0.")
    if args.limit_per_group is not None and args.limit_per_group < 1:
        parser.error("limit-per-group mora biti pozitivan.")

    with args.csv.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        parser.error("CSV ne sadrži partije.")
    keys = [(r["board"], r["ai_role"], r["game_idx"]) for r in rows]
    if len(set(keys)) != len(keys):
        parser.error("Pronađene su duplirane partije.")
    losses = [r for r in rows if r["ai_won"] == "0"]
    if not losses:
        print("Nema poraza.")
        return
    out = args.output_dir or args.csv.parent / "loss_analysis"
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        parser.error(f"Folder {out} nije prazan. Odaberi novi --output-dir.")
    outlier_count = write_timing_and_search(out, rows, args.budget_ms)
    counters = defaultdict(int)
    selected = []
    for r in losses:
        group = (r["board"], r["ai_role"])
        if args.limit_per_group is None or counters[group] < args.limit_per_group:
            selected.append(r)
            counters[group] += 1
    print(f"Partija: {len(rows)}, poraza: {len(losses)}, za analizu: {len(selected)}", flush=True)

    t0 = time.perf_counter()
    results = []
    loss_path, moves_path = out / "loss_games.csv", out / "loss_moves.csv"
    with loss_path.open("w", newline="", encoding="utf-8-sig") as f, moves_path.open("w", newline="", encoding="utf-8-sig") as m:
        loss_writer = move_writer = None
        for i, r in enumerate(selected, 1):
            result, details = examine_loss(r, args.max_active, args.lookback)
            results.append(result)
            if loss_writer is None:
                loss_writer = csv.DictWriter(f, fieldnames=list(result))
                loss_writer.writeheader()
            loss_writer.writerow(result)
            if details and move_writer is None:
                move_writer = csv.DictWriter(m, fieldnames=list(details[0]))
                move_writer.writeheader()
            if details:
                move_writer.writerows(details)
            f.flush()
            m.flush()
            if i == 1 or i % 25 == 0 or i == len(selected):
                print(f"Analizirano {i}/{len(selected)}; proteklo {time.perf_counter()-t0:.1f}s", flush=True)

    grouped = defaultdict(list)
    totals = defaultdict(int)
    for r in losses:
        totals[(r["board"], r["ai_role"])] += 1
    for r in results:
        grouped[(r["board"], r["ai_role"])].append(r)
    summary = []
    for (board, role), group in sorted(grouped.items()):
        summary.append({
            "board": board,
            "ai_role": role,
            "total_losses": totals[(board, role)],
            "analyzed_losses": len(group),
            "proven_missed_win_games": sum(r["diagnosis"] == "DOKAZAN_PROPUST_POBJEDNICKOG_POTEZA" for r in group),
            "already_losing_endgame_games": sum(r["diagnosis"] == "ZAVRSNICA_VEC_GUBITNICKA" for r in group),
            "cause_not_proven_games": sum(r["diagnosis"] == "UZROK_NIJE_DOKAZAN" for r in group),
            "exactly_checked_ai_moves": sum(r["ai_moves_exactly_checked"] for r in group),
            "proven_missed_moves": sum(r["proven_missed_wins"] for r in group),
        })
    write_rows(out / "loss_summary.csv", summary, list(summary[0]))
    metadata = {
        "source_csv": str(args.csv),
        "total_games": len(rows),
        "total_losses": len(losses),
        "analyzed_losses": len(results),
        "max_active": args.max_active,
        "lookback_ai_moves": args.lookback,
        "limit_per_group": args.limit_per_group,
        "timing_outlier_threshold_ms": 10 * args.budget_ms,
        "timing_outliers": outlier_count,
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "notes": "Sve odabrane historije su validirane. Uzrok poraza je dokazan samo kada potpuna pretraga utvrdi propušten pobjednički potez. Vrijeme i prosječna dubina su pokazatelji, ne dokaz uzroka poraza.",
    }
    (out / "analysis_metadata.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
    for r in summary:
        print(r["board"], r["ai_role"], "porazi:", r["analyzed_losses"],
              "dokazani propusti:", r["proven_missed_win_games"],
              "već gubitnička završnica:", r["already_losing_endgame_games"],
              "uzrok nije dokazan:", r["cause_not_proven_games"])
    print(f"Gotovo za {metadata['elapsed_s']} s. Rezultati: {out}")


if __name__ == "__main__":
    main()

