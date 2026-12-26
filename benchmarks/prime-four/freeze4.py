"""Link the winning control to the same Rust driver. Preserve the previous pair."""
import json
import shutil

from report4 import screen_check

from build4 import (OUT, RELEASE, COMPARISON, MANIFEST, SCREEN, HERE, RACE, COMMIT, DIGEST,
                    prior, tests, binary, save, digest, require, lines, link, clang, cc, SOURCES)


def baseline(old):
    # Prefer the exact Clang executable from the Astra 3 race. On a clean machine, use the
    # archived winning options with the original source and 20,096-byte adapter.
    archive = COMPARISON / "results"
    flags = json.loads((archive / "screen.json").read_text())
    with (archive / "windows.jsonl").open() as f:
        history = json.loads(next(f))["manifest"]
    original = COMPARISON / "matched.c"
    require(digest(original) == flags["source"] and history["race_rs"] == old["race_rs"],
            "Unexpected Astra 3 control")
    previous = RELEASE.parent.parent / "prime-comparison/windows"
    names = ("matched", "verify-matched")
    selected = flags["flags"][flags["selected"]]
    obj = previous / (flags["selected"] + ".obj")
    reuse = (obj.is_file() and digest(obj) == selected["object"] and
             all(binary(previous, n).exists() and
                 digest(binary(previous, n)) == history["sha256"][n] for n in names))
    alias = OUT / "clang3.obj"
    if reuse:
        shutil.copy2(obj, alias)
        for n in names:
            shutil.copy2(binary(previous, n), binary(OUT, n.replace("matched", "clang3")))
    else:
        cc(*selected["flags"], "-I", COMPARISON.parent / "primes", "-c", original, "-o", alias)
        link("clang3", alias, old, RELEASE / "rust")
    for n in ("astra3", "verify3"):
        shutil.copy2(binary(RELEASE, n), binary(OUT, n.replace("verify3", "verify-astra3")))
    for n in ("astra3", "clang3"):
        require(lines(binary(OUT, "verify-" + n)) == old["verified"], n)
    return dict(reused=reuse, object=digest(alias), name=flags["selected"], options=selected["flags"],
                source=flags["source"], code=selected["code"])


def main():
    dest = OUT / "manifest.json"
    require(not dest.exists(), "Preserve the previous manifest")
    old = prior()
    hand = json.loads(MANIFEST.read_text())
    screen = screen_check(OUT)
    choice = screen["selected"]
    entry = screen["flags"][choice]
    obj = OUT / (choice + ".obj")
    require(old["commit"] == COMMIT and hand["kernel"] == screen["kernel"] == DIGEST
            and old["race_rs"] == hand["race_rs"] and old["rustc"] == hand["rustc"]
            and hand["compiler"] == screen["compiler"] == lines(clang(), "--version")[0],
            "The build environment changed")
    require(screen["source"] == digest(HERE / "matched4.c") and digest(obj) == entry["object"]
            and digest(binary(OUT, choice)) == entry["sha256"], "Clang build of Astra 4 changed")
    src = OUT / "rust" / RACE / "src"
    for rel, h in {**old["runner"], "astra.rs": hand["adapter"], "race.rs": hand["race_rs"]}.items():
        require(digest(src / rel) == h, rel)
    for rel, h in hand["source"].items():
        require(digest(SOURCES / rel) == h, rel)
    for n, h in hand["sha256"].items():
        require(digest(binary(OUT, n)) == h, n)
    result = tests("clang4", obj, old)
    control = baseline(old)
    info = {k: old[k] for k in ("cpu", "platform", "rustc", "cargo", "commit", "race_rs",
                               "runner", "canaries", "boundaries", "verified")}
    info.update(sha256={**hand["sha256"], **result["sha256"],
                        **{n: digest(binary(OUT, n)) for n in
                           ("astra3", "clang3", "verify-astra3", "verify-clang3")}},
                kernels={"astra3": old["kernels"]["astra3"], "astra4": DIGEST},
                clang3=control, clang4=entry, selected=choice, compiler=screen["compiler"],
                adapter4=hand["adapter"], work=hand["work"], hand=digest(MANIFEST),
                qualification=digest(SCREEN), checked=result)
    save(dest, info)
    print("All four builds verified.", flush=True)


if __name__ == "__main__":
    main()
