#!/usr/bin/env python3
"""Downloads Copernicus DEM GLO-30 (DGED_10 / COG_10) 1°x1° float32 GeoTIFFs from AWS Open Data
and builds exact grid-registered (PixelIsPoint) 3601x3601 big-endian int16 .hgt files (25,934,402 B)
plus compact .khgt (KHG1) bundles bit-compatible with HgtTile.decodeCompactBytes().

Zero half-texel shift:
  - Copernicus COG_10 tiles with GTRasterTypeGeoKey=2 (PixelIsPoint), Tiepoint=(lon, lat+1),
    PixelScale=1/3600 have pixel (0,0) on the NW corner (lat+1, lon) and (3599,3599) at (lat+1/3600, lon+3599/3600).
  - Interior [0..3599, 0..3599] is copied 1:1 with zero resampling blur or coastal ringing.
  - East column c=3600 is stitched from East neighbor c=0 (lat, lon+1), South row r=3600 from
    South neighbor r=0 (lat-1, lon), and SE corner (3600,3600) from SE neighbor (0,0).
  - Adjacent tiles therefore match byte-for-byte on shared 1-degree borders.
"""
import argparse
import array
import ctypes
import gzip
import math
import os
import shutil
import struct
import subprocess
import sys
import urllib.error
import urllib.request
import zlib

SAMPLES_1S = 3601
RAW_HGT_BYTES_1S = SAMPLES_1S * SAMPLES_1S * 2  # 25,934,402 bytes
AWS_BASE = "https://copernicus-dem-30m.s3.amazonaws.com"

_FAST_C_SRC = r"""
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

void unpredict_fp3_tile(
    const uint8_t *decomp,
    float *out_arr,
    int tw,
    int valid_cols,
    int valid_rows,
    int img_w,
    int y0,
    int x0
) {
    int row_len = tw * 4;
    uint8_t *rb = (uint8_t *)malloc((size_t)row_len);
    if (!rb) return;
    for (int lr = 0; lr < valid_rows; lr++) {
        const uint8_t *src = decomp + (size_t)lr * (size_t)row_len;
        uint8_t acc = 0;
        for (int i = 0; i < row_len; i++) {
            acc = (uint8_t)(acc + src[i]);
            rb[i] = acc;
        }
        float *dst = out_arr + (size_t)(y0 + lr) * (size_t)img_w + (size_t)x0;
        for (int c = 0; c < valid_cols; c++) {
            uint32_t bits = ((uint32_t)rb[c] << 24) |
                            ((uint32_t)rb[tw + c] << 16) |
                            ((uint32_t)rb[tw * 2 + c] << 8) |
                            ((uint32_t)rb[tw * 3 + c]);
            float fv;
            memcpy(&fv, &bits, 4);
            dst[c] = fv;
        }
    }
    free(rb);
}

static inline int16_t flt_to_hgt(float v) {
    if (!isfinite(v) || v <= -1000.0f || v >= 15000.0f) return 0;
    if (fabsf(v) < 0.25f) return 0;
    long iv = lrint((double)v);
    if (iv < -32767) return -32767;
    if (iv > 32767) return 32767;
    return (int16_t)iv;
}

static inline uint16_t bswap_u16(int16_t v) {
    uint16_t u = (uint16_t)v;
    return (uint16_t)((u >> 8) | (u << 8));
}

void build_hgt_3601_point_be(
    const float *cdata,
    const float *east,
    const float *south,
    const float *se,
    uint16_t *out_be
) {
    const int S = 3601;
    for (int r = 0; r < 3600; r++) {
        const float *crow = cdata + (size_t)r * 3600u;
        uint16_t *drow = out_be + (size_t)r * (size_t)S;
        for (int c = 0; c < 3600; c++) {
            drow[c] = bswap_u16(flt_to_hgt(crow[c]));
        }
        float e_val = east ? east[(size_t)r * 3600u] : (fabsf(crow[3599]) < 0.25f ? 0.0f : crow[3599]);
        drow[3600] = bswap_u16(flt_to_hgt(e_val));
    }
    uint16_t *last_row = out_be + (size_t)3600 * (size_t)S;
    const float *s_src = south ? south : (cdata + (size_t)3599 * 3600u);
    for (int c = 0; c < 3600; c++) {
        last_row[c] = bswap_u16(flt_to_hgt(s_src[c]));
    }
    if (se) {
        last_row[3600] = bswap_u16(flt_to_hgt(se[0]));
    } else if (east) {
        last_row[3600] = bswap_u16(flt_to_hgt(east[(size_t)3599 * 3600u]));
    } else if (south) {
        last_row[3600] = bswap_u16(flt_to_hgt(south[3599]));
    } else {
        last_row[3600] = last_row[3599];
    }
}

void encode_khgt_planes(
    const uint8_t *in_be,
    uint8_t *hi_out,
    uint8_t *lo_out,
    int samples
) {
    uint16_t *prev = (uint16_t *)calloc((size_t)samples, sizeof(uint16_t));
    uint16_t *cur = (uint16_t *)calloc((size_t)samples, sizeof(uint16_t));
    if (!prev || !cur) {
        free(prev);
        free(cur);
        return;
    }
    size_t pix = 0;
    for (int r = 0; r < samples; r++) {
        for (int c = 0; c < samples; c++) {
            uint16_t v = ((uint16_t)in_be[pix * 2] << 8) | (uint16_t)in_be[pix * 2 + 1];
            uint16_t pred;
            if (r == 0 && c == 0) pred = 0;
            else if (r == 0) pred = cur[c - 1];
            else if (c == 0) pred = prev[0];
            else pred = (uint16_t)(cur[c - 1] + prev[c] - prev[c - 1]);
            uint16_t res = (uint16_t)(v - pred);
            hi_out[pix] = (uint8_t)(res >> 8);
            lo_out[pix] = (uint8_t)(res & 0xFF);
            cur[c] = v;
            pix++;
        }
        uint16_t *tmp = prev;
        prev = cur;
        cur = tmp;
    }
    free(prev);
    free(cur);
}
"""

_FAST_LIB = None


def _get_fast_lib():
    global _FAST_LIB
    if _FAST_LIB is False:
        return None
    if _FAST_LIB is not None:
        return _FAST_LIB
    cc = shutil.which("clang") or shutil.which("cc") or shutil.which("gcc")
    if not cc:
        _FAST_LIB = False
        return None
    c_path = "/tmp/kairn_glo30_fast.c"
    so_path = "/tmp/kairn_glo30_fast.so"
    try:
        if not os.path.exists(so_path):
            with open(c_path, "w") as f:
                f.write(_FAST_C_SRC)
            subprocess.run([cc, "-O3", "-shared", "-fPIC", c_path, "-o", so_path, "-lm"], check=True)
        lib = ctypes.CDLL(so_path)
        lib.unpredict_fp3_tile.argtypes = [
            ctypes.c_void_p, ctypes.c_void_p,
            ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ]
        lib.build_hgt_3601_point_be.argtypes = [
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
        ]
        lib.encode_khgt_planes.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
        _FAST_LIB = lib
        return lib
    except Exception:
        _FAST_LIB = False
        return None


def tile_stem(lat_south: int, lon_west: int) -> str:
    ns = f"N{lat_south:02d}" if lat_south >= 0 else f"S{-lat_south:02d}"
    ew = f"E{lon_west:03d}" if lon_west >= 0 else f"W{-lon_west:03d}"
    return f"{ns}{ew}"


def copernicus_url(lat_south: int, lon_west: int) -> str:
    ns = f"N{lat_south:02d}" if lat_south >= 0 else f"S{-lat_south:02d}"
    ew = f"E{lon_west:03d}" if lon_west >= 0 else f"W{-lon_west:03d}"
    name = f"Copernicus_DSM_COG_10_{ns}_00_{ew}_00_DEM"
    return f"{AWS_BASE}/{name}/{name}.tif"


def download_cog(lat_south: int, lon_west: int, cache_dir: str, timeout: int = 45) -> str | None:
    """Downloads the Copernicus COG .tif into cache_dir; returns path or None on HTTP 404 (pure ocean)."""
    os.makedirs(cache_dir, exist_ok=True)
    stem = tile_stem(lat_south, lon_west)
    dst = os.path.join(cache_dir, f"{stem}.tif")
    sea_marker = os.path.join(cache_dir, f"{stem}.sea")
    if os.path.exists(sea_marker):
        return None
    if os.path.exists(dst) and os.path.getsize(dst) > 16_384:
        return dst

    url = copernicus_url(lat_south, lon_west)
    tmp = dst + ".tmp"
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Kairn-DEM-Builder/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as resp, open(tmp, "wb") as out:
                shutil.copyfileobj(resp, out, 256 * 1024)
            if os.path.getsize(tmp) > 1024:
                os.replace(tmp, dst)
                return dst
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                # Open sea tile without DEM on AWS S3
                with open(sea_marker, "wb") as f:
                    f.write(b"1")
                if os.path.exists(tmp):
                    os.remove(tmp)
                return None
            if attempt == 3:
                raise
        except Exception:
            if attempt == 3:
                raise
    return None


def _read_ifd_values(data: bytes, bo: str, typ: int, cnt: int, raw_val_bytes: bytes):
    type_info = {
        1: ("B", 1),
        2: ("s", 1),
        3: ("H", 2),
        4: ("I", 4),
        5: ("II", 8),
        12: ("d", 8),
        16: ("Q", 8),
    }
    fmt_char, elem_sz = type_info[typ]
    total_bytes = cnt * elem_sz
    if total_bytes <= 4:
        buf = raw_val_bytes[:total_bytes]
    else:
        offset = struct.unpack(bo + "I", raw_val_bytes)[0]
        buf = data[offset:offset + total_bytes]
    if typ == 2:
        return buf.rstrip(b"\x00").decode("ascii", errors="replace")
    return struct.unpack(bo + (fmt_char * cnt), buf)


def _unpredict_fp3_row(row_bytes: bytearray, tw: int, little_endian_out: bool) -> bytes:
    """Reverses TIFF Predictor=3 horizontal differencing and byte-plane interleaving for 1 float32 row."""
    n = tw * 4
    acc = 0
    for i in range(n):
        acc = (acc + row_bytes[i]) & 0xFF
        row_bytes[i] = acc
    out = bytearray(n)
    # TIFF Tech Note 3 puts MSB plane first: p0[0..tw], p1[tw..2tw], p2[2tw..3tw], p3[3tw..4tw]
    if little_endian_out:
        out[0::4] = row_bytes[tw * 3:tw * 4]
        out[1::4] = row_bytes[tw * 2:tw * 3]
        out[2::4] = row_bytes[tw:tw * 2]
        out[3::4] = row_bytes[0:tw]
    else:
        out[0::4] = row_bytes[0:tw]
        out[1::4] = row_bytes[tw:tw * 2]
        out[2::4] = row_bytes[tw * 2:tw * 3]
        out[3::4] = row_bytes[tw * 3:tw * 4]
    return bytes(out)


def decode_copernicus_cog_float32(tif_path: str):
    """Decodes a single Copernicus GLO-30 COG TIFF into (width, height, float_array, meta_dict)."""
    with open(tif_path, "rb") as f:
        data = f.read()

    if data[:2] == b"II":
        bo = "<"
    elif data[:2] == b"MM":
        bo = ">"
    else:
        raise ValueError(f"Unsupported TIFF endian marker in {tif_path}: {data[:4]!r}")

    magic, ifd_off = struct.unpack(bo + "HI", data[2:8])
    if magic != 42:
        raise ValueError(f"Unsupported TIFF magic={magic} in {tif_path}")

    n_entries = struct.unpack(bo + "H", data[ifd_off:ifd_off + 2])[0]
    tags = {}
    for i in range(n_entries):
        base = ifd_off + 2 + i * 12
        tag, typ, cnt = struct.unpack(bo + "HHI", data[base:base + 8])
        raw_val = data[base + 8:base + 12]
        if tag in (256, 257, 258, 259, 277, 317, 322, 323, 324, 325, 339, 33550, 33922, 34735):
            tags[tag] = _read_ifd_values(data, bo, typ, cnt, raw_val)

    img_w = tags[256][0]
    img_h = tags[257][0]
    bps = tags[258][0]
    comp = tags[259][0]
    spp = tags.get(277, (1,))[0]
    predictor = tags.get(317, (1,))[0]
    tw = tags[322][0]
    th = tags[323][0]
    tile_offsets = tags[324]
    tile_counts = tags[325]
    sample_fmt = tags.get(339, (1,))[0]
    pixel_scale = tags.get(33550)
    tiepoint = tags.get(33922)
    geokeys = tags.get(34735)

    if bps != 32 or spp != 1 or sample_fmt != 3 or comp != 8:
        raise ValueError(
            f"Unexpected TIFF format in {tif_path}: w={img_w}, h={img_h}, bps={bps}, spp={spp}, fmt={sample_fmt}, comp={comp}"
        )

    raster_type = None
    if geokeys:
        for k in range(4, len(geokeys), 4):
            if geokeys[k] == 1025:
                raster_type = geokeys[k + 3]
                break

    tiles_x = (img_w + tw - 1) // tw
    tiles_y = (img_h + th - 1) // th
    out_arr = array.array("f", [0.0]) * (img_w * img_h)
    little_cpu = (sys.byteorder == "little")

    if predictor == 3:
        fast = _get_fast_lib()
        row_bytes_len = tw * 4
        t_idx = 0
        if fast is not None:
            out_addr, _ = out_arr.buffer_info()
            for ty in range(tiles_y):
                y0 = ty * th
                valid_rows = min(th, img_h - y0)
                for tx in range(tiles_x):
                    x0 = tx * tw
                    valid_cols = min(tw, img_w - x0)
                    raw_comp = data[tile_offsets[t_idx]:tile_offsets[t_idx] + tile_counts[t_idx]]
                    t_idx += 1
                    decomp = zlib.decompress(raw_comp)
                    fast.unpredict_fp3_tile(decomp, out_addr, tw, valid_cols, valid_rows, img_w, y0, x0)
        else:
            for ty in range(tiles_y):
                y0 = ty * th
                valid_rows = min(th, img_h - y0)
                for tx in range(tiles_x):
                    x0 = tx * tw
                    valid_cols = min(tw, img_w - x0)
                    raw_comp = data[tile_offsets[t_idx]:tile_offsets[t_idx] + tile_counts[t_idx]]
                    t_idx += 1
                    decomp = zlib.decompress(raw_comp)
                    for lr in range(valid_rows):
                        rb = bytearray(decomp[lr * row_bytes_len:(lr + 1) * row_bytes_len])
                        acc = 0
                        for i in range(row_bytes_len):
                            acc = (acc + rb[i]) & 0xFF
                            rb[i] = acc
                        row_raw = bytearray(row_bytes_len)
                        if little_cpu:
                            row_raw[0::4] = rb[tw * 3:tw * 4]
                            row_raw[1::4] = rb[tw * 2:tw * 3]
                            row_raw[2::4] = rb[tw:tw * 2]
                            row_raw[3::4] = rb[0:tw]
                        else:
                            row_raw[0::4] = rb[0:tw]
                            row_raw[1::4] = rb[tw:tw * 2]
                            row_raw[2::4] = rb[tw * 2:tw * 3]
                            row_raw[3::4] = rb[tw * 3:tw * 4]
                        row_floats = array.array("f")
                        row_floats.frombytes(row_raw[:valid_cols * 4])
                        dst_off = (y0 + lr) * img_w + x0
                        out_arr[dst_off:dst_off + valid_cols] = row_floats
    elif predictor == 1:
        t_idx = 0
        for ty in range(tiles_y):
            y0 = ty * th
            valid_rows = min(th, img_h - y0)
            for tx in range(tiles_x):
                x0 = tx * tw
                valid_cols = min(tw, img_w - x0)
                raw_comp = data[tile_offsets[t_idx]:tile_offsets[t_idx] + tile_counts[t_idx]]
                t_idx += 1
                decomp = zlib.decompress(raw_comp)
                tf = array.array("f")
                tf.frombytes(decomp)
                if (bo == "<") != little_cpu:
                    tf.byteswap()
                for lr in range(valid_rows):
                    dst_off = (y0 + lr) * img_w + x0
                    src_off = lr * tw
                    out_arr[dst_off:dst_off + valid_cols] = tf[src_off:src_off + valid_cols]
    else:
        raise ValueError(f"Unsupported TIFF predictor={predictor} in {tif_path}")

    meta = {
        "width": img_w,
        "height": img_h,
        "pixel_scale": pixel_scale,
        "tiepoint": tiepoint,
        "raster_type": raster_type,
    }
    return img_w, img_h, out_arr, meta


def _float_to_hgt_sample(v: float) -> int:
    if not math.isfinite(v) or v <= -1000.0 or v >= 15000.0:
        return 0
    if abs(v) < 0.25:
        return 0
    iv = int(round(v))
    if iv < -32767:
        return -32767
    if iv > 32767:
        return 32767
    return iv


def build_grid_registered_hgt_bytes(
    lat_south: int,
    lon_west: int,
    cache_dir: str,
    decoded_cache: dict | None = None,
) -> tuple[bytes, dict]:
    """Builds exact 3601x3601 big-endian int16 .hgt bytes (25,934,402 B) with zero half-pixel shift."""
    def load_cog(la: int, lo: int):
        key = (la, lo)
        if decoded_cache is not None and key in decoded_cache:
            return decoded_cache[key]
        tif = download_cog(la, lo, cache_dir)
        res = decode_copernicus_cog_float32(tif) if tif else None
        if decoded_cache is not None:
            decoded_cache[key] = res
        return res

    center = load_cog(lat_south, lon_west)
    out = array.array("h", [0]) * (SAMPLES_1S * SAMPLES_1S)

    if center is None:
        # Sea tile
        return out.tobytes(), {"is_sea": True, "center_w": 0, "center_h": 0}

    cw, ch, cdata, cmeta = center
    east = load_cog(lat_south, lon_west + 1)
    south = load_cog(lat_south - 1, lon_west)
    se = load_cog(lat_south - 1, lon_west + 1)

    sx, sy = (cmeta["pixel_scale"][0], cmeta["pixel_scale"][1]) if cmeta["pixel_scale"] else (1.0 / cw, 1.0 / ch)
    tie_lon, tie_lat = (cmeta["tiepoint"][3], cmeta["tiepoint"][4]) if cmeta["tiepoint"] else (float(lon_west), float(lat_south + 1))
    is_exact_1s_point = (
        cw == 3600 and ch == 3600 and
        abs(sx - 1.0 / 3600.0) < 1e-10 and abs(sy - 1.0 / 3600.0) < 1e-10 and
        abs(tie_lon - lon_west) < 1e-7 and abs(tie_lat - (lat_south + 1)) < 1e-7
    )

    # PixelIsArea shifts by +0.5 px relative to tiepoint if G corner vs cell center
    area_shift = 0.5 if cmeta.get("raster_type") == 1 else 0.0

    if is_exact_1s_point and area_shift == 0.0:
        fast = _get_fast_lib()
        if fast is not None:
            e_arr = east[2] if (east is not None and east[0] == 3600 and east[1] == 3600) else None
            s_arr = south[2] if (south is not None and south[0] == 3600 and south[1] == 3600) else None
            se_arr = se[2] if (se is not None and se[0] == 3600 and se[1] == 3600) else None
            fast.build_hgt_3601_point_be(
                cdata.buffer_info()[0],
                e_arr.buffer_info()[0] if e_arr is not None else 0,
                s_arr.buffer_info()[0] if s_arr is not None else 0,
                se_arr.buffer_info()[0] if se_arr is not None else 0,
                out.buffer_info()[0],
            )
            return out.tobytes(), {"is_sea": False, "center_w": cw, "center_h": ch, "exact_1s_point": True}

        # 1:1 copy of [0..3599, 0..3599] with exact stitching of col=3600 and row=3600 from neighbors
        for r in range(3600):
            src_row = r * 3600
            dst_row = r * SAMPLES_1S
            for c in range(3600):
                out[dst_row + c] = _float_to_hgt_sample(cdata[src_row + c])
            # Stitch col=3600 from East tile col=0
            if east is not None and east[0] == 3600 and east[1] == 3600:
                out[dst_row + 3600] = _float_to_hgt_sample(east[2][src_row])
            else:
                out[dst_row + 3600] = 0 if abs(cdata[src_row + 3599]) < 0.25 else _float_to_hgt_sample(cdata[src_row + 3599])

        # Stitch row=3600 (lat = lat_south) from South tile row=0
        dst_last_row = 3600 * SAMPLES_1S
        if south is not None and south[0] == 3600 and south[1] == 3600:
            sdata = south[2]
            for c in range(3600):
                out[dst_last_row + c] = _float_to_hgt_sample(sdata[c])
        else:
            src_last_row = 3599 * 3600
            for c in range(3600):
                out[dst_last_row + c] = _float_to_hgt_sample(cdata[src_last_row + c])

        # Stitch corner (3600, 3600) from SE corner (0, 0)
        if se is not None and se[0] == 3600 and se[1] == 3600:
            out[dst_last_row + 3600] = _float_to_hgt_sample(se[2][0])
        elif east is not None and east[0] == 3600 and east[1] == 3600:
            out[dst_last_row + 3600] = _float_to_hgt_sample(east[2][3599 * 3600])
        elif south is not None and south[0] == 3600 and south[1] == 3600:
            out[dst_last_row + 3600] = _float_to_hgt_sample(south[2][3599])
        else:
            out[dst_last_row + 3600] = out[dst_last_row + 3599]
    else:
        # High-latitude squeezed width or Area-registered GeoTIFF: bilinear sample exact (lat+1 - r/3600, lon + c/3600)
        inv = 1.0 / 3600.0
        ew_scale = (east[0] / cw) if (east is not None) else 1.0
        for r in range(SAMPLES_1S):
            lat = (lat_south + 1.0) - r * inv
            fy_px = ((tie_lat - lat) / sy) - area_shift
            y0 = int(math.floor(fy_px))
            wy = fy_px - y0
            dst_row = r * SAMPLES_1S
            for c in range(SAMPLES_1S):
                lon = lon_west + c * inv
                fx_px = ((lon - tie_lon) / sx) - area_shift
                x0 = int(math.floor(fx_px))
                wx = fx_px - x0

                def sample_px(px: int, py: int) -> float:
                    if 0 <= py < ch and 0 <= px < cw:
                        return cdata[py * cw + px]
                    if py >= ch and 0 <= px < cw and south is not None:
                        sx_p = min(south[0] - 1, max(0, int(round(px * (south[0] / cw)))))
                        return south[2][min(south[1] - 1, py - ch) * south[0] + sx_p]
                    if px >= cw and 0 <= py < ch and east is not None:
                        return east[2][py * east[0] + min(east[0] - 1, max(0, int(round((px - cw) * ew_scale))))]
                    if py >= ch and px >= cw and se is not None:
                        return se[2][0]
                    cy = min(ch - 1, max(0, py))
                    cx = min(cw - 1, max(0, px))
                    return cdata[cy * cw + cx]

                v00 = sample_px(x0, y0)
                v10 = sample_px(x0 + 1, y0)
                v01 = sample_px(x0, y0 + 1)
                v11 = sample_px(x0 + 1, y0 + 1)
                if not (math.isfinite(v00) and math.isfinite(v10) and math.isfinite(v01) and math.isfinite(v11)):
                    v00 = 0.0 if not math.isfinite(v00) else v00
                    v10 = 0.0 if not math.isfinite(v10) else v10
                    v01 = 0.0 if not math.isfinite(v01) else v01
                    v11 = 0.0 if not math.isfinite(v11) else v11
                val = (v00 * (1.0 - wx) + v10 * wx) * (1.0 - wy) + (v01 * (1.0 - wx) + v11 * wx) * wy
                out[dst_row + c] = _float_to_hgt_sample(val)

    if sys.byteorder == "little":
        out.byteswap()
    return out.tobytes(), {"is_sea": False, "center_w": cw, "center_h": ch, "exact_1s_point": is_exact_1s_point}


def encode_khgt_bytes(raw_hgt_bytes: bytes) -> bytes:
    """Encodes raw big-endian int16 .hgt bytes into KHG1 (.khgt) matching HgtTile.decodeCompactBytes."""
    total_bytes = len(raw_hgt_bytes)
    samples = int(math.isqrt(total_bytes // 2))
    if samples * samples * 2 != total_bytes:
        raise ValueError(f"Invalid HGT size {total_bytes}")

    count = samples * samples
    hi = bytearray(count)
    lo = bytearray(count)
    fast = _get_fast_lib()
    if fast is not None:
        hi_arr = array.array("B", [0]) * count
        lo_arr = array.array("B", [0]) * count
        raw_arr = array.array("B")
        raw_arr.frombytes(raw_hgt_bytes)
        fast.encode_khgt_planes(raw_arr.buffer_info()[0], hi_arr.buffer_info()[0], lo_arr.buffer_info()[0], samples)
        header = struct.pack(">4sHH", b"KHG1", samples, 0)
        return gzip.compress(header + hi_arr.tobytes() + lo_arr.tobytes(), compresslevel=9)

    arr = array.array("H")
    arr.frombytes(raw_hgt_bytes)
    if sys.byteorder == "little":
        arr.byteswap()

    prev_row = [0] * samples
    cur_row = [0] * samples
    pix = 0

    for r in range(samples):
        for c in range(samples):
            cur = arr[pix]
            if r == 0 and c == 0:
                pred = 0
            elif r == 0:
                pred = cur_row[c - 1]
            elif c == 0:
                pred = prev_row[0]
            else:
                pred = (cur_row[c - 1] + prev_row[c] - prev_row[c - 1]) & 0xFFFF
            res = (cur - pred) & 0xFFFF
            hi[pix] = (res >> 8) & 0xFF
            lo[pix] = res & 0xFF
            cur_row[c] = cur
            pix += 1
        prev_row, cur_row = cur_row, prev_row

    header = struct.pack(">4sHH", b"KHG1", samples, 0)
    return gzip.compress(header + bytes(hi) + bytes(lo), compresslevel=9)


def sample_hgt_bilinear(raw_hgt_bytes: bytes, lat_south: int, lon_west: int, lat: float, lon: float) -> float:
    samples = int(math.isqrt(len(raw_hgt_bytes) // 2))
    fy = (lat_south + 1.0 - lat) * (samples - 1)
    fx = (lon - lon_west) * (samples - 1)
    r0 = min(samples - 2, max(0, int(math.floor(fy))))
    c0 = min(samples - 2, max(0, int(math.floor(fx))))
    wy = fy - r0
    wx = fx - c0

    def at(r: int, c: int) -> int:
        idx = (r * samples + c) * 2
        return struct.unpack(">h", raw_hgt_bytes[idx:idx + 2])[0]

    h00 = at(r0, c0)
    h10 = at(r0, c0 + 1)
    h01 = at(r0 + 1, c0)
    h11 = at(r0 + 1, c0 + 1)
    return (h00 * (1.0 - wx) + h10 * wx) * (1.0 - wy) + (h01 * (1.0 - wx) + h11 * wx) * wy


def main():
    parser = argparse.ArgumentParser(description="Convert Copernicus GLO-30 COG to grid-registered 3601x3601 .hgt / .khgt")
    parser.add_argument("--cache-dir", default="/tmp/kairn_glo30_build/cog_cache")
    parser.add_argument("--out-dir", default="/tmp/kairn_glo30_build/raw_hgt")
    parser.add_argument("--tiles", nargs="+", required=True, help="Tile coordinates as lat,lon (e.g. 36,30 36,31)")
    parser.add_argument("--khgt", action="store_true", help="Also emit .khgt compact files")
    parser.add_argument("--verify-tahtali", action="store_true")
    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    decoded_cache = {}
    for spec in args.tiles:
        la_s, lo_s = spec.split(",")
        la, lo = int(la_s), int(lo_s)
        stem = tile_stem(la, lo)
        raw_bytes, info = build_grid_registered_hgt_bytes(la, lo, args.cache_dir, decoded_cache)
        assert len(raw_bytes) == RAW_HGT_BYTES_1S, f"{stem} bad len {len(raw_bytes)}"
        hgt_path = os.path.join(args.out_dir, f"{stem}.hgt")
        with open(hgt_path, "wb") as f:
            f.write(raw_bytes)
        msg = f"Built {stem}.hgt ({len(raw_bytes)} B, {info})"
        if args.khgt:
            khgt_bytes = encode_khgt_bytes(raw_bytes)
            with open(os.path.join(args.out_dir, f"{stem}.khgt"), "wb") as f:
                f.write(khgt_bytes)
            msg += f" | .khgt={len(khgt_bytes) / 1024 / 1024:.2f} MB"
        print(msg, flush=True)

    if args.verify_tahtali:
        p30 = os.path.join(args.out_dir, "N36E030.hgt")
        p31 = os.path.join(args.out_dir, "N36E031.hgt")
        if os.path.exists(p30):
            b30 = open(p30, "rb").read()
            elev = sample_hgt_bilinear(b30, 36, 30, 36.5369, 30.4422)
            print(f"Tahtali Dagi (36.5369N, 30.4422E) GLO-30 elev = {elev:.2f} m", flush=True)
            if os.path.exists(p31):
                b31 = open(p31, "rb").read()
                mismatches = 0
                for r in range(SAMPLES_1S):
                    s30 = b30[(r * SAMPLES_1S + 3600) * 2:(r * SAMPLES_1S + 3600) * 2 + 2]
                    s31 = b31[(r * SAMPLES_1S + 0) * 2:(r * SAMPLES_1S + 0) * 2 + 2]
                    if s30 != s31:
                        mismatches += 1
                print(f"Seam N36E030(col=3600) vs N36E031(col=0) diffs = {mismatches}", flush=True)


if __name__ == "__main__":
    main()
