"""The work directory checks of scripts/graphics-v5-repro-check.sh and the RUSTFLAGS record of its manifest.

    python -I tests/test_repro_workdir.py

Runs the shell functions (scripts/graphics-v5-workdir.sh, graphics-v5-common.sh) and the script's --validate-only
mode in temporary directories with a temporary HOME. Needs bash; no toolchain, no game files, nothing is built.
"""
import os
import shutil
import stat
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "graphics-v5-repro-check.sh")
BASH = shutil.which("bash")


@unittest.skipUnless(os.name == "posix" and BASH, "POSIX and bash are needed")
class WorkDir(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.base = os.path.join(self.tmp, "a", "b")
        os.makedirs(self.base)
        self.home = os.path.join(self.tmp, "home")
        os.mkdir(self.home)
        self.env = dict(os.environ, HOME=self.home, ROOT=ROOT,
                        GRAPHICS_V5_HOME=os.path.join(self.home, "state"),
                        CARGO_HOME=os.path.join(self.home, ".cargo"), RUSTUP_HOME=os.path.join(self.home, ".rustup"))

    def tearDown(self):
        for dirpath, dirs, _ in os.walk(self.tmp):
            for d in dirs:
                p = os.path.join(dirpath, d)
                if not os.path.islink(p):
                    os.chmod(p, 0o700)
        shutil.rmtree(self.tmp)

    def sh(self, body, *args):
        """Run `body` with the two files sourced; returns (exit code, stdout+stderr)."""
        code = ('ROOT="$ROOT"; source "$ROOT/scripts/graphics-v5-common.sh"; '
                'source "$ROOT/scripts/graphics-v5-workdir.sh"; ' + body)
        p = subprocess.run([BASH, "-c", code, "bash", *args], env=self.env, capture_output=True, text=True)
        return p.returncode, p.stdout + p.stderr

    def script(self, *args):
        p = subprocess.run([BASH, SCRIPT, *args], env=self.env, capture_output=True, text=True)
        return p.returncode, p.stdout + p.stderr

    def refused(self, work, message):
        code, out = self.sh('prepare_work_dir "$1"', work)
        self.assertNotEqual(code, 0, out)
        self.assertIn(message, out)

    # Paths

    def test_new_dir_is_created_private_with_marker(self):
        work = os.path.join(self.base, "work")
        code, out = self.sh('prepare_work_dir "$1"', work)
        self.assertEqual(code, 0, out)
        self.assertEqual(stat.S_IMODE(os.stat(work).st_mode), 0o700)
        with open(os.path.join(work, ".graphics-v5-repro")) as f:
            self.assertEqual(f.read().strip(), "graphics-v5-repro-check work dir 1")
        code, out = self.sh('prepare_work_dir "$1"', work)  # a second run adopts it
        self.assertEqual(code, 0, out)

    def test_relative_path(self):
        self.refused("a/b/work", "absolute path")

    def test_non_canonical_spellings(self):
        for work in (self.base + "/work/", self.base + "/../b/work", self.base + "//work", self.base + "/./work"):
            self.refused(work, "canonical form")

    def test_symlink_as_work_dir(self):
        target = os.path.join(self.base, "target")
        os.mkdir(target)
        link = os.path.join(self.base, "link")
        os.symlink(target, link)
        self.refused(link, "symbolic link")

    def test_symlink_in_the_parents(self):
        real = os.path.join(self.base, "real")
        os.mkdir(real)
        os.symlink(real, os.path.join(self.base, "alias"))
        self.refused(os.path.join(self.base, "alias", "work"), "canonical path")
        self.assertFalse(os.path.exists(os.path.join(real, "work")))

    def test_too_close_to_the_root(self):
        self.refused("/" + os.path.basename(self.tmp) + "x", "too close to the root")

    def test_system_directory(self):
        parent = "/usr/local/bin"
        if not os.path.isdir(parent) or os.path.realpath(parent) != parent:
            self.skipTest("no canonical /usr/local/bin here")
        self.refused(parent + "/repro-work", "system directory")

    def test_home_itself_and_overlaps(self):
        self.refused(self.home, "itself")
        self.refused(os.path.join(ROOT, "tests", "repro-work"), "inside")
        os.makedirs(self.env["GRAPHICS_V5_HOME"])
        self.refused(os.path.join(self.env["GRAPHICS_V5_HOME"], "work"), "inside")
        os.makedirs(self.env["CARGO_HOME"])
        self.refused(os.path.join(self.env["CARGO_HOME"], "work"), "inside")

    def test_work_dir_containing_the_state(self):
        outer = os.path.join(self.base, "outer")
        self.env["GRAPHICS_V5_HOME"] = os.path.join(outer, "state")
        os.makedirs(self.env["GRAPHICS_V5_HOME"])
        self.refused(outer, "contains")

    def test_inside_a_victory_tree(self):
        tree = os.path.join(self.base, "tree")
        os.makedirs(os.path.join(tree, "sub"))
        open(os.path.join(tree, ".victory-root"), "w").close()
        self.refused(os.path.join(tree, "sub", "work"), "VIctory source tree")

    # Ownership and marker

    def test_non_empty_without_marker_is_left_alone(self):
        work = os.path.join(self.base, "work")
        os.mkdir(work, 0o700)
        keep = os.path.join(work, "keep.txt")
        with open(keep, "w") as f:
            f.write("mine")
        self.refused(work, "not empty and was not made by this script")
        with open(keep) as f:
            self.assertEqual(f.read(), "mine")

    def test_foreign_marker(self):
        work = os.path.join(self.base, "work")
        os.mkdir(work, 0o700)
        with open(os.path.join(work, ".graphics-v5-repro"), "w") as f:
            f.write("something else\n")
        self.refused(work, "not this script's")

    def test_marker_as_symlink(self):
        work = os.path.join(self.base, "work")
        os.mkdir(work, 0o700)
        other = os.path.join(self.base, "other-marker")
        with open(other, "w") as f:
            f.write("graphics-v5-repro-check work dir 1\n")
        os.symlink(other, os.path.join(work, ".graphics-v5-repro"))
        self.refused(work, "symbolic link")

    def test_writable_by_others(self):
        work = os.path.join(self.base, "work")
        os.mkdir(work)
        os.chmod(work, 0o770)
        self.refused(work, "writable by group or others")
        os.chmod(work, 0o707)
        self.refused(work, "writable by group or others")

    def test_not_owned_by_you(self):
        if os.geteuid() == 0:
            self.skipTest("root owns everything")
        for cand in ("/private/var/empty", "/var/empty"):
            if os.path.isdir(cand) and os.path.realpath(cand) == cand and os.stat(cand).st_uid != os.geteuid():
                self.refused(cand, "not owned by you")
                return
        self.skipTest("no canonical directory owned by someone else at a usable depth")

    # Lock

    def test_one_run_at_a_time(self):
        work = os.path.join(self.base, "work")
        code, out = self.sh('prepare_work_dir "$1" && lock_work_dir "$1"', work)
        self.assertEqual(code, 0, out)  # this shell exited without unlocking: the lock stays
        code, out = self.sh('lock_work_dir "$1"', work)
        self.assertNotEqual(code, 0)
        self.assertIn("Another run holds", out)
        code, out = self.script("--work-dir", work, "--validate-only")
        self.assertNotEqual(code, 0)
        self.assertIn("Another run holds", out)
        os.rmdir(os.path.join(work, ".lock"))
        code, out = self.sh('lock_work_dir "$1" && unlock_work_dir && lock_work_dir "$1" && unlock_work_dir', work)
        self.assertEqual(code, 0, out)
        self.assertFalse(os.path.exists(os.path.join(work, ".lock")))

    # What may be deleted

    def prepared(self):
        work = os.path.join(self.base, "work")
        code, out = self.sh('prepare_work_dir "$1"', work)
        self.assertEqual(code, 0, out)
        return work

    def test_existing_src_not_created_by_the_script_is_kept(self):
        work = self.prepared()
        src = os.path.join(work, "src")
        os.mkdir(src, 0o700)
        with open(os.path.join(src, "keep.txt"), "w") as f:
            f.write("mine")
        code, out = self.sh('reset_owned_subdir "$1" src', work)
        self.assertNotEqual(code, 0)
        self.assertIn("did not create it", out)
        self.assertTrue(os.path.exists(os.path.join(src, "keep.txt")))
        code, out = self.script("--work-dir", work, "--validate-only")
        self.assertNotEqual(code, 0)
        self.assertIn("did not create it", out)
        self.assertTrue(os.path.exists(os.path.join(src, "keep.txt")))

    def test_own_subdir_is_reset(self):
        work = self.prepared()
        code, out = self.sh('reset_owned_subdir "$1" out', work)
        self.assertEqual(code, 0, out)
        with open(os.path.join(work, "out", "old.txt"), "w") as f:
            f.write("x")
        code, out = self.sh('reset_owned_subdir "$1" out', work)
        self.assertEqual(code, 0, out)
        self.assertEqual(os.listdir(os.path.join(work, "out")), [])

    def test_own_subdir_replaced_by_a_symlink_is_not_followed(self):
        work = self.prepared()
        code, out = self.sh('reset_owned_subdir "$1" out', work)
        self.assertEqual(code, 0, out)
        victim = os.path.join(self.base, "victim")
        os.mkdir(victim)
        with open(os.path.join(victim, "keep.txt"), "w") as f:
            f.write("mine")
        os.rmdir(os.path.join(work, "out"))
        os.symlink(victim, os.path.join(work, "out"))
        code, out = self.sh('reset_owned_subdir "$1" out', work)
        self.assertNotEqual(code, 0)
        self.assertIn("symbolic link", out)
        self.assertTrue(os.path.exists(os.path.join(victim, "keep.txt")))

    def test_validate_only_through_the_script(self):
        work = os.path.join(self.base, "work")
        code, out = self.script("--work-dir", work, "--validate-only")
        self.assertEqual(code, 0, out)
        self.assertIn("Work dir OK", out)
        self.assertFalse(os.path.exists(os.path.join(work, ".lock")))  # released on exit
        link = os.path.join(self.base, "link")
        os.symlink(work, link)
        code, out = self.script("--work-dir", link, "--validate-only")
        self.assertNotEqual(code, 0)
        self.assertIn("symbolic link", out)


@unittest.skipUnless(os.name == "posix" and BASH and shutil.which("shasum"), "POSIX, bash and shasum are needed")
class RustflagsRecord(unittest.TestCase):
    def record(self, value):
        code = 'source "$1/scripts/graphics-v5-common.sh"; rustflags_record "$2"'
        p = subprocess.run([BASH, "-c", code, "bash", ROOT, value], capture_output=True, text=True, check=True)
        return p.stdout

    def test_unset(self):
        self.assertEqual(self.record(""), "(none)")

    def test_value_is_not_recorded(self):
        value = "--remap-path-prefix=/Users/someone/private=/x\n-C link-arg=-Wl,--no-insert-timestamp"
        out = self.record(value)
        self.assertNotIn("/Users/someone", out)
        self.assertNotIn("\n", out)
        self.assertRegex(out, r"^set, value not recorded, sha256 [0-9a-f]{64}$")
        self.assertNotEqual(out, self.record(value + " "))  # different flags, different record


if __name__ == "__main__":
    unittest.main()
