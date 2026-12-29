
from itertools import combinations
import csv
import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src import experiments as exp
from src.agents import NegamaxAgent, MATE_THRESHOLD
from src.board import TribaBoard
from src.candidates import (
    CandidateInfo, active_points_within_limit,
    generate_all_legal_moves, generate_radar_candidates,
)
from src.evaluator import evaluate_position


class RevisionTests(unittest.TestCase):
    def test_evaluation_weights(self):
        board = TribaBoard(3, 3)
        self.assertEqual(evaluate_position(board, [CandidateInfo((0, 1, 3), 2, True, False, 0)]), 54)
        self.assertEqual(evaluate_position(board, []), -450)

    def test_generators_match_independent_legal_moves(self):
        for removed in (set(), {(1, 0), (3, 3)}):
            with self.subTest(removed=removed):
                board = TribaBoard(4, 4, removed_points=removed)
                rng = random.Random(42)
                for _ in range(5):
                    expected = [
                        move for move in combinations(board.free_indices(), 3)
                        if board.validate_move(*move)[0]
                    ]
                    self.assertEqual(set(generate_all_legal_moves(board)), set(expected))
                    first = board.first_legal_move()
                    self.assertEqual(first is not None, bool(expected))
                    if first is not None:
                        self.assertIn(first, expected)
                    is_small, active = active_points_within_limit(board, 400)
                    self.assertTrue(is_small)
                    self.assertEqual(set(active), {i for m in expected for i in m})
                    candidates = generate_radar_candidates(board, max_moves=12)
                    self.assertEqual(bool(candidates), bool(expected))
                    self.assertTrue(all(c.move in expected for c in candidates))
                    if not expected:
                        break
                    board.apply_move(*rng.choice(expected))

    def test_timeout_never_mutates_board_or_returns_illegal(self):
        board = TribaBoard(20, 20)
        before = board.to_dict(), board.zobrist
        move, stats = NegamaxAgent(time_limit_s=0, use_mirror=False).choose_move(board)
        self.assertIsNotNone(move)
        self.assertTrue(board.validate_move(*move)[0])
        self.assertEqual(stats.stop_reason, "time_limit")
        self.assertTrue(stats.fallback_used)
        self.assertEqual((board.to_dict(), board.zobrist), before)

    def test_deterministic_node_budget(self):
        board = TribaBoard(6, 6)
        outcomes = []
        for _ in range(2):
            agent = NegamaxAgent(max_depth=4, time_limit_s=None, node_limit=12, use_mirror=False)
            move, stats = agent.choose_move(board)
            self.assertIsNotNone(move)
            self.assertTrue(board.validate_move(*move)[0])
            self.assertLessEqual(stats.nodes, 12)
            self.assertEqual(stats.stop_reason, "node_limit")
            outcomes.append((move, stats.score, stats.nodes, stats.completed_depth, stats.partial_root_moves))
        self.assertEqual(outcomes[0], outcomes[1])

    def test_exact_terminal_and_mate_without_mirror(self):
        board = TribaBoard(3, 3)
        agent = NegamaxAgent(max_depth=3, time_limit_s=None, use_mirror=False)
        move, stats = agent.choose_move(board)
        self.assertIsNotNone(move)
        self.assertGreater(stats.score, MATE_THRESHOLD)
        self.assertTrue(stats.endgame_exact and stats.endgame_solved)
        board.apply_move(*move)
        self.assertFalse(board.has_legal_move())
        move, stats = agent.choose_move(board)
        self.assertIsNone(move)
        self.assertLess(stats.score, -MATE_THRESHOLD)

    def test_mirror_opening_is_optimal_by_independent_oracle(self):
        for width, height in ((3, 3), (3, 4), (4, 3), (5, 3), (4, 5)):
            with self.subTest(width=width, height=height):
                board = TribaBoard(width, height)
                move, stats = NegamaxAgent().choose_move(board)
                self.assertTrue(stats.mirror_used)
                self.assertIsNotNone(move)
                board.apply_move(*move)
                before = board.to_dict(), board.zobrist
                self.assertFalse(exp.exact_can_win(board, {}))
                self.assertEqual((board.to_dict(), board.zobrist), before)

    def test_history_of_loss_can_be_replayed(self):
        board = TribaBoard(3, 3)
        p2 = NegamaxAgent(max_depth=1, time_limit_s=None)
        p1 = NegamaxAgent(max_depth=1, time_limit_s=None)
        row = exp.play_game(board, 2, p2, p1, 1)
        self.assertFalse(row["ai_won"])
        self.assertEqual(row["winner"], 1)
        moves = json.loads(row["move_history"])
        self.assertTrue(moves)
        for rec in moves:
            self.assertEqual(board.current_player, rec["player"])
            board.apply_move(*(board.index_of(*p) for p in rec["points"]))
        self.assertFalse(board.has_legal_move())
        self.assertEqual(3 - board.current_player, row["winner"])

    def test_exp1_checkpoint_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with patch.object(exp, "RESULTS_DIR", folder), patch.object(exp, "try_import_plt", return_value=None):
                kwargs = dict(games_per_board=2, time_limit_s=None, max_depth=1,
                              base_seed=2026, node_limit=4, boards=[(6, 6)])
                exp.run_exp1(**kwargs)
                path = folder / "exp1_ai_vs_random_games.csv"
                original = path.read_bytes()
                exp.run_exp1(**kwargs, resume=True)
                self.assertEqual(path.read_bytes(), original)
                with path.open(newline="", encoding="utf-8") as f:
                    rows = list(csv.DictReader(f))
                self.assertEqual(len(rows), 2)
                self.assertEqual({r["ai_role"] for r in rows}, {"P1", "P2"})
                with self.assertRaises(ValueError):
                    exp.run_exp1(**{**kwargs, "base_seed": 123}, resume=True)

    def test_exp2_records_both_opponents(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with patch.object(exp, "RESULTS_DIR", folder), patch.object(exp, "EXP2_SMALL", [(3, 3), (5, 3)]), patch.object(exp, "EXP2_LARGE", [(5, 5)]), patch.object(exp, "try_import_plt", return_value=None):
                exp.run_exp2(1, 2026, games_per_opponent=2, time_limit_s=None, node_limit=4)
                with (folder / "exp2_odd_exact.csv").open(newline="", encoding="utf-8") as f:
                    self.assertTrue(all(r["optimal_opening"] == "1" for r in csv.DictReader(f)))
                with (folder / "exp2_odd_games.csv").open(newline="", encoding="utf-8") as f:
                    rows = list(csv.DictReader(f))
                self.assertEqual(len(rows), 4)
                self.assertEqual({r["opponent"] for r in rows}, {"random", "negamax_seeded_opening"})
                self.assertTrue(all(r["ai_won"] == "1" and r["mirror_moves"] == r["ai_moves"] for r in rows))


if __name__ == "__main__":
    unittest.main()
