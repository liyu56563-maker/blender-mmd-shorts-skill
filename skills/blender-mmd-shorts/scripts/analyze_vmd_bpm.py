"""
Inspect an MMD .vmd motion/expression/camera file:
- Counts bone, morph, and camera keyframes
- Reports keyframe density per frame (>= 0.5 kf/frame indicates true mocap)
- Lists active morph names and peak weights (to check against PMX shape keys)
- Estimates dominant tempo (BPM) and accent peak frames from bone angular velocity
"""
import sys
import struct
import math
from collections import defaultdict


def read_vmd(path):
    with open(path, "rb") as f:
        header = f.read(30).split(b"\x00")[0].decode("ascii", "replace")
        model = f.read(20).split(b"\x00")[0].decode("cp932", "replace")

        nb = struct.unpack("<I", f.read(4))[0]
        bones = defaultdict(list)
        max_b_frame = 0
        for _ in range(nb):
            name = f.read(15).split(b"\x00")[0].decode("cp932", "replace")
            frame = struct.unpack("<I", f.read(4))[0]
            px, py, pz, rx, ry, rz, rw = struct.unpack("<7f", f.read(28))
            f.read(64)  # interpolation
            bones[name].append((frame, px, py, pz, rx, ry, rz, rw))
            if frame > max_b_frame:
                max_b_frame = frame

        nm = struct.unpack("<I", f.read(4))[0] if f.tell() < len(open(path, "rb").read()) else 0
        morphs = {}
        max_m_frame = 0
        for _ in range(nm):
            name = f.read(15).split(b"\x00")[0].decode("cp932", "replace")
            frame, weight = struct.unpack("<If", f.read(8))
            if name not in morphs:
                morphs[name] = [0, 999999, -1, 0.0]
            st = morphs[name]
            st[0] += 1
            st[1] = min(st[1], frame)
            st[2] = max(st[2], frame)
            st[3] = max(st[3], weight)
            if frame > max_m_frame:
                max_m_frame = frame

        nc = 0
        rem = f.read(4)
        if len(rem) == 4:
            nc = struct.unpack("<I", rem)[0]

    return {
        "header": header,
        "model": model,
        "nb": nb,
        "bones": bones,
        "max_b_frame": max_b_frame,
        "nm": nm,
        "morphs": morphs,
        "max_m_frame": max_m_frame,
        "nc": nc,
    }


def estimate_bpm(bones, max_frame, fps=30.0):
    if max_frame < 30:
        return None, []
    energy = [0.0] * (max_frame + 1)
    key_bones = ["上半身", "上半身2", "右腕", "左腕", "右ひじ", "左ひじ", "頭", "センター"]
    selected = [b for b in key_bones if b in bones] or list(bones.keys())[:10]

    for b in selected:
        kfs = sorted(bones[b], key=lambda x: x[0])
        for i in range(1, len(kfs)):
            f0, _, _, _, x0, y0, z0, w0 = kfs[i - 1]
            f1, _, _, _, x1, y1, z1, w1 = kfs[i]
            df = max(1, f1 - f0)
            dot = min(1.0, abs(x0 * x1 + y0 * y1 + z0 * z1 + w0 * w1))
            ang = 2.0 * math.acos(dot)
            vel = ang / df
            if 0 <= f1 <= max_frame:
                energy[f1] += vel

    # Smooth slightly and detect local peaks (min spacing 9 frames ~200 BPM max)
    mean_e = sum(energy) / max(1, len(energy))
    peaks = []
    for f in range(3, max_frame - 2):
        if energy[f] > mean_e * 1.15 and energy[f] == max(energy[f - 3 : f + 4]):
            if not peaks or (f - peaks[-1]) >= 9:
                peaks.append(f)

    # Autocorrelation over lag range corresponding to 95..175 BPM
    best_lag, best_corr = None, -1.0
    min_lag = max(8, int(round(fps * 60.0 / 175.0)))
    max_lag = min(max_frame // 2, int(round(fps * 60.0 / 95.0)))
    for lag in range(min_lag, max_lag + 1):
        c = sum(energy[i] * energy[i + lag] for i in range(max_frame - lag))
        if c > best_corr:
            best_corr = c
            best_lag = lag

    bpm = (60.0 * fps / best_lag) if best_lag else None
    return bpm, peaks


def main():
    if len(sys.argv) < 2:
        print("Usage: python analyze_vmd_bpm.py <file1.vmd> [file2.vmd ...]")
        sys.exit(1)

    for path in sys.argv[1:]:
        info = read_vmd(path)
        print("=" * 60)
        print(f"File: {path}")
        print(f"Header: {info['header']} | Model: {info['model']}")
        print(f"Bones: {info['nb']} kfs ({len(info['bones'])} unique) | Range: 0..{info['max_b_frame']} ({info['max_b_frame']/30.0:.2f}s @ 30fps)")
        print(f"Morphs: {info['nm']} kfs ({len(info['morphs'])} unique) | Range: 0..{info['max_m_frame']} | Camera kfs: {info['nc']}")

        if info["bones"] and info["max_b_frame"] > 0:
            densities = [len(v) / info["max_b_frame"] for v in info["bones"].values()]
            top_d = max(densities)
            verdict = "TRUE MOCAP (per-frame)" if top_d >= 0.5 else "HAND-KEYED / SPARSE"
            print(f"Peak bone keyframe density: {top_d:.2f} kf/frame -> {verdict}")
            bpm, peaks = estimate_bpm(info["bones"], info["max_b_frame"])
            if bpm:
                print(f"Estimated BPM (autocorr): ~{bpm:.1f} BPM")
            print(f"Detected accent peaks ({len(peaks)}): " + ", ".join(f"{p}f({p/30.0:.2f}s)" for p in peaks[:24]))

        if info["morphs"]:
            active = [(k, v) for k, v in info["morphs"].items() if v[3] > 0.001]
            print(f"Active non-zero morphs ({len(active)}/{len(info['morphs'])}):")
            for k, (cnt, f0, f1, wmax) in sorted(active, key=lambda x: -x[1][3])[:20]:
                print(f"  {k:16s} | kfs={cnt:3d} frames={f0:3d}..{f1:3d} max_w={wmax:.2f}")


if __name__ == "__main__":
    main()
