from __future__ import annotations

from functools import cmp_to_key
import math

Point = tuple[int, int]
Triangle = tuple[int, int, int]


def orient(a: Point, b: Point, c: Point) -> int:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def are_collinear(a: Point, b: Point, c: Point) -> bool:
    return orient(a, b, c) == 0


def all_collinear(points: list[Point]) -> bool:
    if len(points) < 3:
        return True
    p0, p1 = points[0], points[1]
    for p in points[2:]:
        if orient(p0, p1, p) != 0:
            return False
    return True


def on_segment(a: Point, b: Point, p: Point) -> bool:
    return (
        min(a[0], b[0]) <= p[0] <= max(a[0], b[0])
        and min(a[1], b[1]) <= p[1] <= max(a[1], b[1])
    )


def segments_intersect(a: Point, b: Point, c: Point, d: Point) -> bool:
    if max(a[0], b[0]) < min(c[0], d[0]) or max(c[0], d[0]) < min(a[0], b[0]):
        return False
    if max(a[1], b[1]) < min(c[1], d[1]) or max(c[1], d[1]) < min(a[1], b[1]):
        return False

    o1 = orient(a, b, c)
    o2 = orient(a, b, d)
    o3 = orient(c, d, a)
    o4 = orient(c, d, b)

    if (o1 > 0 > o2 or o1 < 0 < o2) and (o3 > 0 > o4 or o3 < 0 < o4):
        return True
    if o1 == 0 and on_segment(a, b, c):
        return True
    if o2 == 0 and on_segment(a, b, d):
        return True
    if o3 == 0 and on_segment(c, d, a):
        return True
    if o4 == 0 and on_segment(c, d, b):
        return True
    return False


def triangle_bbox(a: Point, b: Point, c: Point) -> tuple[int, int, int, int]:
    return (
        min(a[0], b[0], c[0]),
        min(a[1], b[1], c[1]),
        max(a[0], b[0], c[0]),
        max(a[1], b[1], c[1]),
    )


def bboxes_overlap(b1: tuple[int, int, int, int], b2: tuple[int, int, int, int]) -> bool:
    return not (b1[2] < b2[0] or b2[2] < b1[0] or b1[3] < b2[1] or b2[3] < b1[1])


def triangles_touch_or_intersect(
    t1: tuple[Point, Point, Point],
    t2: tuple[Point, Point, Point],
    bbox1: tuple[int, int, int, int] | None = None,
    bbox2: tuple[int, int, int, int] | None = None,
) -> bool:
    if bbox1 is None:
        bbox1 = triangle_bbox(*t1)
    if bbox2 is None:
        bbox2 = triangle_bbox(*t2)
    if not bboxes_overlap(bbox1, bbox2):
        return False

    edges1 = ((t1[0], t1[1]), (t1[1], t1[2]), (t1[2], t1[0]))
    edges2 = ((t2[0], t2[1]), (t2[1], t2[2]), (t2[2], t2[0]))

    for a, b in edges1:
        for c, d in edges2:
            if segments_intersect(a, b, c, d):
                return True
    return False


def points_on_segment(a: Point, b: Point) -> list[Point]:
    dx = b[0] - a[0]
    dy = b[1] - a[1]
    g = math.gcd(abs(dx), abs(dy))
    if g == 0:
        return [a]
    sx = dx // g
    sy = dy // g
    return [(a[0] + k * sx, a[1] + k * sy) for k in range(g + 1)]


def triangle_area2(a: Point, b: Point, c: Point) -> int:
    return abs(orient(a, b, c))


def sort_by_polar_angle(origin: Point, coords: list[Point], indices: list[int]) -> list[int]:
    ox, oy = origin

    def half_plane(dx: int, dy: int) -> int:
        return 0 if (dy > 0 or (dy == 0 and dx > 0)) else 1

    def cmp(i: int, j: int) -> int:
        dx1, dy1 = coords[i][0] - ox, coords[i][1] - oy
        dx2, dy2 = coords[j][0] - ox, coords[j][1] - oy
        h1, h2 = half_plane(dx1, dy1), half_plane(dx2, dy2)
        if h1 != h2:
            return -1 if h1 < h2 else 1
        cross = dx1 * dy2 - dy1 * dx2
        if cross != 0:
            return -1 if cross > 0 else 1
        d1 = dx1 * dx1 + dy1 * dy1
        d2 = dx2 * dx2 + dy2 * dy2
        return -1 if d1 < d2 else (1 if d1 > d2 else 0)

    return sorted(indices, key=cmp_to_key(cmp))
