"""
Quick parity script to compare pure fs overlay behavior with Python's pathlib for a small matrix.
Run manually; this does not affect tests.

Usage:
  # Ensure EL_PURE_STD_FS=1 is set if you want to load EL pure behavior in your EL runtime separately.
  python scripts/pure_fs_parity.py
"""
from pathlib import PurePosixPath, PureWindowsPath

POSIX_CASES = [
    ("a/b/c", "a/b"),
    ("/a/b/c", "/a/b"),
    ("a/./b/../c", "."),
    ("/a//b///c", "/"),
    ("/a/b", "."),
    ("a", "/"),  # mixed abs/rel base
]

print("Note: This script uses Python's PurePath semantics for reference;\n"
      "the EL pure fs overlay aims for similar, deterministic behavior but\n"
      "may intentionally differ in edge cases.")

for p, start in POSIX_CASES:
    posix_p = PurePosixPath(p)
    posix_s = PurePosixPath(start)
    print("\nCase:", p, "start:", start)
    print("POSIX normalize:", str(posix_p))
    try:
        rel = posix_p.relative_to(posix_s)
        print("POSIX relpath:", str(rel))
    except Exception as e:
        print("POSIX relpath: <n/a>")

# Windows flavor demonstration (does not run EL code; illustrative only)
print("\nWindows-flavor examples (illustrative):")
WIN_CASES = [
    ("C:/a/b/c", "C:/a/b"),
    ("C:/a/b", "."),
    ("D:/x/y/z", "D:/x"),
    ("C:/a/b", "D:/a/b"),  # cross-drive
    ("C:a/b", "C:/"),      # relative (drive-anchored) vs absolute
]
for p, start in WIN_CASES:
    wp = PureWindowsPath(p)
    ws = PureWindowsPath(start)
    print("\nCase:", p, "start:", start)
    print("WIN normalize:", str(wp))
    try:
        rel = wp.relative_to(ws)
        print("WIN relpath:", str(rel))
    except Exception:
        print("WIN relpath: <n/a>")
