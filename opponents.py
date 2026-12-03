import random
import shogi

from ai import PIECE_VALUES

def random_move(state):
    moves = list(state.legal_moves)

    if not moves:
        return None

    return random.choice(moves)

def greedy_move(state):
    moves = list(state.legal_moves)

    if not moves:
        return None

    best_score = -1
    best_moves = []

    for move in moves:
        captured_piece = state.piece_at(move.to_square)

        score = 0

        if captured_piece is not None:
            score = PIECE_VALUES[captured_piece.piece_type]

        if score > best_score:
            best_score = score
            best_moves = [move]

        elif score == best_score:
            best_moves.append(move)

    return random.choice(best_moves)