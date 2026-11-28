import argparse
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path


def parse_connections(content: str) -> list[dict[str, str]]:
    """Extract remote host, port, and protocol from <connection> blocks."""
    connection_pattern = re.compile(r"<connection>(.*?)</connection>", re.DOTALL)
    connections: list[dict[str, str]] = []

    for block in connection_pattern.findall(content):
        remote_match = re.search(r"remote\s+([^\s]+)\s+(\d+)", block)
        if not remote_match:
            continue
        ip, port = remote_match.groups()
        proto_match = re.search(r"proto\s+([a-zA-Z0-9-]+)", block)
        proto = proto_match.group(1) if proto_match else "udp"
        connections.append({"ip": ip, "port": port, "proto": proto})

    return connections


def clean_template(content: str, auth_filename: str = "auth.txt") -> str:
    """Strip <connection> blocks and normalize OpenVPN options for standalone profiles."""
    connection_pattern = re.compile(r"<connection>(.*?)</connection>", re.DOTALL)
    template = connection_pattern.sub("", content)
    template = re.sub(
        r"^auth-user-pass.*$",
        f"auth-user-pass {auth_filename}",
        template,
        flags=re.MULTILINE,
    )
    template = re.sub(r"^management(?:-hold)?(?:[ \t]+.*)?$\n?", "", template, flags=re.MULTILINE)
    template = re.sub(r"^(?:persist-key|fast-io)[ \t]*$\n?", "", template, flags=re.MULTILINE)
    template = re.sub(r"\n{3,}", "\n\n", template)
    if not re.search(r"^redirect-gateway\b", template, flags=re.MULTILINE):
        template = template.rstrip() + "\nredirect-gateway def1\n"
    return template


def generate_profiles(
    input_file: Path,
    output_dir: Path,
    auth_file: Path | None = None,
    prefix: str = "server_",
) -> list[Path]:
    """Split a multi-<connection> OpenVPN template into individual .ovpn files."""
    if not input_file.is_file():
        raise FileNotFoundError(
            f"Input template not found: {input_file}\n"
            "Place your base OpenVPN template at input/default.txt or pass --input."
        )

    content = input_file.read_text(encoding="utf-8")
    connections = parse_connections(content)
    if not connections:
        raise ValueError(f"No valid <connection> blocks found in {input_file}")

    output_dir.mkdir(parents=True, exist_ok=True)
    auth_name = auth_file.name if auth_file else "auth.txt"
    base_template = clean_template(content, auth_filename=auth_name)

    if auth_file and auth_file.is_file():
        shutil.copy2(auth_file, output_dir / auth_name)

    created: list[Path] = []
    width = max(2, len(str(len(connections))))
    for idx, conn in enumerate(connections, start=1):
        inject = f"proto {conn['proto']}\nremote {conn['ip']} {conn['port']}"
        if re.search(r"^dev tun.*$", base_template, flags=re.MULTILINE):
            final_cfg = re.sub(
                r"^dev tun.*$",
                lambda m: f"{m.group(0)}\n{inject}",
                base_template,
                count=1,
                flags=re.MULTILINE,
            )
        else:
            final_cfg = f"{inject}\n{base_template}"

        out_path = output_dir / f"{prefix}{idx:0{width}d}.ovpn"
        out_path.write_text(final_cfg, encoding="utf-8")
        created.append(out_path)

    return created


def main(argv: list[str] | None = None) -> int:
    repo_root = Path(__file__).resolve().parent.parent
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")

    parser = argparse.ArgumentParser(
        description="Split a multi-connection OpenVPN config into standalone .ovpn profiles."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=repo_root / "input" / "default.txt",
        help="Path to the source OpenVPN template containing <connection> blocks.",
    )
    parser.add_argument(
        "--auth",
        type=Path,
        default=repo_root / "input" / "auth.txt",
        help="Optional credentials file to copy alongside generated profiles.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=repo_root / "configs" / f"ovpn-{timestamp}",
        help="Target directory for generated .ovpn profiles.",
    )
    parser.add_argument(
        "--prefix",
        default="server_",
        help="Filename prefix for generated profiles (default: server_).",
    )
    args = parser.parse_args(argv)

    try:
        created = generate_profiles(args.input, args.output_dir, args.auth, args.prefix)
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(f"Generated {len(created)} .ovpn profiles in {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
