"""Reads the newest code and releases of all games on GitHub and writes ARCHITECTURE.md and architecture.png.

uv run --no-project python -I architecture.py [--force]

Needs `gh` (logged in, or GH_TOKEN) and Chrome or Chromium. Nothing is written when nothing changed (--force draws anyway).
What the code cannot tell, the films, is in architecture.json. "seen" there names the decoders the entry was written for:
when the code has others, the table says so until somebody looks.
"""
import importlib.util, io, json, re, subprocess, sys, tarfile
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path

sys.dont_write_bytecode = True  # draw() imports render.py
HERE = Path(__file__).resolve().parent
OWNER = "maluramichael"
OLD = 10  # so many minor versions behind, an anvil counts as old
TEXT = (".cpp", ".h", ".mm", ".c", ".txt", ".cmake", ".md", ".json")
DOWNLOADS = [("Windows setup", r"setup.*\.exe$"), ("Windows zip", r"portable\.zip$"), ("Linux x86_64", r"linux-x86_64"),
             ("Linux arm64", r"linux-(arm64|aarch64)"), ("macOS", r"mac|darwin|\.dmg$")]
# Decoders of films: found by a file name or by what the code calls.
FILMS = [("DirectShow", None, r"CLSID_FilterGraph"), ("Windows Media", None, r"wmvcore\.dll"), ("FFmpeg libraries", None, r"libavformat/avformat\.h"),
         ("ffmpeg program", None, r"posix_spawnp?\([^;]*\"ffmpeg\""), ("Smacker", None, r"re/smacker\.h"), ("Theora", None, r"theora/\w+\.h"),
         ("Bink", r"/bink\w*\.cpp$", None), ("EA MAD", r"/mad_decoder\.cpp$", None), ("Indeo 5", r"/indeo5\w*\.cpp$", None),
         ("Motion JPEG", r"/jpeg\.cpp$", None), ("AVI", r"/avi\.cpp$", None)]
# Third-party code: name, folder in third_party or name in FetchContent, target of anvil that brings it, licence.
LIBRARIES = [("stb_vorbis", "stb_vorbis", "vorbis", "public domain or MIT"), ("dr_mp3", "dr_libs", "mp3", "public domain or MIT-0"), ("Lua", "lua", "lua", "MIT"),
             ("stb_truetype", "stb", None, "public domain"), ("libtheora", "theora", None, "BSD"), ("libogg", "ogg", None, "BSD"), ("zlib", "zlib", None, "zlib"),
             ("TimGM6mb sounds", "timgm6mb", None, "GPL 2"), ("S-DSP after ares", "snes_dsp", None, "ISC"), ("LakeSnes", "lakesnes", None, "MIT")]
IN_ANVIL = {"stb_truetype": "stb_truetype.h", "dr_mp3": "dr_mp3.h", "stb_vorbis": "stb_vorbis.c", "Lua": "lua.h"}  # the file that tells, in any folder of third_party


def gh(*args):
    done = subprocess.run(["gh", "api", *args], capture_output=True, timeout=120)
    if done.returncode:
        raise SystemExit(f"gh api {args[0]}: {done.stderr.decode(errors='replace').strip()}")
    return done.stdout


def files_of(repo):
    """The text files of the default branch, path to text. The archive stays in memory."""
    out = {}
    with tarfile.open(fileobj=io.BytesIO(gh(f"repos/{OWNER}/{repo}/tarball")), mode="r:gz") as tar:
        for entry in tar:
            path = entry.name.partition("/")[2]
            if entry.isfile() and entry.size < 3_000_000 and (path.endswith(TEXT) or Path(path).name in ("NOTICE", "Dockerfile")):
                out[path] = tar.extractfile(entry).read().decode("utf-8", "replace")
    return out


def first(pattern, text, otherwise=None):
    found = re.search(pattern, text)
    return found.group(1) if found else otherwise


def minor(version):
    return int(version.split(".")[1])


def anvil_tag(cmake):
    return first(r"anvil\.git\s+GIT_TAG\s+v([\d.]+)", cmake)


class Code:
    """What the code of one game calls and links, without comments and tests."""

    def __init__(self, files):
        self.files = files
        self.sources = {p: re.sub(r"(?<!:)//[^\n]*", "", t) for p, t in files.items() if p.startswith(("engine/", "app/")) and p.endswith((".cpp", ".h", ".mm"))
                        and "/tests/" not in p and "/tools/" not in p}
        self.text = "\n".join(self.sources.values())
        self.cmake = "\n".join(re.sub(r"#[^\n]*", "", t) for p, t in files.items() if p.endswith((".cmake", "CMakeLists.txt")) and not p.startswith(("tools/", "tests/")))
        self.docker = files.get("tools/linux/Dockerfile", "")
        self.notes = files.get("NOTICE", "") + files.get("THIRD_PARTY.md", "")

    def has(self, pattern):
        return re.search(pattern, self.text) is not None


def graphics(code, gl_of_anvil):
    own_gl = [first(rf"SDL_GL_CONTEXT_{part}_VERSION, (\d)", code.text) for part in ("MAJOR", "MINOR")]
    gl = f"OpenGL {'.'.join(own_gl)}" if all(own_gl) else f"OpenGL {gl_of_anvil}" if code.has(r'"re/gl/\w+\.h"') else None
    windows = []
    if code.has(r"Direct3DCreate9|D3d9Presenter"):
        windows.append("Direct3D 9")
    if code.has(r"wglCreateContext"):
        windows.append(gl or "OpenGL")
    if code.has(r"\b(StretchDIBits|SetDIBitsToDevice)\(|re/(win32/)?window\.h"):
        windows.append("GDI")
    if code.has(r"bool direct3d = false"):  # Silver: Direct3D 9 is a choice in the settings
        windows.reverse()
    picture = "Software, shown by SDL"
    return ", ".join(windows), "Metal" if code.has("MTLCreateSystemDefaultDevice") else gl or picture, gl or picture


def sound(code):
    if code.has(r"\bwaveOutOpen\("):
        out = "waveOut, own"
    elif code.has(r"\bDirectSoundCreate8?\("):
        out = "DirectSound, own"
    else:
        out = "DirectSound, anvil" if code.has(r"re/(win32/)?audio_output\.h") else ""
    return out + (", MIDI" if out and code.has(r"\bmidiOutOpen\(") else "")


def third_party_file(code, name):
    return next((t for p, t in code.files.items() if name and p.startswith("third_party/") and p.endswith("/" + name)), "")


def has_file(code, name):
    return bool(third_party_file(code, name))


def libraries(code, anvil):
    """Third-party code as (name, version, licence, own copy) and the names nobody wrote down here."""
    folders = {p.split("/")[1] for p in code.files if p.startswith("third_party/") and p.count("/") > 1}
    fetched = {n.lower() for n in re.findall(r"FetchContent_Declare\(\s*(\w+)", code.cmake)} - {"anvil"}
    out = []
    for name, key, target, licence in LIBRARIES:
        own = has_file(code, IN_ANVIL[name]) if name in IN_ANVIL else key in folders or key in fetched
        linked = target and re.search(rf"anvil::{target}\b", code.cmake)
        if not own and not linked:
            continue
        source = third_party_file(code if own else anvil, IN_ANVIL.get(name, ""))
        notes = code.notes if own else anvil.notes
        version = {"dr_mp3": lambda: ".".join(re.findall(r"#define DRMP3_VERSION_(?:MAJOR|MINOR|REVISION)\s+(\d+)", source)),
                   "stb_vorbis": lambda: first(r"v(\d+\.\d+)", source[:400]),
                   "stb_truetype": lambda: first(r"v(\d+\.\d+)", source[:400])}.get(name, lambda: first(rf"{re.escape(name)} (\d+(?:\.\d+)+)", notes))()
        out.append((name, version or "", licence, own and name in IN_ANVIL))
    if "TinySoundFont" in code.cmake:
        out.append(("TinySoundFont", "", "MIT", False))
    ffmpeg = first(r"FFMPEG_VERSION=([\d.]+)", code.docker)
    if ffmpeg:
        out.append(("FFmpeg", ffmpeg, "LGPL 2.1+", False))
    return out, sorted((folders | fetched) - {key for _, key, _, _ in LIBRARIES})


def read_game(game, anvil, newest, gl_of_anvil, films):
    repo = f"re-{game['id']}"
    code = Code(files_of(repo))
    release = json.loads(gh(f"repos/{OWNER}/{repo}/releases/latest"))
    tag = release["tag_name"]
    held = ""
    for path in ("CMakeLists.txt", "cmake/anvil.cmake"):
        if path in code.files and not held:
            held = anvil_tag(gh("-H", "Accept: application/vnd.github.raw", f"repos/{OWNER}/{repo}/contents/{path}?ref={tag}").decode("utf-8", "replace")) or ""
    windows, mac, linux = graphics(code, gl_of_anvil)
    libs, unknown = libraries(code, anvil)
    decoders = sorted(n for n, path, call in FILMS if (path and any(re.search(path, p) for p in code.sources)) or (call and code.has(call)))
    film = films.get(game["id"])
    names = [a["name"] for a in release["assets"]]
    row = {"id": game["id"], "name": game["name"], "release": tag.lstrip("v"), "anvil": anvil_tag(code.cmake) or "", "anvil_release": held,
           "window": "anvil" if code.has(r're/(win32/)?window\.h') else "own", "windows": windows, "mac": mac, "linux": linux, "sound": sound(code),
           "mixer": "anvil" if code.has(r"re/mixer\.h") else "sound chip" if "engine/audio/apu.cpp" in code.files else "own", "film": film, "libs": libs, "sdl": first(r"SDL2_VERSION=([\d.]+)", code.docker, ""),
           "toolset": "v141_xp" if re.search(r'TOOLSET\}? STREQUAL "v141_xp"', code.cmake) else "v143 with XP thunks" if "xp_thunks" in code.cmake else "",
           "cxx": first(r"CMAKE_CXX_STANDARD (\d+)", code.cmake, ""), "downloads": {n: any(re.search(p, a, re.I) for a in names) for n, p in DOWNLOADS}}
    hints = []
    for key, where in (("anvil", "the code"), ("anvil_release", "the release")):
        if row[key] and minor(newest) - minor(row[key]) >= OLD:
            hints.append((key, f"{where} has anvil {row[key]}, the newest is {newest}"))
    hints += [("downloads", f"no download for {n}") for n in ("Windows setup", "Windows zip", "Linux x86_64") if not row["downloads"][n]]
    hints += [("libs", f"own copy of {n}, anvil has it") for n, _, _, double in libs if double and has_file(anvil, IN_ANVIL[n])]
    hints += [("libs", f"{n}: {licence}") for n, _, licence, _ in libs if "GPL" in licence]
    hints += [("libs", f"{n}: not in the list of architecture.py, licence unknown") for n in unknown]
    if decoders != (film["seen"] if film else []):
        hints.append(("film", f"the films changed, the code now has: {', '.join(decoders) or 'no decoder'}. Update architecture.json"))
    elif film and "GPL" in film["licence"] and not re.search("not included|removed", film["licence"]) and "FFmpeg" not in [n for n, *_ in libs]:
        hints.append(("film", f"films: {film['licence']}"))
    if film and "no picture" in film["windows"]:
        hints.append(("film", "films have no picture"))
    if film and "player installs" in film["others"]:
        hints.append(("film", "films on macOS and Linux need a program that the player installs"))
    hints += [(k, f"{k}: not recognised, architecture.py has to learn it") for k in ("anvil", "windows", "sound", "toolset", "cxx") if not row[k]]
    row["hints"] = hints
    return row


def film_lines(film):
    if not film:
        return ["none"]
    others = film["others"]
    return [film["format"], *(["everywhere: " + others] if others == film["windows"] else ["Windows: " + film["windows"], "others: " + others]), film["licence"]]


def lib_lines(row):
    return [f"{n} {v}".strip() + f" ({licence})" for n, v, licence, _ in row["libs"]] or ["none"]


def shared(rows):
    """Who has own code where anvil has a part."""
    names = lambda test: ", ".join(r["name"] for r in rows if test(r)) or "nobody"
    return [("Window on Windows", names(lambda r: r["window"] == "own")), ("Sound output on Windows", names(lambda r: "own" in r["sound"])), ("Mixer", names(lambda r: r["mixer"] == "own"))]


def markdown(rows, newest, sdl_min):
    table = lambda head, body: ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(c.replace("|", "/") for c in line) + " |" for line in body] + [""]
    yes = lambda b: "yes" if b else "**no**"
    out = ["# Architecture of all games", "", "[![Architecture of all games](architecture.png)](architecture.png)", "",
           f"What every game is built on. Read from the code and the releases by `architecture.py`, several times a day. Newest anvil: {newest}. Do not edit this page by hand.", "",
           "## Look here", ""]
    out += table(["Game", "What stands out"], [(r["name"], "<br>".join(t for _, t in r["hints"])) for r in rows if r["hints"]])
    nowhere = [n for n, _ in DOWNLOADS if not any(r["downloads"][n] for r in rows)]
    if nowhere:
        out += [f"No game has a download for {' and '.join(nowhere)}.", ""]
    out += ["Own code where [anvil](https://github.com/maluramichael/anvil) has a part:", ""] + table(["Part", "Games with their own"], shared(rows))
    out += ["## Graphics and sound", "", f"On Windows the first one is the default. macOS and Linux have their window, keys and sound from SDL2 ({sdl_min} or newer) through anvil.", ""]
    out += table(["Game", "Window on Windows", "Windows", "macOS", "Linux", "Sound on Windows", "Mixer"], [[r[k] for k in ("name", "window", "windows", "mac", "linux", "sound", "mixer")] for r in rows])
    out += ["## Films", ""] + table(["Game", "Format", "Windows", "macOS and Linux", "Licence"], [[r["name"]] + ([r["film"][k] for k in ("format", "windows", "others", "licence")] if r["film"] else ["none", "", "", ""]) for r in rows])
    out += ["## Third-party code", "", "Besides SDL2 (zlib licence) and what the launcher of anvil brings: the Archivo fonts (SIL Open Font License 1.1) and stb_truetype (public domain).", ""]
    out += table(["Game", "Code and licence"], [(r["name"], "<br>".join(lib_lines(r))) for r in rows])
    out += ["## Versions and downloads", "", "Every Windows program is 32 bit and made for Windows XP SP3 and later.", ""]
    out += table(["Game", "Release", "anvil in the code", "anvil in the release", "Compiler", "C++", "SDL2 in the Linux download"] + [n for n, _ in DOWNLOADS],
                 [[r["name"], r["release"], r["anvil"], r["anvil_release"] or "?", r["toolset"], r["cxx"], r["sdl"] if r["downloads"]["Linux x86_64"] else ""] + [yes(r["downloads"][n]) for n, _ in DOWNLOADS] for r in rows])
    return "\n".join(out).rstrip() + "\n"


CSS = """
*{box-sizing:border-box;margin:0}
body{width:2300px;padding:36px 32px 30px;background:#dfe6f2;color:#14203a;font:600 17px/1.25 'Avenir Next','Segoe UI','Inter','DejaVu Sans',sans-serif}
h1{font-size:46px;font-weight:800;letter-spacing:-1px}p{font-size:20px;color:#435170;margin:4px 0 20px}
table{border-collapse:separate;border-spacing:4px;width:100%;table-layout:fixed}
th{background:#14203a;color:#fff;border-radius:7px;padding:9px 10px;text-align:left;font-weight:800}
td{background:#f8fafd;border-radius:7px;padding:8px 10px;vertical-align:middle}
td.game{background:#14203a center/cover;color:#fff;padding:0;overflow:hidden;height:86px}
td.game div{background:#14203acc;padding:6px 10px;font-size:18px;font-weight:800;height:100%;display:flex;flex-direction:column;justify-content:center}
small{font-size:14px;font-weight:600;color:#b9c8e8}td span{display:block}td span+span{margin-top:3px}
.d3d{background:#bfe3ff}.gl{background:#c9efd2}.metal{background:#e2d4ff}.soft{background:#e6ebf4}.anvil{background:#c9efd2}.hint{background:#ffc53a}
b{display:inline-block;border-radius:6px;padding:3px 8px;margin:2px;font-size:14px;background:#23a45c;color:#fff}b.no{background:#c9d2e2;color:#55617c}
.legend{display:flex;gap:22px;margin:16px 4px 0;font-size:16px}.legend i{display:inline-block;width:30px;height:20px;border-radius:5px;margin-right:8px;vertical-align:-4px}
"""


def page(rows, newest):
    def cell(row, key, lines, kind=""):
        hot = key in {k for k, _ in row["hints"]}
        return f'<td class="{"hint" if hot else kind}">' + "".join(f"<span>{escape(t)}</span>" for t in lines if t) + "</td>"

    def kind(text):
        return "d3d" if text.startswith("Direct3D") else "gl" if text.startswith("OpenGL") else "metal" if text == "Metal" else "soft"

    body = ""
    for r in rows:
        anvil_hot = {k for k, _ in r["hints"]} & {"anvil", "anvil_release"}
        body += (f'<tr><td class="game" style="background-image:url({(HERE / "art" / (r["id"] + ".jpg")).as_uri()})"><div>{escape(r["name"])}<small>v{r["release"]}</small></div></td>'
                 f'<td class="{"hint" if anvil_hot else ""}"><span>{r["anvil"]}</span><span>release: {r["anvil_release"] or "?"}</span></td>'
                 + cell(r, "window", [r["window"]], "anvil" if r["window"] == "anvil" else "") + "".join(cell(r, k, r[k].split(", ") if k == "windows" else [r[k]], kind(r[k])) for k in ("windows", "mac", "linux"))
                 + cell(r, "sound", [r["sound"]], "anvil" if "anvil" in r["sound"] else "") + cell(r, "mixer", [r["mixer"]], "anvil" if r["mixer"] == "anvil" else "")
                 + cell(r, "film", film_lines(r["film"])) + cell(r, "libs", lib_lines(r)) + cell(r, "toolset", [r["toolset"], f"C++{r['cxx']}"])
                 + "<td>" + "".join(f'<b class="{"" if r["downloads"][n] else "no"}">{n.replace("Windows ", "")}</b>' for n, _ in DOWNLOADS) + "</td></tr>")
    heads = [("Game", 190), ("anvil", 130), ("Window", 85), ("Windows", 130), ("macOS", 125), ("Linux", 125), ("Sound, Windows", 135), ("Mixer", 75), ("Films", 410), ("Third-party code", 330), ("Compiler", 120), ("Downloads", 240)]
    legend = "".join(f'<span><i style="background:{c}"></i>{t}</span>' for c, t in (("#ffc53a", "look here, the reason is in the list on the page"), ("#bfe3ff", "Direct3D 9 is the default"), ("#c9efd2", "OpenGL, or from anvil"), ("#e2d4ff", "Metal"), ("#e6ebf4", "drawn in software")))
    return (f'<!doctype html><meta charset="utf-8"><style>{CSS}</style><body><h1>Architecture of all games</h1><p>Read from the code and the releases. Newest anvil: {newest}</p>'
            f'<table><colgroup>{"".join(f"<col style=width:{w}px>" for _, w in heads)}</colgroup><tr>{"".join(f"<th>{h}</th>" for h, _ in heads)}</tr>{body}</table><div class="legend">{legend}</div>'
            '<script>onload=()=>document.documentElement.dataset.height=Math.ceil(document.body.getBoundingClientRect().height)</script>')


def draw(html_text):
    spec = importlib.util.spec_from_file_location("render", HERE / "render.py")
    render = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(render)
    html, picture = HERE / ".architecture.html", HERE / "architecture.png"
    html.write_text(html_text, "utf-8")
    chrome = [render.browser(), "--headless", "--hide-scrollbars", "--allow-file-access-from-files"]
    try:
        dom = subprocess.run([*chrome, "--window-size=2300,1200", "--dump-dom", html.as_uri()], check=True, timeout=50, capture_output=True).stdout.decode("utf-8", "replace")
        height = int(first(r'data-height="(\d+)"', dom))
        subprocess.run([*chrome, "--force-device-scale-factor=2", f"--window-size=2300,{height + 200}", f"--screenshot={picture}", html.as_uri()], check=True, timeout=50, stderr=subprocess.DEVNULL)
    finally:
        html.unlink()
    render.crop(picture, 2 * height)


def main():
    games = [g for g in json.loads((HERE / "status.json").read_text("utf-8"))["games"] if g["id"] != "anvil"]
    films = json.loads((HERE / "architecture.json").read_text("utf-8"))["films"]
    anvil = Code(files_of("anvil"))
    newest = first(r"project\(anvil VERSION ([\d.]+)", anvil.cmake)
    types = anvil.files["include/re/window_types.h"]
    gl = f"{first(r'int major = (\d)', types)}.{first(r'int minor = (\d)', types)}"
    sdl_min = first(r"find_package\(SDL2 ([\d.]+)", anvil.cmake)
    with ThreadPoolExecutor(6) as pool:
        rows = list(pool.map(lambda g: read_game(g, anvil, newest, gl, films), games))
    text, target = markdown(rows, newest, sdl_min), HERE / "ARCHITECTURE.md"
    if "--force" not in sys.argv and (HERE / "architecture.png").exists() and target.exists() and target.read_text("utf-8") == text:
        print("nothing changed")
        return
    draw(page(rows, newest))
    target.write_text(text, "utf-8")
    print("written: ARCHITECTURE.md, architecture.png")


if __name__ == "__main__":
    main()
