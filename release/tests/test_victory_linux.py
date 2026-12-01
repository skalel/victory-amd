"""Tests for victory-linux. Run: python3 -m unittest discover -s release/tests"""
import importlib.machinery
import importlib.util
import itertools
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "victory-linux"
PS1 = HERE.parent / "VIctory.ps1"


def load(script=SCRIPT, name="victory_linux"):
    sys.dont_write_bytecode = True
    loader = importlib.machinery.SourceFileLoader(name, str(script))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    sys.modules[name] = module
    loader.exec_module(module)
    return module


v = load()


def dll(machine=0x8664, body=b"cs_5_0 cs_5_1"):
    """As much of a Windows DLL as is looked at: the machine it is for, and what its text names."""
    return b"MZ" + bytes(58) + (64).to_bytes(4, "little") + b"PE\0\0" + machine.to_bytes(2, "little") + bytes(64) + body


def hw(vram=12, ram=23, threads=16, gen="RDNA2"):
    return v.Hardware(gpu="AMD Radeon RX 6750 XT", gen=gen, vram_gb=vram, ram_gb=ram, threads=threads, cpu="cpu")


class Temp(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.root = Path(self._t.name)


class Profiles(unittest.TestCase):
    """The port must give what VIctory.ps1 gives, before the Linux changes."""

    def cases(self):
        hws = [(8, 16, 8, "RDNA2"), (12, 23, 16, "RDNA2"), (16, 32, 12, "RDNA3"), (24, 64, 32, "RDNA4"),
               (0, 16, 10, "Unknown"), (10, 24, 6, "RDNA2"), (16, 31, 24, "RDNA4")]
        single = [{}]
        for key, values in {
            "Quality": ["High", "Medium", "Low"], "Resolution": ["1080p", "1440p", "4K"],
            "Console": ["Series S", "Series X (heavier)"],
            "FrameRate": ["Locked 30 + Frame Gen", "Uncapped (unstable)"],
            "Upscaler": ["FSR 4", "FSR 3", "Off"], "UpscaleQuality": ["Balanced", "Quality"],
            "FrameGen": ["Auto (newest for this card)", "FSR 3 FG", "FSR 4 FG"], "RayTracing": ["Software"],
            "Window": ["Windowed"], "Overlay": ["On"], "Mouse": ["Off"], "Performance": ["On"],
            "SkipIntro": ["On"], "Extra": ["VICTORY_RELAY=0; MIMALLOC_X=a b ;PATH=/evil;VICTORY_FILE_PHYSICAL=1"],
        }.items():
            single += [{key: x} for x in values]
        pairs = [{"Console": c, "Performance": p, "Upscaler": u, "FrameGen": f, "FrameRate": r}
                 for c, p, u, f, r in itertools.product(
                     ["Series S", "Series X (heavier)"], ["On", "Off"], ["Auto", "FSR 4", "Off"],
                     ["Off", "FSR 4 FG"], ["Locked 30", "Locked 30 + Frame Gen"])]
        return [(h, s) for h in hws for s in single + pairs]

    @unittest.skipUnless(PS1.exists(), "needs VIctory.ps1")
    def test_same_options_as_the_windows_launcher(self):
        text = PS1.read_text(encoding="utf-8-sig")
        rows = re.findall(r"^Add-Row '([^']*)' '(\w+)' @\((.*)\)\s*$", text, re.M)
        rows += [(label, key, "'Off', 'On'") for label, key in re.findall(
            r"CheckBox -Property @\{ Text = '([^']*)'.*Checked = \(\$s\.(\w+) -eq 'On'\)", text)]  # a row of its own here
        ours = {"Logs"}  # only on Linux
        self.assertEqual([(label, key) for label, key, _ in rows], [x for x in v.ROWS if x[1] not in ours])
        for _, key, items in rows:
            with self.subTest(key=key):
                # (Get-Tier still knows this one, and the README lists it.)
                mine = [c for c in v.CHOICES[key] if c != "Locked 30 + Frame Gen"]
                self.assertEqual(mine, re.findall(r"'([^']*)'", items))
        block = re.search(r"^\$Defaults = \[ordered\]@\{(.*?)^\}", text, re.M | re.S)[1]
        self.assertEqual({k: x for k, x in v.DEFAULTS.items() if k not in ours | {"GameExe"}}, dict(re.findall(r"(\w+) = '([^']*)'", block)))

    def test_ultrawide_saved_by_an_older_release_is_off(self):
        self.assertEqual(v.CHOICES["Ultrawide"][v.picked("Ultrawide", "Auto")], "Off")
        for saved in ("Auto", "On"):  # the mod it takes is not set up on Linux
            self.assertEqual(v.get_tier(hw(), {**v.DEFAULTS, "Ultrawide": saved}), v.get_tier(hw(), dict(v.DEFAULTS)))

    @unittest.skipUnless(shutil.which("pwsh") and PS1.exists(), "needs pwsh and VIctory.ps1")
    def test_same_environment_as_the_windows_launcher(self):
        cases = self.cases()
        data = [{"hw": {"VramGB": h[0], "RamGB": h[1], "Threads": h[2], "Gen": h[3]}, "s": s} for h, s in cases]
        with tempfile.NamedTemporaryFile("w", suffix=".json") as f:
            json.dump(data, f)
            f.flush()
            out = subprocess.run(["pwsh", "-NoProfile", "-File", str(HERE / "oracle.ps1"), "-Src", str(PS1),
                                  "-CasesFile", f.name], capture_output=True, text=True, check=True).stdout
        wants = json.loads(out)
        self.assertEqual(len(wants), len(cases))
        for (h, s), want in zip(cases, wants):
            with self.subTest(hw=h, settings=s):
                tier = v.get_tier(hw(*h), {**v.DEFAULTS, **s}, linux=False)
                self.assertEqual(tier.env, want["env"])
                self.assertEqual(tier.console, want["console"])
                self.assertEqual(tier.summary, want["summary"])

    def test_linux_keeps_the_titles_memory_off_the_disk(self):
        self.assertEqual(v.get_tier(hw(ram=16), dict(v.DEFAULTS)).env["VICTORY_FILE_PHYSICAL"], "0")

    def test_linux_keeps_the_titles_32_bit_heap_out_of_place(self):
        # In place, the menu shows or not (VICTORY_PORT_CBV_PLACE) but the 3D world is black, whatever the quality.
        for quality in ("High", "Medium", "Low"):
            e = v.get_tier(hw(), {**v.DEFAULTS, "Quality": quality}).env
            self.assertEqual(e["VICTORY_PORT_CONSTANTS"], "0")
            self.assertNotIn("VICTORY_PORT_CBV_PLACE", e)

    def test_linux_asks_what_memory_it_may_guard(self):
        # Otherwise a buffer at a null address gets the process's own heap and stack made read-only, and the game freezes.
        for quality in ("High", "Medium", "Low"):
            self.assertEqual(v.get_tier(hw(), {**v.DEFAULTS, "Quality": quality}).env["VICTORY_GUARD_ASK"], "1")

    def test_linux_auto_upscaler_is_fsr_3_on_rx_6000(self):
        # FSR 4 there turns the picture black for a frame, and then for seconds; FSR 3 and Off do not (measured on Navi 22).
        tier = v.get_tier(hw(gen="RDNA2"), dict(v.DEFAULTS))
        self.assertEqual(tier.env["VICTORY_FSR_VERSION"], "3")
        self.assertIn("FSR 3", tier.summary)
        for gen in ("RDNA3", "RDNA4"):  # not measured: as on Windows
            self.assertNotIn("VICTORY_FSR_VERSION", v.get_tier(hw(gen=gen), dict(v.DEFAULTS)).env)

    def test_linux_keeps_an_upscaler_picked_by_hand(self):
        tier = v.get_tier(hw(gen="RDNA2"), {**v.DEFAULTS, "Upscaler": "FSR 4"})
        self.assertNotIn("VICTORY_FSR_VERSION", tier.env)
        self.assertIn("FSR 4", tier.summary)

    def test_advanced_switches_win_over_the_linux_values(self):
        s = {**v.DEFAULTS, "Extra": "VICTORY_FILE_PHYSICAL=1"}
        self.assertEqual(v.get_tier(hw(), s).env["VICTORY_FILE_PHYSICAL"], "1")


class Hardware(Temp):
    def card(self, name, vendor, vram, slot):
        dev = self.root / "devices" / slot
        dev.mkdir(parents=True)
        (dev / "vendor").write_text(vendor + "\n")
        if vram is not None:
            (dev / "mem_info_vram_total").write_text(f"{vram}\n")
        card = self.root / "drm" / name
        card.mkdir(parents=True)
        (card / "device").symlink_to(dev)

    def test_picks_the_amd_card_with_most_vram(self):
        big, small = ("card0", 12868124672, "0000:09:00.0"), ("card1", 512 << 20, "0000:30:00.0")
        base = self.root
        for i, order in enumerate([(big, small), (small, big)]):  # whatever order they are listed in
            self.root = base / str(i)
            for name, vram, slot in order:
                self.card(name, "0x1002", vram, slot)
            self.card("card2", "0x10de", None, "0000:0a:00.0")
            self.assertEqual(v.find_gpu(self.root / "drm"), ("0000:09:00.0", 12))

    def test_no_amd_card(self):
        self.card("card0", "0x10de", None, "0000:0a:00.0")
        self.assertIsNone(v.find_gpu(self.root / "drm"))

    def test_generation_from_the_pci_name(self):
        for name, want in {
            "Navi 22 [Radeon RX 6700/6700 XT/6750 XT / 6800M/6850M XT]": "RDNA2",
            "Navi 33 [Radeon RX 7600/7600 XT/7600M XT/7600S/7700S / PRO W7600]": "RDNA3",
            "Navi 48 [Radeon RX 9070/9070 XT/9070 GRE]": "RDNA4",
            "Navi 10 [Radeon RX 5600 OEM/5600 XT / 5700/5700 XT]": "Unknown",
            "VanGogh [AMD Custom GPU 0405]": "Unknown",
        }.items():
            with self.subTest(name):
                self.assertEqual(v.gpu_generation(name), want)


class Settings(Temp):
    def test_reads_an_ini_written_by_the_windows_launcher(self):
        (self.root / "victory.ini").write_bytes(b"\xef\xbb\xbfQuality=Low\r\nExtra=VICTORY_A=1;VICTORY_B=x y\r\njunk\r\n")
        s = v.load_settings(self.root)
        self.assertEqual((s["Quality"], s["Extra"]), ("Low", "VICTORY_A=1;VICTORY_B=x y"))
        self.assertEqual(s["Console"], "Auto")

    def test_saves_and_reads_back(self):
        s = v.load_settings(self.root)
        s["GameDir"] = "/tmp/a b/ção"
        v.save_settings(self.root, s)
        self.assertEqual(v.load_settings(self.root)["GameDir"], "/tmp/a b/ção")

    def test_rejects_an_unknown_key_or_choice(self):
        s = v.load_settings(self.root)
        for pair in ("Qualidade=High", "Quality=Ultra", "Quality"):
            with self.subTest(pair), self.assertRaises(v.Problem):
                v.apply_setting(s, pair)

    def test_accepts_choices_in_any_case(self):
        s = v.load_settings(self.root)
        v.apply_setting(s, "Quality=high")
        self.assertEqual(s["Quality"], "High")

    def test_game_dir_becomes_absolute(self):
        s = v.load_settings(self.root)
        v.apply_setting(s, "GameDir=~/x")
        self.assertEqual(s["GameDir"], str(Path.home() / "x"))


class TitleFile(Temp):
    """Which file of the game folder is the title's: found, never known by name."""

    def files(self, *names):
        for name in names:
            (self.root / name).write_bytes(b"MZ")

    def find(self, **s):
        return v.title_exe({**v.DEFAULTS, "GameDir": str(self.root), **s})

    def test_the_only_executable_there_is_the_title(self):
        self.files("your_executable.exe", "shaders.rpf", "notes.txt")
        self.assertEqual(self.find(), self.root / "your_executable.exe")

    def test_victory_itself_and_the_case_of_the_name_do_not_matter(self):
        self.files("victory.exe", "YOUR.EXE")
        self.assertEqual(self.find(), self.root / "YOUR.EXE")

    def test_of_several_none_is_guessed(self):
        self.files("a.exe", "b.exe")
        self.assertIsNone(self.find())

    def test_the_setting_decides(self):
        self.files("a.exe", "b.exe")
        self.assertEqual(self.find(GameExe="b.exe"), self.root / "b.exe")
        self.assertIsNone(self.find(GameExe="c.exe"))

    def test_no_folder_or_nothing_in_it(self):
        self.assertIsNone(self.find())
        self.assertIsNone(self.find(GameDir=""))
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.root)
        self.files("here.exe")
        self.assertIsNone(self.find(GameDir=""))  # not the folder it was called from
        (self.root / "here.exe").unlink()
        self.assertIsNone(self.find(GameDir=str(self.root / "missing")))

    def test_the_setting_is_a_name_and_not_a_path(self):
        for value in ("../a.exe", "x/a.exe", "x\\a.exe"):
            with self.subTest(value), self.assertRaises(v.Problem):
                v.apply_setting(dict(v.DEFAULTS), f"GameExe={value}")

    def test_a_folder_beside_the_launcher_is_taken_only_with_game_data_in_it(self):
        app = self.root / "app"
        app.mkdir()
        self.files("your_executable.exe")
        self.assertEqual(v.load_settings(app)["GameDir"], "")
        self.files("shaders.rpf")
        self.assertEqual(v.load_settings(app)["GameDir"], str(self.root))


class Layout(Temp):
    def test_puts_files_with_backslash_names_in_their_folders(self):
        (self.root / "fidelityfx\\up.dll").write_bytes(b"new")
        (self.root / "D3D12\\D3D12Core.dll").write_bytes(b"core")
        self.assertEqual(sorted(v.fix_layout(self.root)), ["D3D12/D3D12Core.dll", "fidelityfx/up.dll"])
        self.assertEqual((self.root / "fidelityfx/up.dll").read_bytes(), b"new")
        self.assertFalse((self.root / "fidelityfx\\up.dll").exists())
        self.assertEqual(v.fix_layout(self.root), [])

    def test_never_leaves_the_folder(self):
        root = self.root / "in"
        root.mkdir()
        (root / "..\\evil.dll").write_bytes(b"x")
        self.assertEqual(v.fix_layout(root), [])
        self.assertFalse((self.root / "evil.dll").exists())

    def test_never_overwrites_a_different_file(self):
        (self.root / "fidelityfx").mkdir()
        (self.root / "fidelityfx/up.dll").write_bytes(b"mine")
        (self.root / "fidelityfx\\up.dll").write_bytes(b"other")
        with self.assertRaises(v.Problem):
            v.fix_layout(self.root)
        self.assertEqual((self.root / "fidelityfx/up.dll").read_bytes(), b"mine")


class App(Temp):
    """The real script in a folder of its own, with a stand-in umu-run that writes down what it was given."""

    def setUp(self):
        super().setUp()
        self.app = self.root / "app dir"
        self.game = self.root / "game dir"
        self.bin = self.root / "bin"
        self.prefix = self.root / "prefix"
        for d in (self.app, self.game, self.bin, self.prefix / "drive_c/windows/system32"):
            d.mkdir(parents=True)
        shutil.copy(SCRIPT, self.app / "victory-linux")
        (self.app / "victory.exe").write_bytes(b"MZ")
        (self.app / "version.txt").write_text("v2026.11.30.4\n")
        (self.app / "fidelityfx").mkdir()
        (self.app / "fidelityfx/amd_fidelityfx_upscaler_dx12.dll").write_bytes(b"x")
        (self.game / "your_executable.exe").write_bytes(b"MZ")
        (self.game / "shaders.rpf").write_bytes(b"x")
        self.calls = self.root / "calls.jsonl"
        umu = self.bin / "umu-run"
        umu.write_text(
            f"#!{sys.executable}\nimport json,os,sys\n"
            f"open({str(self.calls)!r},'a').write(json.dumps([sys.argv[1:],dict(os.environ),os.getcwd()])+'\\n')\n"
            "sys.exit(int(os.environ.get('FAKE_EXIT','0')))\n")
        umu.chmod(umu.stat().st_mode | stat.S_IXUSR)
        self.compiler = self.prefix / "drive_c/windows/system32/d3dcompiler_47.dll"
        self.prepared()

    def prepared(self):
        (self.prefix / "victory-linux.ready").write_text("1\n")
        self.compiler.write_bytes(dll())

    def run_it(self, *args, cwd=None, **env):
        base = {k: x for k, x in os.environ.items() if not k.startswith(("VICTORY_", "PROTON", "WINE", "VKD3D"))}
        for k in ("MESA_SHADER_CACHE_MAX_SIZE", "PRESSURE_VESSEL_FILESYSTEMS_RW"):
            base.pop(k, None)
        base.update({"PATH": f"{self.bin}:{os.environ['PATH']}", "WINEPREFIX": str(self.prefix), "PROTONPATH": "/proton",
                     "HOME": str(self.root / "home"), **env})
        return subprocess.run([sys.executable, str(self.app / "victory-linux"), *args], env=base, cwd=cwd,
                              capture_output=True, text=True)

    def seen(self):
        return [json.loads(x) for x in self.calls.read_text().splitlines()] if self.calls.exists() else []

    def configure(self, *pairs):
        r = self.run_it("set", f"GameDir={self.game}", *pairs)
        self.assertEqual(r.returncode, 0, r.stderr)


class Launch(App):
    def test_play_starts_the_title_through_umu(self):
        self.configure("Precompile=Off")
        r = self.run_it("play")
        self.assertEqual(r.returncode, 0, r.stderr)
        (args, env, cwd), = self.seen()
        self.assertEqual(args, [f"Z:{self.app}/victory.exe".replace("/", "\\"), "run", "--console", "series-s",
                                f"Z:{self.game}/your_executable.exe".replace("/", "\\"), "--execute"])
        self.assertEqual(cwd, str(self.app))
        self.assertEqual(env["WINEPREFIX"], str(self.prefix))
        self.assertEqual(env["PROTONPATH"], "/proton")
        self.assertEqual(env["VICTORY_FIDELITYFX_DIR"], f"Z:{self.app}\\fidelityfx".replace("/", "\\"))
        self.assertEqual(env["VICTORY_TEXTURE_NO_WAIT"], "1")
        self.assertIn("d3dcompiler_47", env["WINEDLLOVERRIDES"])
        self.assertTrue(env["VICTORY_FRAME_TIMES_FILE"].endswith(".csv"))
        self.assertEqual(len(list((self.app / "logs").glob("settings-*.txt"))), 1)

    def test_stale_switches_of_the_shell_do_not_reach_the_game(self):
        self.configure("Precompile=Off")
        self.run_it("play", VICTORY_RELAY="9", VICTORY_NOT_OURS="1", PROTON_LOG="1")
        env = self.seen()[0][1]
        self.assertEqual(env["VICTORY_RELAY"], "2")
        self.assertNotIn("VICTORY_NOT_OURS", env)

    def test_proton_log_is_off_unless_asked_for(self):
        self.configure("Precompile=Off")
        self.run_it("play", PROTON_LOG="1")
        self.run_it("play", "--proton-log")
        first, second = (c[1] for c in self.seen())
        self.assertNotIn("PROTON_LOG", first)
        self.assertEqual(second["PROTON_LOG"], "1")

    def test_own_vkd3d_config_is_kept(self):
        self.configure("Precompile=Off")
        self.run_it("play", VKD3D_CONFIG="no_descriptor_heap")
        self.assertEqual(self.seen()[0][1]["VKD3D_CONFIG"], "no_descriptor_heap")

    def test_logs_are_written_unless_turned_off(self):
        self.configure()
        self.run_it("play")
        for _, env, _ in self.seen():
            self.assertEqual(env["VICTORY_LOG"], "info")
        self.assertIn("VICTORY_LOG_FILE", self.seen()[-1][1])
        self.assertEqual(len(list((self.app / "logs").glob("settings-*.txt"))), 1)

    def test_with_logs_off_nothing_is_written_and_only_errors_are_said(self):
        self.configure("Logs=off")
        r = self.run_it("play")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([c[0][1] for c in self.seen()], ["shaders", "warm", "run"])
        for _, env, _ in self.seen():
            self.assertEqual(env["VICTORY_LOG"], "error")
            self.assertNotIn("VICTORY_LOG_FILE", env)
            self.assertNotIn("VICTORY_FRAME_TIMES_FILE", env)
        self.assertFalse((self.app / "logs").exists())
        self.assertIn("logs are off", r.stdout)

    def test_with_logs_off_the_advanced_switches_still_win(self):
        self.configure("Logs=Off", "Precompile=Off", "Extra=VICTORY_LOG=warn;VICTORY_LOG_FILE=Z:\\mine.log")
        self.run_it("play")
        env = self.seen()[0][1]
        self.assertEqual((env["VICTORY_LOG"], env["VICTORY_LOG_FILE"]), ("warn", "Z:\\mine.log"))

    def test_fps_does_not_pass_an_older_run_for_the_last_one(self):
        self.configure("Logs=Off")
        (self.app / "logs").mkdir()
        old = self.app / "logs/frames-20260101-000000.csv"
        old.write_text("elapsed_s,dt_ms,draws\n" + "1,50,900\n" * 10)
        r = self.run_it("fps")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("Logs=On", r.stderr)
        self.assertIn("median 20.0 fps", self.run_it("fps", str(old)).stdout)  # asked for by name

    def test_the_container_sees_the_folders_wherever_they_are(self):
        """umu tells it of neither: it is given the program as a Windows path, and knows nothing of the game folder."""
        self.configure()
        self.run_it("play")
        self.run_it("warm")
        calls = self.seen()
        self.assertEqual([c[0][1] for c in calls], ["shaders", "warm", "run", "shaders", "warm"])
        for _, env, _ in calls:
            self.assertEqual(env.get("PRESSURE_VESSEL_FILESYSTEMS_RW"), f"{self.app}:{self.game}")

    def test_folders_already_shared_with_the_container_stay_shared(self):
        self.configure("Precompile=Off")
        self.run_it("play", PRESSURE_VESSEL_FILESYSTEMS_RW="/stuff:/more")
        self.assertEqual(self.seen()[0][1]["PRESSURE_VESSEL_FILESYSTEMS_RW"], f"/stuff:/more:{self.app}:{self.game}")

    def test_mesa_may_keep_every_pipeline_unless_told_otherwise(self):
        self.configure("Precompile=Off")
        self.run_it("play")
        self.run_it("play", MESA_SHADER_CACHE_MAX_SIZE="2G")
        self.assertEqual([c[1]["MESA_SHADER_CACHE_MAX_SIZE"] for c in self.seen()], ["10G", "2G"])

    def test_doctor_warns_of_a_proton_that_is_not_ge(self):
        for path, mark in (("/x/GE-Proton11-15-x86_64", "ok"), ("GE-Proton", "ok"), ("/x/proton-cachyos-slr", "warn")):
            with self.subTest(path):
                self.assertRegex(self.run_it("doctor", PROTONPATH=path).stdout, rf"\[{mark}\] proton: {path}")

    def test_precompile_runs_before_the_title_and_never_stops_it(self):
        self.configure()
        self.run_it("play", FAKE_EXIT="3")
        self.assertEqual([c[0][1] for c in self.seen()], ["shaders", "warm", "run"])

    def test_play_gives_the_exit_code_of_the_title(self):
        self.configure("Precompile=Off")
        self.assertEqual(self.run_it("play", FAKE_EXIT="3").returncode, 3)

    def test_a_relative_prefix_is_the_same_one_for_the_launcher_and_proton(self):
        self.configure("Precompile=Off")
        r = self.run_it("play", cwd=self.root, WINEPREFIX="prefix")
        self.assertEqual(r.returncode, 0, r.stderr)  # the marker and the compiler are looked for beside the caller
        self.assertEqual(self.seen()[0][1]["WINEPREFIX"], str(self.prefix))
        (self.prefix / "victory-linux.ready").unlink()
        self.assertEqual(self.run_it("setup", cwd=self.root, WINEPREFIX="prefix").returncode, 0)
        self.assertEqual(self.seen()[1][1]["WINEPREFIX"], str(self.prefix))

    def test_play_asks_which_of_several_executables_it_is(self):
        self.configure("Precompile=Off")
        (self.game / "other.exe").write_bytes(b"MZ")
        r = self.run_it("play")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("GameExe", r.stderr)
        self.assertEqual(self.seen(), [])
        self.configure("GameExe=other.exe")
        self.assertEqual(self.run_it("play").returncode, 0)
        self.assertTrue(self.seen()[0][0][4].endswith("\\other.exe"))

    def test_play_without_a_game_folder_says_so(self):
        r = self.run_it("play")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("GameDir", r.stderr)
        self.assertEqual(self.seen(), [])

    def test_play_before_setup_says_so(self):
        self.configure("Precompile=Off")
        (self.prefix / "victory-linux.ready").unlink()
        r = self.run_it("play")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("setup", r.stderr)
        self.assertEqual(self.seen(), [])

    def test_setup_installs_the_windows_parts_once(self):
        (self.prefix / "victory-linux.ready").unlink()
        self.assertEqual(self.run_it("setup").returncode, 0)
        self.assertEqual(self.seen()[0][0], ["winetricks", "vcrun2022"])
        self.run_it("setup")
        self.assertEqual(len(self.seen()), 1)

    def test_setup_takes_the_compiler_it_is_given(self):
        self.compiler.write_bytes(dll(body=b"cs_5_0"))
        given = self.root / "given.dll"
        given.write_bytes(dll(body=b"cs_5_1 given"))
        r = self.run_it("setup", "--d3dcompiler", str(given))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.compiler.read_bytes(), given.read_bytes())

    def test_setup_finds_the_compiler_in_a_steam_game(self):
        self.compiler.unlink()
        common = self.root / "home/.local/share/Steam/steamapps/common"
        for game, data in (("A old", dll(body=b"cs_5_0")), ("B 32-bit", dll(machine=0x14C)), ("C good/bin/x64", dll(body=b"cs_5_1 C"))):
            (common / game).mkdir(parents=True)
            (common / game / "d3dcompiler_47.dll").write_bytes(data)
        r = self.run_it("setup")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.compiler.read_bytes(), dll(body=b"cs_5_1 C"))

    def test_setup_never_writes_through_a_link_into_proton(self):
        protons = self.root / "protons.dll"
        protons.write_bytes(dll(body=b"Wine builtin DLL"))
        self.compiler.unlink()
        self.compiler.symlink_to(protons)
        given = self.root / "given.dll"
        given.write_bytes(dll())
        self.assertEqual(self.run_it("setup", "--d3dcompiler", str(given)).returncode, 0)
        self.assertEqual(protons.read_bytes(), dll(body=b"Wine builtin DLL"))
        self.assertEqual(self.compiler.read_bytes(), dll())

    def test_compilers_that_cannot_build_the_games_shaders_are_refused(self):
        self.configure("Precompile=Off")
        for name, data in {"Windows 8.1's, no cs_5_1": dll(body=b"cs_5_0"), "32-bit": dll(machine=0x14C),
                           "Wine's own": dll(body=b"Wine builtin DLL cs_5_1"), "not a DLL": b"x", "missing": None}.items():
            with self.subTest(name):
                if data is None:
                    self.compiler.unlink()
                else:
                    self.compiler.write_bytes(data)
                r = self.run_it("play")
                self.assertNotEqual(r.returncode, 0)
                self.assertIn("--d3dcompiler", r.stderr)
                self.assertNotEqual(self.run_it("doctor").returncode, 0)
                given = self.root / "given.dll"
                if data is not None:
                    given.write_bytes(data)
                    self.assertNotEqual(self.run_it("setup", "--d3dcompiler", str(given)).returncode, 0)
        self.assertEqual(self.seen(), [])

    def test_play_refuses_to_start_beside_a_running_game(self):
        self.configure("Precompile=Off")
        # The way Wine shows it: the Windows path as the first argument, the name of the process something else.
        other = subprocess.Popen([f"Z:{self.app}/victory.exe".replace("/", "\\"), "30"], executable=shutil.which("sleep"))
        try:
            r = self.run_it("play")
        finally:
            other.kill()
            other.wait()
        self.assertIn("already running", r.stderr)
        self.assertEqual(self.seen(), [])

    def test_a_failed_setup_is_not_taken_as_done(self):
        (self.prefix / "victory-linux.ready").unlink()
        self.assertNotEqual(self.run_it("setup", FAKE_EXIT="1").returncode, 0)
        self.assertFalse((self.prefix / "victory-linux.ready").exists())

    def test_dry_run_starts_nothing(self):
        self.configure()
        r = self.run_it("play", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("VICTORY_RELAY=2", r.stdout)
        self.assertEqual(self.seen(), [])

    def test_warm_translates_then_compiles(self):
        self.configure()
        self.assertEqual(self.run_it("warm").returncode, 0)
        calls = [c[0][1:] for c in self.seen()]
        self.assertEqual(calls[0], ["shaders", f"Z:{self.game}/shaders.rpf".replace("/", "\\"),
                                    f"Z:{self.game}/your_executable.exe".replace("/", "\\")])
        self.assertEqual(calls[1][:2], ["warm", "--jobs"])

    def test_warm_fails_when_a_step_fails(self):
        self.configure()
        self.assertNotEqual(self.run_it("warm", FAKE_EXIT="4").returncode, 0)

    def test_fix_shaders_moves_the_cache_aside(self):
        (self.app / "cache").mkdir()
        (self.app / "cache/a").write_text("x")
        self.assertEqual(self.run_it("fix-shaders").returncode, 0)
        self.assertFalse((self.app / "cache").exists())
        moved, = self.app.glob("cache-old-*")
        self.assertEqual((moved / "a").read_text(), "x")

    def test_fix_shaders_keeps_only_the_newest_old_cache(self):
        (self.app / "cache-old-20200101-000000").mkdir()
        (self.app / "cache").mkdir()
        self.run_it("fix-shaders")
        self.assertEqual(len(list(self.app.glob("cache-old-*"))), 1)
        self.assertFalse((self.app / "cache-old-20200101-000000").exists())

    def test_doctor_names_what_is_missing(self):
        (self.app / "victory.exe").unlink()
        r = self.run_it("doctor")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("victory.exe", r.stdout)

    def test_doctor_warns_when_the_release_is_not_the_one_ported(self):
        (self.app / "version.txt").write_text("v2099.01.01\n")
        self.assertRegex(self.run_it("doctor").stdout, r"\[warn\] release v2099\.01\.01")


class Window(App):
    """What the window does, without its widgets: the settings it holds and the commands it runs."""

    def setUp(self):
        super().setUp()
        self.configure("Precompile=Off")
        env = mock.patch.dict(os.environ, {"PATH": f"{self.bin}:{os.environ['PATH']}", "WINEPREFIX": str(self.prefix),
                                           "PROTONPATH": "/proton", "HOME": str(self.root / "home")})
        env.start()
        self.addCleanup(env.stop)
        self.v = load(self.app / "victory-linux", "victory_linux_window")

    def session(self):
        s = self.v.Session()
        self.addCleanup(lambda: s.child and (s.child.poll() is not None or s.child.kill(), s.child.wait()))
        return s

    def wait(self, done, seconds=10):
        until = time.monotonic() + seconds
        while not done():
            self.assertLess(time.monotonic(), until, "took too long")
            time.sleep(0.02)

    def slow_umu(self):
        """An umu-run that does not end by itself."""
        umu = self.bin / "umu-run"
        umu.write_text(umu.read_text().replace("sys.exit(", "import time; print('working', flush=True); time.sleep(60); sys.exit("))

    def ini(self):
        return dict(x.split("=", 1) for x in (self.app / "victory.ini").read_text().splitlines())

    def test_every_setting_but_the_executable_is_in_the_window(self):
        self.assertEqual({k for _, k in self.v.ROWS} | {"GameDir", "GameExe", "Extra"}, set(self.v.DEFAULTS))
        self.assertLessEqual({k for _, k in self.v.ROWS}, set(self.v.CHOICES))
        self.assertLessEqual(set(self.v.HELP), {k for _, k in self.v.ROWS})

    def test_picks_what_the_ini_says(self):
        items = self.v.CHOICES["Console"]
        self.assertEqual(items[self.v.picked("Console", "Series S")], "Series S")

    def test_picks_the_same_choice_by_another_note(self):
        items = self.v.CHOICES["Console"]
        self.assertEqual(items[self.v.picked("Console", "Series X")], "Series X (heavier)")
        self.assertEqual(self.v.CHOICES["FrameGen"][self.v.picked("FrameGen", "Auto (recommended)")], "Auto (newest for this card)")

    def test_picks_the_default_for_a_value_it_does_not_know(self):
        self.assertEqual(self.v.picked("Quality", "Ultra"), 0)
        self.assertEqual(self.v.CHOICES["FrameRate"][self.v.picked("FrameRate", "144")], "Locked 30")

    def test_the_summary_follows_the_settings(self):
        s = self.session()
        s.set("Quality", "Low")
        s.set("Console", "Series X (heavier)")
        self.assertRegex(s.tier().summary, r"^Low quality, 4K Series X")

    def test_play_saves_then_starts_the_title(self):
        s = self.session()
        s.set("Quality", "Low")
        s.start("play")
        self.wait(lambda: not s.busy())
        self.assertEqual(s.code(), 0)
        self.assertEqual(self.ini()["Quality"], "Low")
        (args, env, _), = self.seen()
        self.assertEqual(args[1], "run")
        self.assertEqual(env["VICTORY_TEXTURE_MAX"], "512")

    def test_saving_leaves_what_was_changed_elsewhere_meanwhile(self):
        s = self.session()
        self.configure("Overlay=On")
        s.set("Quality", "Low")
        s.save()
        self.assertEqual((self.ini()["Overlay"], self.ini()["Quality"]), ("On", "Low"))

    def test_nothing_changed_writes_nothing(self):
        s = self.session()
        (self.app / "victory.ini").unlink()
        s.save()
        self.assertFalse((self.app / "victory.ini").exists())

    def test_play_says_what_is_missing_and_starts_nothing(self):
        s = self.session()
        s.set("GameDir", str(self.root / "nowhere"))
        with self.assertRaisesRegex(self.v.Problem, "GameDir"):
            s.start("play")
        self.assertFalse(s.busy())
        self.assertEqual(self.seen(), [])

    def test_one_command_at_a_time(self):
        self.slow_umu()
        s = self.session()
        s.start("warm")
        with self.assertRaisesRegex(self.v.Problem, "running"):
            s.start("doctor")
        s.stop()
        self.wait(lambda: not s.busy())

    def says(self, data, more=False):
        (self.app / "logs").mkdir(exist_ok=True)
        with open(self.app / "logs/launcher.log", "ab" if more else "wb") as f:
            f.write(data.encode())

    def test_what_a_command_says_is_shown(self):
        s = self.session()
        s.start("doctor")
        self.wait(lambda: not s.busy())
        self.assertIn("[ok] umu-run", s.news())
        self.assertEqual(s.news(), "")  # once

    def test_the_games_own_log_is_not_shown(self):
        s = self.session()
        self.says("Step 1/2\n2026-11-30T18:50:34.794784Z  INFO victory_gpu: noise\n2026-11-30T18:50:34.794784Z  WARN victory_gpu: noise\n"
                  "2026-11-30T18:50:34.794784Z ERROR victory: broke\nlast")
        self.assertEqual(s.news(), "Step 1/2\n2026-11-30T18:50:34.794784Z ERROR victory: broke\nlast")

    def test_colors_are_not_shown_and_do_not_hide_the_games_log(self):
        s = self.session()
        self.says("\x1b[2m2026-11-30T22:12:16.911184Z\x1b[0m \x1b[32m INFO\x1b[0m \x1b[2mvictory_gpu\x1b[0m\x1b[2m:\x1b[0m noise\n"
                  "\x1b[1;31mError\x1b[0m: broke\r\n\x1b]0;title\x07a\tb\0\n10%\r20%\n")
        self.assertEqual(s.news(), "Error: broke\na\tb\n10%\n20%\n")

    def test_what_it_said_first_stays_however_much_the_game_logs(self):
        s = self.session()
        shown = ""
        self.says("first\n")
        for _ in range(40):
            shown += s.news()
            self.says("2026-11-30T18:50:34.794784Z  INFO victory_gpu: noise\n" * 1000, more=True)
        self.assertEqual(shown + s.news(), "first\n")

    def test_half_a_line_waits_for_the_other_half_while_something_runs(self):
        self.slow_umu()
        s = self.session()
        s.start("warm")
        self.says("whole\n2026-11-30T18:5")
        self.assertEqual(s.news(), "whole\n")
        self.says("0:34.794784Z  INFO victory_gpu: noise\nmore\nrest", more=True)
        self.assertEqual(s.news(), "more\n")
        s.stop()
        self.wait(lambda: not s.busy())
        self.assertEqual(s.news(), "rest")

    def test_the_next_command_is_read_from_its_start(self):
        s = self.session()
        self.says("old\n" * 1000)
        s.news()
        s.start("doctor")
        self.wait(lambda: not s.busy())
        self.assertIn("[ok] umu-run", s.news())

    def test_a_long_output_shows_its_end(self):
        s = self.session()
        self.says("x" * 79 + "\n" + ("line of text\n" * 100000) + "the end\n")
        shown = s.news()
        self.assertLess(len(shown), 300000)
        self.assertTrue(shown.endswith("the end\n"))
        self.assertTrue(shown.startswith("line of text\n"))

    def test_stop_ends_the_preparation_and_the_game_does_not_start_after_it(self):
        self.configure("Precompile=On")
        self.slow_umu()
        s = self.session()
        s.start("play")
        self.wait(lambda: self.seen())
        s.stop()
        self.wait(lambda: not s.busy())
        time.sleep(0.3)
        self.assertEqual([c[0][1] for c in self.seen()], ["shaders"])

    def test_stop_ends_this_game_and_no_other_process(self):
        def stand_in(app):
            return subprocess.Popen([f"Z:{app}/victory.exe".replace("/", "\\"), "30"], executable=shutil.which("sleep"))
        ours, other = stand_in(self.app), stand_in(self.root / "another app")
        try:
            s = self.session()
            self.assertTrue(s.busy())
            s.stop()
            self.assertEqual(ours.wait(5), -9)
            self.assertIsNone(other.poll())
        finally:
            for p in (ours, other):
                p.kill()
                p.wait()

    def test_stop_goes_on_until_a_game_that_was_just_starting_is_gone(self):
        s = self.session()
        s.stop()
        late = subprocess.Popen([f"Z:{self.app}/victory.exe".replace("/", "\\"), "30"], executable=shutil.which("sleep"))
        try:
            self.wait(lambda: s.busy() and late.poll() is not None, 5)
        finally:
            late.kill()
            late.wait()

    def test_the_game_outlives_the_window(self):
        self.slow_umu()
        code = (f"import importlib.machinery as m, importlib.util as u\n"
                f"l = m.SourceFileLoader('w', {str(self.app / 'victory-linux')!r})\n"
                f"w = u.module_from_spec(u.spec_from_loader('w', l)); l.exec_module(w)\n"
                f"s = w.Session(); s.start('play'); print(s.child.pid)")
        pid = int(subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, check=True).stdout)
        try:
            self.wait(lambda: self.seen())
            os.kill(pid, 0)
            self.assertNotEqual(os.getpgid(pid), os.getpgid(0))
        finally:
            os.killpg(pid, 9)

    def test_without_gtk_the_window_says_what_to_install(self):
        empty = self.root / "no gtk"
        (empty / "gi").mkdir(parents=True)
        (empty / "gi/__init__.py").write_text("raise ImportError('not here')\n")
        r = self.run_it("config", PYTHONPATH=str(empty))
        self.assertEqual(r.returncode, 2)
        self.assertIn("python-gobject", r.stderr)
        self.assertNotIn("Traceback", r.stderr)


def gtk():
    try:
        import gi
        gi.require_version("Gtk", "4.0")
        return shutil.which("gtk4-broadwayd")
    except (ImportError, ValueError):
        return None


@unittest.skipUnless(gtk(), "needs GTK 4 for Python and gtk4-broadwayd")
class Widgets(App):
    """The window itself, on a display nobody sees."""

    def drive(self, script, *shots):
        """Runs `script` in a process that has the window open. It gets `w` (the window), `v` and `run(seconds)`."""
        port = 8100 + os.getpid() % 800
        server = subprocess.Popen(["gtk4-broadwayd", "--address=127.0.0.1", f"--port={port}", f":{port}"],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                  env={**os.environ, "XDG_RUNTIME_DIR": self.runtime()})
        try:
            until = time.monotonic() + 5
            while not (Path(self.runtime()) / f"broadway{port + 1}.socket").exists():
                self.assertLess(time.monotonic(), until, "broadwayd did not come up")
                time.sleep(0.05)
            code = DRIVER + script
            env = {k: x for k, x in os.environ.items() if k not in ("WAYLAND_DISPLAY", "DISPLAY")}
            env.update({"GDK_BACKEND": "broadway", "BROADWAY_DISPLAY": f":{port}", "XDG_RUNTIME_DIR": self.runtime(),
                        "PATH": f"{self.bin}:{os.environ['PATH']}", "WINEPREFIX": str(self.prefix), "PROTONPATH": "/proton",
                        "HOME": str(self.root / "home"), "APP": str(self.app / "victory-linux")})
            r = subprocess.run([sys.executable, "-B", "-c", code, *map(str, shots)], env=env, capture_output=True, text=True,
                               timeout=60)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertNotIn("Traceback", r.stderr)
            self.assertNotRegex(r.stderr, "CRITICAL|Gtk-WARNING|[A-Za-z]Warning")
            return r
        finally:
            server.kill()
            server.wait()

    def runtime(self):
        path = self.root / "runtime"
        path.mkdir(mode=0o700, exist_ok=True)
        return str(path)

    def test_without_a_display_it_says_so(self):
        r = self.run_it(GDK_BACKEND="broadway", BROADWAY_DISPLAY=":99", XDG_RUNTIME_DIR=self.runtime())
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("no display", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_shows_the_settings_and_changes_them(self):
        self.configure("Precompile=Off", "Quality=Low", "Extra=VICTORY_SKIP_INTRO=1")
        self.drive("""
assert w.boxes["Quality"].get_selected() == v.CHOICES["Quality"].index("Low")
assert w.folder.get_text() and w.extra.get_text() == "VICTORY_SKIP_INTRO=1"
assert "Low quality" in w.summary.get_text()
assert not w.boxes["UpscaleQuality"].get_sensitive()
assert not w.boxes["Ultrawide"].get_sensitive()
assert w.boxes["Logs"].get_selected() == v.CHOICES["Logs"].index("On")
w.boxes["Logs"].set_selected(v.CHOICES["Logs"].index("Off"))
w.boxes["Quality"].set_selected(v.CHOICES["Quality"].index("High"))
w.boxes["Console"].set_selected(2)
run(.1)
assert "High quality, 4K Series X" in w.summary.get_text(), w.summary.get_text()
assert w.boxes["UpscaleQuality"].get_sensitive()
w.extra.set_text("VICTORY_RELAY=0")
w.close(); run(.1)
""")
        ini = (self.app / "victory.ini").read_text()
        self.assertIn("Quality=High\n", ini)
        self.assertIn("Console=Series X (heavier)\n", ini)
        self.assertIn("Extra=VICTORY_RELAY=0\n", ini)
        self.assertIn("Logs=Off\n", ini)

    def test_play_starts_the_title_and_comes_back(self):
        self.configure("Precompile=Off")
        self.drive("""
assert w.play.get_label() == "PLAY"
w.play.emit("clicked")
assert w.pages.get_visible_child_name() == "output"
for _ in range(100):
    run(.1)
    if not w.session.busy(): break
run(1)
assert w.play.get_label() == "PLAY", w.play.get_label()
assert w.pages.get_visible_child_name() == "settings"
""")
        self.assertEqual([c[0][1] for c in self.seen()], ["run"])

    def test_output_follows_what_is_said_without_jumping(self):
        """Drawn anew from the top twice a second, it was unreadable."""
        self.configure("Precompile=Off")
        self.drive("""
log = v.ROOT / "logs/launcher.log"
log.parent.mkdir(exist_ok=True)
log.write_text("".join(f"line {i}\\n" for i in range(300)))
w.show_page("output"); run(1.5)
at = w.told_at
def end(): return at.get_upper() - at.get_page_size()
assert end() > 500 and end() - at.get_value() <= 8, (at.get_value(), end())
seen = []  # as it is drawn
w.text.get_frame_clock().connect("after-paint", lambda _: seen.append(at.get_value()))
top = at.get_value()
for n in range(4):
    with open(log, "a") as f: f.write(f"more {n}\\nand more\\n")
    run(.7)
assert end() - at.get_value() <= 8 and end() > top, (at.get_value(), end(), top)
assert seen == sorted(seen) and min(seen) >= top, (top, seen)
assert len(set(seen)) <= 5, seen  # no scrolling animation
# Scrolled up to read: left there.
at.set_value(40); run(.1)
with open(log, "a") as f: f.write("later\\n" * 20)
run(.8)
assert at.get_value() == 40, at.get_value()
b = w.text.get_buffer()
text = b.get_text(b.get_start_iter(), b.get_end_iter(), False)
assert text.startswith("line 0\\n") and text.endswith("later\\n") and text.count("more 2") == 1
""")

    def test_output_keeps_the_last_lines_of_very_many(self):
        self.drive("""
log = v.ROOT / "logs/launcher.log"
log.parent.mkdir(exist_ok=True)
log.write_text("old\\n")
w.show_page("output"); run(.8)
for n in range(3):
    with open(log, "a") as f: f.write("".join(f"line {n} {i}\\n" for i in range(1500)))
    run(.8)
b = w.text.get_buffer()
assert b.get_line_count() <= 2001, b.get_line_count()
assert b.get_text(b.get_start_iter(), b.get_end_iter(), False).endswith("line 2 1499\\n")
assert w.told_at.get_upper() - w.told_at.get_page_size() - w.told_at.get_value() <= 8, (w.told_at.get_value(), w.told_at.get_upper())
""")

    def test_output_is_of_the_last_command(self):
        self.drive("""
def text():
    b = w.text.get_buffer()
    return b.get_text(b.get_start_iter(), b.get_end_iter(), False)
def wait():
    for _ in range(100):
        run(.1)
        if not w.session.busy(): break
    run(.8)
w.start("doctor"); wait()
assert text().count("[ok] umu-run") == 1, text()
first = text()
w.start("fps"); wait()
assert "[ok] umu-run" not in text(), text()
assert text().count("(ended with code") == 1, text()
""")

    def test_play_becomes_stop_while_something_runs(self):
        self.configure("Precompile=Off")
        umu = self.bin / "umu-run"
        umu.write_text(umu.read_text().replace("sys.exit(", "import time; time.sleep(60); sys.exit("))
        self.drive("""
w.play.emit("clicked"); run(.8)
assert w.play.get_label() == "STOP", w.play.get_label()
assert not any(b.get_sensitive() for b in w.tools)
w.session.stop()
for _ in range(100):
    run(.1)
    if w.play.get_label() == "PLAY": break
assert w.play.get_label() == "PLAY"
assert all(b.get_sensitive() for b in w.tools)
""")

    def test_what_was_changed_elsewhere_is_shown_and_not_put_back(self):
        self.configure("Precompile=Off", "Overlay=Off")
        self.drive("""
other = v.load_settings(v.ROOT); other["Overlay"] = "On"; v.save_settings(v.ROOT, other)
w.boxes["Quality"].set_selected(v.CHOICES["Quality"].index("High"))
w.start("doctor")
for _ in range(100):
    run(.1)
    if not w.was_busy: break
assert w.boxes["Overlay"].get_selected() == v.CHOICES["Overlay"].index("On")
assert w.boxes["Quality"].get_selected() == v.CHOICES["Quality"].index("High")
w.close(); run(.1)
""")
        ini = (self.app / "victory.ini").read_text()
        self.assertIn("Overlay=On\n", ini)
        self.assertIn("Quality=High\n", ini)

    def test_play_says_what_is_missing(self):
        self.drive("""
said = []
w.say = lambda text, detail="": said.append(text + detail)
w.play.emit("clicked"); run(.2)
assert said and "GameDir" in said[0], said
assert w.play.get_label() == "PLAY"
""")
        self.assertEqual(self.seen(), [])


DRIVER = """
import importlib.machinery, importlib.util, os, sys, time
loader = importlib.machinery.SourceFileLoader("victory_linux_gui", os.environ["APP"])
v = importlib.util.module_from_spec(importlib.util.spec_from_loader("victory_linux_gui", loader))
loader.exec_module(v)
w = v.window()
from gi.repository import GLib
def run(seconds):
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        while GLib.MainContext.default().iteration(False): pass
        time.sleep(.01)
w.present()
run(.3)
"""


class Frames(Temp):
    def test_counts_only_frames_of_the_world(self):
        f = self.root / "frames.csv"
        rows = ["elapsed_s,dt_ms,draws"] + ["1.0,16.0,5"] * 50 + ["2.0,50.0,4000"] * 90 + ["3.0,100.0,4000"] * 10
        f.write_text("\n".join(rows) + "\n3.1,1")  # the last line is cut when the run is killed
        r = v.frame_stats(f)
        self.assertEqual((r.frames, round(r.median_fps, 1), round(r.p10_fps, 1)), (100, 20.0, 10.0))

    def test_no_world_frames(self):
        f = self.root / "frames.csv"
        f.write_text("elapsed_s,dt_ms,draws\n1.0,16.0,5\n")
        self.assertIsNone(v.frame_stats(f))


if __name__ == "__main__":
    unittest.main()
