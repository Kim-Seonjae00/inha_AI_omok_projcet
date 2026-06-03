"""pygame drawing helpers for the Omok UI."""

from typing import Dict, List, Optional, Tuple

import pygame

from config import (
    BLACK,
    BLOCKED,
    BOARD_MARGIN_LEFT,
    BOARD_MARGIN_TOP,
    BOARD_SIZE,
    CELL_SIZE,
    COLOR_BACKGROUND,
    COLOR_BLACK_STONE,
    COLOR_BLOCKED,
    COLOR_BOARD,
    COLOR_BUTTON,
    COLOR_BUTTON_ACTIVE,
    COLOR_BUTTON_HOVER,
    COLOR_ERROR,
    COLOR_GRID,
    COLOR_HINT,
    COLOR_INPUT_BG,
    COLOR_INPUT_FOCUS,
    COLOR_MUTED_TEXT,
    COLOR_PANEL,
    COLOR_PANEL_BORDER,
    COLOR_TEXT,
    COLOR_WHITE_STONE,
    COLOR_WHITE_STONE_BORDER,
    EMPTY,
    FONT_CANDIDATES,
    PANEL_WIDTH,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    TITLE,
    WHITE,
)
from models import Button, Move


class UI:
    def __init__(self) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.font = self._make_font(18)
        self.small_font = self._make_font(15)
        self.large_font = self._make_font(28, bold=True)
        self.board_pixel_size = CELL_SIZE * (BOARD_SIZE - 1)
        self.panel_x = BOARD_MARGIN_LEFT + self.board_pixel_size + 48

    def board_to_screen(self, x: int, y: int) -> Tuple[int, int]:
        sx = BOARD_MARGIN_LEFT + (x - 1) * CELL_SIZE
        sy = BOARD_MARGIN_TOP + (BOARD_SIZE - y) * CELL_SIZE
        return sx, sy

    def screen_to_board(self, pos: Tuple[int, int]) -> Optional[Tuple[int, int]]:
        mx, my = pos
        board_left = BOARD_MARGIN_LEFT
        board_top = BOARD_MARGIN_TOP
        board_right = board_left + self.board_pixel_size
        board_bottom = board_top + self.board_pixel_size
        snap_distance = CELL_SIZE * 0.45

        if (
            mx < board_left - snap_distance
            or mx > board_right + snap_distance
            or my < board_top - snap_distance
            or my > board_bottom + snap_distance
        ):
            return None

        col = round((mx - board_left) / CELL_SIZE)
        row_from_top = round((my - board_top) / CELL_SIZE)
        if not (0 <= col < BOARD_SIZE and 0 <= row_from_top < BOARD_SIZE):
            return None
        x = col + 1
        y = BOARD_SIZE - row_from_top
        return x, y

    def make_game_buttons(self, blocked_mode: bool) -> Dict[str, Button]:
        return {
            "blocked": Button(
                pygame.Rect(self.panel_x, 210, 220, 38),
                "금지칸 모드: ON" if blocked_mode else "금지칸 모드: OFF",
                active=blocked_mode,
            ),
            "undo": Button(pygame.Rect(self.panel_x, 258, 106, 38), "무르기"),
            "restart": Button(pygame.Rect(self.panel_x + 114, 258, 106, 38), "다시 시작"),
            "load_record": Button(pygame.Rect(self.panel_x, 306, 106, 38), "불러오기"),
            "save_record": Button(pygame.Rect(self.panel_x + 114, 306, 106, 38), "저장"),
        }

    def make_start_buttons(self) -> Dict[str, Button]:
        center_x = SCREEN_WIDTH // 2
        return {
            "black": Button(
                pygame.Rect(center_x - 170, SCREEN_HEIGHT // 2 - 20, 150, 48),
                "흑돌로 시작",
            ),
            "white": Button(
                pygame.Rect(center_x + 20, SCREEN_HEIGHT // 2 - 20, 150, 48),
                "백돌로 시작",
            ),
        }

    def draw_start_screen(self, buttons: Dict[str, Button]) -> None:
        self.screen.fill(COLOR_BACKGROUND)
        title = self.large_font.render("오목", True, COLOR_TEXT)
        subtitle = self.font.render("사용자 돌 색을 선택하세요", True, COLOR_MUTED_TEXT)
        self.screen.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 190)))
        self.screen.blit(subtitle, subtitle.get_rect(center=(SCREEN_WIDTH // 2, 232)))
        self._draw_button(buttons["black"])
        self._draw_button(buttons["white"])
        pygame.display.flip()

    def draw_game_screen(
        self,
        grid: List[List[int]],
        current_turn: int,
        user_color: int,
        setup_complete: bool,
        game_over: bool,
        winner: Optional[int],
        blocked_mode: bool,
        blocked_count: int,
        moves: List[Move],
        input_text: str,
        message: str,
        ai_last_elapsed: Optional[float],
        ai_thinking: bool,
        buttons: Dict[str, Button],
        mouse_pos: Tuple[int, int],
    ) -> None:
        self.screen.fill(COLOR_BACKGROUND)
        self._draw_board_area(grid)
        self._draw_panel(
            current_turn,
            user_color,
            setup_complete,
            game_over,
            winner,
            blocked_mode,
            blocked_count,
            moves,
            input_text,
            message,
            ai_last_elapsed,
            ai_thinking,
            buttons,
            mouse_pos,
        )
        pygame.display.flip()

    def _draw_board_area(self, grid: List[List[int]]) -> None:
        board_rect = pygame.Rect(
            BOARD_MARGIN_LEFT - 24,
            BOARD_MARGIN_TOP - 24,
            self.board_pixel_size + 48,
            self.board_pixel_size + 48,
        )
        pygame.draw.rect(self.screen, COLOR_BOARD, board_rect)

        for i in range(BOARD_SIZE):
            start = (BOARD_MARGIN_LEFT, BOARD_MARGIN_TOP + i * CELL_SIZE)
            end = (
                BOARD_MARGIN_LEFT + self.board_pixel_size,
                BOARD_MARGIN_TOP + i * CELL_SIZE,
            )
            pygame.draw.line(self.screen, COLOR_GRID, start, end, 1)

            start = (BOARD_MARGIN_LEFT + i * CELL_SIZE, BOARD_MARGIN_TOP)
            end = (
                BOARD_MARGIN_LEFT + i * CELL_SIZE,
                BOARD_MARGIN_TOP + self.board_pixel_size,
            )
            pygame.draw.line(self.screen, COLOR_GRID, start, end, 1)

        for x, y in ((4, 4), (4, 10), (4, 16), (10, 4), (10, 10), (10, 16), (16, 4), (16, 10), (16, 16)):
            pygame.draw.circle(self.screen, COLOR_GRID, self.board_to_screen(x, y), 4)

        for x in range(1, BOARD_SIZE + 1):
            label = self.small_font.render(str(x), True, COLOR_TEXT)
            sx, sy = self.board_to_screen(x, 1)
            self.screen.blit(label, label.get_rect(center=(sx, sy + 24)))

        for y in range(1, BOARD_SIZE + 1):
            label = self.small_font.render(str(y), True, COLOR_TEXT)
            sx, sy = self.board_to_screen(1, y)
            self.screen.blit(label, label.get_rect(center=(sx - 26, sy)))

        for row in range(BOARD_SIZE):
            for col in range(BOARD_SIZE):
                value = grid[row][col]
                if value != EMPTY:
                    x = col + 1
                    y = BOARD_SIZE - row
                    self._draw_stone(x, y, value)

    def _draw_stone(self, x: int, y: int, value: int) -> None:
        center = self.board_to_screen(x, y)
        radius = CELL_SIZE // 2 - 3
        if value == BLACK:
            pygame.draw.circle(self.screen, COLOR_BLACK_STONE, center, radius)
        elif value == WHITE:
            pygame.draw.circle(self.screen, COLOR_WHITE_STONE, center, radius)
            pygame.draw.circle(self.screen, COLOR_WHITE_STONE_BORDER, center, radius, 1)
        elif value == BLOCKED:
            pygame.draw.circle(self.screen, COLOR_BLOCKED, center, radius)

    def _draw_panel(
        self,
        current_turn: int,
        user_color: int,
        setup_complete: bool,
        game_over: bool,
        winner: Optional[int],
        blocked_mode: bool,
        blocked_count: int,
        moves: List[Move],
        input_text: str,
        message: str,
        ai_last_elapsed: Optional[float],
        ai_thinking: bool,
        buttons: Dict[str, Button],
        mouse_pos: Tuple[int, int],
    ) -> None:
        panel_rect = pygame.Rect(self.panel_x - 18, 0, PANEL_WIDTH, SCREEN_HEIGHT)
        pygame.draw.rect(self.screen, COLOR_PANEL, panel_rect)
        pygame.draw.line(
            self.screen,
            COLOR_PANEL_BORDER,
            (self.panel_x - 18, 0),
            (self.panel_x - 18, SCREEN_HEIGHT),
            1,
        )

        y = 30
        self._draw_text("게임", self.large_font, self.panel_x, y, COLOR_TEXT)
        y += 48
        self._draw_text(f"사용자: {self._stone_name(user_color)}", self.font, self.panel_x, y, COLOR_TEXT)
        y += 28
        if game_over and winner is not None:
            status_text = f"{self._stone_name(winner)}돌 승리"
            status_color = COLOR_HINT
        elif setup_complete:
            actor = "사용자" if current_turn == user_color else "AI"
            status_text = f"{actor} 턴: {self._stone_name(current_turn)}"
            status_color = COLOR_TEXT
        else:
            status_text = "금지칸 3개를 지정하세요"
            status_color = COLOR_HINT
        self._draw_text(status_text, self.font, self.panel_x, y, status_color)
        y += 28
        mode_text = "금지칸 입력 모드" if blocked_mode else "착수 입력 모드"
        self._draw_text(mode_text, self.font, self.panel_x, y, COLOR_HINT if blocked_mode else COLOR_TEXT)
        y += 28
        self._draw_text(f"금지칸: {blocked_count}/3", self.font, self.panel_x, y, COLOR_TEXT)
        y += 28
        if ai_thinking:
            ai_time_text = "AI 계산: 진행 중"
        elif ai_last_elapsed is None:
            ai_time_text = "AI 계산: -"
        else:
            ai_time_text = f"AI 계산: {ai_last_elapsed:.2f}초"
        self._draw_text(ai_time_text, self.font, self.panel_x, y, COLOR_TEXT)

        for button in buttons.values():
            self._draw_button(button, hover=button.contains(mouse_pos))

        input_rect = pygame.Rect(self.panel_x, 365, 220, 36)
        pygame.draw.rect(self.screen, COLOR_INPUT_BG, input_rect)
        pygame.draw.rect(self.screen, COLOR_INPUT_FOCUS, input_rect, 2)
        input_x = self.panel_x + 10
        input_y = 374
        display_text = input_text or "x y  또는  x,y"
        self._draw_text(display_text, self.font, input_x, input_y, COLOR_TEXT if input_text else COLOR_MUTED_TEXT)
        self._draw_input_cursor(input_text, input_x, input_y)
        self._draw_text("Enter로 입력 적용", self.small_font, self.panel_x, 410, COLOR_MUTED_TEXT)

        if message:
            color = COLOR_ERROR if message.startswith("잘못") or message.startswith("둘 수") or message.startswith("지정할 수") or message.startswith("더 이상") or message.startswith("금수") else COLOR_HINT
            self._draw_wrapped_text(message, self.panel_x, 440, 220, color)

        self._draw_text("최근 착수", self.font, self.panel_x, 500, COLOR_TEXT)
        recent = moves[-8:]
        first_idx = max(1, len(moves) - len(recent) + 1)
        for row_offset, (idx, move) in enumerate(enumerate(recent, start=first_idx)):
            text = f"{idx:02d}. {self._stone_name(move.stone)} ({move.x},{move.y})"
            self._draw_text(text, self.small_font, self.panel_x, 525 + row_offset * 22, COLOR_TEXT)

    def _draw_button(self, button: Button, hover: bool = False) -> None:
        color = COLOR_BUTTON_ACTIVE if button.active else COLOR_BUTTON_HOVER if hover else COLOR_BUTTON
        pygame.draw.rect(self.screen, color, button.rect, border_radius=6)
        pygame.draw.rect(self.screen, COLOR_PANEL_BORDER, button.rect, 1, border_radius=6)
        text = self.font.render(button.text, True, COLOR_TEXT)
        self.screen.blit(text, text.get_rect(center=button.rect.center))

    def _draw_text(self, text: str, font: pygame.font.Font, x: int, y: int, color: Tuple[int, int, int]) -> None:
        self.screen.blit(font.render(text, True, color), (x, y))

    def _draw_input_cursor(self, input_text: str, x: int, y: int) -> None:
        if pygame.time.get_ticks() % 1000 >= 500:
            return

        text_width = self.font.size(input_text)[0] if input_text else 0
        cursor_x = x + text_width + 2
        pygame.draw.line(self.screen, COLOR_INPUT_FOCUS, (cursor_x, y + 3), (cursor_x, y + 23), 2)

    def _draw_wrapped_text(self, text: str, x: int, y: int, width: int, color: Tuple[int, int, int]) -> None:
        words = text.split()
        line = ""
        for word in words:
            test = word if not line else f"{line} {word}"
            if self.small_font.size(test)[0] <= width:
                line = test
            else:
                self._draw_text(line, self.small_font, x, y, color)
                y += 20
                line = word
        if line:
            self._draw_text(line, self.small_font, x, y, color)

    @staticmethod
    def _make_font(size: int, bold: bool = False) -> pygame.font.Font:
        return pygame.font.SysFont(FONT_CANDIDATES, size, bold=bold)

    @staticmethod
    def _stone_name(stone: int) -> str:
        if stone == BLACK:
            return "흑"
        if stone == WHITE:
            return "백"
        return "-"
