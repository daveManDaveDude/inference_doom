"""Two further controls fixed before the main race. Keep the same compiler flags for the cast."""
import json

from build4 import (OUT, HERE, MANIFEST, SCREEN, RACE, SOURCES, prior, digest, cc, require, tests, sizes,
                    save, now, lines, clang)


def wide_source():
    text = (HERE / "matched4.c").read_text(encoding="ascii")
    needle = "y[first + gap*c]"
    require(text.count(needle) == 1, "Unexpected second subscript")
    return text.replace(needle, "y[first + (size_t)gap*c]")


def main():
    dest = OUT / "controls.json"
    require(not dest.exists(), "Preserve the previous controls")
    start = now()
    old = prior()
    hand = json.loads(MANIFEST.read_text())
    screen = json.loads(SCREEN.read_text())
    info = json.loads((OUT / "manifest.json").read_text())
    require(info["qualification"] == digest(SCREEN) and info["hand"] == digest(MANIFEST)
            and info["compiler"] == lines(clang(), "--version")[0], "Recheck the qualification")
    require(digest(HERE / "matched4.c") == screen["source"] and
            digest(SOURCES / "shared.h") == screen["header"], "Control source changed")
    require(digest(OUT / "rust" / RACE / "src/astra.rs") == hand["adapter"],
            "Different adapter")
    small = min(screen["flags"], key=lambda k: screen["flags"][k]["code"])
    compact = OUT / (small + ".obj")
    require(digest(compact) == screen["flags"][small]["object"], "Size control changed")
    src, obj = OUT / "index4.c", OUT / "index4.obj"
    src.write_text(wide_source(), encoding="ascii", newline="\n")
    flags = info["clang4"]["flags"]
    cc(*flags, "-I", SOURCES, "-c", src, "-o", obj)
    index4 = dict(source=digest(src), flags=flags, **sizes(obj), **tests("index4", obj, old))
    size4 = dict(name=small, flags=screen["flags"][small]["flags"],
                 **sizes(compact), **tests("size4", compact, old))
    save(dest, dict(start=start, manifest=digest(OUT / "manifest.json"), index4=index4, size4=size4))
    print("Index and size controls verified", flush=True)


if __name__ == "__main__":
    main()
