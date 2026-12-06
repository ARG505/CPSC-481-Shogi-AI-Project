import copy
import time
from concurrent.futures import ThreadPoolExecutor
import pygame
import shogi
from ai import choose_move, evaluate_position
from shogi_game import ShogiGame
from opponents import random_move, greedy_move

WIDTH, HEIGHT = 1240, 840
CELL = 76

BX, BY = 45, 90
PX = 765
BG = (24, 28, 27)
PANEL = (36, 43, 40)
WHITE = (240, 237, 229)
MUTED = (163, 174, 166)
GREEN = (76, 120, 94)
WOOD = (222, 188, 135)
INK = (94, 65, 37)
GOLD = (207, 176, 112)
BORDER = (64, 76, 68)
PIECE_LIGHT = (249, 226, 183)
PIECE_DARK = (224, 191, 137)
SELECTED = (151, 181, 121)
LAST_MOVE = (239, 213, 144)
MAX_TURNS = 200
GAME_MODES = [
    "Human vs AI",
    "AI vs AI",
    "AI vs Random",
    "AI vs Greedy"
]

KANJI = {
    shogi.PAWN: "歩",
    shogi.LANCE: "香",
    shogi.KNIGHT: "桂",
    shogi.SILVER: "銀",
    shogi.GOLD: "金",
    shogi.BISHOP: "角",
    shogi.ROOK: "飛",
    shogi.KING: "王",
    shogi.PROM_PAWN: "と",
    shogi.PROM_LANCE: "杏",
    shogi.PROM_KNIGHT: "圭",
    shogi.PROM_SILVER: "全",
    shogi.PROM_BISHOP: "馬",
    shogi.PROM_ROOK: "龍"
}

HAND = [
    shogi.PAWN,
    shogi.LANCE,
    shogi.KNIGHT,
    shogi.SILVER,
    shogi.GOLD,
    shogi.BISHOP,
    shogi.ROOK
]

def search(board, depth, enchanced, strategy = "search"):

    if strategy == "search":

        return choose_move(
            ShogiGame(),
            board,
            depth = depth,
            enhanced = enchanced
        )

    start = time.perf_counter()

    if strategy == "random":
        move = random_move(board)

    elif strategy == "greedy":
        move = greedy_move(board)

    else:
        raise ValueError("Unknown opponent strategy")

    elapsed = time.perf_counter() - start

    return move, {
        "depth": None,
        "nodes": None,
        "time": elapsed
    }

class ShogiGUI:

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode(
            (WIDTH, HEIGHT)
        )

        pygame.display.set_caption("CPSC 481 Shogi AI")

        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("arial", 19)
        self.small = pygame.font.SysFont("arial", 16)
        self.title = pygame.font.SysFont("arial", 29, bold = True)
        path = pygame.font.match_font("meiryo,yugothic,msgothic,notosanscjkjp")
        self.kanji = bool(path)
        self.piece_font = pygame.font.Font(path, 37)
        self.executor = ThreadPoolExecutor(max_workers = 1)
        self.future = None
        self.generation = 0

        self.mode = 0
        self.depths = {
            shogi.BLACK: 2,
            shogi.WHITE: 2
        }
        self.evaluations = {
            shogi.BLACK: True,
            shogi.WHITE: True
        }
        self.reset()

    def reset(self):
        self.generation += 1

        self.game = ShogiGame()
        self.board = self.game.initial
        self.selected = None
        self.drop = None
        self.options = []
        self.promotion = []
        self.last = None
        self.stats = None
        self.total_nodes = 0
        self.total_time = 0
        self.ai_count = 0
        self.turns = 0
        self.started = False
        self.paused = False
        self.error = ""

        self.history = []

        self.player_stats = {
            shogi.BLACK: {
                "nodes": 0,
                "time": 0.0,
                "moves": 0
            },

            shogi.WHITE: {
                "nodes": 0,
                "time": 0.0,
                "moves": 0
            }
        }

    def text(self, value, x, y, font = None, color = WHITE):
        surface = (font or self.font).render(str(value), True, color)
        self.screen.blit(surface, (x, y))

    def button(self, rect, label, active = False):
        hovered = rect.collidepoint(pygame.mouse.get_pos())

        if active:
            color = GREEN

        elif hovered:
            color = (58, 71, 63)

        else:
            color = PANEL

        pygame.draw.rect(
            self.screen,
            color,
            rect,
            border_radius = 7
        )

        pygame.draw.rect(
            self.screen,
            GOLD if active else BORDER,
            rect,
            1,
            border_radius = 7
        )

        surface = self.small.render(label, True, WHITE)
        self.screen.blit(surface, surface.get_rect(center = rect.center))
        return rect

    def square(self, index):
        return pygame.Rect(
            BX + index % 9 * CELL,
            BY + index // 9 * CELL,
            CELL,
            CELL
        )

    def piece(self, kind, color, center, size = 60):
        title = pygame.Surface((80, 84), pygame.SRCALPHA)
        points = [
            (40, 4),
            (62, 19),
            (72, 77),
            (8, 77),
            (18, 19)
        ]

        inner_points = [
            (40, 8),
            (59, 22),
            (67, 71),
            (13, 71),
            (21, 22)
        ]

        shadow = [(x + 2, y + 3) for x, y in points]

        pygame.draw.polygon(title, (0, 0, 0, 65), shadow)
        pygame.draw.polygon(title, PIECE_DARK, points)
        pygame.draw.polygon(title, PIECE_LIGHT, inner_points)
        pygame.draw.polygon(title, INK, points, 1)

        if self.kanji:
            symbol = KANJI.get(kind, "?")
        else:
            symbol = shogi.Piece(kind, shogi.BLACK).symbol().upper()

        text_color = ((157, 39, 30) if kind >= shogi.PROM_PAWN else (43, 32, 22))
        label = self.piece_font.render(symbol, True, text_color)
        title.blit(label, label.get_rect(center = (40, 43)))
        if color == shogi.WHITE:
            title = pygame.transform.rotate(title, 180)

        title = pygame.transform.smoothscale(title, (size, size))
        self.screen.blit(title, title.get_rect(center = center))

    def over(self):
        
        return(self.board.is_game_over() or self.turns >= MAX_TURNS)

    def current_strategy(self):

        if self.board.turn == shogi.WHITE:

            if self.mode == 2:
                return "random"
            if self.mode == 3:
                return "greedy"

        return "search"

    def ai_turn(self):
        if self.mode == 0:
            return(self.board.turn == shogi.WHITE)
        return True

    def clear_selection(self):
        self.selected = None
        self.drop = None
        self.options = []   

    def apply (self, move):
        player = self.board.turn
        self.board = self.game.result(self.board, move)
        self.last = move
        self.turns += 1
        player_name = ("Black" if player == shogi.BLACK else "White")
        self.history.append(f"{self.turns}. {player_name}: {move.usi()}")
        self.clear_selection()
        self.promotion = []

    def update_ai(self):
        if self.future is not None and self.future.done():
            try:
                move, stats = self.future.result()

                valid_search = (
                    self.search_generation == self.generation
                    and self.started
                    and not self.over()
                    and not self.paused
                    and self.ai_turn()
                )

                if valid_search:
                    if(move is None or move not in self.board.legal_moves):
                        raise RuntimeError("AI has no legal moves")

                    player = self.board.turn
                    self.apply(move)
                    self.stats = stats
                    player_data = self.player_stats[player]
                    player_data["moves"] += 1
                    player_data["time"] += stats["time"]
                    if stats["nodes"] is not None:
                        player_data["nodes"] += stats["nodes"]
                        self.total_nodes += stats["nodes"]
                        self.total_time += stats["time"]
                        self.ai_count += 1

            except Exception as exc:
                if self.search_generation == self.generation:
                    self.error = str(exc)
                    self.paused = True

            self.future = None

        if (self.future is None and self.started and not self.over() and not self.paused and self.ai_turn() and not self.promotion):
            player = self.board.turn
            self.search_generation = self.generation
            self.future = self.executor.submit(search, copy.deepcopy(self.board), self.depths[player], self.evaluations[player], self.current_strategy())

    def draw_hand(self, color, y):
        name = ("Black" if color == shogi.BLACK else "White")
        self.text(name + " | Captured pieces", PX, y, self.small, MUTED)

        for i, kind in enumerate(HAND):
            count = self.board.pieces_in_hand[color].get(kind, 0)
            rect = pygame.Rect(PX + i * 49, y + 22, 45, 54)
            selected = (color == shogi.BLACK and self.drop == kind)
            pygame.draw.rect(self.screen, GREEN if selected else PANEL, rect, border_radius = 4)

            if count:
                self.piece(kind, color, (rect.centerx, rect.y + 19), 35)
                self.text("x" + str(count), rect.x + 12, rect.y + 35, self.small)

                if color == shogi.BLACK:
                    self.hand_buttons.append((rect, kind))

    def draw_board(self):
        board_size = CELL * 9
        frame = pygame.Rect(BX - 9, BY - 9, board_size + 18, board_size + 18)
        pygame.draw.rect(self.screen, (113, 79, 46), frame, border_radius = 4)

        for i in range (9):
            self.text(9 - i, BX + i * CELL + 32, BY - 32, self.small, MUTED)
            self.text(chr(97 + i), BX - 29, BY + i * CELL + 25, self.small, MUTED)

        destinations = {move.to_square for move in self.options}

        checked_king = None

        if self.board.is_check():
            checked_king = self.board.king_squares[self.board.turn]

        for i in range(81):
            rect = self.square(i)
            color = WOOD

            if self.last and i in (self.last.from_square, self.last.to_square):
                color = LAST_MOVE

            if i == self.selected:
                color = SELECTED

            if i == checked_king:
                color = (205, 105, 95)

            pygame.draw.rect(self.screen, color, rect)
            pygame.draw.rect(self.screen, INK, rect, 1)
            piece = self.board.piece_at(i)
            if piece:
                self.piece(piece.piece_type, piece.color, rect.center)

            if i in destinations:

                if piece:
                    pygame.draw.rect(self.screen, GREEN, rect.inflate(-6, -6), 4, border_radius = 4)

                else:
                    pygame.draw.circle(self.screen, GREEN, rect.center, 8)

        for row in [3, 6]:
            for col in [3, 6]:
                pygame.draw.circle(self.screen, INK, (BX + col * CELL, BY + row * CELL), 4)

    def draw_status(self):

        if self.over():

            if self.board.is_fourfold_repetition():
                status = "Draw by repitition."

            elif self.board.is_game_over():
                winner = ("White" if self.board.turn == shogi.BLACK else "Black")
                status = winner + " wins!"

            else:
                status = "Draw by move limit"

        elif not self.started:
            status = "Ready to play"

        elif self.paused:
            status = "Game paused"

        elif self.ai_turn():
            color = ("Black" if self.board.turn == shogi.BLACK else "White")
            status = color + " AI thinking..."

        else:
            status = "Your turn | Black"

        self.text(status, PX, 55, self.title)

        move_text = f"Moves: {self.turns}"

        if self.board.is_check():
            move_text += " | Check!"

        self.text(move_text, PX, 96, self.font, MUTED)

    def draw_settings(self):
        self.text("MATCH CONFIGURATION", PX, 132, self.small, GOLD)
        self.mode_button = self.button(pygame.Rect(PX, 158, 430, 38), GAME_MODES[self.mode])
        self.depth_buttons = []
        self.eval_buttons = []

        for index, player in enumerate([shogi.BLACK, shogi.WHITE]):
            y = 210 + index * 98
            name = ("Black" if player == shogi.BLACK else "White")
            is_human = (self.mode == 0 and player == shogi.BLACK)
            is_random = (self.mode == 2 and player == shogi.WHITE)
            is_greedy = (self.mode == 3 and player == shogi.WHITE)
            self.text(name, PX, y, self.font)
            if is_human:
                self.text("Human player", PX, y + 30, self.small, MUTED)
                continue
            if is_random or is_greedy:
                self.text("Random opponent" if is_random else "Greedy opponent", PX, y + 30, self.small, MUTED)
                continue
            for i in range(3):
                rect = pygame.Rect(PX + i * 52, y + 30, 46, 34)
                self.button(rect, str(i + 1), self.depths[player] == i +1)
                self.depth_buttons.append((rect, player, i + 1))
            evaluation = ("Enhanced" if self.evaluations[player] else "Material")
            rect = pygame.Rect(PX + 165, y + 30, 265, 34)
            self.button(rect, evaluation, self.evaluations[player])
            self.eval_buttons.append((rect, player))

    def draw_statistics(self):
        pygame.draw.rect(self.screen, PANEL, (PX, 405, 430, 156), border_radius = 8)
        self.text("SEARCH PERFORMANCE", PX + 14, 416, self.small, GOLD)
        self.text("Player", PX + 14, 446, self.small, MUTED)
        self.text("Nodes", PX + 145, 446, self.small, MUTED)
        self.text("Avg. time", PX + 290, 446, self.small, MUTED)

        for i, player in enumerate([shogi.BLACK, shogi.WHITE]):
            data = self.player_stats[player]
            name = ("Black" if player == shogi.BLACK else "White")
            average = (data["time"] / data["moves"] if data["moves"] > 0 else 0)

            y = 476 + i * 28
            self.text(name, PX + 14, y, self.small)
            uses_search = (not(self.mode == 0 and player == shogi.BLACK) and not (self.mode in [2, 3] and player == shogi.WHITE))
            nodes = (f"{data['nodes']:,}" if uses_search else "N/A")
            self.text(nodes, PX + 145, y, self.small)
            self.text(f"{average:.4f} s", PX + 290, y, self.small)

        if self.stats:
            self.text(f"Last decision: {self.stats['time']:.4f} s", PX + 14, 535, self.small, MUTED)

    def draw_promotion(self):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 170))
        self.screen.blit(overlay, (0, 0))
        pygame.draw.rect(self.screen, PANEL, (310, 290, 460, 150), border_radius = 10)
        self.text("Promote this piecee?", 420, 310, self.title)
        self.yes = self.button(pygame.Rect(355, 370, 195, 42), "Promote", True)
        self.no = self.button(pygame.Rect(550, 370, 195, 42), "Do not promote")

    def draw(self):
        self.screen.fill(BG)
        self.text("SHOGI", BX, 15, self.title, GOLD)
        self.text("AI", BX + 115, 17, self.small, MUTED)
        self.text("MINIMAX / ALPHA BETA PRUNING", PX, 20, self.small, GOLD)
        self.draw_board()
        self.draw_status()
        self.draw_settings()
        self.draw_statistics()
        self.hand_buttons = []

        self.draw_hand(shogi.WHITE, 575)
        self.draw_hand(shogi.BLACK, 655)

        if not self.started:
            start_label = "Start Game"

        elif self.over():
            start_label = "Play Again"

        elif self.paused:
            start_label = "Resume"

        else:
            start_label = "Pause"

        self.start_button = self.button(pygame.Rect(PX, 742, 210, 42), start_label, True)
        self.reset_button = self.button(pygame.Rect(PX + 220, 742, 210, 42), "New game")

        if not self.started:
            instruction = ("Conifigure your match config and select Start Game.")

        else:
            instruction = ("Select a piece, then a highlighted square.")

        self.text(instruction, BX, 792, self.small, MUTED)

        if self.started and not self.over():
            score = evaluate_position(self.board, shogi.BLACK)

            if score > 0:
                evaluation = f"Evaluation: Black +{score}"

            elif score < 0:
                evaluation = f"Evaluation: White +{abs(score)}"

            else:
                evaluation = "Evaluation: Even"

            self.text(evaluation, BX + 450, 792, self.small, GOLD)
        
        if self.last:
            self.text("Last move: " + self.last.usi(), PX, 795, self.small, MUTED)

        if self.error:
            self.text(self.error[:90], BX, 815, self.small, (255, 120, 120))

        if self.promotion:
            self.draw_promotion()

    def click(self, pos):
        if self.promotion:
            if(self.yes.collidepoint(pos) or self.no.collidepoint(pos)):
                promote = self.yes.collidepoint(pos)

                move = next(move for move in self.promotion if bool(move.promotion) == promote)
                self.apply(move)

            return

        if self.reset_button.collidepoint(pos):
            self.reset()
            return

        if self.start_button.collidepoint(pos):
            if self.over():
                self.reset()
                self.started = True

            elif not self.started:
                self.started = True
                self.paused = False

            else:
                self.paused = not self.paused
                self.generation += 1

            self.error = ""
            return

        if not self.started:

            if self.mode_button.collidepoint(pos):
                self.mode = (self.mode + 1) % len(GAME_MODES)
                self.clear_selection()
                return

            for rect, player, depth in self.depth_buttons:

                if rect.collidepoint(pos):
                    self.depths[player] = depth
                    return

            for rect, player in self.eval_buttons:

                if rect.collidepoint(pos):
                    self.evaluations[player] = (not self.evaluations[player])
                    return
                
            return

        if(self.over() or self.paused or self.ai_turn()):

            return

        for rect, kind in self.hand_buttons:

            if rect.collidepoint(pos):

                self.selected = None
                self.drop = kind
                self.options = [move for move in self.board.legal_moves if move.drop_piece_type == kind]
                return

        x, y = pos
        col = (x - BX) // CELL
        row = (y - BY) // CELL

        if not(0 <= row < 9 and 0 <= col < 9):
            return

        index = row * 9 + col

        matches = [move for move in self.options if move.to_square == index]

        if len(matches) > 1:

            self.promotion = matches

        elif matches:

            self.apply(matches[0])

        else:

            self.clear_selection()

            piece = self.board.piece_at(index)

            if (piece and piece.color == shogi.BLACK):

                self.selected = index

                self.options = [move for move in self.board.legal_moves if move.from_square == index]

    def run(self):
        running = True
        try:

            while running:
                self.update_ai()
                self.draw()

                for event in pygame.event.get():

                    if event.type == pygame.QUIT:
                        running = False

                    elif(event.type == pygame.MOUSEBUTTONDOWN and event.button == 1):
                        self.click(event.pos)
                        self.draw()

                pygame.display.flip()
                self.clock.tick(30)

        finally:
            self.executor.shutdown(wait = False, cancel_futures = True)
            pygame.quit()

if __name__ == "__main__":
    ShogiGUI().run()