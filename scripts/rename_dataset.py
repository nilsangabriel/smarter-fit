"""Dataset preparation utility: replace spaces with underscores across video files."""

import argparse
import pathlib
import sys


def rename_files(dataset_path: pathlib.Path, extension: str = "*.avi"):
    """Recursively rename files matching extension, replacing spaces with underscores."""
    if not dataset_path.exists():
        print(f"Error: Path does not exist: {dataset_path}")
        return

    count = 0
    for file_path in dataset_path.rglob(extension):
        if " " in file_path.name:
            file_clean = file_path.name.replace(" ", "_")
            new_path = file_path.parent / file_clean
            print(f"Renaming: {file_path} -> {new_path}")
            file_path.rename(new_path)
            count += 1

    print(f"Finished renaming {count} files matching '{extension}' in {dataset_path}")


def main():
    parser = argparse.ArgumentParser(description="Clean video file names in training dataset.")
    parser.add_argument("path", nargs="?", default=".", help="Root dataset directory path")
    parser.add_argument("--ext", default="*.avi", help="File pattern to match (default: *.avi)")
    args = parser.parse_args()

    rename_files(pathlib.Path(args.path), args.ext)


if __name__ == "__main__":
    main()
