from pathlib import Path

PATTERNS = (
    "flake.nix",
    "*.md",
    "core/*.py",
    "checks/*.py",
    "profiles/alignment/**/*.md",
    "docs/*Alignment*.md",
    "docs/Layer-Profiles.md",
    "docs/CLI-and-Command-Reference.md",
    "docs/Workspaces-and-Generated-Artifacts.md",
    "docs/README.md",
    "workspaces/alignment/artifacts/SOUL.md",
    "workspaces/alignment/artifacts/INTERACTION_POSTURE.md",
)


def main() -> int:
    root = Path.cwd()
    if not (root / "flake.nix").is_file():
        print("Run the ASCII check from the Cognitive-Assistant repository root.")
        return 1

    invalid = False
    for path in sorted({path for pattern in PATTERNS for path in root.glob(pattern)}):
        for number, line in enumerate(path.read_bytes().splitlines(), start=1):
            if not line.isascii():
                print(f"{path.relative_to(root)}:{number}: expected strict ASCII")
                invalid = True
    return int(invalid)


if __name__ == "__main__":
    raise SystemExit(main())
