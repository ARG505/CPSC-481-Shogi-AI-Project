import argparse
import csv
import random
import time
import shogi

from shogi_game import ShogiGame
from ai import choose_move
from opponents import random_move, greedy_move


MAX_TURNS = 200
SEED = 481

SEARCH_FILE = "search_benchmark.csv"
MATCH_FILE = "match_benchmark.csv"


# ==========================================
# EXPERIMENT 1: SEARCH PERFORMANCE
# ==========================================

def generate_positions():
    positions = []
    state = shogi.Board()

    rng = random.Random(SEED)

    positions.append(("Opening", state.sfen()))

    for turn in range(40):

        if state.is_game_over():
            break

        moves = list(state.legal_moves)
        move = rng.choice(moves)

        state.push(move)

        if turn + 1 in [10, 20, 30, 40]:

            if not state.is_game_over():
                positions.append((
                    f"After {turn + 1} moves",
                    state.sfen()
                ))

    return positions


def benchmark_search():

    positions = generate_positions()

    print("\n========================================")
    print("SEARCH PERFORMANCE BENCHMARK")
    print("========================================")

    results = []

    with open(SEARCH_FILE, "w", newline="") as file:

        writer = csv.writer(file)

        writer.writerow([
            "position",
            "evaluation",
            "depth",
            "selected_move",
            "nodes",
            "search_time"
        ])

        for enhanced in [False, True]:

            evaluation = (
                "Enhanced" if enhanced else "Material"
            )

            for depth in [1, 2, 3]:

                total_nodes = 0
                total_time = 0

                for name, sfen in positions:

                    game = ShogiGame()
                    state = shogi.Board(sfen)

                    move, stats = choose_move(
                        game,
                        state,
                        depth=depth,
                        enhanced=enhanced
                    )

                    if move not in state.legal_moves:
                        raise RuntimeError(
                            "AI returned an illegal move"
                        )

                    nodes = stats["nodes"]
                    elapsed = stats["time"]

                    total_nodes += nodes
                    total_time += elapsed

                    writer.writerow([
                        name,
                        evaluation,
                        depth,
                        move.usi(),
                        nodes,
                        round(elapsed, 6)
                    ])

                    file.flush()

                    print(
                        f"{evaluation:8} | "
                        f"Depth {depth} | "
                        f"{name:15} | "
                        f"Nodes: {nodes:8,} | "
                        f"Time: {elapsed:.4f}s",
                        flush=True
                    )

                count = len(positions)

                results.append({
                    "evaluation": evaluation,
                    "depth": depth,
                    "average_nodes": total_nodes / count,
                    "average_time": total_time / count
                })

    print("\n========================================")
    print("SEARCH BENCHMARK SUMMARY")
    print("========================================")

    print(
        f"{'Evaluation':12}"
        f"{'Depth':8}"
        f"{'Avg. Nodes':15}"
        f"{'Avg. Time':15}"
    )

    for result in results:

        print(
            f"{result['evaluation']:12}"
            f"{result['depth']:<8}"
            f"{result['average_nodes']:<15,.2f}"
            f"{result['average_time']:<15.4f}"
        )

    print(f"\nResults saved to {SEARCH_FILE}")


# ==========================================
# EXPERIMENT 2: FULL GAMEPLAY
# ==========================================

def select_move(game, state, strategy, depth):

    if strategy == "Material":

        return choose_move(
            game,
            state,
            depth=depth,
            enhanced=False
        )

    if strategy == "Enhanced":

        return choose_move(
            game,
            state,
            depth=depth,
            enhanced=True
        )

    start = time.perf_counter()

    if strategy == "Random":
        move = random_move(state)

    elif strategy == "Greedy":
        move = greedy_move(state)

    else:
        raise ValueError("Unknown strategy")

    elapsed = time.perf_counter() - start

    return move, {
        "nodes": None,
        "time": elapsed
    }


def play_match(
    black_strategy,
    white_strategy,
    black_depth=2,
    white_depth=2,
    seed=SEED
):

    random.seed(seed)

    game = ShogiGame()
    state = game.initial

    strategies = {
        shogi.BLACK: black_strategy,
        shogi.WHITE: white_strategy
    }

    depths = {
        shogi.BLACK: black_depth,
        shogi.WHITE: white_depth
    }

    statistics = {
        shogi.BLACK: {
            "moves": 0,
            "nodes": 0,
            "time": 0.0
        },
        shogi.WHITE: {
            "moves": 0,
            "nodes": 0,
            "time": 0.0
        }
    }

    turns = 0
    start = time.perf_counter()

    while (
        not state.is_game_over()
        and turns < MAX_TURNS
    ):

        player = state.turn

        move, stats = select_move(
            game,
            state,
            strategies[player],
            depths[player]
        )

        if move is None or move not in state.legal_moves:
            raise RuntimeError(
                "Opponent returned an invalid move"
            )

        player_stats = statistics[player]

        player_stats["moves"] += 1
        player_stats["time"] += stats["time"]

        if stats["nodes"] is not None:
            player_stats["nodes"] += stats["nodes"]

        state = game.result(state, move)
        turns += 1

        if turns % 20 == 0:

            elapsed = time.perf_counter() - start

            print(
                f"  Moves: {turns}/{MAX_TURNS} | "
                f"Elapsed: {elapsed:.1f}s",
                flush=True
            )

    if state.is_fourfold_repetition():

        winner = "Draw"
        winning_strategy = "Draw"
        reason = "Repetition"

    elif state.is_game_over():

        winning_color = (
            shogi.WHITE
            if state.turn == shogi.BLACK
            else shogi.BLACK
        )

        winner = (
            "Black"
            if winning_color == shogi.BLACK
            else "White"
        )

        winning_strategy = strategies[winning_color]
        reason = "Game over"

    else:

        winner = "Draw"
        winning_strategy = "Draw"
        reason = "Move limit"

    black = statistics[shogi.BLACK]
    white = statistics[shogi.WHITE]

    black_moves = max(black["moves"], 1)
    white_moves = max(white["moves"], 1)

    black_search = black_strategy in [
        "Material", "Enhanced"
    ]

    white_search = white_strategy in [
        "Material", "Enhanced"
    ]

    return {
        "black_strategy": black_strategy,
        "white_strategy": white_strategy,

        "black_depth": black_depth if black_search else "",
        "white_depth": white_depth if white_search else "",

        "winner": winner,
        "winning_strategy": winning_strategy,
        "reason": reason,
        "total_moves": turns,

        "black_moves": black["moves"],
        "white_moves": white["moves"],

        "black_nodes": black["nodes"] if black_search else "",
        "white_nodes": white["nodes"] if white_search else "",

        "black_avg_nodes": round(
            black["nodes"] / black_moves, 2
        ) if black_search else "",

        "white_avg_nodes": round(
            white["nodes"] / white_moves, 2
        ) if white_search else "",

        "black_avg_time": round(
            black["time"] / black_moves, 6
        ),

        "white_avg_time": round(
            white["time"] / white_moves, 6
        ),

        "total_game_time": round(
            time.perf_counter() - start, 4
        ),

        "seed": seed
    }


def benchmark_matches(games_per_pair):

    matchups = [
        ("Material", "Random"),
        ("Enhanced", "Random"),
        ("Material", "Greedy"),
        ("Enhanced", "Greedy"),
        ("Material", "Enhanced")
    ]

    results = []

    total_games = len(matchups) * games_per_pair

    game_number = 0

    print("\n========================================")
    print("GAMEPLAY BENCHMARK")
    print("========================================")

    with open(MATCH_FILE, "w", newline="") as file:

        writer = None

        for strategy_a, strategy_b in matchups:

            for match in range(games_per_pair):

                game_number += 1

                # Alternate colors between games.

                if match % 2 == 0:

                    black = strategy_a
                    white = strategy_b

                else:

                    black = strategy_b
                    white = strategy_a

                print(
                    f"\nGame {game_number}/{total_games}: "
                    f"{black} (Black) vs "
                    f"{white} (White)",
                    flush=True
                )

                result = play_match(
                    black,
                    white,
                    black_depth=2,
                    white_depth=2,
                    seed=SEED + match // 2
                )

                if writer is None:

                    writer = csv.DictWriter(
                        file,
                        fieldnames=list(result.keys())
                    )

                    writer.writeheader()

                writer.writerow(result)
                file.flush()

                results.append(result)

                print(
                    f"Winner: {result['winning_strategy']}"
                )

                print(
                    f"Result: {result['reason']}"
                )

                print(
                    f"Moves: {result['total_moves']}"
                )

                print(
                    f"Game time: "
                    f"{result['total_game_time']:.2f}s"
                )

    print("\n========================================")
    print("GAMEPLAY BENCHMARK SUMMARY")
    print("========================================")

    for strategy_a, strategy_b in matchups:

        wins_a = 0
        wins_b = 0
        draws = 0

        for result in results:

            participants = {
                result["black_strategy"],
                result["white_strategy"]
            }

            if participants != {strategy_a, strategy_b}:
                continue

            winner = result["winning_strategy"]

            if winner == strategy_a:
                wins_a += 1

            elif winner == strategy_b:
                wins_b += 1

            else:
                draws += 1

        print(
            f"{strategy_a} vs {strategy_b}: "
            f"{wins_a} wins, "
            f"{wins_b} losses, "
            f"{draws} draws "
            f"({strategy_a}'s perspective)"
        )

    print(f"\nResults saved to {MATCH_FILE}")


# ==========================================
# MAIN
# ==========================================

def main():

    parser = argparse.ArgumentParser(
        description="Shogi AI Benchmark Suite"
    )

    parser.add_argument(
        "experiment",
        choices=["search", "matches", "all"]
    )

    parser.add_argument(
        "--games",
        type=int,
        default=2,
        help="Number of games per matchup"
    )

    args = parser.parse_args()

    if args.games < 2 or args.games % 2 != 0:

        parser.error(
            "--games must be a positive even number "
            "of at least 2"
        )

    if args.experiment in ["search", "all"]:
        benchmark_search()

    if args.experiment in ["matches", "all"]:
        benchmark_matches(args.games)


if __name__ == "__main__":
    main()