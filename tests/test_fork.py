"""隔离执行分支函数。只使用上游模板与合成数据，不执行安装器。"""
import json
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
import unittest

SCRIPT = (Path(__file__).resolve().parents[1] / "sb.sh").read_text()
HELPERS = SCRIPT.split("# BEGIN fork-reality\n", 1)[1].split("# END fork-reality\n", 1)[0]
UPDATER = SCRIPT.split("\nlnsb(){\n", 1)[1].split("\n}\n", 1)[0]


def template(version):
    body = SCRIPT.split(f"cat > /etc/s-box/sb{version}.json <<EOF\n", 1)[1].split("\nEOF", 1)[0]
    values = dict(ym_vl_re="old.example.org", port_vl_re="443", tlsyn="false", res="[1,2,3]")
    return re.sub(r"\$\{?(\w+)\}?", lambda m: values.get(m[1], "123"), body) + "\n"


class ForkTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.paths = [self.root / name for name in ("sb10.json", "sb11.json", "sb.json")]
        for path, version in zip(self.paths, ("10", "11", "11")):
            path.write_text(template(version))
        self.binary = self.root / "sing-box"
        self.binary.write_text('#!/bin/bash\n[[ "$1" == check && "$2" == -c && -s "$3" ]]\n')
        self.binary.chmod(0o700)

    def snapshot(self):
        return {p.name: p.read_bytes() for p in self.root.iterdir()}

    def apply(self, *args, fail=False, stub=""):
        body = HELPERS.replace("local root=/etc/s-box ", 'local root="$PWD" ')
        self.assertNotIn("/etc/s-box", body)
        code = """
set -u
sbnh=1.14
red(){ echo "$1"; }
restartsb(){ return 0; }
""" + body + "\n" + stub + '\nyg_apply "$@"\n'
        p = subprocess.run(["bash", "-c", code, "test", *args], cwd=self.root,
                           text=True, capture_output=True, timeout=10)
        self.assertEqual(p.returncode == 0, not fail, p.stdout + p.stderr)

    def fields(self, path):
        tls = json.loads(path.read_text())["inbounds"][0]["tls"]
        h = tls["reality"]["handshake"]
        return tls["server_name"], h["server"], h["server_port"]

    def test_local_and_domain_edits(self):
        original = [p.read_text().splitlines() for p in self.paths]
        self.apply("new.example.org", "local", "9443", "")
        self.apply("changed.example.org", "keep", "", "")
        for path, old in zip(self.paths, original):
            self.assertEqual(self.fields(path), ("changed.example.org", "127.0.0.1", 9443))
            lines = path.read_text().splitlines()
            self.assertEqual(len(old), len(lines))
            self.assertEqual([i for i,(a,b) in enumerate(zip(old, lines),1) if a != b], [23,27,28])
        self.apply("", "linked", "", "")
        self.apply("other.example.org", "keep", "", "")
        for path in self.paths:
            self.assertEqual(self.fields(path), ("other.example.org", "other.example.org", 443))

    def test_bad_inputs_and_drift(self):
        before = self.snapshot()
        for host, port in [("bad/name", "9443"), ("", "443"), ("", "0"), ("", "65536"), ("", "44x")]:
            self.apply(host, "local", port, "", fail=True)
            self.assertEqual(self.snapshot(), before)
        self.paths[0].write_text("\n" + template("10"))
        before = self.snapshot()
        self.apply("", "local", "9443", "", fail=True)
        self.assertEqual(self.snapshot(), before)

    def test_upgrade(self):
        # 仅运行文件有自定义目标，模拟用户从旧版迁入。
        live = self.paths[2]
        live.write_text(live.read_text().replace('"server": "old.example.org"', '"server": "127.0.0.1"')
                        .replace('"server_port": 443', '"server_port": 9443')
                        .replace('"level": "info"', '"level": "warn"'))
        original = live.read_bytes()
        stub = 'yg_download_core(){ cp -p sing-box "$2/sing-box"; }'
        self.apply("", "keep", "", "1.14.9", stub=stub)
        self.assertEqual(original, live.read_bytes())
        self.apply("", "keep", "", "1.10.7", stub=stub)
        self.assertEqual(live.read_bytes(), self.paths[0].read_bytes())
        for path in self.paths:
            self.assertEqual(self.fields(path), ("old.example.org", "127.0.0.1", 9443))

    def test_core_failure_and_rollback(self):
        before = self.snapshot()
        for stub in [
            "yg_download_core(){ return 1; }",
            'yg_download_core(){ cp /usr/bin/false "$2/sing-box"; }',
            'yg_download_core(){ cp /usr/bin/true "$2/sing-box"; }; restartsb(){ return 1; }',
        ]:
            self.apply("other.example.org", "local", "9443", "1.14.9", fail=True, stub=stub)
            self.assertEqual(self.snapshot(), before)

    def test_package_version_and_extraction(self):
        # 仅模拟网络传输，执行实际的归档提取、版本比对、暂存及检查。
        def archive(version):
            mock = self.root / "release"
            mock.write_text('#!/bin/bash\nif [[ "$1" == version ]]; then echo "sing-box version '
                            + version + '"; else [[ "$1" == check && -s "$3" ]]; fi\n')
            with tarfile.open(self.root / "pkg", "w:gz") as pkg:
                pkg.add(mock, arcname="sing-box-1.14.9-linux-amd64/sing-box")

        mock_network = """
cpu=amd64
curl(){ while [[ $1 != -o ]]; do shift; done; cp pkg "$2"; }
"""
        archive("1.14.8")
        before = self.snapshot()
        self.apply("", "keep", "", "1.14.9", fail=True, stub=mock_network)
        self.assertEqual(before, self.snapshot())
        archive("1.14.9")
        self.apply("", "keep", "", "1.14.9", stub=mock_network)
        self.assertEqual(self.binary.read_bytes(), (self.root / "release").read_bytes())

    def test_script_refresh(self):
        dest = self.root / "sb"
        dest.write_text("previous\n")
        code = 'red(){ :; }\nlnsb(){\n' + UPDATER.replace("/usr/bin/", '"$PWD"/') + '\n}\n'
        self.assertNotIn("/usr/bin/sb", code)
        code += """
curl(){ while [[ $1 != -o ]]; do shift; done; cp candidate "$2"; }
lnsb
"""
        for data in ["", "echo upstream", "# BEGIN fork-reality\nif\n", SCRIPT]:
            (self.root / "candidate").write_text(data)
            p = subprocess.run(["bash", "-c", code], cwd=self.root, capture_output=True, timeout=10)
            self.assertEqual(p.returncode == 0, data == SCRIPT)
            self.assertEqual(dest.read_text(), SCRIPT if data == SCRIPT else "previous\n")

    def test_menu_wiring(self):
        self.assertIn('yg_apply "" keep "" "$upcore"', SCRIPT)
        self.assertIn("yg_edit_reality || return 1", SCRIPT)
        self.assertNotIn("raw.githubusercontent.com/yonggekkk/sing-box-yg/main/sb.sh", SCRIPT)
        self.assertIn("Simon-xuan/sing-box-yg/main/sb.sh", UPDATER)
        self.assertNotIn("--insecure", UPDATER)
        self.assertIn("github.com/SagerNet/sing-box/releases/download/", HELPERS)


if __name__ == "__main__":
    unittest.main(verbosity=2)
