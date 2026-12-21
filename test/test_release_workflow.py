#!/usr/bin/env python3
"""static checks on release workflow and packaging hygiene for precommit."""

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/release.yml"
PAGES_WORKFLOW = ROOT / ".github/workflows/pages.yml"
RELEASE_NOTES = ROOT / ".github/release-notes.md"
RELEASE_SCRIPT = ROOT / "scripts/release.sh"
WASM_SCRIPT = ROOT / "scripts/build_core_wasm.sh"
BUMP_SCRIPT = ROOT / "scripts/bump.py"
MAKEFILE = ROOT / "Makefile"
CARGO_TOML = ROOT / "Cargo.toml"
CLI_BUILD_RS = ROOT / "cli/build.rs"
CLI_MAIN_RS = ROOT / "cli/src/main.rs"

SHA_USES = re.compile(r"^\s*-?\s*uses:\s*([^\s#]+)")
FULL_SHA = re.compile(r"^[^@]+@[0-9a-f]{40}$")
BAD_TAG_GLOB = re.compile(r"v\[0-9\]\+")
MISE_ACTION = re.compile(r"^\s*-?\s*uses:\s*jdx/mise-action@")
LOCAL_PATH = re.compile(r"(/home/|/Users/)[A-Za-z0-9._-]+/")


class ReleaseWorkflowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workflow_exists = WORKFLOW.is_file()
        cls.text = WORKFLOW.read_text(encoding="utf-8") if cls.workflow_exists else ""

    def test_exists_and_ascii(self):
        self.assertTrue(self.workflow_exists, f"missing {WORKFLOW}")
        self.assertTrue(self.text.isascii(), "workflow must be ASCII only")
        self.assertTrue(RELEASE_SCRIPT.is_file(), f"missing {RELEASE_SCRIPT}")
        self.assertTrue(
            RELEASE_SCRIPT.read_text(encoding="utf-8").isascii(),
            "release script must be ASCII only",
        )

    def test_tag_glob_and_strict_check(self):
        self.assertTrue(self.workflow_exists, f"missing {WORKFLOW}")
        top = self.text.split("\njobs:", 1)[0]
        self.assertIsNone(
            BAD_TAG_GLOB.search(top),
            "github actions tag filters use glob syntax, not regex '+'",
        )
        self.assertIn("v[0-9]*.[0-9]*.[0-9]*", top)
        self.assertIn(r"^v[0-9]+\.[0-9]+\.[0-9]+$", self.text)

    def test_actions_pinned_to_full_sha(self):
        self.assertTrue(self.workflow_exists, f"missing {WORKFLOW}")
        uses = [
            m.group(1) for line in self.text.splitlines() if (m := SHA_USES.match(line))
        ]
        self.assertTrue(uses, "expected at least one uses: step")
        for ref in uses:
            self.assertRegex(ref, FULL_SHA, f"action not pinned to 40-char sha: {ref}")

    def test_concurrency_and_least_privilege(self):
        self.assertTrue(self.workflow_exists, f"missing {WORKFLOW}")
        self.assertIn("cancel-in-progress: false", self.text)
        top = self.text.split("\njobs:", 1)[0]
        self.assertIn("contents: read", top)
        self.assertNotIn("contents: write", top)

    def test_no_workflow_level_secrets(self):
        self.assertTrue(self.workflow_exists, f"missing {WORKFLOW}")
        top = self.text.split("\njobs:", 1)[0]
        self.assertNotIn(
            "secrets.", top, "scope secrets to individual steps, not workflow env"
        )

    def test_mise_deterministic_and_scoped(self):
        self.assertTrue(self.workflow_exists, f"missing {WORKFLOW}")
        self.assertIn('MISE_AUTO_INSTALL: "0"', self.text)
        lines = self.text.splitlines()
        mise_indices = [i for i, line in enumerate(lines) if MISE_ACTION.match(line)]
        self.assertTrue(mise_indices, "expected jdx/mise-action step")
        for idx in mise_indices:
            window = "\n".join(lines[idx : idx + 5])
            self.assertIn(
                "install_args:",
                window,
                f"jdx/mise-action at line {idx + 1} must pass job-scoped install_args",
            )

    def test_uses_gh_release_and_checksums(self):
        self.assertTrue(self.workflow_exists, f"missing {WORKFLOW}")
        self.assertNotIn("softprops/action-gh-release", self.text)
        self.assertIn("gh release create", self.text)
        self.assertIn("SHA256SUMS", self.text)

    def test_cargo_build_locked_and_remapped(self):
        sources = [WORKFLOW, RELEASE_SCRIPT, WASM_SCRIPT]
        found_cargo_build = False
        for path in sources:
            self.assertTrue(path.is_file(), f"missing {path}")
            text = path.read_text(encoding="utf-8")
            if "cargo build" in text:
                found_cargo_build = True
                self.assertIn("--locked", text, f"{path.name} must pass --locked")
                self.assertIn(
                    "--remap-path-prefix",
                    text,
                    f"{path.name} must pass --remap-path-prefix",
                )
        self.assertTrue(found_cargo_build, "expected at least one cargo build")

    def test_release_profile_strips_binaries(self):
        cargo = CARGO_TOML.read_text(encoding="utf-8")
        self.assertIn("[profile.release]", cargo)
        self.assertRegex(cargo, r"(?m)^strip\s*=\s*true\b")

    def test_no_build_rs_version_override(self):
        self.assertFalse(
            CLI_BUILD_RS.exists(),
            "cli/build.rs APP_VERSION override should be removed; use CARGO_PKG_VERSION",
        )
        main_rs = CLI_MAIN_RS.read_text(encoding="utf-8")
        self.assertIn('env!("CARGO_PKG_VERSION")', main_rs)
        self.assertNotIn("APP_VERSION", main_rs)

    def test_manifest_version_matches_tag(self):
        self.assertTrue(self.workflow_exists, f"missing {WORKFLOW}")
        check_job = self.text.split("\n  build-dana:", 1)[0]
        self.assertIn(
            "actions/checkout@",
            check_job,
            "check job must checkout repo to read manifests",
        )
        self.assertIn(
            "GITHUB_REF_NAME#v",
            check_job,
            "check job must verify manifest version == tag",
        )
        self.assertIn("Cargo.toml", check_job)
        self.assertIn("pubspec.yaml", check_job)
        self.assertIn("%%+*", check_job)

    def test_bump_script_and_makefile_target(self):
        import subprocess
        import tempfile

        self.assertTrue(BUMP_SCRIPT.is_file(), f"missing {BUMP_SCRIPT}")
        self.assertTrue(
            BUMP_SCRIPT.read_text(encoding="utf-8").isascii(),
            "bump script must be ASCII only",
        )
        makefile = MAKEFILE.read_text(encoding="utf-8")
        self.assertRegex(makefile, r"(?m)^bump:")
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "Cargo.toml").write_text(
                '[workspace.package]\nversion = "0.0.1"\n', encoding="utf-8"
            )
            (root / "pubspec.yaml").write_text(
                "name: mudita\nversion: 0.1.0+1\n", encoding="utf-8"
            )
            # default minor bump converges both manifests and computes versionCode.
            out = subprocess.check_output(
                ["python3", str(BUMP_SCRIPT), "--root", str(root)], text=True
            )
            self.assertIn('version = "0.2.0"', (root / "Cargo.toml").read_text())
            self.assertIn("version: 0.2.0+2000000", (root / "pubspec.yaml").read_text())
            self.assertIn('git commit -am "release v0.2.0"', out)
            self.assertIn("git tag v0.2.0", out)
            # patch bump
            subprocess.check_call(
                ["python3", str(BUMP_SCRIPT), "--root", str(root), "--level", "patch"],
                stdout=subprocess.DEVNULL,
            )
            self.assertIn('version = "0.2.1"', (root / "Cargo.toml").read_text())
            self.assertIn("version: 0.2.1+2010000", (root / "pubspec.yaml").read_text())
            # monotonic fallback: re-bumping same version advances by +10,000.
            subprocess.check_call(
                [
                    "python3",
                    str(BUMP_SCRIPT),
                    "--root",
                    str(root),
                    "--version",
                    "0.2.1",
                ],
                stdout=subprocess.DEVNULL,
            )
            self.assertIn("version: 0.2.1+2020000", (root / "pubspec.yaml").read_text())
            # major bump
            subprocess.check_call(
                ["python3", str(BUMP_SCRIPT), "--root", str(root), "--level", "major"],
                stdout=subprocess.DEVNULL,
            )
            self.assertIn('version = "1.0.0"', (root / "Cargo.toml").read_text())
            self.assertIn(
                "version: 1.0.0+100000000", (root / "pubspec.yaml").read_text()
            )
            # explicit version and build override
            subprocess.check_call(
                [
                    "python3",
                    str(BUMP_SCRIPT),
                    "--root",
                    str(root),
                    "--version",
                    "2.3.4",
                    "--build",
                    "10",
                ],
                stdout=subprocess.DEVNULL,
            )
            self.assertIn('version = "2.3.4"', (root / "Cargo.toml").read_text())
            self.assertIn("version: 2.3.4+10", (root / "pubspec.yaml").read_text())

    def test_bump_patches_cargo_lock_with_empty_cargo_home(self):
        import os
        import subprocess
        import tempfile

        with (
            tempfile.TemporaryDirectory() as tmp,
            tempfile.TemporaryDirectory() as empty_cargo_home,
        ):
            root = pathlib.Path(tmp)
            (root / "Cargo.toml").write_text(
                '[workspace]\nmembers = ["core", "cli", "wasm"]\n\n'
                '[workspace.package]\nversion = "0.0.1"\n',
                encoding="utf-8",
            )
            for member, name in (
                ("core", "mudita-core"),
                ("cli", "dana"),
                ("wasm", "mudita-wasm"),
            ):
                (root / member / "src").mkdir(parents=True)
                (root / member / "src" / "lib.rs").write_text("", encoding="utf-8")
                deps = '\n[dependencies]\nr-efi = "0.0.1"\n' if member == "cli" else ""
                (root / member / "Cargo.toml").write_text(
                    f'[package]\nname = "{name}"\nversion.workspace = true\n{deps}',
                    encoding="utf-8",
                )
            (root / "pubspec.yaml").write_text(
                "name: mudita\nversion: 0.1.0+1\n", encoding="utf-8"
            )
            (root / "Cargo.lock").write_text(
                "version = 4\n\n"
                "[[package]]\n"
                'name = "dana"\n'
                'version = "0.0.1"\n'
                "dependencies = [\n"
                ' "mudita-core",\n'
                ' "r-efi",\n'
                "]\n\n"
                "[[package]]\n"
                'name = "mudita-core"\n'
                'version = "0.0.1"\n\n'
                "[[package]]\n"
                'name = "mudita-wasm"\n'
                'version = "0.0.1"\n\n'
                "[[package]]\n"
                'name = "r-efi"\n'
                'version = "0.0.1"\n'
                'source = "registry+https://github.com/rust-lang/crates.io-index"\n\n'
                "[[package]]\n"
                'name = "other-local"\n'
                'version = "0.0.1"\n',
                encoding="utf-8",
            )
            env = {**os.environ, "CARGO_HOME": empty_cargo_home}
            subprocess.check_call(
                ["python3", str(BUMP_SCRIPT), "--root", str(root)],
                env=env,
                stdout=subprocess.DEVNULL,
            )
            lock = (root / "Cargo.lock").read_text(encoding="utf-8")
            self.assertIn('name = "dana"\nversion = "0.2.0"', lock)
            self.assertIn('name = "mudita-core"\nversion = "0.2.0"', lock)
            self.assertIn('name = "mudita-wasm"\nversion = "0.2.0"', lock)
            # third-party crate with source = and non-workspace block stay untouched.
            self.assertIn('name = "r-efi"\nversion = "0.0.1"', lock)
            self.assertIn('name = "other-local"\nversion = "0.0.1"', lock)
            self.assertIn("version: 0.2.0+2000000", (root / "pubspec.yaml").read_text())

    def test_release_notes_and_publish_wiring(self):
        self.assertTrue(RELEASE_NOTES.is_file(), f"missing {RELEASE_NOTES}")
        notes = RELEASE_NOTES.read_text(encoding="utf-8")
        self.assertTrue(notes.isascii(), "release-notes.md must be ASCII only")
        self.assertIsNone(LOCAL_PATH.search(notes))
        self.assertIn("## install", notes)
        self.assertIn("reap install", notes)
        self.assertIn("SHA256SUMS", notes)
        self.assertIn("## quick start", notes)
        publish_job = self.text.split("\n  publish:", 1)[1].split("\n  pages:", 1)[0]
        self.assertIn("actions/checkout@", publish_job)
        self.assertIn('--notes "$(cat .github/release-notes.md)"', publish_job)
        self.assertIn("--generate-notes", publish_job)

    def test_tag_only_github_pages(self):
        self.assertFalse(
            PAGES_WORKFLOW.exists(),
            "branch-push pages.yml should not exist; deploy Pages from release.yml tags",
        )
        self.assertIn(
            "actions/upload-pages-artifact@184611a949513b20f61dfa428290541c8711cfdf",
            self.text,
        )
        self.assertIn("\n  pages:\n", self.text)
        pages_job = self.text.split("\n  pages:\n", 1)[1]
        self.assertIn("needs: publish", pages_job)
        self.assertIn("pages: write", pages_job)
        self.assertIn("id-token: write", pages_job)
        self.assertIn("name: github-pages", pages_job)
        self.assertIn(
            "actions/deploy-pages@368f82528645a54fb793d4d04e342629a3f51346",
            pages_job,
        )

    def test_desktop_bundles_include_reap_metadata(self):
        script = RELEASE_SCRIPT.read_text(encoding="utf-8")
        self.assertIn(".desktop", script)
        self.assertIn("mudita.png", script)

    def test_makefile_canonical_targets_and_deps(self):
        makefile = MAKEFILE.read_text(encoding="utf-8")
        for target in (
            "build",
            "lint",
            "test",
            "test-e2e",
            "precommit",
            "bump",
            "release",
            "clean",
            "clean-intermediates",
        ):
            self.assertRegex(
                makefile,
                rf"(?m)^{re.escape(target)}:",
                f"Makefile missing canonical target {target}",
            )
        self.assertRegex(makefile, r"(?m)^analyze:.*\bdeps\b")
        self.assertRegex(makefile, r"(?m)^test:.*\bdeps\b")
        self.assertRegex(
            makefile,
            r"(?m)^release:.*\brelease-dana\b.*\brelease-desktop\b.*\brelease-web\b",
        )

    def test_no_local_paths_or_unsigned_apk(self):
        self.assertTrue(self.workflow_exists, f"missing {WORKFLOW}")
        self.assertIsNone(LOCAL_PATH.search(self.text))
        self.assertNotIn(".apk", self.text, "android apk has no core or signing yet")
        if RELEASE_SCRIPT.is_file():
            self.assertIsNone(
                LOCAL_PATH.search(RELEASE_SCRIPT.read_text(encoding="utf-8"))
            )


if __name__ == "__main__":
    unittest.main()
