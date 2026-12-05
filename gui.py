import copy
from concurrent.futures import ThreadPoolExecutor
import pygame
import shogi
from ai import choose_move
from shogi_game import ShogiGame

WIDTH, HEIGHT = 1080, 760
CELL = 70

BX, BY = 35, 75
PX = 690
BG = (27, 33, 40)
PANEL = (39, 48, 58)
WHITE = (239, 242, 245)
MUTED = (170, 184, 195)
GREEN = (65, 115, 91)
WOOD = (218, 178, 119)
INK = (80, 53, 31)
MAX_TURNS = 200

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

def search(board, depth, enchanced):

    return choose_move(
        ShogiGame(),
        board,
        depth = depth,
        enhanced = enchanced
    )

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
        self.piece_font = pygame.font.Font(path, 29)
        self.executor = ThreadPoolExecutor(max_workers = 1)
        self.future = None
        self.generation = 0

        self.depth = 2
        self.enhanced = True
        self.auto = False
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
        self.paused = False
        self.error = ""

    def text(self, value, x, y, font = None, color = WHITE):
        surface = (font or self.font).render(str(value), True, color)
        self.screen.blit(surface, (x, y))

    def button(self, rect, label, active = False):
        color = GREEN if active else (55, 67, 79)

        pygame.draw.rect(
            self.screen,
            color,
            rect,
            border_radius = 6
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
        title = pygame.Surface((64, 64), pygame.SRCALPHA)
        points = [
            (32, 3),
            (53, 17),
            (59, 60),
            (5, 60),
            (11, 17)
        ]

        pygame.draw.polygon(title, (248, 220, 171), points)
        pygame.draw.polygon(title, INK, points, 2)

        if self.kanji:
            symbol = KANJI.get(kind, "?")
        else:
            symbol = shogi.Piece(kind, shogi.BLACK).symbol().upper()

        if kind >= shogi.PROM_PAWN:
            text_color = (160, 35, 30)
        else:
            text_color = INK

        label = self.piece_font.render(symbol, True, text_color)
        title.blit(label, label.get_rect(center = (32, 35)))
        if color == shogi.WHITE:
            title = pygame.transform.rotate(title, 180)

        title = pygame.transform.smoothscale(title, (size, size))
        self.screen.blit(title, title.get_rect(center = center))

    def over(self):
        return(self.board.is_game_over() or self.turns >= MAX_TURNS)

    def ai_turn(self):
        return(self.auto or self.board.turn == shogi.WHITE)

    def clear_selection(self):
        self.selected = None
        self.drop = None
        self.options = []   

    def apply (self, move):
        self.board = self.game.result(self.board, move)
        self.last = move
        self.turns += 1
        self.clear_selection()
        self.promotion = []

    def update_ai(self):
        if self.future is not None and self.future.done():
            try:
                move, stats = self.future.result()

                valid_search = (
                    self.search_generation == self.generation
                    and not self.over()
                    and not self.paused
                    and self.ai_turn()
                )

                if valid_search:
                    if(move is None or move not in self.board.legal_moves):
                        raise RuntimeError("AI has no legal moves")

                    self.apply(move)
                    self.stats = stats
                    self.total_nodes += stats["nodes"]
                    self.total_time += stats["time"]
                    self.ai_count += 1

            except Exception as exc:
                if self.search_generation == self.generation:
                    self.error = str(exc)
                    self.paused = True

            self.future = None

        if (self.future is None and not self.over() and not self.paused and self.ai_turn() and not self.promotion):
            self.search_generation = self.generation
            self.future = self.executor.submit(search, copy.deepcopy(self.board), self.depth, self.enhanced)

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
        for i in range (9):
            self.text(9 - i, BX + i * CELL + 29, BY - 24, self.small, MUTED)
            self.text(chr(97 + i), BX - 20, BY + i * CELL + 25, self.small, MUTED)

        destinations = {move.to_square for move in self.options}

        for i in range(81):
            rect = self.square(i)
            color = WOOD

            if self.last and i in (self.last.from_square, self.last.to_square):
                color = (232, 204, 110)

            if i == self.selected:
                color = (143, 181, 119)

            pygame.draw.rect(self.screen, color, rect)
            pygame.draw.rect(self.screen, INK, rect, 1)
            piece = self.board.piece_at(i)
            if piece:
                self.piece(piece.piece_type, piece.color, rect.center)

            if i in destinations:

                if piece:
                    pygame.draw.rect(self.screen, GREEN, rect.inflate(-6, -6), 4)

                else:
                    pygame.draw.circle(self.screen, GREEN, rect.center, 8)

    def draw_status(self):

        if self.over():

            if self.board.is_fourfold_repetition():
                status = "Draw by repitition."

            elif self.board.is_game_over():
                winner = ("White" if self.board.turn == shogi.BLACK else "Black")
                status = winner + "wins!"

            else:
                status = "Draw by move limit"

        elif self.paused:
            status = "Paused"

        elif self.ai_turn():
            color = ("Black" if self.board.turn == shogi.BLACK else "White")
            status = color + "AI thinking..."

        else:
            status = "Your turn | Black"

        self.text(status, PX, 65, self.title)

        move_text = f"Moves: {self.turns}"

        if self.board.is_check():
            move_text += " | Check!"

        self.text(move_text, PX, 105)

    def draw_settings(self):
        self.text("Search depth", PX, 138, self.small, MUTED)
        self.depth_buttons = []

        for i in range(3):
            rect = pygame.Rect(PX + i * 116, 160, 108, 34)
            button = self.button(rect, str(i + 1), self.depth == i + 1)
            self.depth_buttons.append(button)

        evaluation = ("Enhanced" if self.enhanced else "Material")
        self.eval_button = self.button(pygame.Rect(PX, 207, 340, 35), "Evaluation: " + evaluation)
        mode = ("AI vs AI" if self.auto else "Human vs AI")
        self.mode_button = self.button(pygame.Rect(PX, 252, 340, 35), "Mode: " + mode)

    def draw_statistics(self):
        pygame.draw.rect(self.screen, PANEL, (PX, 303, 340, 160), border_radius = 8)
        self.text("AI SEARCH STATS", PX + 12, 314, self.small, MUTED)
        if self.stats:
            search_depth = self.stats.get("depth", self.depth)
            self.text(f"Last search: depth {search_depth}", PX + 12, 340, self.small)
            self.text(f"Nodes explored: {self.stats['nodes']:,}", PX + 12, 363)
            self.text(f"Decision time: {self.stats['time']:.4f} s", PX + 12, 388)
            self.text(f"Total nodes: {self.total_nodes:,}", PX + 12, 414, self.small)
            average = self.total_time / self.ai_count
            self.text(f"Average time: {average:.4f} s", PX + 12, 437, self.small)

        else:
            self.text("Waiting for first AI move", PX + 12, 350, self.small)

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
        self.text("SHOGI AI", BX, 12, self.title)
        self.text("Classical adversarial search", PX, 20, self.small, MUTED)
        self.draw_board()
        self.draw_status()
        self.draw_settings()
        self.draw_statistics()
        self.hand_buttons = []

        self.draw_hand(shogi.WHITE, 476)
        self.draw_hand(shogi.BLACK, 562)

        self.pause_button = self.button(pygame.Rect(PX, 650, 164, 42), "Resume" if self.paused else "Pause")

        self.reset_button = self.button(pygame.Rect(PX + 176, 650, 164, 42), "New game", True)
        self.text("Select a piece, then a highlighted square.", BX, 720, self.small, MUTED)
        if self.last:
            self.text("Last move: " + self.last.usi(), PX, 705, self.small)
        if self.error:
            self.text(self.error[:70], BX, 739, self.small, (255, 120, 120))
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

        if self.pause_button.collidepoint(pos):
            self.paused = not self.paused
            self.generation += 1
            self.error = ""
            return

        if self.eval_button.collidepoint(pos):
            self.enhanced = not self.enhanced
            self.generation += 1
            return

        if self.mode_button.collidepoint(pos):
            self.auto = not self.auto
            self.generation += 1
            self.clear_selection()
            return

        for i, rect in enumerate(self.depth_buttons):
            
            if rect.collidepoint(pos):
                self.depth = i + 1
                self.generation += 1
                return

        if (self.over() or self.paused or self.ai_turn()):
            return

        for rect, kind in self.hand_buttons:

            if rect.collidepoint(pos):
                self.selected = None
                self.drop = kind

                self.options = [
                    move
                    for move in self.board.legal_moves
                    if move.drop_piece_type == kind
                ]

                return

        x, y = pos
        col = (x - BX) // CELL
        row = (y - BY) // CELL

        if not (0 <= row < 9 and 0 <= col < 9):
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
            if piece and piece.color == shogi.BLACK:

                self.selected = index
                self.options = [
                    move
                    for move in self.board.legal_moves
                    if move.from_square == index
                ]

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