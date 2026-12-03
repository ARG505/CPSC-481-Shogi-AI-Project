import shogi
import time

from aima.games import alpha_beta_cutoff_search

PIECE_VALUES = {
    shogi.PAWN: 100,
    shogi.LANCE: 300,
    shogi.KNIGHT: 350,
    shogi.SILVER: 450,
    shogi.GOLD: 550,
    shogi.BISHOP: 800,
    shogi.ROOK: 1000,
    shogi.KING: 20000,

    shogi.PROM_PAWN: 550,
    shogi.PROM_LANCE: 550,
    shogi.PROM_KNIGHT: 550,
    shogi.PROM_SILVER: 550,
    shogi.PROM_BISHOP: 1100,
    shogi.PROM_ROOK: 1300,
}

MATE_SCORE = 1000000

def evaluate_board(state, player):
    if state.is_fourfold_repetition():
        return 0

    if state.is_game_over():
        if state.turn == player:
            return -MATE_SCORE
        return MATE_SCORE

    score = 0

    for square in range(81):
        piece = state.piece_at(square)

        if piece is None:
            continue

        value = PIECE_VALUES[piece.piece_type]

        if piece.color == player:
            score += value
        else:
            score -= value

    for color in [shogi.BLACK, shogi.WHITE]:
        for piece_type, count in state.pieces_in_hand[color].items():
            value = PIECE_VALUES[piece_type] * count

            if color == player:
                score += value
            else:
                score -= value

    return score

def choose_move(game, state, depth = 2):
    if depth < 1:
        raise ValueError("Depth must be at least 1")

    player = game.to_move(state)

    game.reset_statistics()

    start = time.perf_counter()

    move = alpha_beta_cutoff_search(
        state,
        game,
        d = depth,
        cutoff_test = lambda s, d: (d >= depth or game.terminal_test(s)),
        eval_fn = lambda s: evaluate_board(s, player)
    )

    elapsed = time.perf_counter() - start

    statistics = {
        "depth": depth,
        "nodes": game.nodes_explored,
        "time": elapsed
    }

    return move, statistics