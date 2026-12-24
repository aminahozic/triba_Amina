from __future__ import annotations

from src.board import TribaBoard
from src.geometry import Triangle


def _reflect_vertical(board: TribaBoard, move: Triangle) -> Triangle:
    w = board.width
    pts = []
    for idx in move:
        x, y = board.coords[idx]
        pts.append(board.index_of(w - 1 - x, y))
    a, b, c = sorted(pts)
    return (a, b, c)


def _reflect_horizontal(board: TribaBoard, move: Triangle) -> Triangle:
    h = board.height
    pts = []
    for idx in move:
        x, y = board.coords[idx]
        pts.append(board.index_of(x, h - 1 - y))
    a, b, c = sorted(pts)
    return (a, b, c)


def _mask_is_symmetric(board: TribaBoard, mask: int, axis: str) -> bool:
    m = mask
    while m:
        lsb = m & -m
        idx = lsb.bit_length() - 1
        x, y = board.coords[idx]
        nx, ny = (board.width - 1 - x, y) if axis == "vertical" else (x, board.height - 1 - y)
        if not ((mask >> board.index_of(nx, ny)) & 1):
            return False
        m ^= lsb
    return True


def _opening_move(board: TribaBoard, axis: str) -> Triangle | None:
    if axis == "vertical":
        if board.width < 3 or board.height < 2 or board.width % 2 == 0:
            return None
        if not _mask_is_symmetric(board, board.removed_mask, "vertical"):
            return None
        k = board.width // 2
        pts = (
            board.index_of(k - 1, 0),
            board.index_of(k + 1, 0),
            board.index_of(k, board.height - 1),
        )
    else:
        if board.height < 3 or board.width < 2 or board.height % 2 == 0:
            return None
        if not _mask_is_symmetric(board, board.removed_mask, "horizontal"):
            return None
        k = board.height // 2
        pts = (
            board.index_of(0, k - 1),
            board.index_of(0, k + 1),
            board.index_of(board.width - 1, k),
        )

    for idx in pts:
        if board.is_removed(idx):
            return None
    a, b, c = sorted(pts)
    return (a, b, c)


def get_mirror_move(board: TribaBoard) -> tuple[Triangle, str] | None:
    if board.current_player != 1 or len(board.moves) % 2 != 0:
        return None

    if not board.moves:
        for axis in ("vertical", "horizontal"):
            opening = _opening_move(board, axis)
            if opening is not None and board.validate_move(*opening)[0]:
                return opening, axis
        return None

    first_move = board.moves[0].move
    for axis in ("vertical", "horizontal"):
        opening = _opening_move(board, axis)
        if opening is None or first_move != opening:
            continue

        reflect = _reflect_vertical if axis == "vertical" else _reflect_horizontal
        invariant_ok = True
        for i in range(1, len(board.moves), 2):
            if i + 1 >= len(board.moves):
                break
            if reflect(board, board.moves[i].move) != board.moves[i + 1].move:
                invariant_ok = False
                break
        if not invariant_ok:
            continue

        reply = reflect(board, board.moves[-1].move)
        if board.validate_move(*reply)[0]:
            return reply, axis

    return None
