import argparse
from pathlib import Path


def resolve_default_config_dir(repo_root: Path) -> Path:
    """Return the newest configs/ovpn* directory, or fallback to configs/ovpn."""
    configs_dir = repo_root / "configs"
    if configs_dir.is_dir():
        candidates = sorted(
            (p for p in configs_dir.iterdir() if p.is_dir() and p.name.startswith("ovpn")),
            key=lambda p: p.name,
            reverse=True,
        )
        if candidates:
            return candidates[0]
    return configs_dir / "ovpn"


def process_ovpn_files(config_dir: Path, pass_file_path: str) -> int:
    """Normalize or append `auth-user-pass <pass_file_path>` across all .ovpn files."""
    if not config_dir.is_dir():
        print(f"Config directory does not exist: {config_dir}")
        return 0

    ovpn_files = sorted(config_dir.glob("*.ovpn"))
    if not ovpn_files:
        print(f"No .ovpn files found in {config_dir}")
        return 0

    updated = 0
    for filepath in ovpn_files:
        lines = filepath.read_text(encoding="utf-8").splitlines(keepends=True)
        new_lines: list[str] = []
        found_auth_line = False

        for line in lines:
            if line.strip().startswith("auth-user-pass"):
                new_lines.append(f"auth-user-pass {pass_file_path}\n")
                found_auth_line = True
            else:
                new_lines.append(line)

        if not found_auth_line:
            if new_lines and not new_lines[-1].endswith("\n"):
                new_lines[-1] = f"{new_lines[-1]}\n"
            new_lines.append(f"auth-user-pass {pass_file_path}\n")

        filepath.write_text("".join(new_lines), encoding="utf-8")
        updated += 1
        print(f"Updated: {filepath.name}")

    return updated


def main(argv: list[str] | None = None) -> int:
    repo_root = Path(__file__).resolve().parent.parent
    default_cfg = resolve_default_config_dir(repo_root)

    parser = argparse.ArgumentParser(description="Update auth-user-pass path in .ovpn files.")
    parser.add_argument(
        "--config-dir",
        type=Path,
        default=default_cfg,
        help="Directory containing .ovpn files (defaults to newest configs/ovpn*).",
    )
    parser.add_argument(
        "--pass-path",
        default=str(repo_root / "pass.txt"),
        help="Path to credentials file written into auth-user-pass.",
    )
    args = parser.parse_args(argv)

    count = process_ovpn_files(args.config_dir, args.pass_path)
    print(f"\nDone ({count} profiles updated).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
