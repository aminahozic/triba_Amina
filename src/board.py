from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Callable

from src.geometry import (
    Point,
    Triangle,
    are_collinear,
    bboxes_overlap,
    points_on_segment,
    segments_intersect,
    triangle_bbox,
    triangles_touch_or_intersect,
)


def _mix64(x: int) -> int:
    x = (x + 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    return (x ^ (x >> 31)) & 0xFFFFFFFFFFFFFFFF


def edge_zobrist_key(u: int, v: int) -> int:
    if u > v:
        u, v = v, u
    return _mix64((u << 16) | v)


def _build_symmetry_map(width: int, height: int, kind: str) -> list[int]:
    mp = [0] * (width * height)
    for y in range(height):
        for x in range(width):
            if kind == "identity":
                nx, ny = x, y
            elif kind == "flip_x":
                nx, ny = width - 1 - x, y
            elif kind == "flip_y":
                nx, ny = x, height - 1 - y
            elif kind == "rot_180":
                nx, ny = width - 1 - x, height - 1 - y
            elif kind == "transpose":
                nx, ny = y, x
            elif kind == "rot_90":
                nx, ny = height - 1 - y, x
            elif kind == "rot_270":
                nx, ny = y, width - 1 - x
            elif kind == "anti_diag":
                nx, ny = height - 1 - y, width - 1 - x
            else:
                raise ValueError(f"Nepoznata simetrija: {kind}")
            mp[y * width + x] = ny * width + nx
    return mp


def _transform_mask(mask: int, mp: list[int]) -> int:
    out = 0
    m = mask
    while m:
        lsb = m & -m
        idx = lsb.bit_length() - 1
        out |= 1 << mp[idx]
        m ^= lsb
    return out


@dataclass(frozen=True)
class MoveRecord:
    move: Triangle
    player: int
    points: tuple[Point, Point, Point]
    bbox: tuple[int, int, int, int]
    added_blocked_mask: int
    sym_edge_hashes: tuple[int, ...]


class TribaBoard:
    def __init__(
        self,
        width: int,
        height: int,
        removed_points: set[Point] | None = None,
    ) -> None:
        if not (1 <= width <= 20 and 1 <= height <= 20):
            raise ValueError("Dimenzije table moraju biti između 1 i 20.")
        self.width = width
        self.height = height
        self.num_points = width * height
        self.coords: list[Point] = [(x, y) for y in range(height) for x in range(width)]

        self.removed_mask = 0
        if removed_points:
            for x, y in removed_points:
                if 0 <= x < width and 0 <= y < height:
                    self.removed_mask |= 1 << self.index_of(x, y)

        self.blocked_mask = 0
        self.moves: list[MoveRecord] = []
        self.current_player = 1
        self._valid_sym_maps: list[list[int]] = []
        self._valid_sym_inv_maps: list[list[int]] = []
        self.sym_zobrist: list[int] = []
        self._recompute_symmetries()

    def _recompute_symmetries(self) -> None:
        kinds = ["identity", "flip_x", "flip_y", "rot_180"]
        if self.width == self.height:
            kinds.extend(["transpose", "rot_90", "rot_270", "anti_diag"])

        valid: list[list[int]] = []
        inv_valid: list[list[int]] = []
        for kind in kinds:
            mp = _build_symmetry_map(self.width, self.height, kind)
            if _transform_mask(self.removed_mask, mp) == self.removed_mask:
                valid.append(mp)
                inv = [0] * len(mp)
                for i, j in enumerate(mp):
                    inv[j] = i
                inv_valid.append(inv)

        self._valid_sym_maps = valid
        self._valid_sym_inv_maps = inv_valid
        self.sym_zobrist = [0] * len(valid)

    @property
    def num_symmetries(self) -> int:
        return len(self._valid_sym_maps)

    @property
    def zobrist(self) -> int:
        return self.sym_zobrist[0]

    @property
    def canonical_zobrist(self) -> int:
        return min(self.sym_zobrist)

    def canonical_key_and_sym(self) -> tuple[int, int]:
        best_si = 0
        best_key = self.sym_zobrist[0]
        for si in range(1, len(self.sym_zobrist)):
            k = self.sym_zobrist[si]
            if k < best_key:
                best_key = k
                best_si = si
        return best_key, best_si

    def move_to_canonical(self, move: Triangle, sym_idx: int) -> Triangle:
        mp = self._valid_sym_maps[sym_idx]
        a, b, c = sorted((mp[move[0]], mp[move[1]], mp[move[2]]))
        return (a, b, c)

    def move_from_canonical(self, move: Triangle, sym_idx: int) -> Triangle:
        inv = self._valid_sym_inv_maps[sym_idx]
        a, b, c = sorted((inv[move[0]], inv[move[1]], inv[move[2]]))
        return (a, b, c)

    def index_of(self, x: int, y: int) -> int:
        return y * self.width + x

    def point_of(self, idx: int) -> Point:
        return self.coords[idx]

    def is_removed(self, idx: int) -> bool:
        return bool((self.removed_mask >> idx) & 1)

    def is_blocked(self, idx: int) -> bool:
        return bool((self.blocked_mask >> idx) & 1)

    def is_free(self, idx: int) -> bool:
        return not (((self.blocked_mask | self.removed_mask) >> idx) & 1)

    def toggle_removed(self, x: int, y: int) -> None:
        if self.moves:
            raise ValueError("Izbačene tačke se mogu mijenjati samo prije prvog poteza.")
        if not (0 <= x < self.width and 0 <= y < self.height):
            raise ValueError("Tačka je izvan granica table.")
        self.removed_mask ^= 1 << self.index_of(x, y)
        self._recompute_symmetries()

    def free_indices(self) -> list[int]:
        unavailable = self.blocked_mask | self.removed_mask
        return [i for i in range(self.num_points) if not ((unavailable >> i) & 1)]

    def is_edge_legal(self, u: int, v: int) -> bool:
        pu = self.coords[u]
        pv = self.coords[v]
        eb = (min(pu[0], pv[0]), min(pu[1], pv[1]), max(pu[0], pv[0]), max(pu[1], pv[1]))
        for rec in self.moves:
            if not bboxes_overlap(eb, rec.bbox):
                continue
            p0, p1, p2 = rec.points
            if (
                segments_intersect(pu, pv, p0, p1)
                or segments_intersect(pu, pv, p1, p2)
                or segments_intersect(pu, pv, p2, p0)
            ):
                return False
        return True

    def validate_move(self, a: int, b: int, c: int) -> tuple[bool, str]:
        for idx in (a, b, c):
            if not (0 <= idx < self.num_points):
                return False, "Odabrana tačka je izvan table."
        if len({a, b, c}) < 3:
            return False, "Potrebno je odabrati tri različite tačke."

        for idx in (a, b, c):
            if self.is_removed(idx):
                return False, "Izbačena tačka ne može biti vrh trougla."
            if self.is_blocked(idx):
                return False, "Tačka je već iskorištena ili leži na stranici postojećeg trougla."

        pa, pb, pc = self.coords[a], self.coords[b], self.coords[c]
        if are_collinear(pa, pb, pc):
            return False, "Odabrane tri tačke leže na istoj pravoj."

        bbox = triangle_bbox(pa, pb, pc)
        pts = (pa, pb, pc)
        for rec in self.moves:
            if triangles_touch_or_intersect(pts, rec.points, bbox, rec.bbox):
                return False, "Novi trougao siječe ili dodiruje postojeći trougao."

        return True, ""

    def apply_move(self, a: int, b: int, c: int, validate: bool = True) -> MoveRecord:
        if validate:
            ok, reason = self.validate_move(a, b, c)
            if not ok:
                raise ValueError(reason)

        s = tuple(sorted((a, b, c)))
        pa, pb, pc = self.coords[s[0]], self.coords[s[1]], self.coords[s[2]]
        tri_mask = 0
        for p, q in ((pa, pb), (pb, pc), (pc, pa)):
            for x, y in points_on_segment(p, q):
                tri_mask |= 1 << (y * self.width + x)

        added_mask = tri_mask & ~self.blocked_mask & ~self.removed_mask
        sym_hashes = tuple(
            edge_zobrist_key(mp[s[0]], mp[s[1]])
            ^ edge_zobrist_key(mp[s[1]], mp[s[2]])
            ^ edge_zobrist_key(mp[s[0]], mp[s[2]])
            for mp in self._valid_sym_maps
        )

        rec = MoveRecord(
            move=(s[0], s[1], s[2]),
            player=self.current_player,
            points=(pa, pb, pc),
            bbox=triangle_bbox(pa, pb, pc),
            added_blocked_mask=added_mask,
            sym_edge_hashes=sym_hashes,
        )
        self.blocked_mask |= added_mask
        self.moves.append(rec)
        for si, eh in enumerate(sym_hashes):
            self.sym_zobrist[si] ^= eh
        self.current_player = 3 - self.current_player
        return rec

    def undo_move(self) -> MoveRecord:
        if not self.moves:
            raise ValueError("Nema poteza za poništavanje.")
        rec = self.moves.pop()
        self.blocked_mask ^= rec.added_blocked_mask
        for si, eh in enumerate(rec.sym_edge_hashes):
            self.sym_zobrist[si] ^= eh
        self.current_player = rec.player
        return rec

    def first_legal_move(self, check_time: Callable[[], None] | None = None) -> Triangle | None:
        """Prvi legalni trougao ili None, bez generisanja svih kombinacija."""
        free = self.free_indices()
        n = len(free)
        if n < 3:
            return None

        coords = self.coords
        edge_cache: dict[int, bool] = {}

        def edge_ok(a: int, b: int) -> bool:
            key = (a << 10) | b if a < b else (b << 10) | a
            res = edge_cache.get(key)
            if res is None:
                res = self.is_edge_legal(a, b)
                edge_cache[key] = res
            return res

        for i in range(n - 2):
            if check_time is not None:
                check_time()
            u = free[i]
            pu = coords[u]
            vis: list[int] = []
            non_collinear_found = False
            for j in range(i + 1, n):
                if check_time is not None and j % 32 == 0:
                    check_time()
                v = free[j]
                if not edge_ok(u, v):
                    continue
                pv = coords[v]
                if vis and not non_collinear_found:
                    if not are_collinear(pu, coords[vis[0]], pv):
                        non_collinear_found = True
                if non_collinear_found:
                    for w in vis:
                        if are_collinear(pu, pv, coords[w]):
                            continue
                        if edge_ok(v, w):
                            return (u, w, v)
                vis.append(v)
        return None


    def has_legal_move(self) -> bool:
        return self.first_legal_move() is not None

    def copy(self) -> TribaBoard:
        clone = TribaBoard(self.width, self.height)
        clone.removed_mask = self.removed_mask
        clone.blocked_mask = self.blocked_mask
        clone.moves = list(self.moves)
        clone.current_player = self.current_player
        clone._valid_sym_maps = self._valid_sym_maps
        clone._valid_sym_inv_maps = self._valid_sym_inv_maps
        clone.sym_zobrist = list(self.sym_zobrist)
        return clone

    def to_dict(self) -> dict:
        return {
            "width": self.width,
            "height": self.height,
            "current_player": self.current_player,
            "removed": [list(self.coords[i]) for i in range(self.num_points) if self.is_removed(i)],
            "blocked": [list(self.coords[i]) for i in range(self.num_points) if self.is_blocked(i)],
            "moves": [
                {
                    "player": rec.player,
                    "points": [list(p) for p in rec.points],
                    "indices": list(rec.move),
                }
                for rec in self.moves
            ],
        }
