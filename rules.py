"""Omok rule checks for win and forbidden-move detection."""

from typing import List, Tuple

from config import BLACK, BLOCKED, BOARD_SIZE, EMPTY, WHITE

Grid = List[List[int]]

DIRECTIONS = (
    (0, 1),
    (1, 0),
    (1, 1),
    (1, -1),
)

OPEN_THREE_PATTERNS = (
    "_OOO_",
    "_OO_O_",
    "_O_OO_",
)

OPEN_FOUR_PATTERNS = (
    "_OOOO_",
    "_OOO_O_",
    "_OO_OO_",
    "_O_OOO_",
)


def can_place_stone(board: Grid, row: int, col: int, color: int) -> bool:
    return (
        color in (BLACK, WHITE)
        and _in_bounds(row, col)
        and board[row][col] == EMPTY
    )


def check_win(board: Grid, row: int, col: int, color: int) -> bool:
    if color not in (BLACK, WHITE) or not _in_bounds(row, col):
        return False

    return any(_count_connected(board, row, col, color, dr, dc) >= 5 for dr, dc in DIRECTIONS)


def is_forbidden_move(board: Grid, row: int, col: int, color: int) -> bool:
    if not can_place_stone(board, row, col, color):
        return False

    board[row][col] = color
    open_threes = count_open_threes(board, row, col, color)
    open_fours = count_open_fours(board, row, col, color)
    open_fives = count_open_fives(board, row, col, color)
    board[row][col] = EMPTY

    return (
        open_threes >= 2
        or open_fours >= 2
        or (open_fours >= 1 and open_threes >= 1)
        or (open_fives >= 1 and open_threes >= 1)
    )


def count_open_threes(board: Grid, row: int, col: int, color: int) -> int:
    return _count_pattern_directions(board, row, col, color, OPEN_THREE_PATTERNS)


def count_open_fours(board: Grid, row: int, col: int, color: int) -> int:
    return _count_pattern_directions(board, row, col, color, OPEN_FOUR_PATTERNS)


def count_open_fives(board: Grid, row: int, col: int, color: int) -> int:
    return sum(
        1
        for dr, dc in DIRECTIONS
        if _count_connected(board, row, col, color, dr, dc) >= 5
    )


def _count_pattern_directions(
    board: Grid,
    row: int,
    col: int,
    color: int,
    patterns: Tuple[str, ...],
) -> int:
    count = 0
    for dr, dc in DIRECTIONS:
        line = _line_string(board, row, col, color, dr, dc)
        if any(pattern in line for pattern in patterns):
            count += 1
    return count


def _line_string(board: Grid, row: int, col: int, color: int, dr: int, dc: int) -> str:
    values = []
    for offset in range(-5, 6):
        current_row = row + dr * offset
        current_col = col + dc * offset
        values.append(_cell_symbol(board, current_row, current_col, color))
    return "".join(values)


def _cell_symbol(board: Grid, row: int, col: int, color: int) -> str:
    if not _in_bounds(row, col):
        return "B"
    value = board[row][col]
    if value == color:
        return "O"
    if value == EMPTY:
        return "_"
    if value == BLOCKED:
        return "B"
    return "B"


def _count_connected(board: Grid, row: int, col: int, color: int, dr: int, dc: int) -> int:
    return (
        1
        + _count_one_side(board, row, col, color, dr, dc)
        + _count_one_side(board, row, col, color, -dr, -dc)
    )


def _count_one_side(board: Grid, row: int, col: int, color: int, dr: int, dc: int) -> int:
    count = 0
    current_row = row + dr
    current_col = col + dc
    while _in_bounds(current_row, current_col) and board[current_row][current_col] == color:
        count += 1
        current_row += dr
        current_col += dc
    return count


def _in_bounds(row: int, col: int) -> bool:
    return 0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE
