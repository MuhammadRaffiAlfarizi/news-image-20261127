#!/usr/bin/env python3
"""Copy entry.png to /output/entry.png (make.fun entrypoint).

Stdlib only. Deterministic: copies the bytes produced by render.py.
"""
import os
import shutil


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    outdir = "/output"
    os.makedirs(outdir, exist_ok=True)
    shutil.copyfile(src, os.path.join(outdir, "entry.png"))


if __name__ == "__main__":
    main()
