"""Draws status.json as status.png and writes the README. Needs Chrome or Chromium.

uv run --no-project python -I render.py
"""
import glob, json, os, shutil, struct, subprocess, zlib
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
LABEL = {"released": "yes", "source": "next", "planned": "planned", "partly": "partly", "open": "no", "none": ""}
LEGEND = [("released", "0.6", "in a release, since this version"), ("released", "yes", "in a release"), ("source", "next", "built, comes with the next release"),
          ("partly", "partly", "works in part"), ("planned", "planned", "on the list"), ("open", "no", "not there, no plan yet"), ("none", "", "does not apply")]
CSS = """
*{box-sizing:border-box;margin:0}
body{width:1720px;padding:36px 32px 30px;background:#dfe6f2;color:#14203a;font:600 18px/1.2 'Avenir Next','Segoe UI','DejaVu Sans',sans-serif}
header{display:flex;justify-content:space-between;align-items:end;margin-bottom:22px}
h1{font-size:46px;font-weight:800;letter-spacing:-1px} header p{font-size:20px;color:#435170;margin-top:4px}
.sum{display:flex;gap:10px}.sum div{background:#14203a;color:#fff;border-radius:12px;padding:10px 18px;font-size:16px;text-align:center}.sum b{display:block;font-size:30px;font-weight:800}
table{border-collapse:separate;border-spacing:4px;width:100%;table-layout:fixed}
th.f{width:238px;text-align:left;background:#c9d4e8;border-radius:7px;padding:0 12px;font-weight:700;font-size:17px}
td{height:40px;border-radius:7px;text-align:center;font-weight:700;font-size:18px}
.head{vertical-align:bottom;background:#14203a;border-radius:10px;overflow:hidden;color:#fff;padding:0;height:142px}
.head i{display:block;height:56px;background:#e8662a center/cover;font:800 28px/54px 'Avenir Next',sans-serif}
.head span{display:flex;align-items:center;justify-content:center;height:46px;font-size:15px;line-height:1.1;font-weight:700;padding:0 4px}
.head small{display:block;height:36px;font-size:14px;color:#b9c8e8;line-height:1.2}
.group th{text-align:left;background:#14203a;color:#fff;border-radius:7px;padding:7px 12px;font-size:19px;font-weight:800}
.released{background:#23a45c;color:#fff}.source{background:#2f7de1;color:#fff}.partly{background:#ffc53a;color:#3b2a00}.planned{background:#a58bf0;color:#1f0d57}
.open{background:#f3f6fb;color:#8a97b1;font-weight:600}.none{background:#d3dcea}.text{background:#fff3cf;color:#4a3500;font-size:15px;line-height:1.1;height:46px}
.legend{display:flex;gap:20px;margin:18px 4px 0;font-size:16px;color:#33415f;flex-wrap:wrap}.legend span{display:flex;align-items:center;gap:8px}
.legend b{min-width:46px;height:28px;padding:0 9px;border-radius:6px;display:grid;place-items:center;font-size:15px}
"""


def words(cell):
    return cell.get("text") or cell.get("since") or LABEL[cell["state"]]


def page(data):
    games = data["games"]
    cells = [f["cells"][g["id"]] for grp in data["groups"] for f in grp["features"] for g in games]
    count = lambda state: sum(c.get("state") == state for c in cells)
    head = ""
    for g in games:
        art = HERE / "art" / f"{g['id']}.jpg"
        top = f'<i style="background-image:url({art.as_uri()})"></i>' if art.exists() else f"<i>{escape(g['name'])}</i>"
        release = f"v{g['release']}" if g["release"] else "no release yet"
        head += f'<td class="head">{top}<span>{escape(g["name"])}</span><small>{g["year"]}<br>{release}</small></td>'
    body = ""
    for grp in data["groups"]:
        body += f'<tr class="group"><th colspan="{len(games) + 1}">{escape(grp["name"])}</th></tr>'
        for f in grp["features"]:
            body += f'<tr><th class="f">{escape(f["name"])}</th>'
            body += "".join(f'<td class="{c.get("state", "text")}">{escape(words(c))}</td>' for c in (f["cells"][g["id"]] for g in games)) + "</tr>"
    legend = "".join(f'<span><b class="{s}">{t}</b>{d}</span>' for s, t, d in LEGEND)
    total = "".join(f"<div><b>{count(s)}</b>{t}</div>" for s, t in (("released", "released"), ("source", "next release"), ("planned", "planned")))
    return (f'<!doctype html><meta charset="utf-8"><style>{CSS}</style><body><header><div><h1>What works in which game</h1>'
            f'<p>{len(games) - 1} unofficial fan-made engines for classic games, open source, and the code they share. As of {data["updated"]}</p></div><div class="sum">{total}</div></header>'
            f'<table><tr><th class="f">Feature</th>{head}</tr>{body}</table><div class="legend">{legend}</div>')


def link(game):
    repo = "anvil" if game["id"] == "anvil" else f"re-{game['id']}"
    return f"https://github.com/maluramichael/{repo}"


def readme(data):
    games = data["games"]
    out = ["# Unofficial fan engines for classic games", "",
           "Fan-made, open-source engines for old games, built by fans of these games, with no connection to the original developers or publishers.", "",
           "[![Roadmap: what works in which game](status.png)](status.png)", "",
           "What works in which game, what comes next and what is planned. Click the picture for the full size, or read it [as text](#the-same-as-text).", "",
           "Every engine is new C++ code and reads the files of your own copy. No game files are included. These are unofficial fan projects, not affiliated with or endorsed by the original developers or publishers. All game names and trademarks belong to their owners.", "",
           "What every game is built on, and where they differ: [architecture of all games](ARCHITECTURE.md).", "", "## The games", "", "<table>"]
    shown = [g for g in games if (HERE / "art" / f"{g['id']}.jpg").exists()]
    for i in range(0, len(shown), 3):
        out.append("<tr>")
        for g in shown[i:i + 3]:
            url = link(g)
            release = f'<a href="{url}/releases">Release {g["release"]}</a>' if g["release"] else "No release yet"
            out.append(f'<td align="center" width="33%"><a href="{url}"><img src="art/{g["id"]}.jpg" alt="{escape(g["name"])}" width="100%"></a><br>'
                       f'<b><a href="{url}">{escape(g["name"])}</a></b> ({g["year"]})<br>{release}</td>')
        out.append("</tr>")
    out += ["</table>", "", "The code they share: [anvil](https://github.com/maluramichael/anvil). More about every game: [games.devnetik.de](https://games.devnetik.de)."]
    out += ["", "## The same as text", "", "A number is the release that brought the feature. \"next\" is built and comes with the next release."]
    for grp in data["groups"]:
        out += ["", f"### {grp['name']}", "", "| | " + " | ".join(g["name"] for g in games) + " |", "|---|" + "---|" * len(games)]
        out += [f"| {f['name']} | " + " | ".join(words(f["cells"][g["id"]]) for g in games) + " |" for f in grp["features"]]
    out += ["", "## Keep it up to date", "",
            "Update this page when a big feature is finished, newly planned or dropped, and with every release of a game. Fixes and small things do not belong here.", "",
            "1. Change the cells of the game in `status.json`. At a release also set `release` of the game, turn its `source` cells that are in it into `released` with `since`, and set `updated`. \"Features proven by tests\" is the number in the README of the game.",
            "2. Run `uv run --no-project python -I render.py`. It draws `status.png` and writes this page, so do not edit those two by hand.",
            "3. Look at the picture, then commit and push.", "",
            "[ARCHITECTURE.md](ARCHITECTURE.md) keeps itself up to date: `.github/workflows/architecture.yml` runs `architecture.py` every six hours. Only the films are written by hand, in `architecture.json`. When the decoders in the code of a game change, the page says that its entry has to be looked at.", "",
            "| State | Meaning |", "|---|---|", "| `released` | in a release, `since` names the first version if known |", "| `source` | built, comes with the next release |",
            "| `partly` | works in part |", "| `planned` | on the list, there is a card for it |", "| `open` | not there, no plan yet |", "| `none` | does not apply |"]
    return "\n".join(out) + "\n"


def browser():
    found = sorted(glob.glob(os.path.expanduser("~/Library/Caches/ms-playwright/chromium_headless_shell-*/*/*headless*shell")))
    names = [os.environ.get("CHROME"), *found[-1:], shutil.which("chromium"), shutil.which("google-chrome"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
             r"C:\Program Files\Google\Chrome\Application\chrome.exe"]
    return next(n for n in names if n and os.path.exists(n))


def crop(path, height):
    """Cuts a PNG (8 bit RGB or RGBA, not interlaced) off below height rows."""
    raw, pos, idat = path.read_bytes(), 8, b""
    while pos < len(raw):
        size, kind = struct.unpack(">I4s", raw[pos:pos + 8])
        body = raw[pos + 8:pos + 8 + size]
        if kind == b"IHDR":
            head = body
        elif kind == b"IDAT":
            idat += body
        pos += size + 12
    width, _, depth, color, _, _, interlace = struct.unpack(">IIBBBBB", head)
    assert depth == 8 and color in (2, 6) and not interlace
    rows = zlib.decompress(idat)[:height * (1 + width * (3 if color == 2 else 4))]
    chunk = lambda kind, body: struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    path.write_bytes(raw[:8] + chunk(b"IHDR", struct.pack(">II", width, height) + head[8:]) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


def main():
    data = json.loads((HERE / "status.json").read_text("utf-8"))
    html = HERE / ".page.html"
    html.write_text(page(data), "utf-8")
    rows = sum(len(g["features"]) for g in data["groups"])
    height = 366 + rows * 44 + len(data["groups"]) * 42
    spare = 200 if os.name == "nt" else 0  # Chrome on Windows takes the window frame off the height of the page
    try:
        subprocess.run([browser(), "--headless", "--hide-scrollbars", "--allow-file-access-from-files", "--force-device-scale-factor=2", f"--window-size=1720,{height + spare}",
                        f"--screenshot={HERE / 'status.png'}", html.as_uri()], check=True, timeout=50, stderr=subprocess.DEVNULL)
    finally:
        html.unlink()
    if spare:
        crop(HERE / "status.png", 2 * height)
    (HERE / "README.md").write_text(readme(data), "utf-8")


if __name__ == "__main__":
    main()
