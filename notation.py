"""Import/export helpers for simple Omok record text files."""

from dataclasses import dataclass
import re
from typing import Iterable, List, Optional, Tuple

from config import BLACK, WHITE
from models import Move


@dataclass
class ParsedRecord:
    blocked_points: List[Tuple[int, int]]
    moves: List[Move]


MOVE_COLOR_TOKENS = {
    "B": BLACK,
    "BLACK": BLACK,
    "흑": BLACK,
    "흑돌": BLACK,
    "W": WHITE,
    "WHITE": WHITE,
    "백": WHITE,
    "백돌": WHITE,
}

BLOCK_TOKENS = {"BLOCK", "BLOCKED", "X", "금지", "금지칸"}


def parse_record(text: str) -> ParsedRecord:
    blocked_points: List[Tuple[int, int]] = []
    moves: List[Move] = []

    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = _strip_comment(raw_line).strip()
        if not line:
            continue

        parsed_line = _parse_line(line, line_no)
        if parsed_line is None:
            continue
        token, x, y = parsed_line
        upper_token = token.upper()
        if upper_token in BLOCK_TOKENS or token in BLOCK_TOKENS:
            blocked_points.append((x, y))
            continue

        color = MOVE_COLOR_TOKENS.get(upper_token) or MOVE_COLOR_TOKENS.get(token)
        if token == "":
            color = BLACK if len(moves) % 2 == 0 else WHITE
        if color is None:
            raise ValueError(f"{line_no}행: 알 수 없는 기보 토큰입니다: {token}")
        moves.append(Move(x=x, y=y, stone=color))

    return ParsedRecord(blocked_points=blocked_points, moves=moves)


def format_record(blocked_points: Iterable[Tuple[int, int]], moves: Iterable[Move]) -> str:
    lines = [
        "# Omok record",
        "# BLOCK x,y",
        "# B x,y / W x,y",
        "",
        "[BLOCKED]",
    ]
    for x, y in sorted(blocked_points):
        lines.append(f"BLOCK {x},{y}")

    lines.extend(["", "[MOVES]"])
    for move in moves:
        color = "B" if move.stone == BLACK else "W"
        lines.append(f"{color} {move.x},{move.y}")

    return "\n".join(lines) + "\n"


def _parse_line(line: str, line_no: int) -> Optional[Tuple[str, int, int]]:
    normalized = (
        line.replace("(", " ")
        .replace(")", " ")
        .replace(",", " ")
        .replace(".", " ")
    )
    parts = [part for part in normalized.split() if part]
    if parts and parts[0].startswith("[") and parts[0].endswith("]"):
        return None

    if len(parts) == 2:
        token = ""
        coord_parts = parts
    elif len(parts) >= 3:
        token = parts[-3]
        coord_parts = parts[-2:]
    else:
        raise ValueError(f"{line_no}행: 기보 형식이 잘못되었습니다.")

    try:
        x = int(_extract_number(coord_parts[0]))
        y = int(_extract_number(coord_parts[1]))
    except ValueError as exc:
        raise ValueError(f"{line_no}행: 좌표를 읽을 수 없습니다.") from exc

    if not (1 <= x <= 19 and 1 <= y <= 19):
        raise ValueError(f"{line_no}행: 좌표는 1~19 범위여야 합니다.")
    return token, x, y


def _strip_comment(line: str) -> str:
    return line.split("#", 1)[0]


def _extract_number(text: str) -> str:
    match = re.search(r"\d+", text)
    if match is None:
        raise ValueError(text)
    return match.group(0)
