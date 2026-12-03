#!/usr/bin/env python3
"""
prepare_bathy.py: turn any bathymetry grid into the trainer's "prepared terrain"
folder (meta.json + dem.png + map.jpg).

You only need this for formats the browser cannot read itself (BAG, NetCDF/GRD,
very large GeoTIFFs, odd projections). GeoTIFF, ESRI ASCII (.asc) and XYZ point
files can be opened directly with "Open bathymetry folder" in the app.

Usage
  python tools/prepare_bathy.py INPUT OUTDIR [--name "Site name"] [--cell 10]
                                [--zone 37] [--south] [--max-px 1600] [--register]

  INPUT    any raster GDAL can read (needs: pip install rasterio pyproj), or an
           ESRI ASCII grid already in UTM metres (needs only numpy + Pillow)
  OUTDIR   e.g. data/my_site/ : the folder is created
  --register  also add the terrain to data/terrains.json so it shows as a button

Depths may be positive down or negative elevations; the sign is detected from
the median. No-data cells are filled for display and flagged as "no data".
"""
import argparse, json, math, os, sys
import numpy as np
from PIL import Image

MAXPX = 1600


# ---------------------------------------------------------------- reading
def read_asc(path):
    head, rows = {}, []
    with open(path) as f:
        for line in f:
            p = line.split()
            if not p:
                continue
            if p[0].replace("_", "").isalpha() and len(head) < 6 and len(p) == 2:
                head[p[0].lower()] = float(p[1])
            else:
                rows.append([float(v) for v in p])
    a = np.array(rows, dtype="float64")
    nd = head.get("nodata_value")
    if nd is not None:
        a[a == nd] = np.nan
    cs = head["cellsize"]
    x0 = head.get("xllcorner", head.get("xllcenter", 0) - cs / 2)
    y0 = head.get("yllcorner", head.get("yllcenter", 0) - cs / 2) + a.shape[0] * cs
    return a, x0, y0, cs


def utm_zone_of(lon):
    return int(math.floor((lon + 180) / 6)) + 1


def read_any(path, zone, south, cell):
    """Read with rasterio and warp to UTM (north-up, square cells)."""
    try:
        import rasterio
        from rasterio.warp import calculate_default_transform, reproject, Resampling
        from pyproj import CRS
    except ImportError:
        sys.exit("This format needs rasterio + pyproj:  pip install rasterio pyproj")
    with rasterio.open(path) as src:
        if src.crs is None:
            sys.exit("The file has no coordinate system; add one with gdal_edit.py -a_srs EPSG:xxxx")
        crs = CRS.from_user_input(src.crs)
        if crs.utm_zone and zone is None:
            dst = crs
        else:
            if zone is None:
                b = rasterio.warp.transform_bounds(src.crs, "EPSG:4326", *src.bounds)
                zone = utm_zone_of((b[0] + b[2]) / 2)
                south = (b[1] + b[3]) / 2 < 0
            dst = CRS.from_epsg((32700 if south else 32600) + zone)
        tr, w, h = calculate_default_transform(src.crs, dst, src.width, src.height, *src.bounds,
                                               resolution=cell)
        out = np.full((h, w), np.nan, dtype="float32")
        reproject(rasterio.band(src, 1), out, src_transform=src.transform, src_crs=src.crs,
                  src_nodata=src.nodata, dst_transform=tr, dst_crs=dst, dst_nodata=np.nan,
                  resampling=Resampling.bilinear)
        z = dst.utm_zone
        return out.astype("float64"), tr.c, tr.f, tr.a, int(z[:-1]), z[-1].upper() == "S"


# ---------------------------------------------------------------- processing
def downsample(a, cs, maxpx):
    f = max(1, math.ceil(max(a.shape) / maxpx))
    if f == 1:
        return a, cs
    h, w = (a.shape[0] // f) * f, (a.shape[1] // f) * f
    b = a[:h, :w].reshape(h // f, f, w // f, f)
    with np.errstate(all="ignore"):
        return np.nanmean(b, axis=(1, 3)), cs * f


def gap_fill(d):
    """Nearest-valid fill for display; returns the filled grid and the gap mask."""
    gap = ~np.isfinite(d)
    if not gap.any():
        return d, gap
    try:
        from scipy.ndimage import distance_transform_edt
        idx = distance_transform_edt(gap, return_distances=False, return_indices=True)
        return d[tuple(idx)], gap
    except ImportError:
        f = d.copy()
        for _ in range(max(f.shape)):
            m = ~np.isfinite(f)
            if not m.any():
                break
            p = np.pad(f, 1, constant_values=np.nan)
            nb = np.stack([p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]])
            with np.errstate(all="ignore"):
                f[m] = np.nanmean(nb, axis=0)[m]
        return f, gap


def ramp(t):
    S = [(0, (245, 226, 90)), (0.18, (240, 150, 60)), (0.38, (205, 80, 95)),
         (0.58, (130, 60, 150)), (0.8, (55, 80, 170)), (1, (25, 40, 95))]
    xs = [s[0] for s in S]
    return np.stack([np.interp(t, xs, [s[1][k] for s in S]) for k in range(3)], -1)


def write_prepared(dep, x0, y0, cs, zone, south, name, out):
    fin = dep[np.isfinite(dep)]
    if fin.size < 16:
        sys.exit("The grid has (almost) no valid depths")
    sgn = -1 if np.median(fin) < 0 else 1
    dep = np.where(np.isfinite(dep), np.maximum(0.5, sgn * dep), np.nan)
    dep, gap = gap_fill(dep)
    zS, zD = math.floor(np.nanmin(dep)), math.ceil(np.nanmax(dep))
    zD = max(zD, zS + 1)
    H, W = dep.shape

    # dem.png: R,G = 16-bit (zD - depth)/(zD - zS), B = 255 where no data
    q = np.round((zD - dep) / (zD - zS) * 65535).astype("uint16")
    px = np.zeros((H, W, 4), "uint8")
    px[..., 0], px[..., 1], px[..., 2], px[..., 3] = q >> 8, q & 255, gap * 255, 255
    os.makedirs(out, exist_ok=True)
    Image.fromarray(px, "RGBA").save(os.path.join(out, "dem.png"), optimize=True)

    # map.jpg: coloured hillshade
    gy, gx = np.gradient(dep, cs)
    sh = np.clip(0.8 - (gx - gy) * 1.6, 0.25, 1.15)
    col = ramp((dep - zS) / (zD - zS)) * sh[..., None] * np.where(gap, 0.45, 1)[..., None]
    Image.fromarray(np.clip(col, 0, 255).astype("uint8"), "RGB").save(
        os.path.join(out, "map.jpg"), quality=90)

    # practice lines through the middle of the data
    jj, ii = np.where(~gap)
    i0, i1, j0, j1 = ii.min(), ii.max(), jj.min(), jj.max()
    E, N = x0 + (i0 + i1 + 1) / 2 * cs, y0 - (j0 + j1 + 1) / 2 * cs
    ext = min((i1 - i0) * cs, (j1 - j0) * cs)
    ln = max(200, round(ext * 0.6 / 50) * 50)
    lng = (i1 - i0) > (j1 - j0)
    short = name[:28]
    meta = dict(name=name, short=short, E0=float(x0), N0=float(y0), cs=float(cs), nx=W, ny=H,
                zS=zS, zD=zD, calibrated=True, shallow=zD < 250, strike=0, seamounts=[],
                zone=int(zone), south=bool(south),
                sites=[dict(name="Centre line (along)", E=float(E), N=float(N), hdg=90 if lng else 0, len=ln),
                       dict(name="Centre line (across)", E=float(E), N=float(N), hdg=0 if lng else 90,
                            len=max(200, round(ln * 0.6 / 50) * 50))])
    with open(os.path.join(out, "meta.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print(f"{name}: {W}x{H} cells at {cs:g} m, depth {zS}-{zD} m, UTM {zone}{'S' if south else 'N'}"
          f", {gap.mean()*100:.1f}% no data -> {out}")
    return meta


def register(out, name, cs):
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    tj = os.path.join(root, "data", "terrains.json")
    L = json.load(open(tj)) if os.path.exists(tj) else []
    rel = os.path.relpath(os.path.abspath(out), root).replace(os.sep, "/").rstrip("/") + "/"
    tid = "".join(c if c.isalnum() else "_" for c in os.path.basename(rel.rstrip("/"))).lower()
    L = [t for t in L if t["id"] != tid] + [dict(id=tid, dir=rel, label=f"{name} · {cs:g} m grid")]
    json.dump(L, open(tj, "w"), indent=1)
    print(f"registered '{tid}' in {tj}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input"); ap.add_argument("outdir")
    ap.add_argument("--name"); ap.add_argument("--cell", type=float, help="output cell size in metres")
    ap.add_argument("--zone", type=int, help="force a UTM zone (default: from the file / its centre)")
    ap.add_argument("--south", action="store_true")
    ap.add_argument("--max-px", type=int, default=MAXPX, help="largest grid side in cells (default 1600)")
    ap.add_argument("--register", action="store_true", help="add to data/terrains.json")
    a = ap.parse_args()
    name = a.name or os.path.splitext(os.path.basename(a.input))[0]
    if a.input.lower().endswith(".asc"):
        if a.zone is None:
            sys.exit(".asc files carry no projection: give --zone (and --south if needed)")
        d, x0, y0, cs = read_asc(a.input); zone, south = a.zone, a.south
    else:
        d, x0, y0, cs, zone, south = read_any(a.input, a.zone, a.south, a.cell)
    d, cs = downsample(d, cs, a.max_px)
    write_prepared(d, x0, y0, cs, zone, south, name, a.outdir)
    if a.register:
        register(a.outdir, name, cs)


if __name__ == "__main__":
    main()
