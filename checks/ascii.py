from pathlib import Path

PATTERNS = (
    "flake.nix",
    "*.md",
    "persona/core/*.py",
    "checks/*.py",
    "langfuse/*.py",
    "persona/profiles/alignment/**/*.md",
    "persona/docs/*Alignment*.md",
    "persona/docs/Layer-Profiles.md",
    "persona/docs/CLI-and-Command-Reference.md",
    "persona/docs/Workspaces-and-Generated-Artifacts.md",
    "persona/docs/README.md",
    "persona/workspaces/alignment/artifacts/SOUL.md",
    "persona/workspaces/alignment/artifacts/INTERACTION_POSTURE.md",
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
