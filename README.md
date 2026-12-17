# CPSC-481-Shogi-AI-Project

Overview:
A Shogi AI implemented in Python using depth-limited adversarial search, alpha-beta pruning, and heuristic board evaluation. The project includes a Pygame interface, 
configurable search depth, and benchmarking against random and greedy opponents.

Installation:
Requires Python 3. install the libraries using:
pip install python-shogi pygame

Running the Project:
Graphical interface:
python gui.py

Command line interface:
python main.py

Benchmarking:
Run performance tests:
python benchmark.py

Benchmark results are exported to CSV files that contain the search times, explored nodes and match results.

## File Structure

- main.py - Command-line interface and game execution.
- gui.py - Pygame graphical user interface.
- ai.py - AI move selection and heuristic evaluation.
- games.py - Alpha-beta pruning and adversarial search.
- shogi_game.py - Shogi game representation.
- opponents.py - Random and greedy baseline opponents.
- benchmark.py - Search and match performance testing.
- search_benchmark.csv - Search performance results.
- match_benchmark.csv - Match evaluation results.
- README.md - Project documentation.

References:
AIMA Python - Alpha beta pruning search algorithm
Python-shogi - Shogi rules and board representation
Pygame - Graphical user interface
