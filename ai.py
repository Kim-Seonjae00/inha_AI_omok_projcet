"""Rule-based Omok AI with shallow minimax and alpha-beta pruning."""

import time
from typing import List, Optional, Tuple

from config import BLACK, BLOCKED, BOARD_SIZE, EMPTY, WHITE
import rules

Grid = List[List[int]]
Point = Tuple[int, int]

DEFENSE_WEIGHT = 1.2
NEIGHBOR_RADIUS = 2
DEFAULT_SEARCH_DEPTH = 2
MAX_MINIMAX_CANDIDATES = 10
WIN_SCORE = 10_000_000

CENTER_ROW = BOARD_SIZE // 2
CENTER_COL = BOARD_SIZE // 2


def select_move(
    board: Grid,
    color: int,
    time_limit: float = 2.8,
    depth: int = DEFAULT_SEARCH_DEPTH,
) -> Optional[Point]:
    start_time = time.monotonic()
    candidates = generate_legal_candidates(board, color)
    if not candidates:
        return None

    ordered_candidates = order_candidates(board, color, candidates)
    best_move = ordered_candidates[0] if ordered_candidates else _nearest_to_center(candidates)
    opponent = _opponent(color)

    winning_move = find_immediate_win(board, color, candidates)
    if winning_move is not None:
        return winning_move

    defense_move = find_immediate_win(board, opponent, candidates)
    if defense_move is not None:
        return defense_move

    open_four_move = _find_open_four_move(board, color, candidates)
    if open_four_move is not None:
        return open_four_move

    block_open_four_move = _find_open_four_move(board, opponent, candidates)
    if block_open_four_move is not None:
        return block_open_four_move

    search_candidates = ordered_candidates[:MAX_MINIMAX_CANDIDATES]
    best_score = float("-inf")
    alpha = float("-inf")
    beta = float("inf")
    for row, col in search_candidates:
        if time.monotonic() - start_time >= time_limit:
            return best_move
        if not _is_legal_move(board, row, col, color):
            continue

        board[row][col] = color
        if rules.check_win(board, row, col, color):
            board[row][col] = EMPTY
            return row, col
        score = _minimax(
            board,
            depth - 1,
            _opponent(color),
            color,
            alpha,
            beta,
            start_time,
            time_limit,
            False,
        )
        board[row][col] = EMPTY

        if score > best_score:
            best_score = score
            best_move = (row, col)
        alpha = max(alpha, best_score)

    return best_move


def generate_legal_candidates(board: Grid, color: int) -> List[Point]:
    candidates = _near_existing_stones(board)
    legal = _filter_legal_candidates(board, color, candidates)
    if legal:
        return legal

    all_empty = [
        (row, col)
        for row in range(BOARD_SIZE)
        for col in range(BOARD_SIZE)
        if board[row][col] == EMPTY
    ]
    return _filter_legal_candidates(board, color, all_empty)


def find_immediate_win(board: Grid, color: int, candidates: List[Point]) -> Optional[Point]:
    for row, col in candidates:
        if not _is_legal_move(board, row, col, color):
            continue
        board[row][col] = color
        is_win = rules.check_win(board, row, col, color)
        board[row][col] = EMPTY
        if is_win:
            return row, col
    return None


def order_candidates(board: Grid, color: int, candidates: List[Point]) -> List[Point]:
    return sorted(
        candidates,
        key=lambda point: (
            evaluate_move(board, point[0], point[1], color),
            -_center_distance(point[0], point[1]),
        ),
        reverse=True,
    )


def evaluate_move(board: Grid, row: int, col: int, color: int) -> float:
    if not _is_legal_move(board, row, col, color):
        return float("-inf")

    opponent = _opponent(color)
    attack_score = _pattern_score_after_move(board, row, col, color)
    defense_score = 0
    if _is_legal_move(board, row, col, opponent):
        defense_score = _pattern_score_after_move(board, row, col, opponent)

    return attack_score + defense_score * DEFENSE_WEIGHT + _position_bonus(board, row, col, color)


def evaluate_board(board: Grid, ai_color: int) -> float:
    opponent = _opponent(ai_color)
    if _board_has_win(board, ai_color):
        return WIN_SCORE
    if _board_has_win(board, opponent):
        return -WIN_SCORE

    ai_candidates = order_candidates(board, ai_color, generate_legal_candidates(board, ai_color))[:8]
    opponent_candidates = order_candidates(board, opponent, generate_legal_candidates(board, opponent))[:8]

    ai_score = sum(_single_color_move_score(board, row, col, ai_color) for row, col in ai_candidates)
    opponent_score = sum(_single_color_move_score(board, row, col, opponent) for row, col in opponent_candidates)
    return ai_score - opponent_score * DEFENSE_WEIGHT


def _minimax(
    board: Grid,
    depth: int,
    current_color: int,
    ai_color: int,
    alpha: float,
    beta: float,
    start_time: float,
    time_limit: float,
    maximizing: bool,
) -> float:
    if depth <= 0 or time.monotonic() - start_time >= time_limit:
        return evaluate_board(board, ai_color)

    candidates = generate_legal_candidates(board, current_color)
    if not candidates:
        return evaluate_board(board, ai_color)

    candidates = order_candidates(board, current_color, candidates)[:MAX_MINIMAX_CANDIDATES]
    next_color = _opponent(current_color)

    if maximizing:
        value = float("-inf")
        for row, col in candidates:
            if time.monotonic() - start_time >= time_limit:
                return value if value != float("-inf") else evaluate_board(board, ai_color)
            board[row][col] = current_color
            if rules.check_win(board, row, col, current_color):
                score = WIN_SCORE if current_color == ai_color else -WIN_SCORE
            else:
                score = _minimax(
                    board,
                    depth - 1,
                    next_color,
                    ai_color,
                    alpha,
                    beta,
                    start_time,
                    time_limit,
                    False,
                )
            board[row][col] = EMPTY
            value = max(value, score)
            alpha = max(alpha, value)
            if alpha >= beta:
                break
        return value

    value = float("inf")
    for row, col in candidates:
        if time.monotonic() - start_time >= time_limit:
            return value if value != float("inf") else evaluate_board(board, ai_color)
        board[row][col] = current_color
        if rules.check_win(board, row, col, current_color):
            score = WIN_SCORE if current_color == ai_color else -WIN_SCORE
        else:
            score = _minimax(
                board,
                depth - 1,
                next_color,
                ai_color,
                alpha,
                beta,
                start_time,
                time_limit,
                True,
            )
        board[row][col] = EMPTY
        value = min(value, score)
        beta = min(beta, value)
        if alpha >= beta:
            break
    return value


def _find_open_four_move(board: Grid, color: int, candidates: List[Point]) -> Optional[Point]:
    best_move = None
    best_score = float("-inf")
    for row, col in candidates:
        if not _is_legal_move(board, row, col, color):
            continue
        board[row][col] = color
        open_fours = rules.count_open_fours(board, row, col, color)
        open_threes = rules.count_open_threes(board, row, col, color)
        board[row][col] = EMPTY
        if open_fours <= 0:
            continue
        score = open_fours * 100 + open_threes * 10 - _center_distance(row, col)
        if score > best_score:
            best_score = score
            best_move = (row, col)
    return best_move


def _pattern_score_after_move(board: Grid, row: int, col: int, color: int) -> int:
    board[row][col] = color
    if rules.check_win(board, row, col, color):
        board[row][col] = EMPTY
        return 1_000_000

    open_fours = rules.count_open_fours(board, row, col, color)
    open_threes = rules.count_open_threes(board, row, col, color)
    blocked_fours = _count_blocked_lines(board, row, col, color, 4)
    blocked_threes = _count_blocked_lines(board, row, col, color, 3)
    open_twos = _count_open_twos(board, row, col, color)
    board[row][col] = EMPTY

    score = 0
    score += open_fours * 50_000
    score += blocked_fours * 8_000
    score += open_fours * open_threes * 12_000
    score += open_threes * 4_000
    score += blocked_threes * 700
    score += open_twos * 120
    return score


def _single_color_move_score(board: Grid, row: int, col: int, color: int) -> float:
    if not _is_legal_move(board, row, col, color):
        return 0
    return _pattern_score_after_move(board, row, col, color) + _position_bonus(board, row, col, color)


def _board_has_win(board: Grid, color: int) -> bool:
    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            if board[row][col] == color and rules.check_win(board, row, col, color):
                return True
    return False


def _near_existing_stones(board: Grid) -> List[Point]:
    candidates = set()
    has_stone = False
    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            if board[row][col] not in (BLACK, WHITE):
                continue
            has_stone = True
            for dr in range(-NEIGHBOR_RADIUS, NEIGHBOR_RADIUS + 1):
                for dc in range(-NEIGHBOR_RADIUS, NEIGHBOR_RADIUS + 1):
                    current_row = row + dr
                    current_col = col + dc
                    if _in_bounds(current_row, current_col) and board[current_row][current_col] == EMPTY:
                        candidates.add((current_row, current_col))

    if not has_stone:
        return [(CENTER_ROW, CENTER_COL)]
    return sorted(candidates, key=lambda point: (_center_distance(*point), point[0], point[1]))


def _filter_legal_candidates(board: Grid, color: int, candidates: List[Point]) -> List[Point]:
    return [
        (row, col)
        for row, col in candidates
        if _is_legal_move(board, row, col, color)
    ]


def _is_legal_move(board: Grid, row: int, col: int, color: int) -> bool:
    return (
        rules.can_place_stone(board, row, col, color)
        and board[row][col] != BLOCKED
        and not rules.is_forbidden_move(board, row, col, color)
    )


def _count_blocked_lines(board: Grid, row: int, col: int, color: int, length: int) -> int:
    count = 0
    for dr, dc in rules.DIRECTIONS:
        stones = 1
        stones += _count_one_side(board, row, col, color, dr, dc)
        stones += _count_one_side(board, row, col, color, -dr, -dc)
        if stones != length:
            continue

        open_ends = _open_end_count(board, row, col, color, dr, dc)
        if open_ends == 1:
            count += 1
    return count


def _count_open_twos(board: Grid, row: int, col: int, color: int) -> int:
    count = 0
    for dr, dc in rules.DIRECTIONS:
        stones = 1
        stones += _count_one_side(board, row, col, color, dr, dc)
        stones += _count_one_side(board, row, col, color, -dr, -dc)
        if stones == 2 and _open_end_count(board, row, col, color, dr, dc) == 2:
            count += 1
    return count


def _open_end_count(board: Grid, row: int, col: int, color: int, dr: int, dc: int) -> int:
    return int(_is_open_end(board, row, col, color, dr, dc)) + int(
        _is_open_end(board, row, col, color, -dr, -dc)
    )


def _is_open_end(board: Grid, row: int, col: int, color: int, dr: int, dc: int) -> bool:
    current_row = row + dr
    current_col = col + dc
    while _in_bounds(current_row, current_col) and board[current_row][current_col] == color:
        current_row += dr
        current_col += dc
    return _in_bounds(current_row, current_col) and board[current_row][current_col] == EMPTY


def _count_one_side(board: Grid, row: int, col: int, color: int, dr: int, dc: int) -> int:
    count = 0
    current_row = row + dr
    current_col = col + dc
    while _in_bounds(current_row, current_col) and board[current_row][current_col] == color:
        count += 1
        current_row += dr
        current_col += dc
    return count


def _position_bonus(board: Grid, row: int, col: int, color: int) -> float:
    distance = _center_distance(row, col)
    bonus = max(0, 18 - distance) * 3

    near_center_blocked = _near_center_blocked_count(board)
    if color == WHITE:
        bonus += max(0, 6 - distance) * 8
        bonus += near_center_blocked * max(0, 5 - distance) * 2
    else:
        if near_center_blocked >= 2:
            bonus += _local_space_score(board, row, col) * 2

    return bonus


def _local_space_score(board: Grid, row: int, col: int) -> int:
    space = 0
    for dr in range(-2, 3):
        for dc in range(-2, 3):
            current_row = row + dr
            current_col = col + dc
            if _in_bounds(current_row, current_col) and board[current_row][current_col] == EMPTY:
                space += 1
    return space


def _near_center_blocked_count(board: Grid) -> int:
    count = 0
    for row in range(CENTER_ROW - 2, CENTER_ROW + 3):
        for col in range(CENTER_COL - 2, CENTER_COL + 3):
            if _in_bounds(row, col) and board[row][col] == BLOCKED:
                count += 1
    return count


def _nearest_to_center(candidates: List[Point]) -> Point:
    return min(candidates, key=lambda point: (_center_distance(*point), point[0], point[1]))


def _center_distance(row: int, col: int) -> int:
    return abs(row - CENTER_ROW) + abs(col - CENTER_COL)


def _opponent(color: int) -> int:
    return WHITE if color == BLACK else BLACK


def _in_bounds(row: int, col: int) -> bool:
    return 0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE
