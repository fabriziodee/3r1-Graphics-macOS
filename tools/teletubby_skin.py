"""Generate a reversible runtime Teletubby texture override pack for VIctory.

Reads the local read-only GTA VI TTPF texture pools (never modifying any game
file) to compute 128-bit FNV-1a packed-mip fingerprints for the main
characters (Jason / `player_story000_01` and Lucia / `player_story000_00`),
and writes 100% original procedural Teletubby DX10 DDS textures plus a
`manifest.txt` consumed by VIctory when `VICTORY_TEX_OVERRIDE=<out_dir>` is
set.

Standard library only; no game bytes are bundled or emitted into the repo.

Usage:
    python3 -I tools/teletubby_skin.py \\
        --game-dir /path/to/game \\
        --out-dir  /path/to/skins/teletubby-purple \\
        --color    purple|green|yellow|red|duo \\
        [--preview-dir /path/to/png_previews] \\
        [--character both|jason|lucia]
"""
from __future__ import annotations

import argparse
import glob
import math
import os
import struct
import sys
import zlib

# -I keeps the script directory off sys.path, so add it explicitly before importing sibling tools.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ttpf_mips  # noqa: E402

FNV_OFFSET = 0x6C62272E07BB014262B821756295C58D
FNV_PRIME = 0x0000000001000000000000000000013B
MASK128 = (1 << 128) - 1

# Classic Teletubby palettes: (primary_fur_rgb, highlight_fur_rgb, shadow_fur_rgb, face_rgb, cheek_rgb)
PRESETS: dict[str, dict[str, tuple[int, int, int]]] = {
    "purple": {  # Tinky Winky
        "fur": (126, 46, 198),
        "fur_hi": (166, 86, 232),
        "fur_lo": (72, 22, 124),
        "face": (244, 220, 202),
        "cheek": (240, 152, 156),
        "lip": (214, 118, 128),
    },
    "green": {  # Dipsy
        "fur": (106, 202, 44),
        "fur_hi": (152, 236, 84),
        "fur_lo": (56, 128, 22),
        "face": (222, 186, 154),
        "cheek": (218, 134, 124),
        "lip": (188, 102, 102),
    },
    "yellow": {  # Laa-Laa
        "fur": (244, 202, 24),
        "fur_hi": (255, 232, 92),
        "fur_lo": (176, 134, 10),
        "face": (244, 218, 196),
        "cheek": (242, 150, 150),
        "lip": (214, 118, 124),
    },
    "red": {  # Po
        "fur": (224, 34, 42),
        "fur_hi": (250, 82, 86),
        "fur_lo": (140, 16, 22),
        "face": (245, 222, 204),
        "cheek": (242, 152, 156),
        "lip": (214, 116, 126),
    },
}

VALID_COLORS = ("purple", "green", "yellow", "red", "duo")
PACK_VERSION = 4

# Target descriptors for Jason (player_story000_01) and Lucia (player_story000_00).
# Each entry: (name, owner, role, asset_key_or_shape, extra_live_mip_hashes)
# - `asset_key_or_shape` is either a 64-bit TTPF AssetKey resolved against local read-only
#   `data/ttdb/peds/*.ttpf` pools (deriving zlib-coded mip hashes directly from game files), or
#   an explicit `(width, height, dxgi_format, mip_count)` tuple for runtime-only variants whose
#   mip 0/1 do not share another target's TTPF AssetKey.
# - `extra_live_mip_hashes` supplies 128-bit FNV-1a fingerprints for BCPack-coded tail mips (mips
#   3..7 of the 512x1024 BC7 body skin sheets) that cannot be decoded offline without a calibrated
#   BCPack BC7 history table. They are one-way hashes only (zero game bytes).
TARGETS = (
    # --- Jason (player_story000_01) ---
    ("jason_head", "jason", "head", 0xC85EE3B916769181, ()),
    ("jason_hands_feet", "jason", "fur", 0x702E9063BE82161D, ()),
    (
        "jason_upper_skin",
        "jason",
        "torso_tv",
        0xC17045096FB434EB,
        (
            (3, "f099d3896a775c6367d557e4d7eaffba"),
            (4, "2a2383d59c28323d22afa1ec35f5a166"),
            (5, "c847a5c733d1ca7fc564b35d1a5dcc92"),
            (6, "a32c303816dbb8039ca798884e696ff4"),
            (7, "bb1ea48afdbb2db0c773c857b389f136"),
        ),
    ),
    (
        "jason_lower_skin",
        "jason",
        "fur",
        0xC1EA3112FBC3488C,
        (
            (3, "fe086079600ef6c6c5b844faa70480de"),
            (4, "d50927202dc32ba8a7bb92d62c807ceb"),
            (5, "b50cfa3997d24225bd978a7942fad75e"),
            (6, "ad2b2156c18eb05fb40e5b53cf9cf935"),
            (7, "9e94c539e6f8d8baa4df3d5d9e6f405c"),
        ),
    ),
    ("jason_shirt_gray", "jason", "fur", 0x241279039E5F1E38, ()),
    ("jason_top_charcoal", "jason", "fur", 0x12705E252A164C68, ()),
    ("jason_top_red", "jason", "fur", 0xF12DA4F8BEBAFC43, ()),
    ("jason_shirt_hawaiian", "jason", "fur", 0xF3E14F89268759BB, ()),
    ("jason_jeans_a", "jason", "fur", 0xBC20F28813B3A5AA, ()),
    ("jason_jeans_b", "jason", "fur", 0xC9FA28F1F178B5B7, ()),
    ("jason_shorts", "jason", "fur", 0x925715BDA75171CF, ()),
    ("jason_garment_tan", "jason", "fur", 0xB228E7B6AAE766E6, ()),
    ("jason_boots", "jason", "fur", 0x3AD336E9CA0CA49A, ()),
    ("jason_camo", "jason", "fur", 0x6EA76EE6FF233270, ()),
    # --- Lucia (player_story000_00) ---
    ("lucia_head", "lucia", "head", 0x8EDB5664DA38C47E, ()),
    ("lucia_hands_feet", "lucia", "fur", 0x9138399AD1C3EE70, ()),
    (
        "lucia_upper_skin",
        "lucia",
        "torso_tv",
        0x61210A63220F6879,
        (
            (3, "8d841d42ba3a676d5d23447f48628b10"),
            (4, "c3670bfa7a562e5ac985496b5a4322f0"),
            (5, "f13bb1bcdfcf67522fbeeccd233b2a8f"),
            (6, "4e2f3f508c81eb5eff051ccc0e5d1db0"),
            (7, "19d3f749c8c68b110801c9136fcccc0d"),
        ),
    ),
    (
        "lucia_upper_skin_alt",
        "lucia",
        "torso_tv",
        (512, 1024, 99, 8),
        (
            (3, "b1767e0cb5ad3f3ced59262924e62747"),
            (4, "968d08d1152bbf56aeba10b817e42470"),
            (5, "870f548ea89d30ee24c03a265a5fd888"),
            (6, "c7d99d52519bde8b38a96413fef38dc3"),
            (7, "c14290c63ebcf7fa93905cecdde6a881"),
        ),
    ),
    (
        "lucia_lower_skin",
        "lucia",
        "fur",
        0x684784BDAAF9DD3C,
        (
            (3, "011f43ca4be416013d087961578d872f"),
            (4, "7841fb611b9c1d765c4976f82c9bfefe"),
            (5, "3c80d577357f6e85d3cb2e626387da27"),
            (6, "918201fa7730427222b5d42354c590f2"),
            (7, "5f6309f8de98f2daa79514b2d3c8eaee"),
        ),
    ),
    ("lucia_garment_gray", "lucia", "fur", 0xA923B94B89B54F80, ()),
    ("lucia_pants_dark", "lucia", "fur", 0x075608DFC3558934, ()),
    ("lucia_camo", "lucia", "fur", 0x7486EA8330313933, ()),
    ("lucia_white_fabric", "lucia", "fur", 0x9A1908DEE7C7BD32, ()),
)

# Runtime MUV garment material overrides for GTA VI's `ped_standard_muv*` shaders
# (which carry no `diffusetex` slot and read per-zone color ramps from the global
# 4,915,200-byte MATERIALS buffer). Each entry:
#   (name, owner, slot_kind, anchor_asset_key, orig_filter, belly_tv, flags_or)
# `orig_filter = (rrggbb, tol)` checks the garment's original zone-0 mid RGB in
# title memory so NPCs wearing the same mesh in a different colorway (e.g. Cal's
# yellow cap `603700` on `hatcapcasual_mr1_009`) remain 100% untouched.
MUV_TARGETS = (
    # Jason's playable *Just Like Paradise* white long-sleeve fishing shirt
    # (`speculartex`, 512x512 BC7, all 7 non-4x4 mips zlib-coded, 0 collisions
    # across all 57 retail TTPF pools). Front torso UV0 center (0.312, 0.655)
    # receives the procedural silver belly-TV `materialid` mask.
    ("jason_boat_shirt", "jason", "spec", 0xD8D22FD8E3573023, ("cac6ca", 32), True, 0xFFFFFFFE),
    # Jason's playable *Just Like Paradise* dark charcoal cargo shorts
    # (`shortscargo_mr1_000_regular_lw_long_full` bump, 512x512 BC5, 0 collisions).
    ("jason_boat_shorts", "jason", "bump", 0x79BB549B8524FAA0, ("161823", 28), False, 0),
    # Jason's playable *Just Like Paradise* black backwards cap
    # (`hatcapcasual_mr1_009_regular_ws00_full` bump, 512x512 BC5, 0 collisions;
    # colorway-filtered to black `030303` so Cal's yellow cap `603700` stays yellow).
    ("jason_boat_cap", "jason", "bump", 0xEEBA77B68767EA42, ("030303", 24), False, 0),
)

# Zone R-channel bytes for `ped_standard_muv`'s `min(7, uint(tex.r * 63.0))` lookup.
MUV_ZONE_BYTES: dict[int, int] = {
    0: 0,   # 0/255 * 63 = 0.00 -> zone 0 (Teletubby fur)
    4: 18,  # 18/255 * 63 = 4.45 -> zone 4 (recessed fur drop-shadow rim around bezel)
    5: 22,  # 22/255 * 63 = 5.44 -> zone 5 (dark metallic TV bezel)
    6: 26,  # 26/255 * 63 = 6.42 -> zone 6 (bright silver-gray CRT belly-TV screen)
    7: 30,  # 30/255 * 63 = 7.41 -> zone 7 (diagonal glossy CRT glass reflection)
}


def fnv1a_128(data: bytes) -> str:
    h = FNV_OFFSET
    for b in data:
        h ^= b
        h = (h * FNV_PRIME) & MASK128
    return f"{h:032x}"


def _clamp(v: float) -> int:
    if v <= 0.0:
        return 0
    if v >= 255.0:
        return 255
    return int(v + 0.5)


def _lerp_rgb(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def _hash2(x: int, y: int) -> float:
    n = (x * 374761393 + y * 668265263) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def _plush_noise(x: int, y: int) -> float:
    """Tileable 128x128 soft plush fleece height variation in [-1, 1]."""
    x0 = x & 127
    y0 = y & 127
    fine = _hash2(x0, y0)
    # Soft directional tuft clusters at 2px and 4px scale
    med = _hash2(x0 >> 1, y0 >> 1)
    coarse = _hash2(x0 >> 2, y0 >> 2)
    wave = 0.5 + 0.5 * math.sin((x0 * 0.19635) + math.cos(y0 * 0.14726) * 1.4)
    return (fine * 0.35 + med * 0.35 + coarse * 0.20 + wave * 0.10) * 2.0 - 1.0


def _fur_pixel(x: int, y: int, pal: dict[str, tuple[int, int, int]]) -> tuple[int, int, int]:
    n = _plush_noise(x, y)
    base = pal["fur"]
    if n >= 0.0:
        c = _lerp_rgb(base, pal["fur_hi"], n * 0.42)
    else:
        c = _lerp_rgb(base, pal["fur_lo"], (-n) * 0.38)
    return (_clamp(c[0]), _clamp(c[1]), _clamp(c[2]))


# --- Fast pure-Python BC1 & BC7 Mode 6 encoders -----------------------------

def _rgb_to_565(r: int, g: int, b: int) -> int:
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


def _decode_565(c: int) -> tuple[int, int, int]:
    r = (c >> 11) & 31
    g = (c >> 5) & 63
    b = c & 31
    return ((r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2))


def encode_bc1_block(rgba_block: list[tuple[int, int, int]]) -> bytes:
    """Encode 16 RGB pixels (4x4) into an 8-byte opaque BC1 block."""
    # Pick endpoints by projecting onto luminance axis (fast, clean for plush/skin/bezel gradients).
    min_l = 1_000_000
    max_l = -1
    p_min = rgba_block[0]
    p_max = rgba_block[0]
    for p in rgba_block:
        lum = p[0] * 77 + p[1] * 150 + p[2] * 29
        if lum < min_l:
            min_l = lum
            p_min = p
        if lum > max_l:
            max_l = lum
            p_max = p
    c0 = _rgb_to_565(*p_max)
    c1 = _rgb_to_565(*p_min)
    if c0 == c1:
        # Solid block: index 0 for all pixels; ensure c0 >= c1 (or equal -> opaque 4-color? In BC1 c0<=c1 is 3-color+alpha, index 0 is still c0!).
        return struct.pack("<HHI", c0, c1, 0)
    if c0 < c1:
        c0, c1 = c1, c0
    e0 = _decode_565(c0)
    e1 = _decode_565(c1)
    pal = (
        e0,
        e1,
        ((2 * e0[0] + e1[0] + 1) // 3, (2 * e0[1] + e1[1] + 1) // 3, (2 * e0[2] + e1[2] + 1) // 3),
        ((e0[0] + 2 * e1[0] + 1) // 3, (e0[1] + 2 * e1[1] + 1) // 3, (e0[2] + 2 * e1[2] + 1) // 3),
    )
    bits = 0
    for i, (r, g, b) in enumerate(rgba_block):
        best_j = 0
        best_d = 1_000_000_000
        for j, (pr, pg, pb) in enumerate(pal):
            dr = r - pr
            dg = g - pg
            db = b - pb
            d = dr * dr + dg * dg + db * db
            if d < best_d:
                best_d = d
                best_j = j
        bits |= best_j << (i * 2)
    return struct.pack("<HHI", c0, c1, bits)


def encode_bc7_mode6_block(rgb_block: list[tuple[int, int, int]]) -> bytes:
    """Encode 16 opaque RGB pixels (4x4) into a 16-byte BC7 Mode 6 block.

    BC7 Mode 6 layout (128 bits LSB-first):
      - bits 0..6:    mode bits = 0b1000000 (6 zero bits then 1)
      - bits 7..20:   R0 (7b), R1 (7b)
      - bits 21..34:  G0 (7b), G1 (7b)
      - bits 35..48:  B0 (7b), B1 (7b)
      - bits 49..62:  A0 (7b)=127, A1 (7b)=127
      - bits 63..64:  P0 (1b)=1, P1 (1b)=1  (so reconstructed 8-bit alpha = 255)
      - bits 65..127: 16 indices (anchor pixel 0 uses 3 bits; pixels 1..15 use 4 bits)
    """
    min_l = 1_000_000
    max_l = -1
    p0 = rgb_block[0]
    p1 = rgb_block[0]
    for p in rgb_block:
        lum = p[0] * 77 + p[1] * 150 + p[2] * 29
        if lum < min_l:
            min_l = lum
            p0 = p
        if lum > max_l:
            max_l = lum
            p1 = p

    # Quantize endpoints to 7-bit + P-bit=1 -> effective 8-bit value is (v7 << 1) | 1.
    r0, g0, b0 = p0[0] >> 1, p0[1] >> 1, p0[2] >> 1
    r1, g1, b1 = p1[0] >> 1, p1[1] >> 1, p1[2] >> 1
    er0, eg0, eb0 = (r0 << 1) | 1, (g0 << 1) | 1, (b0 << 1) | 1
    er1, eg1, eb1 = (r1 << 1) | 1, (g1 << 1) | 1, (b1 << 1) | 1

    dr = er1 - er0
    dg = eg1 - eg0
    db = eb1 - eb0
    denom = dr * dr + dg * dg + db * db

    if denom == 0:
        indices = [0] * 16
    else:
        indices = []
        for r, g, b in rgb_block:
            t = ((r - er0) * dr + (g - eg0) * dg + (b - eb0) * db) / denom
            if t <= 0.0:
                indices.append(0)
            elif t >= 1.0:
                indices.append(15)
            else:
                indices.append(int(t * 15.0 + 0.5))

    # Anchor pixel 0 must have MSB=0 (index <= 7). If > 7, swap endpoints and invert indices.
    if indices[0] > 7:
        r0, r1 = r1, r0
        g0, g1 = g1, g0
        b0, b1 = b1, b0
        indices = [15 - idx for idx in indices]

    v = 1 << 6  # Mode 6
    v |= (r0 & 0x7F) << 7
    v |= (r1 & 0x7F) << 14
    v |= (g0 & 0x7F) << 21
    v |= (g1 & 0x7F) << 28
    v |= (b0 & 0x7F) << 35
    v |= (b1 & 0x7F) << 42
    v |= 0x7F << 49  # A0 = 127
    v |= 0x7F << 56  # A1 = 127
    v |= 1 << 63     # P0 = 1
    v |= 1 << 64     # P1 = 1

    bitpos = 65
    v |= (indices[0] & 0x7) << bitpos
    bitpos += 3
    for idx in indices[1:]:
        v |= (idx & 0xF) << bitpos
        bitpos += 4

    return v.to_bytes(16, "little")


def _encode_image_blocks(
    rgb_buf: bytes,
    w: int,
    h: int,
    dxgi: int,
    tile_blocks: list[bytes] | None = None,
    tile_bw: int = 0,
    tile_bh: int = 0,
    dirty_rect: tuple[int, int, int, int] | None = None,
    dirty_rects: list[tuple[int, int, int, int]] | None = None,
) -> bytes:
    """Encode an RGB byte buffer into packed BC1 (dxgi 71/72) or BC7 (dxgi 98/99) blocks.

    When `tile_blocks` + `dirty_rects` are supplied, blocks outside every dirty rect are copied
    directly from the pre-encoded seamless plush fur tile, making 1024x1024 encoding ~8x faster.
    """
    is_bc1 = dxgi in (70, 71, 72)
    enc = encode_bc1_block if is_bc1 else encode_bc7_mode6_block
    bw = max(1, (w + 3) // 4)
    bh = max(1, (h + 3) // 4)
    rects = dirty_rects if dirty_rects is not None else ([dirty_rect] if dirty_rect is not None else None)
    out = bytearray()
    for by in range(bh):
        y0 = by * 4
        for bx in range(bw):
            x0 = bx * 4
            if tile_blocks is not None and rects is not None:
                inside = False
                for rx0, ry0, rx1, ry1 in rects:
                    if x0 + 4 > rx0 and x0 < rx1 and y0 + 4 > ry0 and y0 < ry1:
                        inside = True
                        break
                if not inside:
                    out.extend(tile_blocks[(by % tile_bh) * tile_bw + (bx % tile_bw)])
                    continue
            pix: list[tuple[int, int, int]] = []
            for dy in range(4):
                yy = y0 + dy
                if yy >= h:
                    yy = h - 1
                row_off = yy * w * 3
                for dx in range(4):
                    xx = x0 + dx
                    if xx >= w:
                        xx = w - 1
                    o = row_off + xx * 3
                    pix.append((rgb_buf[o], rgb_buf[o + 1], rgb_buf[o + 2]))
            out.extend(enc(pix))
    return bytes(out)


def _downsample_rgb2x(src: bytes, w: int, h: int) -> tuple[int, int, bytes]:
    nw = max(1, w // 2)
    nh = max(1, h // 2)
    dst = bytearray(nw * nh * 3)
    for y in range(nh):
        sy0 = min(h - 1, y * 2)
        sy1 = min(h - 1, y * 2 + 1)
        r0 = sy0 * w * 3
        r1 = sy1 * w * 3
        do = y * nw * 3
        for x in range(nw):
            sx0 = min(w - 1, x * 2) * 3
            sx1 = min(w - 1, x * 2 + 1) * 3
            dst[do] = (src[r0 + sx0] + src[r0 + sx1] + src[r1 + sx0] + src[r1 + sx1] + 2) >> 2
            dst[do + 1] = (src[r0 + sx0 + 1] + src[r0 + sx1 + 1] + src[r1 + sx0 + 1] + src[r1 + sx1 + 1] + 2) >> 2
            dst[do + 2] = (src[r0 + sx0 + 2] + src[r0 + sx1 + 2] + src[r1 + sx0 + 2] + src[r1 + sx1 + 2] + 2) >> 2
            do += 3
    return nw, nh, bytes(dst)


def _build_dx10_dds(w: int, h: int, dxgi: int, mip_payloads: list[bytes]) -> bytes:
    payload = b"".join(mip_payloads)
    return ttpf_mips.dds_bytes(w, h, dxgi, len(mip_payloads), len(mip_payloads[0]), payload)


# --- Procedural Teletubby artwork generators --------------------------------

def _make_fur_tile(pal: dict[str, tuple[int, int, int]], size: int = 128) -> bytes:
    buf = bytearray(size * size * 3)
    o = 0
    for y in range(size):
        for x in range(size):
            r, g, b = _fur_pixel(x, y, pal)
            buf[o] = r
            buf[o + 1] = g
            buf[o + 2] = b
            o += 3
    return bytes(buf)


def _preencode_tile(tile_rgb: bytes, size: int, dxgi: int) -> list[bytes]:
    is_bc1 = dxgi in (70, 71, 72)
    enc = encode_bc1_block if is_bc1 else encode_bc7_mode6_block
    bw = size // 4
    blocks: list[bytes] = []
    for by in range(bw):
        for bx in range(bw):
            pix = []
            for dy in range(4):
                ro = (by * 4 + dy) * size * 3
                for dx in range(4):
                    o = ro + (bx * 4 + dx) * 3
                    pix.append((tile_rgb[o], tile_rgb[o + 1], tile_rgb[o + 2]))
            blocks.append(enc(pix))
    return blocks


def generate_fur_dds(w: int, h: int, dxgi: int, mips: int, pal: dict[str, tuple[int, int, int]]) -> tuple[bytes, bytes]:
    """Generate a tiled plush Teletubby fur DDS with full mip chain. Returns (dds_bytes, mip0_preview_rgb_256)."""
    tile_sz = 128
    tile_rgb = _make_fur_tile(pal, tile_sz)
    # Build mip chain for the tile itself down to 4x4 so every mip level tiles in O(blocks) without re-encoding!
    tile_mips_rgb: list[tuple[int, bytes]] = [(tile_sz, tile_rgb)]
    cw, cur = tile_sz, tile_rgb
    while cw > 4:
        cw, _, cur = _downsample_rgb2x(cur, cw, cw)
        tile_mips_rgb.append((cw, cur))

    mip_payloads: list[bytes] = []
    for level in range(mips):
        mw = max(1, w >> level)
        mh = max(1, h >> level)
        # Pick matching scale of the seamless fur tile
        t_idx = min(level, len(tile_mips_rgb) - 1)
        tsz, trgb = tile_mips_rgb[t_idx]
        if mw >= tsz and mh >= tsz and (mw % tsz == 0) and (mh % tsz == 0):
            tb = _preencode_tile(trgb, tsz, dxgi)
            tbw = tsz // 4
            bw = mw // 4
            bh = mh // 4
            out = bytearray()
            for by in range(bh):
                row_base = (by % tbw) * tbw
                for bx in range(bw):
                    out.extend(tb[row_base + (bx % tbw)])
            mip_payloads.append(bytes(out))
        else:
            # Small mip: extract top-left mw x mh crop of tile (wrapping) and encode directly
            small = bytearray(mw * mh * 3)
            o = 0
            for y in range(mh):
                sy = y % tsz
                for x in range(mw):
                    sx = x % tsz
                    so = (sy * tsz + sx) * 3
                    small[o:o + 3] = trgb[so:so + 3]
                    o += 3
            mip_payloads.append(_encode_image_blocks(bytes(small), mw, mh, dxgi))
    return _build_dx10_dds(w, h, dxgi, mip_payloads), tile_rgb


def _in_mouth_interior(u: float, v: float) -> bool:
    """Bottom-left mouth cavity/throat UV island in RAGE's canonical head sheet."""
    return (
        (u < 0.120 and v > 0.785)
        or (u < 0.235 and v > 0.815)
        or (u < 0.310 and v > 0.855)
    )


def _in_teeth_gums(u: float, v: float) -> bool:
    """Bottom-right teeth/gums/palate UV island in RAGE's canonical head sheet.

    Tightly excludes the side-of-neck UV strip at u=0.66..0.81, v=0.75..0.855.
    """
    return (u > 0.815 and v > 0.780) or (u > 0.690 and v > 0.860)


def _paint_head_pixel(
    u: float,
    v: float,
    x: int,
    y: int,
    pal: dict[str, tuple[int, int, int]],
) -> tuple[int, int, int]:
    """Render one pixel of the Teletubby hood + pale cream face oval on RAGE's canonical head UV."""
    # Bottom-left (mouth interior / throat) and bottom-right (teeth & gums): preserve clean mouth UVs!
    if v > 0.775:
        if _in_mouth_interior(u, v):
            return (78, 36, 38)
        if _in_teeth_gums(u, v):
            if v > 0.905:
                tooth = 0.94 + 0.06 * math.cos((u - 0.69) * 95.0)
                return (_clamp(236 * tooth), _clamp(230 * tooth), _clamp(220 * tooth))
            if v > 0.860:
                return (186, 86, 88)  # gums
            return (222, 214, 206)    # upper palate

    # Teletubby face oval centered on RAGE's canonical face (brows v=0.275, eyes v=0.325, lips v=0.495, chin v=0.58)
    cu, cv = 0.50, 0.410
    ru, rv = 0.175, 0.184
    du = (u - cu) / ru
    dv = (v - cv) / rv
    # Slight cute widening at the cheeks (v around 0.46) and gentle brow clearance at top
    cheek_bulge = 1.0 + 0.08 * math.exp(-((v - 0.465) / 0.075) ** 2)
    r_oval = math.hypot(du / cheek_bulge, dv)

    if r_oval >= 1.15:
        # Pure plush Teletubby hood wrapping forehead, scalp, ears, jaw & neck!
        return _fur_pixel(x, y, pal)

    if r_oval >= 0.985:
        # Padded plush hood rim framing the face opening (3D bevel highlight + inner seam crease)
        t = (r_oval - 0.985) / (1.15 - 0.985)  # 0 at face edge -> 1 at outer fur
        fur = _fur_pixel(x, y, pal)
        if t < 0.18:
            # Deep cozy shadow tuck right against face edge
            s = t / 0.18
            rim = _lerp_rgb(pal["fur_lo"], fur, 0.25 + 0.75 * s)
            return (_clamp(rim[0] * 0.78), _clamp(rim[1] * 0.78), _clamp(rim[2] * 0.78))
        if t < 0.65:
            # Raised plush padded highlight ridge
            bump = math.sin(((t - 0.18) / 0.47) * math.pi)
            rim = _lerp_rgb(fur, pal["fur_hi"], bump * 0.58)
            return (_clamp(rim[0]), _clamp(rim[1]), _clamp(rim[2]))
        # Subtle outer stitch line
        stitch = math.exp(-((t - 0.80) / 0.055) ** 2)
        rim = _lerp_rgb(fur, pal["fur_lo"], stitch * 0.45)
        return (_clamp(rim[0]), _clamp(rim[1]), _clamp(rim[2]))

    # Inside the smooth porcelain-cream Teletubby face oval!
    col = (float(pal["face"][0]), float(pal["face"][1]), float(pal["face"][2]))

    # Soft inner ambient-occlusion shadow right inside the plush hood rim
    if r_oval > 0.86:
        ao = ((r_oval - 0.86) / (0.985 - 0.86)) ** 1.6
        col = _lerp_rgb(col, (col[0] * 0.76, col[1] * 0.73, col[2] * 0.75), ao)

    # Warm rosy Teletubby cheeks!
    for cx in (0.392, 0.608):
        dc = math.hypot((u - cx) / 0.058, (v - 0.448) / 0.044)
        if dc < 1.35:
            blush = math.exp(-(dc * dc) * 1.45) * 0.52
            col = _lerp_rgb(col, pal["cheek"], blush)

    # Gentle cute curved Teletubby eyebrows (above eyes at v=0.325)
    for ex, sgn in ((0.425, -1.0), (0.575, 1.0)):
        bx = (u - ex) / 0.042
        if abs(bx) < 1.15:
            arch_v = 0.278 + 0.008 * (bx * bx)
            by = (v - arch_v) / 0.0085
            d_brow = bx * bx * 0.75 + by * by
            if d_brow < 1.3:
                w_brow = math.exp(-d_brow * 2.2) * 0.55
                col = _lerp_rgb(col, (112.0, 82.0, 68.0), w_brow)

    # Subtle soft lash-line / eyelid depth around eye sockets (v=0.325)
    for ex in (0.425, 0.575):
        de = math.hypot((u - ex) / 0.036, (v - 0.324) / 0.018)
        if de < 1.25:
            w_eye = math.exp(-(de * de) * 1.8) * 0.24
            col = _lerp_rgb(col, (152.0, 114.0, 104.0), w_eye)

    # Subtle cute nose button highlight (u=0.50, v=0.408)
    dn = math.hypot((u - 0.50) / 0.024, (v - 0.405) / 0.020)
    if dn < 1.2:
        col = _lerp_rgb(col, (255.0, 240.0, 228.0), math.exp(-(dn * dn) * 2.0) * 0.22)

    # Cute rosy Teletubby lips centered right at u=0.50, v=0.496
    dl = math.hypot((u - 0.50) / 0.048, (v - 0.496) / 0.017)
    if dl < 1.25:
        w_lip = math.exp(-(dl * dl) * 2.2) * 0.72
        col = _lerp_rgb(col, pal["lip"], w_lip)

    return (_clamp(col[0]), _clamp(col[1]), _clamp(col[2]))


def _fill_fur_canvas(w: int, h: int, tile_rgb: bytes, tile_sz: int) -> bytearray:
    """Fill a `w x h` RGB canvas by tiling `tile_rgb` seamlessly for any positive dimensions."""
    buf = bytearray(w * h * 3)
    reps = (w + tile_sz - 1) // tile_sz
    row_bytes = w * 3
    row_tiles = [
        (tile_rgb[ty * tile_sz * 3:(ty + 1) * tile_sz * 3] * reps)[:row_bytes]
        for ty in range(tile_sz)
    ]
    for y in range(h):
        buf[y * row_bytes:(y + 1) * row_bytes] = row_tiles[y % tile_sz]
    return buf


def generate_head_dds(
    w: int,
    h: int,
    dxgi: int,
    mips: int,
    pal: dict[str, tuple[int, int, int]],
) -> tuple[bytes, tuple[int, int, bytes]]:
    """Generate Teletubby head+hood DDS with full mip chain. Returns `(dds, (pw, ph, preview_rgb))`."""
    tile_sz = 128
    tile_rgb = _make_fur_tile(pal, tile_sz)
    tile_blocks_m0 = _preencode_tile(tile_rgb, tile_sz, dxgi)

    # Paint mip 0: fill with tiled fur first, then paint ONLY the face oval + mouth/teeth regions!
    buf = _fill_fur_canvas(w, h, tile_rgb, tile_sz)

    # Dirty rectangles for face oval + mouth/teeth corners
    face_x0, face_x1 = int(w * 0.23), int(w * 0.77)
    face_y0, face_y1 = int(h * 0.17), int(h * 0.66)
    for y in range(face_y0, face_y1):
        v = (y + 0.5) / h
        ro = y * w * 3
        for x in range(face_x0, face_x1):
            u = (x + 0.5) / w
            r, g, b = _paint_head_pixel(u, v, x, y, pal)
            o = ro + x * 3
            buf[o] = r
            buf[o + 1] = g
            buf[o + 2] = b

    mouth_y0 = int(h * 0.75)
    for y in range(mouth_y0, h):
        v = (y + 0.5) / h
        ro = y * w * 3
        for x in range(0, int(w * 0.35)):
            u = (x + 0.5) / w
            r, g, b = _paint_head_pixel(u, v, x, y, pal)
            o = ro + x * 3
            buf[o] = r
            buf[o + 1] = g
            buf[o + 2] = b
        for x in range(int(w * 0.65), w):
            u = (x + 0.5) / w
            r, g, b = _paint_head_pixel(u, v, x, y, pal)
            o = ro + x * 3
            buf[o] = r
            buf[o + 1] = g
            buf[o + 2] = b

    dirty0 = [
        (face_x0, face_y0, face_x1, face_y1),
        (0, mouth_y0, int(w * 0.35), h),
        (int(w * 0.65), mouth_y0, w, h),
    ]

    mip_payloads: list[bytes] = []
    cw, ch, cur = w, h, bytes(buf)
    preview = (cw, ch, cur)
    can_reuse_tile = (w % 4 == 0) and (h % 4 == 0)
    for level in range(mips):
        if level == 0 and can_reuse_tile:
            mip_payloads.append(
                _encode_image_blocks(
                    cur, cw, ch, dxgi,
                    tile_blocks=tile_blocks_m0, tile_bw=tile_sz // 4, tile_bh=tile_sz // 4,
                    dirty_rects=dirty0,
                )
            )
        else:
            mip_payloads.append(_encode_image_blocks(cur, cw, ch, dxgi))
        if cw == 256 and ch == 256:
            preview = (cw, ch, cur)
        if level + 1 < mips:
            cw, ch, cur = _downsample_rgb2x(cur, cw, ch)

    return _build_dx10_dds(w, h, dxgi, mip_payloads), preview


def _paint_torso_tv_pixel(
    u: float,
    v: float,
    x: int,
    y: int,
    pal: dict[str, tuple[int, int, int]],
) -> tuple[int, int, int]:
    """Render the iconic silver-gray Teletubby CRT belly screen on RAGE's 512x1024 upper-body UV."""
    # Front torso chest/belly lies at u=0.50, v=0.67 (nipples) .. 0.89 (navel).
    cu, cv = 0.50, 0.785
    # Pixel aspect is 1:2 (512x1024), so hu=0.19 (97 px) and hv=0.088 (90 px) -> crisp rounded TV!
    ax = abs(u - cu) * 512.0
    ay = abs(v - cv) * 1024.0
    # Signed distance to rounded rectangle (half-width=96, half-height=82, corner radius=22)
    hw, hh, rad = 96.0, 82.0, 22.0
    qx = max(ax - (hw - rad), 0.0)
    qy = max(ay - (hh - rad), 0.0)
    sdf = math.hypot(qx, qy) - rad

    if sdf > 10.0:
        return _fur_pixel(x, y, pal)

    if sdf > 0.0:
        # Plush stitched shadow lip around the TV screen
        t = sdf / 10.0
        fur = _fur_pixel(x, y, pal)
        shadow = _lerp_rgb(pal["fur_lo"], fur, t)
        return (_clamp(shadow[0] * (0.65 + 0.35 * t)), _clamp(shadow[1] * (0.65 + 0.35 * t)), _clamp(shadow[2] * (0.65 + 0.35 * t)))

    if sdf > -12.0:
        # Metallic silver-gray outer TV bezel with top-left specular sheen
        bezel_t = (-sdf) / 12.0  # 0 at outer rim -> 1 at inner glass rim
        shade = 0.82 + 0.22 * math.sin(bezel_t * math.pi) - 0.14 * ((v - cv) / 0.09)
        return (_clamp(186 * shade), _clamp(194 * shade), _clamp(204 * shade))

    if sdf > -16.0:
        # Dark recessed inner CRT shadow frame
        return (86, 94, 106)

    # Shiny glowing silver-gray Teletubby CRT tummy screen!
    nx = (u - cu) / 0.16
    ny = (v - cv) / 0.072
    vignette = max(0.0, 1.0 - 0.20 * (nx * nx + ny * ny))
    # Soft diagonal glass reflection streak + subtle CRT scanlines
    glare = math.exp(-(((nx * 0.7 + ny * 0.7) + 0.35) ** 2) * 5.5) * 0.26
    scan = 0.97 + 0.03 * math.sin(y * 1.57)
    r = (198.0 * vignette + 56.0 * glare) * scan
    g = (206.0 * vignette + 54.0 * glare) * scan
    b = (216.0 * vignette + 50.0 * glare) * scan
    return (_clamp(r), _clamp(g), _clamp(b))


def generate_torso_tv_dds(
    w: int,
    h: int,
    dxgi: int,
    mips: int,
    pal: dict[str, tuple[int, int, int]],
) -> tuple[bytes, tuple[int, int, bytes]]:
    """Generate Teletubby upper-body fur + silver belly TV screen DDS with full mip chain."""
    tile_sz = 128
    tile_rgb = _make_fur_tile(pal, tile_sz)
    tile_blocks_m0 = _preencode_tile(tile_rgb, tile_sz, dxgi)

    buf = _fill_fur_canvas(w, h, tile_rgb, tile_sz)

    tv_x0, tv_x1 = int(w * 0.24), int(w * 0.76)
    tv_y0, tv_y1 = int(h * 0.67), int(h * 0.90)
    for y in range(tv_y0, tv_y1):
        v = (y + 0.5) / h
        ro = y * w * 3
        for x in range(tv_x0, tv_x1):
            u = (x + 0.5) / w
            r, g, b = _paint_torso_tv_pixel(u, v, x, y, pal)
            o = ro + x * 3
            buf[o] = r
            buf[o + 1] = g
            buf[o + 2] = b

    mip_payloads: list[bytes] = []
    cw, ch, cur = w, h, bytes(buf)
    preview = (cw, ch, cur)
    can_reuse_tile = (w % 4 == 0) and (h % 4 == 0)
    for level in range(mips):
        if level == 0 and can_reuse_tile:
            mip_payloads.append(
                _encode_image_blocks(
                    cur, cw, ch, dxgi,
                    tile_blocks=tile_blocks_m0, tile_bw=tile_sz // 4, tile_bh=tile_sz // 4,
                    dirty_rect=(tv_x0, tv_y0, tv_x1, tv_y1),
                )
            )
        else:
            mip_payloads.append(_encode_image_blocks(cur, cw, ch, dxgi))
        if cw == 128 and ch == 256:
            preview = (cw, ch, cur)
        if level + 1 < mips:
            cw, ch, cur = _downsample_rgb2x(cur, cw, ch)

    return _build_dx10_dds(w, h, dxgi, mip_payloads), preview


def _rgba_hex(rgb: tuple[float, float, float], alpha: int = 255) -> str:
    return f"{_clamp(rgb[0]):02x}{_clamp(rgb[1]):02x}{_clamp(rgb[2]):02x}{_clamp(alpha):02x}"


def _muv_fur_ramp(pal: dict[str, tuple[int, int, int]], *, bright_fabric: bool = False) -> tuple[str, str, str]:
    fur = pal["fur"]
    if bright_fabric:
        # Bright-swatch fabrics (e.g. Jason's white fishing shirt) sample near the
        # upper end of the 3-stop MUV ramp; anchor `high` at `fur` and deepen `mid`
        # so direct sunlight matches Jason's diffuse hood, neck, hands, and shorts.
        lo = (fur[0] * 0.16, fur[1] * 0.16, fur[2] * 0.16)
        mid = (fur[0] * 0.72, fur[1] * 0.72, fur[2] * 0.72)
        hi = (fur[0] * 0.96, fur[1] * 0.96, fur[2] * 0.96)
        return _rgba_hex(lo), _rgba_hex(mid), _rgba_hex(hi)
    hi = pal["fur_hi"]
    lo = (fur[0] * 0.24, fur[1] * 0.24, fur[2] * 0.24)
    return _rgba_hex(lo), _rgba_hex(fur), _rgba_hex(hi)


def _shirt_tv_mask_zone(u: float, v: float, w: int) -> int:
    """Return MUV material zone ID `{0, 4, 5, 6, 7}` for Jason's boat fishing shirt UV0.

    Front torso sits at u in [0.141, 0.484] (center 0.312), v in [0.49, 0.95].
    Placing the rounded-rectangle belly-TV at (0.312, 0.655) keeps it dead-center
    on Jason's front chest/upper belly (visible above the boat console) with zero
    bleed onto sleeves, collar, side panels, or back torso.
    """
    cu, cv = 0.312, 0.655
    rx, ry, cr = 0.098, 0.092, 0.022
    qx = abs(u - cu) - (rx - cr)
    qy = abs(v - cv) - (ry - cr)
    sdf = (math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0) - cr) * w
    if sdf > 3.5:
        return 0
    if sdf > 0.0:
        return 4
    if sdf > -6.5:
        return 5
    nx = (u - cu) / max(1e-6, rx - 0.025)
    ny = (v - cv) / max(1e-6, ry - 0.025)
    if abs((nx * 0.72 + ny * 0.72) + 0.38) < 0.22 and nx < 0.75 and ny < 0.75:
        return 7
    return 6


def generate_shirt_tv_mask_dds(w: int = 256, h: int = 256) -> tuple[bytes, tuple[int, int, bytes]]:
    """Generate a single-mip RGBA8_UNORM (`f=28`) `materialid` zone mask for Jason's boat shirt."""
    rgba = bytearray(w * h * 4)
    prev = bytearray(w * h * 3)
    prev_palette = {
        0: (126, 46, 198),
        4: (58, 18, 96),
        5: (56, 64, 74),
        6: (204, 214, 226),
        7: (238, 244, 250),
    }
    for y in range(h):
        v = (y + 0.5) / h
        ro4 = y * w * 4
        ro3 = y * w * 3
        for x in range(w):
            u = (x + 0.5) / w
            z = _shirt_tv_mask_zone(u, v, w)
            zb = MUV_ZONE_BYTES[z]
            o4 = ro4 + x * 4
            rgba[o4] = zb
            rgba[o4 + 1] = zb
            rgba[o4 + 2] = zb
            rgba[o4 + 3] = 255
            pr, pg, pb = prev_palette[z]
            o3 = ro3 + x * 3
            prev[o3] = pr
            prev[o3 + 1] = pg
            prev[o3 + 2] = pb
    dds = ttpf_mips.dds_bytes(w, h, 28, 1, w * 4, bytes(rgba))
    return dds, (w, h, bytes(prev))


def _write_png_rgb(path: str, w: int, h: int, rgb: bytes) -> None:
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw.extend(rgb[y * stride:(y + 1) * stride])

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b"")
    with open(path, "wb") as fp:
        fp.write(png)


def _index_ped_pools(game_dir: str) -> dict[int, tuple[ttpf_mips.Pool, int]]:
    pools_glob = sorted(glob.glob(os.path.join(game_dir, "data", "ttdb", "peds", "ttdb_peds_*_3.ttpf")))
    if not pools_glob:
        raise FileNotFoundError(f"No ttdb_peds_*_3.ttpf pools found under {game_dir}")
    index: dict[int, tuple[ttpf_mips.Pool, int]] = {}
    for p in pools_glob:
        pool = ttpf_mips.Pool(p)
        for i in range(pool.textures):
            hid = pool.asset_key(i)
            if hid is not None:
                index[hid] = (pool, i)
    return index


def _hash_zlib_mips(pool: ttpf_mips.Pool, idx: int) -> tuple[int, int, int, int, list[tuple[int, str]]]:
    """Return `(width, height, dxgi, mip_count, [(mip_level, fnv1a_128_hex), ...])` for zlib/raw mips.

    Single-block tail mips (e.g. 4x4 BC1 = 8 bytes) are omitted whenever larger mips exist to
    prevent false-positive collisions against unrelated NPC/world textures.
    """
    a = ttpf_mips.analyze(pool, idx)
    d = a["descriptor"]
    layout = a.get("layout")
    mc_all = a.get("mip_codecs")
    w, h, fmt, mips = d["width"], d["height"], d["format"], d["mips"]
    hashes: list[tuple[int, str]] = []
    single_block: list[tuple[int, str]] = []
    if layout and mc_all and a.get("shape", "2d") == "2d":
        block = 4 if fmt in ttpf_mips.BC_FORMATS else 1
        cache: dict = {}
        for m in range(mips):
            if m >= len(mc_all) or any(c not in (0, 8) for c in mc_all[m]):
                continue
            mip = layout["mips"][m]
            try:
                tiled = pool.read_range(d["base"] + mip["offset"], mip["region"], cache)
                raw = ttpf_mips._visible_rows(layout, mip, ttpf_mips.detile(layout, mip, tiled), block)
            except Exception:
                continue
            if any(raw):
                mw = max(1, w >> m)
                mh = max(1, h >> m)
                pair = (m, fnv1a_128(raw))
                if mw <= block and mh <= block:
                    single_block.append(pair)
                else:
                    hashes.append(pair)
    return w, h, fmt, mips, (hashes if hashes else single_block)


def _is_within(child: str, parent: str) -> bool:
    c = os.path.realpath(child)
    p = os.path.realpath(parent)
    try:
        return os.path.commonpath([c, p]) == p
    except ValueError:
        return False


def generate_pack(
    game_dir: str,
    out_dir: str,
    color: str = "purple",
    character: str = "both",
    preview_dir: str | None = None,
) -> dict[str, int]:
    if color not in VALID_COLORS:
        raise ValueError(f"Unknown color {color!r}; choose from {', '.join(VALID_COLORS)}")
    if character not in ("both", "jason", "lucia"):
        raise ValueError(f"Unknown character {character!r}; choose both, jason, or lucia")
    if _is_within(out_dir, game_dir):
        raise ValueError(f"Refusing to write skin pack inside read-only game directory: {out_dir}")
    if preview_dir and _is_within(preview_dir, game_dir):
        raise ValueError(f"Refusing to write previews inside read-only game directory: {preview_dir}")

    ped_index = _index_ped_pools(game_dir)

    os.makedirs(out_dir, exist_ok=True)
    if preview_dir:
        os.makedirs(preview_dir, exist_ok=True)

    # Cache generated DDS files by (preset_name, role, w, h, canonical_fmt, mips) so shared shapes reuse 1 file.
    written_dds: dict[tuple[str, str, int, int, int, int], str] = {}
    manifest_lines = [
        f"# VIctory runtime Teletubby skin pack (color={color}, character={character})",
        f"# teletubby_skin_version={PACK_VERSION}",
        "# Generated procedurally from local read-only TTPF fingerprints; zero game data modified.",
        "# Diffuse format: <name> <width> <height> <dxgi_format> <dds_file> <mip>:<fnv1a128> [...]",
        "# MUV format: muv <name> <w> <h> <fmt> <slot> <low> <mid> <high> [opts...] <mip>:<fnv1a128> [...]",
    ]
    entries = 0
    muv_entries = 0
    total_mip_keys = 0

    for name, owner, role, asset_ref, extra_hashes in TARGETS:
        if character != "both" and owner != character:
            continue
        preset_name = ("purple" if owner == "jason" else "red") if color == "duo" else color
        pal = PRESETS[preset_name]

        if isinstance(asset_ref, tuple):
            w, h, dxgi, mips = asset_ref
            mip_hashes: list[tuple[int, str]] = []
        else:
            if asset_ref not in ped_index:
                continue
            pool, idx = ped_index[asset_ref]
            w, h, dxgi, mips, mip_hashes = _hash_zlib_mips(pool, idx)

        # Merge any BCPack tail-mip hashes (deduplicating by mip index, preferring offline zlib if present).
        seen_m = {m for m, _ in mip_hashes}
        for m, hv in extra_hashes:
            if m not in seen_m:
                mip_hashes.append((m, hv))
                seen_m.add(m)
        mip_hashes.sort(key=lambda pair: pair[0])
        if not mip_hashes:
            continue

        # Normalize format family for DDS reuse (BC1 -> 72 sRGB, BC7 -> 99 sRGB)
        if dxgi in (70, 71, 72):
            out_dxgi = 72
            fam = 71
        elif dxgi in (97, 98, 99):
            out_dxgi = 99
            fam = 98
        else:
            continue

        dds_key = (preset_name, role, w, h, fam, mips)
        if dds_key not in written_dds:
            dds_name = f"teletubby_{preset_name}_{role}_{w}x{h}_f{out_dxgi}.dds"
            if role == "head":
                dds_bytes, (pw, ph, prev) = generate_head_dds(w, h, out_dxgi, mips, pal)
                if preview_dir:
                    _write_png_rgb(os.path.join(preview_dir, f"preview_{preset_name}_head.png"), pw, ph, prev)
            elif role == "torso_tv":
                dds_bytes, (pw, ph, prev) = generate_torso_tv_dds(w, h, out_dxgi, mips, pal)
                if preview_dir:
                    _write_png_rgb(os.path.join(preview_dir, f"preview_{preset_name}_torso_tv.png"), pw, ph, prev)
            else:
                dds_bytes, prev = generate_fur_dds(w, h, out_dxgi, mips, pal)
                if preview_dir and (w, h) == (512, 512):
                    _write_png_rgb(os.path.join(preview_dir, f"preview_{preset_name}_fur.png"), 128, 128, prev)
            dds_path = os.path.join(out_dir, dds_name)
            dds_tmp = dds_path + ".tmp"
            with open(dds_tmp, "wb") as fp:
                fp.write(dds_bytes)
            os.replace(dds_tmp, dds_path)
            written_dds[dds_key] = dds_name

        hash_toks = " ".join(f"{m}:{hv}" for m, hv in mip_hashes)
        manifest_lines.append(f"{name} {w} {h} {out_dxgi} {written_dds[dds_key]} {hash_toks}")
        entries += 1
        total_mip_keys += len(mip_hashes)

    for name, owner, slot_kind, asset_key, orig_filter, belly_tv, flags_or in MUV_TARGETS:
        if character != "both" and owner != character:
            continue
        if asset_key not in ped_index:
            continue
        pool, idx = ped_index[asset_key]
        w, h, dxgi, _mips, mip_hashes = _hash_zlib_mips(pool, idx)
        if not mip_hashes:
            continue
        preset_name = ("purple" if owner == "jason" else "red") if color == "duo" else color
        pal = PRESETS[preset_name]
        lo_hex, mid_hex, hi_hex = _muv_fur_ramp(pal, bright_fabric=belly_tv)
        opts: list[str] = []
        if orig_filter is not None:
            orig_rgb, orig_tol = orig_filter
            opts.append(f"orig={orig_rgb}/{orig_tol}")
        if belly_tv:
            mask_key = ("shared", "shirt_tv_mask", 256, 256, 28, 1)
            if mask_key not in written_dds:
                mask_name = "teletubby_shirt_tv_mask_256x256_f28.dds"
                mask_bytes, (mw, mh, mprev) = generate_shirt_tv_mask_dds(256, 256)
                if preview_dir:
                    _write_png_rgb(os.path.join(preview_dir, "preview_shirt_tv_mask.png"), mw, mh, mprev)
                mask_path = os.path.join(out_dir, mask_name)
                mask_tmp = mask_path + ".tmp"
                with open(mask_tmp, "wb") as fp:
                    fp.write(mask_bytes)
                os.replace(mask_tmp, mask_path)
                written_dds[mask_key] = mask_name
            fur = pal["fur"]
            z4_lo = _rgba_hex((fur[0] * 0.10, fur[1] * 0.10, fur[2] * 0.10))
            z4_mid = _rgba_hex((fur[0] * 0.38, fur[1] * 0.38, fur[2] * 0.38))
            z4_hi = _rgba_hex((fur[0] * 0.60, fur[1] * 0.60, fur[2] * 0.60))
            opts.append("copy_zone0=1")
            if flags_or:
                opts.append(f"flags_or=0x{flags_or:x}")
            opts.append(f"mat_mask={written_dds[mask_key]}")
            opts.append(f"zone=4:{z4_lo}/{z4_mid}/{z4_hi}")
            opts.append("zone=5:0c0f14ff/222830ff/3e4652ff")
            opts.append("zone=6:7c8898ff/bcc8d6ff/e4eef8ff")
            opts.append("zone=7:b4c2d0ff/e6f0f8ff/ffffffff")
        elif flags_or:
            opts.append(f"flags_or=0x{flags_or:x}")
        hash_toks = " ".join(f"{m}:{hv}" for m, hv in mip_hashes)
        opt_str = (" " + " ".join(opts)) if opts else ""
        manifest_lines.append(
            f"muv {name} {w} {h} {dxgi} {slot_kind} {lo_hex} {mid_hex} {hi_hex}{opt_str} {hash_toks}"
        )
        entries += 1
        muv_entries += 1
        total_mip_keys += len(mip_hashes)

    manifest_path = os.path.join(out_dir, "manifest.txt")
    manifest_tmp = manifest_path + ".tmp"
    with open(manifest_tmp, "w", encoding="utf-8", newline="\n") as fp:
        fp.write("\n".join(manifest_lines) + "\n")
    os.replace(manifest_tmp, manifest_path)

    return {"entries": entries, "muv_entries": muv_entries, "dds_files": len(written_dds), "mip_keys": total_mip_keys}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Generate a reversible VIctory runtime Teletubby skin pack.")
    ap.add_argument("--game-dir", required=True, help="Read-only GTA VI game directory containing data/ttdb/peds/*.ttpf")
    ap.add_argument("--out-dir", required=True, help="Output directory for manifest.txt and DDS files")
    ap.add_argument("--color", default="purple", choices=VALID_COLORS, help="Teletubby color preset (default: purple)")
    ap.add_argument("--character", default="both", choices=("both", "jason", "lucia"), help="Which protagonist(s) to skin")
    ap.add_argument("--preview-dir", default=None, help="Optional directory to write PNG previews of generated artwork")
    args = ap.parse_args(argv)
    stats = generate_pack(args.game_dir, args.out_dir, color=args.color, character=args.character, preview_dir=args.preview_dir)
    print(
        f"Generated Teletubby ({args.color}, {args.character}) pack in {args.out_dir}: "
        f"{stats['entries']} targets, {stats['dds_files']} DDS files, {stats['mip_keys']} mip keys."
    )
    return 0


if __name__ == "__main__":
    try:  # a redirected stdout is strict ANSI code page under -I; write '?' for what it cannot encode
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError, OSError):
        pass
    raise SystemExit(main())
