"""Main game loop and event handling."""

from pathlib import Path
import time
from typing import Dict, Optional, Tuple

import pygame

import ai
from board import Board
from config import BLACK, BLOCKED, CENTER_POINT, EMPTY, FPS, MAX_BLOCKED_POINTS, WHITE
import notation
import rules
from models import Button, Move
from ui import UI


RECORD_PATH = Path(__file__).with_name("record.txt")


class Game:
    def __init__(self) -> None:
        self.ui = UI()
        self.board = Board()
        self.running = True
        self.started = False
        self.user_color: Optional[int] = None
        self.current_turn = BLACK
        self.moves: list[Move] = []
        self.blocked_points: set[Tuple[int, int]] = set()
        self.blocked_mode = False
        self.setup_complete = False
        self.game_over = False
        self.winner: Optional[int] = None
        self.ai_thinking = False
        self.ai_move_pending = False
        self.ai_last_elapsed: Optional[float] = None
        self.input_text = ""
        self.message = ""

    def run(self) -> None:
        while self.running:
            if self.started:
                buttons = self.ui.make_game_buttons(self.blocked_mode)
                self._handle_events(buttons)
                self.ui.draw_game_screen(
                    self.board.grid,
                    self.current_turn,
                    self.user_color or BLACK,
                    self.setup_complete,
                    self.game_over,
                    self.winner,
                    self.blocked_mode,
                    len(self.blocked_points),
                    self.moves,
                    self.input_text,
                    self.message,
                    self.ai_last_elapsed,
                    self.ai_thinking,
                    buttons,
                    pygame.mouse.get_pos(),
                )
                self._maybe_apply_ai_move()
            else:
                buttons = self.ui.make_start_buttons()
                self._handle_start_events(buttons)
                self.ui.draw_start_screen(buttons)
            self.ui.clock.tick(FPS)
        pygame.quit()

    def _handle_start_events(self, buttons: Dict[str, Button]) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if buttons["black"].contains(event.pos):
                    self._start_game(BLACK)
                elif buttons["white"].contains(event.pos):
                    self._start_game(WHITE)

    def _handle_events(self, buttons: Dict[str, Button]) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self._handle_mouse_click(event.pos, buttons)
            elif event.type == pygame.KEYDOWN:
                self._handle_key(event)

    def _start_game(self, user_color: int) -> None:
        self.user_color = user_color
        self.started = True
        self.reset_game()
        self.message = f"{'흑' if user_color == BLACK else '백'}돌을 선택했습니다. 금지칸 3개를 지정하세요."

    def reset_game(self) -> None:
        self.board.reset()
        self.current_turn = BLACK
        self.moves.clear()
        self.blocked_points.clear()
        self.blocked_mode = True
        self.setup_complete = False
        self.game_over = False
        self.winner = None
        self.ai_thinking = False
        self.ai_move_pending = False
        self.ai_last_elapsed = None
        self.input_text = ""

    def _handle_mouse_click(self, pos: Tuple[int, int], buttons: Dict[str, Button]) -> None:
        if buttons["blocked"].contains(pos):
            if self.setup_complete:
                self.blocked_mode = not self.blocked_mode
                self.message = "금지칸 모드를 전환했습니다."
            else:
                self.message = "시작 전에는 금지칸 3개를 먼저 지정해야 합니다."
            return
        if buttons["undo"].contains(pos):
            self.undo_last_move()
            return
        if buttons["restart"].contains(pos):
            self.reset_game()
            self.message = "게임을 다시 시작했습니다."
            return
        if buttons["load_record"].contains(pos):
            self.load_record()
            return
        if buttons["save_record"].contains(pos):
            self.save_record()
            return

        coord = self.ui.screen_to_board(pos)
        if coord is None:
            return
        self.apply_coord(*coord)

    def _handle_key(self, event: pygame.event.Event) -> None:
        if event.key == pygame.K_ESCAPE:
            self.running = False
        elif event.key == pygame.K_z:
            self.undo_last_move()
        elif event.key == pygame.K_RETURN:
            coord = self._parse_input(self.input_text)
            if coord is None:
                self.message = "잘못된 좌표 입력입니다."
            else:
                self.apply_coord(*coord)
            self.input_text = ""
        elif event.key == pygame.K_BACKSPACE:
            self.input_text = self.input_text[:-1]
        elif event.key == pygame.K_TAB:
            if self.setup_complete:
                self.blocked_mode = not self.blocked_mode
                self.message = "금지칸 모드를 전환했습니다."
            else:
                self.message = "시작 전에는 금지칸 3개를 먼저 지정해야 합니다."
        else:
            char = event.unicode
            if char and (char.isdigit() or char in {" ", ","}):
                self.input_text = (self.input_text + char)[:12]

    def apply_coord(self, x: int, y: int) -> None:
        if self.game_over:
            self.message = "게임이 종료되었습니다. 다시 시작을 누르세요."
            return
        if not self.setup_complete or self.blocked_mode:
            self._apply_blocked_point(x, y)
        elif not self._is_user_turn():
            self.message = "AI 차례입니다."
        else:
            self._apply_move(x, y, is_ai=False)

    def _apply_move(self, x: int, y: int, is_ai: bool = False) -> None:
        if not self.board.is_valid_user_coord(x, y):
            self.message = "잘못된 좌표 범위입니다."
            return
        if self.board.get(x, y) == BLOCKED:
            self.message = "둘 수 없는 금지칸입니다."
            return
        if self.board.get(x, y) != EMPTY:
            self.message = "이미 돌이 있는 위치입니다."
            return
        row, col = self.board.user_to_index(x, y)
        if rules.is_forbidden_move(self.board.grid, row, col, self.current_turn):
            self.message = "금수입니다. 열린 3-3, 4-3, 5-3은 둘 수 없습니다."
            return
        if not self.board.place_stone(x, y, self.current_turn):
            self.message = "착수할 수 없는 위치입니다."
            return
        placed_color = self.current_turn
        self.moves.append(Move(x=x, y=y, stone=self.current_turn, is_ai=is_ai))
        if rules.check_win(self.board.grid, row, col, self.current_turn):
            self.winner = self.current_turn
            self.game_over = True
            self.ai_move_pending = False
            self.message = f"{'흑' if self.current_turn == BLACK else '백'}돌 승리"
            return
        self.current_turn = WHITE if self.current_turn == BLACK else BLACK
        self.ai_move_pending = not is_ai and not self._is_user_turn()
        actor = "AI" if is_ai else "사용자"
        self.message = f"{actor}: {'흑' if placed_color == BLACK else '백'} ({x},{y}) 착수"

    def load_record(self) -> None:
        if not RECORD_PATH.exists():
            self.message = "record.txt 파일이 없습니다."
            return

        try:
            record = notation.parse_record(RECORD_PATH.read_text(encoding="utf-8"))
            self._apply_record(record)
        except OSError as exc:
            self.message = f"기보 불러오기 실패: {exc}"
        except ValueError as exc:
            self.message = f"기보 오류: {exc}"

    def save_record(self) -> None:
        try:
            text = notation.format_record(self.blocked_points, self.moves)
            RECORD_PATH.write_text(text, encoding="utf-8")
        except OSError as exc:
            self.message = f"기보 저장 실패: {exc}"
            return
        self.message = "record.txt에 기보를 저장했습니다."

    def _apply_record(self, record: notation.ParsedRecord) -> None:
        if len(record.blocked_points) > MAX_BLOCKED_POINTS:
            raise ValueError("금지칸은 최대 3개까지 가능합니다.")
        if len(set(record.blocked_points)) != len(record.blocked_points):
            raise ValueError("중복된 금지칸이 있습니다.")

        self.board.reset()
        self.moves.clear()
        self.blocked_points.clear()
        self.blocked_mode = False
        self.setup_complete = True
        self.game_over = False
        self.winner = None
        self.ai_thinking = False
        self.ai_move_pending = False
        self.ai_last_elapsed = None
        self.input_text = ""

        for x, y in record.blocked_points:
            if not self.board.can_block_point(x, y):
                raise ValueError(f"금지칸 ({x},{y})을 지정할 수 없습니다.")
            self.board.set_blocked(x, y)
            self.blocked_points.add((x, y))

        expected_turn = BLACK
        for index, move in enumerate(record.moves, start=1):
            if move.stone != expected_turn:
                expected_name = "흑" if expected_turn == BLACK else "백"
                raise ValueError(f"{index}수: {expected_name} 차례가 아닙니다.")
            self._place_record_move(move, index)
            if self.game_over:
                break
            expected_turn = WHITE if expected_turn == BLACK else BLACK

        if not record.moves and len(self.blocked_points) == MAX_BLOCKED_POINTS:
            self._finish_setup()
        elif record.moves:
            self.current_turn = WHITE if record.moves[-1].stone == BLACK else BLACK
        else:
            self.current_turn = BLACK
            self.setup_complete = len(self.blocked_points) == MAX_BLOCKED_POINTS
            self.blocked_mode = not self.setup_complete

        if not self.game_over and self.setup_complete:
            self.user_color = self.current_turn
        self.ai_move_pending = False
        self.message = f"record.txt에서 기보를 불러왔습니다. 다음 턴은 사용자 차례입니다."

    def _place_record_move(self, move: Move, move_number: int) -> None:
        x, y = move.x, move.y
        if not self.board.is_valid_user_coord(x, y):
            raise ValueError(f"{move_number}수: 좌표 범위가 잘못되었습니다.")
        if self.board.get(x, y) == BLOCKED:
            raise ValueError(f"{move_number}수: 금지칸에는 둘 수 없습니다.")
        if self.board.get(x, y) != EMPTY:
            raise ValueError(f"{move_number}수: 이미 돌이 있는 위치입니다.")

        row, col = self.board.user_to_index(x, y)
        if rules.is_forbidden_move(self.board.grid, row, col, move.stone):
            raise ValueError(f"{move_number}수: 금수입니다.")
        if not self.board.place_stone(x, y, move.stone):
            raise ValueError(f"{move_number}수: 착수할 수 없습니다.")

        self.moves.append(Move(x=x, y=y, stone=move.stone))
        if rules.check_win(self.board.grid, row, col, move.stone):
            self.winner = move.stone
            self.game_over = True
            self.current_turn = move.stone

    def _apply_blocked_point(self, x: int, y: int) -> None:
        if len(self.blocked_points) >= MAX_BLOCKED_POINTS:
            self.message = "더 이상 금지칸을 추가할 수 없습니다."
            return
        if (x, y) == (10, 10):
            self.message = "중앙점 (10,10)은 금지칸으로 지정할 수 없습니다."
            return
        if not self.board.is_valid_user_coord(x, y):
            self.message = "잘못된 좌표 범위입니다."
            return
        if self.board.get(x, y) != 0:
            self.message = "돌이 있는 위치는 금지칸으로 지정할 수 없습니다."
            return
        if self.board.set_blocked(x, y):
            self.blocked_points.add((x, y))
            if len(self.blocked_points) == MAX_BLOCKED_POINTS and not self.setup_complete:
                self._finish_setup()
            else:
                self.message = f"({x},{y})을 금지칸으로 지정했습니다."

    def _finish_setup(self) -> None:
        x, y = CENTER_POINT
        if self.board.place_stone(x, y, BLACK):
            self.moves.append(Move(x=x, y=y, stone=BLACK, is_auto=True))
        self.current_turn = WHITE
        self.blocked_mode = False
        self.setup_complete = True
        self.ai_move_pending = not self._is_user_turn()
        self.message = "흑돌 첫 수를 중앙 (10,10)에 자동 배치했습니다. 백돌 턴입니다."

    def _maybe_apply_ai_move(self) -> None:
        if (
            not self.setup_complete
            or self.game_over
            or self.blocked_mode
            or self.user_color is None
            or self._is_user_turn()
            or self.ai_thinking
            or not self.ai_move_pending
        ):
            return

        self.ai_thinking = True
        start_time = time.monotonic()
        move = ai.select_move(self.board.grid, self.current_turn, time_limit=2.8)
        self.ai_last_elapsed = time.monotonic() - start_time
        self.ai_thinking = False
        self.ai_move_pending = False
        if move is None:
            self.message = "AI가 둘 수 있는 합법 수가 없습니다."
            return

        row, col = move
        x, y = self.board.index_to_user(row, col)
        self._apply_move(x, y, is_ai=True)
        if not self.game_over and self.ai_last_elapsed is not None:
            self.message += f" / 계산 {self.ai_last_elapsed:.2f}초"

    def _is_user_turn(self) -> bool:
        return self.user_color == self.current_turn

    def undo_last_move(self) -> None:
        if not self.setup_complete:
            self.message = "금지칸 설정 중에는 착수 무르기를 사용할 수 없습니다."
            return
        if len(self.moves) <= 1:
            self.message = "자동 배치된 첫 수는 무를 수 없습니다."
            return
        if not self.moves:
            self.message = "무를 착수가 없습니다."
            return

        undone = []
        last = self._pop_last_move()
        if last is None:
            self.message = "무를 착수가 없습니다."
            return
        undone.append(last)

        if last.is_ai and len(self.moves) > 1:
            previous = self._pop_last_move()
            if previous is not None and not previous.is_auto:
                undone.append(previous)

        self.current_turn = self.user_color or undone[-1].stone
        self.game_over = False
        self.winner = None
        self.ai_move_pending = False
        undone_text = ", ".join(f"({move.x},{move.y})" for move in undone)
        self.message = f"{undone_text} 착수를 물렀습니다."

    def _pop_last_move(self) -> Optional[Move]:
        if not self.moves:
            return None
        move = self.moves.pop()
        self.board.clear_point(move.x, move.y)
        return move

    @staticmethod
    def _parse_input(text: str) -> Optional[Tuple[int, int]]:
        normalized = text.replace(",", " ")
        parts = [part for part in normalized.split() if part]
        if len(parts) != 2:
            return None
        try:
            x = int(parts[0])
            y = int(parts[1])
        except ValueError:
            return None
        if not Board.is_valid_user_coord(x, y):
            return None
        return x, y
