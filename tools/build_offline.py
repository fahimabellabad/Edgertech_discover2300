#!/usr/bin/env python3
"""
build_offline.py: pack index.html and every terrain listed in data/terrains.json
into ONE html file that runs from disk in Chrome/Edge with no server or internet.

  python tools/build_offline.py                 -> dist/Discover2300_Trainer_offline.html
  python tools/build_offline.py -o my_file.html

Only needs the Python standard library.
"""
import argparse, base64, json, os, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def b64(path, mime):
    with open(path, "rb") as f:
        return f"data:{mime};base64," + base64.b64encode(f.read()).decode()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--out", default=os.path.join(ROOT, "dist", "Discover2300_Trainer_offline.html"))
    a = ap.parse_args()
    s = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()

    tj = os.path.join(ROOT, "data", "terrains.json")
    terrains = json.load(open(tj)) if os.path.exists(tj) else []
    A, kept = {}, []
    for t in terrains:
        d = t["dir"]
        p = os.path.join(ROOT, d)
        need = [os.path.join(p, n) for n in ("meta.json", "dem.png", "map.jpg")]
        if not all(os.path.exists(x) for x in need):
            print(f"skip {t['id']}: {d} is missing meta.json / dem.png / map.jpg")
            continue
        A[d + "meta.json"] = json.load(open(need[0]))
        A[d + "dem.png"] = b64(need[1], "image/png")
        A[d + "map.jpg"] = b64(need[2], "image/jpeg")
        kept.append(t)
        print(f"embedded {t['id']} ({d})")
    A["data/terrains.json"] = kept

    def R(old, new):
        nonlocal s
        c = s.count(old)
        assert c == 1, f"expected one '{old}' in index.html, found {c}"
        s = s.replace(old, new)

    R('await (await fetch(dir+"meta.json")).json()',
      '(window.OFFLINE_ASSETS&&OFFLINE_ASSETS[dir+"meta.json"]?JSON.parse(JSON.stringify(OFFLINE_ASSETS[dir+"meta.json"])):await (await fetch(dir+"meta.json")).json())')
    R('await (await fetch(dir+"dem.png")).blob()',
      '(window.OFFLINE_ASSETS&&OFFLINE_ASSETS[dir+"dem.png"]?b64Blob(OFFLINE_ASSETS[dir+"dem.png"]):await (await fetch(dir+"dem.png")).blob())')
    R('FS?FS.map:dir+"map.jpg"',
      'FS?FS.map:(window.OFFLINE_ASSETS&&OFFLINE_ASSETS[dir+"map.jpg"]?OFFLINE_ASSETS[dir+"map.jpg"]:dir+"map.jpg")')
    # web fonts: drop them so nothing waits on the network (system fonts are used)
    s = re.sub(r'<link[^>]*fonts\.(googleapis|gstatic)\.com[^>]*>\s*', '', s)
    assets = ('<script>window.OFFLINE_ASSETS=' + json.dumps(A) + ';\n'
              'function b64Blob(u){const i=u.indexOf(","), b=atob(u.slice(i+1)), a=new Uint8Array(b.length); '
              'for(let k=0;k<b.length;k++) a[k]=b.charCodeAt(k); return new Blob([a],{type:u.slice(5,u.indexOf(";"))});}</script>\n')
    i = s.index('<script')
    s = s[:i] + assets + s[i:]
    s = s.replace('Discover 2300 · Acquisition Trainer <small>', 'Discover 2300 · Acquisition Trainer <small>offline · ', 1)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    open(a.out, "w", encoding="utf-8").write(s)
    print(f"wrote {a.out} ({len(s)/1e6:.1f} MB, {len(kept)} terrain(s))")


if __name__ == "__main__":
    main()
