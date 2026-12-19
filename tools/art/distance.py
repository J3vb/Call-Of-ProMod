"""Optional lower-density garment panels for the gameplay meshes."""


def reduce_panels(verts, faces, smooth, ring_size):
    """Thin columns before UV projection, keeping every station and its skinning."""
    n = ring_size
    # Leave finger sweeps, piping, hardware and unstructured surfaces alone.
    if not smooth or not n or n < 14 or n % 2:
        return verts, faces, n

    rows, centers = divmod(len(verts), n)
    if (rows < 2 or centers not in (0, 2)
            or len(faces) != (rows - 1) * n + (2 * n if centers else 2)):
        return verts, faces, n

    if centers:
        # Thin horizontal sections can fold back on themselves. Preserve
        # both faces of the visor and every fringe anchor on the scarf.
        x, y, _ = zip(*verts[:n])
        spans = (max(x) - min(x), max(y) - min(y))
        if min(spans) * 3 < max(spans):
            return verts, faces, n

    columns = range(0, n, 2)
    if n == 14:
        # arms._shell puts the lower cap first. These patches wrap nine
        # outer samples around five inner ones. Match both sides point for
        # point, including the corners, so the narrow returns stay closed.
        if centers or len(faces[0]) != n:
            return verts, faces, n
        columns = (0, 2, 4, 6, 8, 9, 10, 11, 12, 13)

    width = len(columns)
    points = [verts[r * n + i] for r in range(rows) for i in columns]
    panels = []
    for r in range(rows - 1):
        for i in range(width):
            a = r * width + i
            b = r * width + (i + 1) % width
            panels.append((a, b, b + width, a + width))

    # Preserve the authored fan centers on non-planar hems and crowns.
    last = (rows - 1) * width
    if centers:
        for start, step, center in ((0, -1, verts[-2]), (last, 1, verts[-1])):
            tip = len(points)
            points.append(center)
            for i in range(width):
                panels.append((start + i, start + (i + step) % width, tip))
    else:
        panels.extend((tuple(reversed(range(width))), tuple(range(last, last + width))))
    return points, panels, width
