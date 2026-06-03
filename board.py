"""Board state and user-coordinate conversion."""

from typing import List, Tuple

from config import BLACK, BLOCKED, BOARD_SIZE, CENTER_POINT, EMPTY, WHITE


class Board:
    def __init__(self) -> None:
        self.grid: List[List[int]] = [
            [EMPTY for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)
        ]

    def reset(self) -> None:
        for row in range(BOARD_SIZE):
            for col in range(BOARD_SIZE):
                self.grid[row][col] = EMPTY

    @staticmethod
    def is_valid_user_coord(x: int, y: int) -> bool:
        return 1 <= x <= BOARD_SIZE and 1 <= y <= BOARD_SIZE

    @staticmethod
    def user_to_index(x: int, y: int) -> Tuple[int, int]:
        row = BOARD_SIZE - y
        col = x - 1
        return row, col

    @staticmethod
    def index_to_user(row: int, col: int) -> Tuple[int, int]:
        x = col + 1
        y = BOARD_SIZE - row
        return x, y

    def get(self, x: int, y: int) -> int:
        row, col = self.user_to_index(x, y)
        return self.grid[row][col]

    def set_point(self, x: int, y: int, value: int) -> bool:
        if not self.is_valid_user_coord(x, y):
            return False
        row, col = self.user_to_index(x, y)
        self.grid[row][col] = value
        return True

    def can_place_stone(self, x: int, y: int) -> bool:
        return self.is_valid_user_coord(x, y) and self.get(x, y) == EMPTY

    def place_stone(self, x: int, y: int, stone: int) -> bool:
        if stone not in (BLACK, WHITE) or not self.can_place_stone(x, y):
            return False
        return self.set_point(x, y, stone)

    def can_block_point(self, x: int, y: int) -> bool:
        return (
            self.is_valid_user_coord(x, y)
            and (x, y) != CENTER_POINT
            and self.get(x, y) == EMPTY
        )

    def set_blocked(self, x: int, y: int) -> bool:
        if not self.can_block_point(x, y):
            return False
        return self.set_point(x, y, BLOCKED)

    def clear_point(self, x: int, y: int) -> bool:
        if not self.is_valid_user_coord(x, y):
            return False
        return self.set_point(x, y, EMPTY)
