// what both apps' entrypoints, bindu (one file) and mudita (the full
// desktop app), set up alike before showing their own screens: the root
// logger and the look. the look is one set of measures, named here so that no
// widget carries a number of its own.

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:logging/logging.dart';

// shared dark-first OLED brand theme tokens (golden-ratio geometry, neutral
// surfaces, and per-project violet accent #a78bfa).
class BrandTokens {
  static const Color darkBg = Color(0xFF09090B);
  static const Color darkSurface = Color(0xFF121215);
  static const Color darkStage = Color(0xFF0D0D10);
  static const Color darkFg = Color(0xFFECECEE);
  static const Color darkMuted = Color(0xFF8B8B92);
  static const Color darkBorder = Color(0xFF232329);
  static const Color darkBorderStrong = Color(0xFF3F3F48);

  static const Color lightBg = Color(0xFFF2F2F5);
  static const Color lightSurface = Color(0xFFFFFFFF);
  static const Color lightFg = Color(0xFF111113);
  static const Color lightMuted = Color(0xFF5C5C64);
  static const Color lightBorder = Color(0xFFE0E0E6);
  static const Color lightBorderStrong = Color(0xFFA0A0AA);

  static const Color ok = Color(0xFF4ADE80);
  static const Color warn = Color(0xFFFBBF24);
  static const Color err = Color(0xFFF87171);

  static const double radius = 14.0;
  static const double radiusSm = 9.0;
  static const double radiusBadge = 5.0;
}

// golden-ratio spacing: inside a control, between rows and columns, around
// and between cards, and around the page.
const double kSpaceIn = 6;
const double kSpaceRow = 10;
const double kSpaceCard = 16;
const double kSpacePage = 26;

// corners: containers, controls, bars.
const double kRadiusBox = BrandTokens.radius;
const double kRadiusControl = BrandTokens.radiusSm;
const double kRadiusBar = BrandTokens.radiusBadge;

// heights: every button, field and chip; the send/receive switch; the bar
// along the top; the log bar along the bottom.
const double kControlHeight = 34;
const double kNavHeight = 42;
const double kTopBarHeight = kControlHeight + 2 * kSpaceRow;
const double kStatusHeight = 44;

// the row grid: [lead] [content] [action], and a right-aligned size.
const double kLeadWidth = 26;
const double kActionWidth = 126;
const double kSizeWidth = 89;

// keeps the cards readable on a wide desktop window: the one-file page, and
// the library's window, whose rows hold more.
const double kColumnWidth = 680;
const double kMainWidth = 890;

// the button in the top bar that sums up the transfers, the panel it
// opens down the side of the window, and a worded button in that panel,
// which is narrower than a row's action so that a row fits.
const double kTransfersButtonWidth = 178;
const double kPanelWidth = 520;
const double kPanelButtonWidth = 104;

// the place a file is dropped or chosen, while nothing is shared.
const double kDropHeight = 233;

const double kIconSize = 18;
const double kIconBig = 34;

// the two sides both apps have are called and drawn the same in each.
const String kLabelDownload = 'download';
const String kLabelShare = 'share';
const IconData kIconDownload = Icons.download;
const IconData kIconShare = Icons.upload;
const double kDotSize = 8;
const double kProgressHeight = 8;
const double kLineWidth = 1;
const double kDashLength = 4;
const double kDisabledOpacity = 0.5;

// project violet accent (#a78bfa) over the shared OLED neutral shell.
const Color kColorAccent = Color(0xFFA78BFA);
const Color kColorAccentSoft = Color(0x29A78BFA);
const Color kColorAccentRing = Color(0x8CA78BFA);
// what fills the transfers button as far as the transfers have got, and
// what dims the page behind the panel.
const Color kColorAccentFill = kColorAccentRing;
const Color kColorShade = Color(0x9909090B);
const Color kColorBg = BrandTokens.darkBg;
const Color kColorSurface = BrandTokens.darkSurface;
// the bar across the top of a card that has one, a shade off the card.
const Color kColorHead = Color(0xFF18181D);
const Color kColorRaised = Color(0xFF1B1B20);
const Color kColorWell = BrandTokens.darkStage;
const Color kColorLine = BrandTokens.darkBorder;
const Color kColorLineStrong = BrandTokens.darkBorderStrong;
const Color kColorText = BrandTokens.darkFg;
const Color kColorDim = BrandTokens.darkMuted;
const Color kColorOnAccent = BrandTokens.darkBg;
const Color kColorGreen = BrandTokens.ok;
const Color kColorAmber = BrandTokens.warn;
const Color kColorRed = BrandTokens.err;

const double _kLineHeight = 21;
const String _kMonoFamily = 'monospace';

const TextStyle kTextBody = TextStyle(
  color: kColorText,
  fontSize: 14,
  height: _kLineHeight / 14,
);
const TextStyle kTextTitle = TextStyle(
  color: kColorText,
  fontSize: 21,
  fontWeight: FontWeight.w600,
);
const TextStyle kTextName = TextStyle(
  color: kColorText,
  fontSize: 16,
  height: _kLineHeight / 16,
  fontWeight: FontWeight.w600,
);
const TextStyle kTextCaption = TextStyle(
  color: kColorDim,
  fontSize: 13,
  height: _kLineHeight / 13,
);
const TextStyle kTextMono = TextStyle(
  color: kColorText,
  fontFamily: _kMonoFamily,
  fontSize: 13,
  height: _kLineHeight / 13,
);

// what is left of a control's height around one line of text.
const double kControlPadding = (kControlHeight - _kLineHeight) / 2;

/// configure the root logger every logger in the app reports to. the ui's
/// log section listens there for itself; a debug build also echoes every
/// record, diagnostics included, to the console.
void setUpLogging() {
  Logger.root.level = kDebugMode ? Level.ALL : Level.INFO;
  if (!kDebugMode) return;
  Logger.root.onRecord.listen(
    (record) => debugPrint(
      '${record.time.toIso8601String()} ${record.level.name} '
      '${record.loggerName}: ${record.message}',
    ),
  );
}

ThemeData buildBrandTheme({
  required Color accent,
  Brightness brightness = Brightness.dark,
}) {
  final isDark = brightness == Brightness.dark;
  final bg = isDark ? BrandTokens.darkBg : BrandTokens.lightBg;
  final surface = isDark ? BrandTokens.darkSurface : BrandTokens.lightSurface;
  final fg = isDark ? BrandTokens.darkFg : BrandTokens.lightFg;
  final muted = isDark ? BrandTokens.darkMuted : BrandTokens.lightMuted;
  final border = isDark ? BrandTokens.darkBorder : BrandTokens.lightBorder;
  final onAccent = accent.computeLuminance() > 0.30
      ? BrandTokens.darkBg
      : BrandTokens.darkFg;

  final scheme = ColorScheme(
    brightness: brightness,
    primary: accent,
    onPrimary: onAccent,
    secondary: fg,
    onSecondary: bg,
    error: BrandTokens.err,
    onError: BrandTokens.darkBg,
    surface: surface,
    onSurface: fg,
    outline: border,
    outlineVariant: border,
    onSurfaceVariant: muted,
  );

  return ThemeData(
    useMaterial3: true,
    brightness: brightness,
    colorScheme: scheme,
    scaffoldBackgroundColor: bg,
    dividerColor: border,
    splashFactory: NoSplash.splashFactory,
    cardTheme: CardThemeData(
      color: surface,
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(BrandTokens.radius),
        side: BorderSide(color: border),
      ),
    ),
  );
}

ThemeData appTheme(Brightness brightness) =>
    buildBrandTheme(accent: kColorAccent, brightness: brightness);
