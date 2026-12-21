#!/usr/bin/env python3
"""static checks on brand icons, tokens, launcher wiring, and hero media."""

import pathlib
import struct
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
ICON_SVG = ROOT / "docs/media/icon.svg"
ICON_MONO_SVG = ROOT / "docs/media/icon-mono.svg"
HERO_PNG = ROOT / "docs/media/hero.png"
WEB_FAVICON_SVG = ROOT / "web/favicon.svg"
WEB_INDEX = ROOT / "web/index.html"
WEB_MANIFEST = ROOT / "web/manifest.json"
LINUX_ICON = ROOT / "linux/runner/resources/mudita.png"
ANDROID_COLORS = ROOT / "android/app/src/main/res/values/colors.xml"
ANDROID_ADAPTIVE = ROOT / "android/app/src/main/res/mipmap-anydpi-v26/ic_launcher.xml"
ANDROID_FG = ROOT / "android/app/src/main/res/drawable/ic_launcher_foreground.xml"
ANDROID_MONO = ROOT / "android/app/src/main/res/drawable/ic_launcher_monochrome.xml"
APP_SHELL = ROOT / "lib/ui/app_shell.dart"
MAKEFILE = ROOT / "Makefile"

MAX_SVG_BYTES = 10 * 1024
MAX_HERO_BYTES = 500 * 1024
HERO_SIZE = (1280, 800)
LINUX_ICON_SIZE = (256, 256)
PNG_SIG = b"\x89PNG\r\n\x1a\n"


def png_dimensions(path: pathlib.Path) -> tuple[int, int]:
    """read width and height from a PNG IHDR chunk without external deps."""
    data = path.read_bytes()
    if len(data) < 24 or data[:8] != PNG_SIG or data[12:16] != b"IHDR":
        raise ValueError(f"{path} is not a valid PNG")
    return struct.unpack(">II", data[16:24])


class BrandAndMediaTest(unittest.TestCase):
    def test_icons_exist_and_meet_brand_spec(self):
        for path in (ICON_SVG, ICON_MONO_SVG):
            self.assertTrue(path.is_file(), f"missing {path}")
            raw = path.read_bytes()
            self.assertLessEqual(len(raw), MAX_SVG_BYTES)
            text = raw.decode("utf-8")
            self.assertTrue(text.isascii(), f"{path} must be ASCII only")
            self.assertIn('viewBox="0 0 48 48"', text)
            self.assertNotIn("<rect", text, "SVG master must have transparent canvas")
            self.assertNotIn("<text", text)
            self.assertNotIn("<filter", text)
            self.assertNotIn("<image", text)
        color = ICON_SVG.read_text(encoding="utf-8")
        mono = ICON_MONO_SVG.read_text(encoding="utf-8")
        self.assertIn("#a78bfa", color)
        self.assertIn('fill="none"', mono)
        self.assertIn('stroke="currentColor"', mono)

    def test_web_and_desktop_icon_wiring(self):
        self.assertTrue(WEB_FAVICON_SVG.is_file(), f"missing {WEB_FAVICON_SVG}")
        self.assertEqual(
            WEB_FAVICON_SVG.read_text(encoding="utf-8"),
            ICON_SVG.read_text(encoding="utf-8"),
        )
        index = WEB_INDEX.read_text(encoding="utf-8")
        self.assertIn("favicon.svg", index)
        self.assertIn("#09090b", index.lower())
        self.assertIn("#a78bfa", index.lower())
        manifest = WEB_MANIFEST.read_text(encoding="utf-8")
        self.assertIn("#09090b", manifest.lower())
        self.assertTrue(LINUX_ICON.is_file())
        self.assertEqual(png_dimensions(LINUX_ICON), LINUX_ICON_SIZE)

    def test_android_adaptive_launcher(self):
        for path in (ANDROID_COLORS, ANDROID_ADAPTIVE, ANDROID_FG, ANDROID_MONO):
            self.assertTrue(path.is_file(), f"missing {path}")
            self.assertTrue(path.read_text(encoding="utf-8").isascii())
        self.assertIn("#09090B", ANDROID_COLORS.read_text(encoding="utf-8").upper())
        adaptive = ANDROID_ADAPTIVE.read_text(encoding="utf-8")
        self.assertIn("@color/ic_launcher_background", adaptive)
        self.assertIn("@drawable/ic_launcher_foreground", adaptive)
        self.assertIn("@drawable/ic_launcher_monochrome", adaptive)
        for vec in (ANDROID_FG, ANDROID_MONO):
            text = vec.read_text(encoding="utf-8")
            self.assertIn('android:viewportWidth="108"', text)
            self.assertIn('android:viewportHeight="108"', text)
            self.assertIn('android:scaleX="1.3905"', text)
            self.assertIn('android:translateX="20.628"', text)

    def test_flutter_brand_tokens_and_themes(self):
        shell = APP_SHELL.read_text(encoding="utf-8")
        for token in (
            "class BrandTokens",
            "0xFF09090B",
            "0xFF121215",
            "0xFF232329",
            "0xFFECECEE",
            "0xFF8B8B92",
            "0xFFF2F2F5",
            "0xFFA78BFA",
            "buildBrandTheme",
        ):
            self.assertIn(token, shell)

    def test_hero_media_and_makefile_target(self):
        makefile = MAKEFILE.read_text(encoding="utf-8")
        self.assertRegex(makefile, r"(?m)^media:.*\bdeps\b")
        self.assertTrue(HERO_PNG.is_file(), f"missing {HERO_PNG}")
        self.assertLessEqual(HERO_PNG.stat().st_size, MAX_HERO_BYTES)
        self.assertEqual(png_dimensions(HERO_PNG), HERO_SIZE)


if __name__ == "__main__":
    unittest.main()
