
import shogi
import time

from shogi_game import ShogiGame
from ai import choose_move, evaluate_position
from opponents import random_move, greedy_move


MAX_TURNS = 200


def display_board(state):
    print("\n    9  8  7  6  5  4  3  2  1")
    print("   ---------------------------")

    rows = str(state).splitlines()

    for i, row in enumerate(rows[:9]):
        print(f"{chr(97 + i)} | {row}")

    print("\nPieces in hand:")

    for color in [shogi.BLACK, shogi.WHITE]:
        name = "Black" if color == shogi.BLACK else "White"

        pieces = []

        for piece_type, count in state.pieces_in_hand[color].items():
            symbol = shogi.Piece(piece_type, color).symbol()
            pieces.append(f"{symbol} x{count}")

        print(f"{name}: {', '.join(pieces) or 'None'}")


def human_move(state):

    while True:
        user_input = input("Enter your move (USI): ").strip()

        try:
            move = shogi.Move.from_usi(user_input)

            if move in state.legal_moves:
                return move

            print("Illegal move. Try again.")

        except ValueError:
            print("Invalid move format. Try again.")


def play_game(mode, depth):

    game = ShogiGame()
    state = game.initial

    turn_count = 0
    ai_moves = 0
    total_nodes = 0
    total_search_time = 0

    start_time = time.perf_counter()

    while not game.terminal_test(state) and turn_count < MAX_TURNS:

        display_board(state)

        player = state.turn
        player_name = "Black" if player == shogi.BLACK else "White"

        print(f"\nTurn {turn_count + 1}: {player_name}")
        print("Evaluation:", evaluate_position(state, shogi.BLACK))

        if mode == 1 and player == shogi.BLACK:

            move = human_move(state)

        elif mode == 2 and player == shogi.WHITE:

            move = random_move(state)
            print("Random opponent:", move.usi())

        elif mode == 3 and player == shogi.WHITE:

            move = greedy_move(state)
            print("Greedy opponent:", move.usi())

        else:

            print("AI is thinking...")

            move, stats = choose_move(
                game,
                state,
                depth=depth
            )

            if move is None:
                break

            ai_moves += 1
            total_nodes += stats["nodes"]
            total_search_time += stats["time"]

            print("AI selected:", move.usi())
            print("Nodes explored:", stats["nodes"])
            print(f"Search time: {stats['time']:.4f} seconds")

        if move is None:
            break

        state = game.result(state, move)
        turn_count += 1

    display_board(state)

    print("\n================================")
    print("GAME OVER")
    print("================================")

    if state.is_fourfold_repetition():
        print("Result: Draw by repetition")

    elif game.terminal_test(state):

        winner = "White" if state.turn == shogi.BLACK else "Black"

        print("Winner:", winner)

    else:
        print("Result: Draw by move limit")

    print("\nGame statistics:")
    print("Total moves:", turn_count)
    print("AI moves:", ai_moves)
    print("Total nodes explored:", total_nodes)

    if ai_moves > 0:

        print(
            f"Average nodes per AI move: "
            f"{total_nodes / ai_moves:.2f}"
        )

        print(
            f"Average AI search time: "
            f"{total_search_time / ai_moves:.4f} seconds"
        )

    elapsed = time.perf_counter() - start_time

    print(f"Total game time: {elapsed:.2f} seconds")


def main():

    print("================================")
    print("CPSC 481 - Shogi AI")
    print("Minimax with Alpha-Beta Pruning")
    print("================================")

    print("\n1. Human vs. AI")
    print("2. AI vs. Random")
    print("3. AI vs. Greedy")
    print("4. AI vs. AI")

    try:
        mode = int(input("\nSelect game mode: "))

        if mode not in [1, 2, 3, 4]:
            print("Invalid game mode.")
            return

        depth = int(input("Enter search depth (1-3): "))

        if depth not in [1, 2, 3]:
            print("Invalid search depth.")
            return

    except ValueError:
        print("Please enter a valid number.")
        return

    play_game(mode, depth)


if __name__ == "__main__":
    main()
