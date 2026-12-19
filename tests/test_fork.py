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

    def assert_clean(self):
        self.assertEqual(list(self.root.glob(".yg-*")), [], "临时配置目录未清理")

    def snapshot(self):
        return {p.name: p.read_bytes() for p in self.root.iterdir()}

    def apply(self, *args, fail=False, stub=""):
        body = HELPERS.replace("/etc/s-box", "$PWD")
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
        self.assert_clean()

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

    def types(self):
        return [x["type"] for x in json.loads(self.paths[2].read_text())["inbounds"]]

    def nodes(self, mask, **kw):
        state = self.root / "yg-nodes"
        old = state.read_text().strip() if state.exists() else "11111"
        self.apply("", "nodes", "", "", mask, old, **kw)

    def test_all_node_combinations_and_restore(self):
        before = self.paths[2].read_bytes()
        kinds = self.types()
        for i in range(1, 32):
            mask = format(i, "05b")
            self.nodes(mask)
            self.assertEqual(self.types(), [k for k, bit in zip(kinds, mask) if bit == "1"])
            self.assertEqual((self.root / "sb-full.json").read_bytes(), before)
            self.assertEqual((self.root / "yg-nodes").read_text().strip(), mask)
        self.assertEqual(self.paths[2].read_bytes(), before)

    def test_nodes_refuse_invalid_or_stale(self):
        before = self.snapshot()
        for mask in ["00000", "111111", "011", "x1111"]:
            self.nodes(mask, fail=True)
            self.assertEqual(self.snapshot(), before)
        self.nodes("01000")
        before = self.snapshot()
        self.apply("", "nodes", "", "", "11111", "11111", fail=True)
        self.assertEqual(self.snapshot(), before)
        live = self.paths[2]
        live.write_text(live.read_text().replace('"info"', '"warn"'))
        before = self.snapshot()
        self.nodes("11111", fail=True)
        self.assertEqual(self.snapshot(), before)
        (self.root / "yg-nodes").unlink()
        before = self.snapshot()
        self.nodes("11111", fail=True)
        self.assertEqual(self.snapshot(), before)

    def test_nodes_and_upgrades(self):
        stub = 'yg_download_core(){ cp -p sing-box "$2/sing-box"; }'
        self.nodes("00100")
        self.apply("new.example.org", "local", "9443", "")
        self.assertEqual(self.types(), ["hysteria2"])
        self.apply("", "keep", "", "1.14.9", stub=stub)
        self.apply("", "keep", "", "1.10.7", stub=stub)
        self.assertEqual(self.types(), ["hysteria2"])
        before = self.snapshot()
        self.nodes("00101", fail=True)
        self.assertEqual(self.snapshot(), before)
        self.apply("", "keep", "", "1.14.9", stub="sbnh=1.10\n" + stub)
        self.assertEqual(self.types(), ["hysteria2"])
        self.nodes("10100")
        self.assertEqual(self.fields(self.paths[2]), ("new.example.org", "127.0.0.1", 9443))
        self.nodes("00001")
        before = self.snapshot()
        self.apply("", "keep", "", "1.10.7", stub=stub, fail=True)
        self.assertEqual(self.snapshot(), before)

    def test_node_rollback(self):
        for existing in [False, True]:
            if existing:
                self.nodes("11000")
            before = self.snapshot()
            self.nodes("10000", fail=True, stub="restartsb(){ return 1; }")
            self.assertEqual(self.snapshot(), before)
            self.nodes("10000", fail=True, stub="yg_stage_reality(){ return 1; }")
            self.assertEqual(self.snapshot(), before)
        self.binary.write_text("#!/bin/bash\nexit 1\n")
        before = self.snapshot()
        self.nodes("11111", fail=True)
        self.assertEqual(self.snapshot(), before)

    def shell(self, extra, stdin="", fail=False):
        init = SCRIPT[SCRIPT.index("yg_load_nodes(){"):SCRIPT.index("export sbnh=")]
        code = """
red(){ echo "$1"; }
green(){ echo "$1"; }
yellow(){ echo "$1"; }
white(){ :; }
sleep(){ :; }
restartsb(){ echo yes >> restarts; }
sbshare(){ :; }
crontab(){ :; }
sbnh=1.14
""" + init + HELPERS + "\n" + extra
        code = code.replace("/etc/s-box", "$PWD").replace("/etc/local.d", "$PWD")
        proc = subprocess.run(["bash", "-c", code], text=True, cwd=self.root,
                              input=stdin, capture_output=True, timeout=12)
        self.assertEqual(proc.returncode == 0, not fail, proc.stdout + proc.stderr)
        self.assert_clean()
        return proc.stdout

    def test_interactive_menu(self):
        before = self.snapshot()
        for data in ["2\n0\n", "1\ns\nn\n", "1\n2\n3\n4\n5\ns\n0\n", "3\n3\ns\n"]:
            self.shell("yg_node_menu", data)
            self.assertEqual(before, self.snapshot())
        self.shell("crontab(){ echo 'cloudflared localhost: inbounds[1]'; }\nyg_node_menu",
                   "2\ns\ny\n", fail=True)
        self.assertEqual(before, self.snapshot())
        self.shell("yg_node_menu", "2\n3\n4\n5\nS\ny\n")
        self.assertEqual(self.types(), ["vless"])
        self.assertEqual((self.root / "restarts").read_text(), "yes\n")
        self.shell("yg_node_menu", "2\ns\ny\n")
        self.assertEqual(self.types(), ["vless", "vmess"])

    def test_rebuild_after_legacy_port_edit(self):
        self.nodes("01000")
        full = self.root / "sb-full.json"
        lines = full.read_text().splitlines(True)
        lines[40] = lines[40].replace("123", "456")
        full.write_text("".join(lines))
        self.shell("yg_rebuild")
        self.assertEqual(self.types(), ["vmess"])
        self.assertEqual(json.loads(self.paths[2].read_text())["inbounds"][0]["listen_port"], 456)
        self.nodes("11111")
        self.assertEqual(self.paths[2].read_bytes(), full.read_bytes())

    def test_status_and_settings_entry(self):
        settings = SCRIPT[SCRIPT.index("changeserv(){"):SCRIPT.index("\nipsub(){")]
        setup = "sbactive(){ :; }\nreadp(){ menu=10; }\n"
        self.shell(settings + setup + "changeserv", "2\n4\ns\ny\n")
        status = SCRIPT.split('yellow "节点开关见 3 → 10，关闭的端口仅保留设置"', 1)[1].split("\nelse", 1)[0]
        rows = self.shell(status).splitlines()
        self.assertEqual([row.split()[:2] for row in rows], [
            ["启用", "vless"], ["关闭", "vmess"], ["启用", "hysteria2"],
            ["关闭", "tuic"], ["启用", "anytls"]])

    def test_unknown_inbound_and_partial_subscription(self):
        live = self.paths[2]
        live.write_text(live.read_text().replace("vmess-sb", "custom"))
        before = self.snapshot()
        self.nodes("10000", fail=True)
        self.assertEqual(self.snapshot(), before)
        live.write_text(template("11"))
        self.nodes("10000")
        for name in ("sbox.json", "clmi.yaml"):
            (self.root / name).write_text("previous")
        before = self.snapshot()
        self.shell('sb_client(){ echo invalid > "$1/sbox.json"; }\nyg_publish_clients', fail=True)
        self.assertEqual(self.snapshot(), before)

    def test_real_client_templates(self):
        render = SCRIPT[SCRIPT.index("sb_client(){"):SCRIPT.index("\ncfargo_ym(){")]
        share = SCRIPT[SCRIPT.index("sbshare(){"):SCRIPT.index("\nclash_sb_share(){")]
        setup = r"""
result_vl_vm_hy_tu(){
    hostname=demo
    vl_port=443 vm_port=123 hy2_port=234 tu5_port=345 an_port=456
    an_ins=true tu5_ins=true hy2_ins=true
}
resvless(){ echo vless > vl_reality.txt; }
resvmess(){ echo vmess > vm_ws.txt; }
reshy2(){ echo hysteria2 > hy2.txt; }
restu5(){ echo tuic > tuic5.txt; }
resan(){ echo anytls > an.txt; }
"""
        for mask, ps, expected in [
            ("10000", "cloudflared run localhost:123", ["vless"]),
            ("01000", "cloudflared run", ["vmess"]),
            ("00110", "localhost:123", ["hysteria2", "tuic"]),
            ("00001", "", ["anytls"]),
            ("11011", "cloudflared run localhost:123", ["vless", "vmess", "tuic", "anytls"]),
        ]:
            self.nodes(mask)
            self.shell(render + share + setup + f"ps(){{ echo '{ps}'; }}\nsbshare")
            self.assertEqual((self.root / "jhsub.txt").read_text().splitlines(), expected)
            nodes = json.loads((self.root / "sbox.json").read_text())["outbounds"]
            tags = {x["tag"] for x in nodes}
            self.assertEqual({x["type"] for x in nodes}, set(expected + ["direct", "selector", "urltest"]))
            for node in nodes:
                if "outbounds" in node:
                    self.assertTrue(node["outbounds"])
                    self.assertLessEqual(set(node["outbounds"]), tags)
            proxies, groups = (self.root / "clmi.yaml").read_text().split("\nproxy-groups:")
            self.assertEqual(set(re.findall(r"^  type: (\w+)", proxies, re.M)), set(expected))
            names = set(re.findall(r"^- name: (.+?) *$", proxies, re.M))
            refs = set(re.findall(r"^    - (.+?) *$", groups, re.M))
            self.assertEqual(refs - {"负载均衡", "自动选择", "DIRECT"}, names)
            if ps and "vmess" in expected:
                self.assertTrue(any("argo" in tag for tag in tags))

    def test_menu_wiring(self):
        self.assertIn("10：节点开关", SCRIPT)
        self.assertIn("\nyg_node_menu\n", SCRIPT)
        self.assertIn('yg_apply "" keep "" "$upcore"', SCRIPT)
        self.assertIn("yg_edit_reality || return 1", SCRIPT)
        self.assertNotIn("raw.githubusercontent.com/yonggekkk/sing-box-yg/main/sb.sh", SCRIPT)
        self.assertIn("Simon-xuan/sing-box-yg/main/sb.sh", UPDATER)
        self.assertNotIn("--insecure", UPDATER)
        self.assertIn("github.com/SagerNet/sing-box/releases/download/", HELPERS)


if __name__ == "__main__":
    unittest.main(verbosity=2)
