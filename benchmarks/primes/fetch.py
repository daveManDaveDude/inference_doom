"""Fetch only the two benchmark directories into a fresh, local Git checkout."""
import subprocess as sp

from screen import SRC, COMMIT, check_source

URL = "https://github.com/PlummersSoftwareLLC/Primes.git"


def main():
    if not SRC.exists():
        SRC.mkdir(parents=True)

        def git(*args):
            sp.run(["git", *args], cwd=SRC, check=True)

        git("init", "-q")
        git("remote", "add", "origin", URL)
        git("config", "core.autocrlf", "false")
        git("config", "remote.origin.promisor", "true")
        git("config", "remote.origin.partialclonefilter", "blob:none")
        git("fetch", "--filter=blob:none", "--no-tags", "--depth=1", "origin", COMMIT)
        git("sparse-checkout", "set", "PrimeC", "PrimeCPP")
        git("checkout", "--detach", COMMIT)
    check_source()
    print(f"Verified pinned C and C++ files in {SRC}")


if __name__ == "__main__":
    main()
