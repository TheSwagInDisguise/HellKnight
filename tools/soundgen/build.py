"""Writes HellKnight/Sound: python build.py <repo root> [sfx|music|<piece>]. Needs numpy and ffmpeg."""
import json, multiprocessing, os, subprocess, sys, wave
import numpy as np
from synth import SR

PAD = 8192   # extra loop material before and after, so the app can cut an exact loop whatever delay the AAC decoder adds


def wav(path, x):
    x = np.atleast_2d(x)
    with wave.open(path, "wb") as w:
        w.setnchannels(x.shape[0]); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x.T, -1, 1) * 32767).astype("<i2").tobytes())


def piece(job):
    out, group = job
    import music
    lengths = {}
    for name, x in music.PIECES[group]().items():
        tmp = f"/tmp/{name}.wav"
        wav(tmp, np.concatenate([x[:, -PAD:], x, x[:, :PAD]], axis=1))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-c:a", "aac", "-b:a", "80k" if name.startswith("air") else "128k", f"{out}/{name}.m4a"], check=True)
        os.remove(tmp)
        lengths[name] = x.shape[1]
    return lengths


def main():
    out = os.path.join(sys.argv[1], "HellKnight/Sound"); os.makedirs(out, exist_ok=True)
    what = sys.argv[2] if len(sys.argv) > 2 else "all"
    if what in ("all", "sfx"):
        import sfx
        for name, (f, takes) in sfx.ALL.items():
            for k in range(takes): wav(f"{out}/{name}{k}.wav", f(k))
    if what != "sfx":
        import music
        groups = [g for g in music.PIECES if what in ("all", "music", g)]
        lengths = {}
        with multiprocessing.Pool(min(4, len(groups))) as pool:
            for d in pool.imap_unordered(piece, [(out, g) for g in groups]): lengths.update(d)
        path = f"{out}/music.json"
        known = json.load(open(path)) if os.path.exists(path) else {}
        json.dump({**known, **lengths}, open(path, "w"), indent=1, sort_keys=True)      # exact loop lengths, read by Audio.swift


if __name__ == "__main__": main()
