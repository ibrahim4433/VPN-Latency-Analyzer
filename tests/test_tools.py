import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

import fix  # noqa: E402
import generate_ovpn  # noqa: E402


SAMPLE_TEMPLATE = """client
dev tun
nobind
persist-key
fast-io
management 127.0.0.1 7505
management-hold
auth-user-pass "/old/path/creds.txt"
<connection>
remote 203.0.113.10 1194
proto udp
</connection>
<connection>
remote 203.0.113.20 443
proto tcp-client
</connection>
"""


class TestGenerateOvpn(unittest.TestCase):
    def test_parse_connections(self) -> None:
        conns = generate_ovpn.parse_connections(SAMPLE_TEMPLATE)
        self.assertEqual(
            conns,
            [
                {"ip": "203.0.113.10", "port": "1194", "proto": "udp"},
                {"ip": "203.0.113.20", "port": "443", "proto": "tcp-client"},
            ],
        )

    def test_clean_template_strips_management_and_normalizes_auth(self) -> None:
        cleaned = generate_ovpn.clean_template(SAMPLE_TEMPLATE, auth_filename="pass.txt")
        self.assertNotIn("<connection>", cleaned)
        self.assertNotIn("management", cleaned)
        self.assertNotIn("persist-key", cleaned)
        self.assertNotIn("fast-io", cleaned)
        self.assertIn("auth-user-pass pass.txt", cleaned)
        self.assertIn("redirect-gateway def1", cleaned)

    def test_generate_profiles_creates_individual_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tpl = root / "default.txt"
            tpl.write_text(SAMPLE_TEMPLATE, encoding="utf-8")
            auth = root / "auth.txt"
            auth.write_text("demo_user\ndemo_pass\n", encoding="utf-8")
            out_dir = root / "out"

            created = generate_ovpn.generate_profiles(tpl, out_dir, auth, prefix="srv_")
            self.assertEqual(len(created), 2)
            self.assertTrue((out_dir / "auth.txt").is_file())

            c1 = (out_dir / "srv_01.ovpn").read_text(encoding="utf-8")
            c2 = (out_dir / "srv_02.ovpn").read_text(encoding="utf-8")
            self.assertIn("remote 203.0.113.10 1194", c1)
            self.assertIn("proto udp", c1)
            self.assertIn("remote 203.0.113.20 443", c2)
            self.assertIn("proto tcp-client", c2)

    def test_generate_profiles_missing_input_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                generate_ovpn.generate_profiles(Path(tmp) / "missing.txt", Path(tmp) / "out")


class TestFixOvpn(unittest.TestCase):
    def test_process_ovpn_replaces_and_appends_auth_user_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_dir = Path(tmp)
            p1 = cfg_dir / "a.ovpn"
            p2 = cfg_dir / "b.ovpn"
            p1.write_text("client\nauth-user-pass old.txt\ndev tun\n", encoding="utf-8")
            p2.write_text("client\ndev tun", encoding="utf-8")

            updated = fix.process_ovpn_files(cfg_dir, "/secure/pass.txt")
            self.assertEqual(updated, 2)
            self.assertIn("auth-user-pass /secure/pass.txt\n", p1.read_text(encoding="utf-8"))
            self.assertNotIn("old.txt", p1.read_text(encoding="utf-8"))
            self.assertTrue(p2.read_text(encoding="utf-8").endswith("\nauth-user-pass /secure/pass.txt\n"))

    def test_resolve_default_config_dir_picks_newest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "configs" / "ovpn-20260101-000000").mkdir(parents=True)
            newest = root / "configs" / "ovpn-20261128-120000"
            newest.mkdir(parents=True)
            self.assertEqual(fix.resolve_default_config_dir(root), newest)


if __name__ == "__main__":
    unittest.main()
