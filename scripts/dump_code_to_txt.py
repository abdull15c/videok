#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path


DEFAULT_EXTENSIONS = {
    ".py",
    ".js",
    ".ts",
    ".tsx",
    ".jsx",
    ".json",
    ".yml",
    ".yaml",
    ".md",
    ".sh",
    ".sql",
    ".toml",
    ".ini",
    ".conf",
    ".txt",
    ".env",
}

DEFAULT_EXCLUDED_DIRS = {
    ".git",
    "__pycache__",
    ".venv",
    "venv",
    "node_modules",
    "storage",
    "secrets",
}

DEFAULT_EXCLUDED_FILES = {
    "code_dump.txt",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Dump project code into one txt file.",
    )
    parser.add_argument(
        "--root",
        default=".",
        help="Project root to scan (default: current directory).",
    )
    parser.add_argument(
        "--output",
        default="code_dump.txt",
        help="Output txt file path (default: code_dump.txt).",
    )
    parser.add_argument(
        "--extensions",
        default=",".join(sorted(DEFAULT_EXTENSIONS)),
        help="Comma-separated list of file extensions to include.",
    )
    parser.add_argument(
        "--exclude-dirs",
        default=",".join(sorted(DEFAULT_EXCLUDED_DIRS)),
        help="Comma-separated directory names to exclude.",
    )
    parser.add_argument(
        "--exclude-files",
        default=",".join(sorted(DEFAULT_EXCLUDED_FILES)),
        help="Comma-separated file names to exclude.",
    )
    return parser.parse_args()


def parse_csv(raw: str) -> set[str]:
    return {item.strip() for item in raw.split(",") if item.strip()}


def should_include(path: Path, extensions: set[str], excluded_files: set[str]) -> bool:
    if path.name in excluded_files:
        return False
    if path.suffix in extensions:
        return True
    return path.name in {".env", "Dockerfile"}


def collect_files(root: Path, excluded_dirs: set[str], extensions: set[str], excluded_files: set[str]) -> list[Path]:
    files: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in excluded_dirs for part in path.parts):
            continue
        if should_include(path, extensions, excluded_files):
            files.append(path)
    return sorted(files)


def dump_files(files: list[Path], root: Path, output: Path) -> None:
    with output.open("w", encoding="utf-8") as out:
        out.write(f"CODE DUMP\n")
        out.write(f"ROOT: {root.resolve()}\n")
        out.write(f"FILES: {len(files)}\n\n")
        for file_path in files:
            rel = file_path.relative_to(root)
            out.write("=" * 100 + "\n")
            out.write(f"FILE: {rel}\n")
            out.write("=" * 100 + "\n")
            try:
                content = file_path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                out.write("[Skipped: non-UTF-8 file]\n\n")
                continue
            out.write(content)
            if not content.endswith("\n"):
                out.write("\n")
            out.write("\n")


def main() -> None:
    args = parse_args()
    root = Path(args.root).resolve()
    output = Path(args.output).resolve()

    extensions = parse_csv(args.extensions)
    excluded_dirs = parse_csv(args.exclude_dirs)
    excluded_files = parse_csv(args.exclude_files)

    files = collect_files(root, excluded_dirs, extensions, excluded_files)
    dump_files(files, root, output)
    print(f"Done: dumped {len(files)} files to {output}")


if __name__ == "__main__":
    main()
