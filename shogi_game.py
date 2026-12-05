import copy
import shogi

from aima.games import Game

class ShogiGame(Game):
    def __init__(self):
        self.initial = shogi.Board()
        self.nodes_explored = 0

    def actions(self, state):
        moves = list(state.legal_moves)

        def move_priority(move):
            score = 0

            captured_piece = state.piece_at(move.to_square)

            if captured_piece is not None:
                score += 1000

            if move.promotion:
                score += 500
                
            return score

        moves.sort(key = move_priority, reverse = True)

        return moves

    def result(self, state, move):
        new_state = copy.deepcopy(state)
        new_state.push(move)

        self.nodes_explored += 1

        return new_state

    def utility(self, state, player):
        if state.is_fourfold_repetition():
            return 0

        if state.is_game_over():
            if state.turn == player:
                return -1
            return 1

        return 0

    def terminal_test(self, state):
        return state.is_game_over()

    def to_move(self, state):
        return state.turn

    def display(self, state):
        print(state)

    def reset_statistics(self):
        self.nodes_explored = 0