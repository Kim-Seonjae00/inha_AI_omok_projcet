"""Small data models used by the game and UI layers."""

from dataclasses import dataclass
from typing import Callable, Optional, Tuple


@dataclass
class Move:
    x: int
    y: int
    stone: int
    is_ai: bool = False
    is_auto: bool = False


@dataclass
class Button:
    rect: object
    text: str
    action: Optional[Callable[[], None]] = None
    active: bool = False

    def contains(self, pos: Tuple[int, int]) -> bool:
        return self.rect.collidepoint(pos)
