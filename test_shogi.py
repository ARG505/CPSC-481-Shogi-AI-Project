import unittest
import shogi

from shogi_game import ShogiGame
from ai import choose_move, evaluate_board, evaluate_position, PIECE_VALUES
from opponents import random_move, greedy_move

class TestShogiAI(unittest.TestCase):
    def setUp(self):
        self.game = ShogiGame()
        self.state = self.game.initial

    def test_initial_board(self):
        self.assertEqual(self.state.turn, shogi.BLACK)
        self.assertEqual(len(self.game.actions(self.state)), 30)

    def test_initial_evaluation(self):
        self.assertEqual(evaluate_board(self.state, shogi.BLACK), 0)
        self.assertEqual(evaluate_board(self.state, shogi.WHITE), 0)

    def test_legal_move(self):
        move = shogi.Move.from_usi("7g7f")
        self.assertIn(move, self.game.actions(self.state))

    def test_illegal_move(self):
        move = shogi.Move.from_usi("7g7e")
        self.assertNotIn(move, self.game.actions(self.state))

    def test_board_transition(self):
        move = shogi.Move.from_usi("7g7f")
        new_state = self.game.result(self.state, move)

        self.assertEqual(new_state.turn, shogi.WHITE)
        self.assertIsNone(new_state.piece_at(shogi.SQUARE_NAMES.index("7g")))
        self.assertIsNotNone(new_state.piece_at(shogi.SQUARE_NAMES.index("7f")))

    def test_board_independence(self):
        original = self.state.sfen()

        move = shogi.Move.from_usi("7g7f")
        self.game.result(self.state, move)

        self.assertEqual(self.state.sfen(), original)

    def test_random_opponent(self):
        move = random_move(self.state)
        self.assertIn(move, self.state.legal_moves)

    def test_greedy_opponent(self):
        move = greedy_move(self.state)
        self.assertIn(move, self.state.legal_moves)

    def test_ai_depth_one(self):
        move, states = choose_move(self.game, self.state, depth = 1)

        self.assertIn(move, self.state.legal_moves)
        self.assertGreater(states["nodes"], 0)

    def test_ai_depth_two(self):
        move, states = choose_move(self.game, self.state, depth = 2)

        self.assertIn(move, self.state.legal_moves)
        self.assertGreater(states["nodes"], 0)

    def test_ai_depth_three(self):
        move, states = choose_move(self.game, self.state, depth = 3)

        self.assertIn(move, self.state.legal_moves)
        self.assertGreater(states["nodes"], 0)

    def test_search_board_independence(self):
        original = self.state.sfen()

        choose_move(self.game, self.state, depth = 2)

        self.assertEqual(self.state.sfen(), original)

    def test_capture(self):
        state = shogi.Board("4k4/9/9/9/4p4/4P4/9/9/4K4 b - 1")

        move = shogi.Move.from_usi("5f5e")

        self.assertIn(move, state.legal_moves)

        new_state = self.game.result(state, move)

        self.assertEqual(new_state.pieces_in_hand[shogi.BLACK][shogi.PAWN], 1)

    def test_piece_drop(self):
        state = shogi.Board("4k4/9/9/9/9/9/9/9/4K4 b P 1")

        move = shogi.Move.from_usi("P*5e")

        self.assertIn(move, state.legal_moves)

        new_state = self.game.result(state, move)

        piece = new_state.piece_at(shogi.SQUARE_NAMES.index("5e"))

        self.assertEqual(piece.piece_type, shogi.PAWN)
        self.assertEqual(piece.color, shogi.BLACK)

        self.assertEqual(new_state.pieces_in_hand[shogi.BLACK].get(shogi.PAWN, 0), 0)

    def test_promotion(self):
        state = shogi.Board("4k4/9/9/4P4/9/9/9/9/4K4 b - 1")

        move = shogi.Move.from_usi("5d5c+")

        self.assertIn(move, state.legal_moves)

        new_state = self.game.result(state, move)

        piece = new_state.piece_at(shogi.SQUARE_NAMES.index("5c"))

        self.assertEqual(piece.piece_type, shogi.PROM_PAWN)

    def test_evaluation_perspective(self):
        state = shogi.Board("4k4/9/9/9/4P4/9/9/9/4K4 b - 1")

        self.assertEqual(
            evaluate_board(state, shogi.BLACK),
            PIECE_VALUES[shogi.PAWN]
        )

        self.assertEqual(
            evaluate_board(state, shogi.WHITE),
            -PIECE_VALUES[shogi.PAWN]
        )

    def test_hand_evaluation(self):
        state = shogi.Board("4k4/9/9/9/9/9/9/9/4K4 b R 1")

        self.assertEqual(
            evaluate_board(state, shogi.BLACK),
            PIECE_VALUES[shogi.ROOK]
        )

    def test_greedy_capture(self):
        state = shogi.Board("4k4/9/9/9/4p4/4P4/9/9/4K4 b - 1")

        move = greedy_move(state)

        self.assertEqual(move.usi(), "5f5e")

    def test_checkmate(self):
        state = shogi.Board("4k4/3GRG3/9/9/9/9/9/9/4K4 w - 1")

        self.assertTrue(state.is_checkmate())
        self.assertTrue(self.game.terminal_test(state))

        self.assertEqual(self.game.utility(state, shogi.BLACK), 1)
        self.assertEqual(self.game.utility(state, shogi.WHITE), -1)

    def test_enhanced_initial_evaluation(self):
        self.assertEqual(evaluate_position(self.state, shogi.BLACK), 0)
        self.assertEqual(evaluate_position(self.state, shogi.WHITE), 0)

    def test_enhanced_perspective(self):
        state = shogi.Board("4k4/9/9/9/4P4/9/9/9/4K4 b - 1")

        black_score = evaluate_position(state, shogi.BLACK)
        white_score = evaluate_position(state, shogi.WHITE)

        self.assertEqual(black_score, -white_score)

    def test_pawn_advancement(self):
        state_one = shogi.Board("4k4/9/9/9/9/9/4P4/9/4K4 b - 1")

        state_two = shogi.Board("4k4/9/9/9/4P4/9/9/9/4K4 b - 1")

        self.assertGreater(
            evaluate_position(state_two, shogi.BLACK),
            evaluate_position(state_one, shogi.BLACK)
        )

    def test_original_ai(self):
        move, stats = choose_move(
            self.game,
            self.state,
            depth = 2,
            enhanced = False
        )

        self.assertIn(move, self.state.legal_moves)
        self.assertGreater(stats["nodes"], 0)

if __name__ == "__main__":
    unittest.main()