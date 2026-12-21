// deterministic 1280x800 dark-mode hero capture of the mudita desktop search
// ui over synthetic fixtures into docs/media/hero.png. run with `make media`.

import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:logging/logging.dart';
import 'package:mudita/core/log_history.dart';
import 'package:mudita/desktop/library_model.dart';
import 'package:mudita/desktop/ui/home.dart';
import 'package:mudita/ui/app_shell.dart';

import '../fakes/fake_library.dart';

const String _kHeroOut = 'docs/media/hero.png';
const Size _kHeroSize = Size(1280, 800);
const double _kPixelRatio = 1;

const String _kFlutterFonts = 'bin/cache/artifacts/material_fonts';
const Map<String, List<String>> _kFonts = {
  'Roboto': ['Roboto-Regular.ttf', 'Roboto-Medium.ttf', 'Roboto-Bold.ttf'],
  'MaterialIcons': ['MaterialIcons-Regular.otf'],
};
const String _kMonoFamily = 'monospace';

const String _kImages = '/srv/images';
const String _kTalks = '/srv/talks';
const String _kDownloads = '/srv/downloads';
const String _kOwn = 'linux images';
const String _kQuery = 'debian';

const int _kMiB = 1024 * 1024;
const int _kNetinst = 754 * _kMiB;
const int _kHandbook = 31 * _kMiB;
const int _kSettles = 6;
const Key _kShot = Key('hero-shot');

Future<void> _loadFonts() async {
  final flutter = Platform.environment['FLUTTER_ROOT']!;
  final mono = Process.runSync(
    'fc-match',
    ['--format=%{file}', _kMonoFamily],
    environment: {'HOME': Platform.environment['HOME']!},
    includeParentEnvironment: false,
  ).stdout;
  final families = {
    _kMonoFamily: ['$mono'],
    for (final MapEntry(key: family, value: files) in _kFonts.entries)
      family: [for (final file in files) '$flutter/$_kFlutterFonts/$file'],
  };
  for (final MapEntry(key: family, value: paths) in families.entries) {
    final loader = FontLoader(family);
    for (final path in paths) {
      loader.addFont(
        File(path).readAsBytes().then((bytes) => ByteData.sublistView(bytes)),
      );
    }
    await loader.load();
  }
}

Json _hit(
  String name,
  int size,
  int seed,
  List<String> libraries, [
  List<String>? names,
]) => {
  ...fileJson(name, size, seed),
  'token': 'VLD0:$name:key',
  'sources': libraries.length,
  'libraries': libraries,
  'names': names ?? [name],
};

FakeLibraryCore _fixtureCore() {
  final core = FakeLibraryCore();
  core.state
    ..downloadFolder = _kDownloads
    ..libraries = [
      {
        'name': _kOwn,
        'folders': [_kImages],
        'listed': true,
        'token': 'VLD0:images:key',
      },
      {
        'name': 'conference talks',
        'folders': [_kTalks],
        'listed': false,
        'token': 'VLD0:talks:key',
      },
      {
        'name': 'downloads',
        'folders': [_kDownloads],
        'listed': false,
        'token': 'VLD0:downloads:key',
      },
    ]
    ..files = [
      sharedJson(
        _kOwn,
        '$_kImages/debian/debian-13.1.0-amd64-netinst.iso',
        _kNetinst,
      ),
      sharedJson(
        _kOwn,
        '$_kImages/debian/debian-13.1.0-arm64-netinst.iso',
        698 * _kMiB,
      ),
      sharedJson(_kOwn, '$_kImages/debian/SHA256SUMS', 412),
      sharedJson('downloads', '$_kDownloads/debian-handbook.pdf', _kHandbook),
    ]
    ..discovered = [
      {'id': '0011223344556677', 'name': 'the shelf', 'seen': 1, 'files': 214},
      {
        'id': '2233445566778899',
        'name': 'public domain films',
        'seen': 1,
        'files': 37,
      },
      {'id': '445566778899aabb', 'name': 'open maps', 'seen': 1, 'files': 12},
    ]
    ..polls = [
      {
        'asked': 4,
        'done': true,
        'results': [
          _hit(
            'debian-13.1.0-amd64-netinst.iso',
            _kNetinst,
            1,
            ['the shelf', 'open maps'],
            ['debian-13.1.0-amd64-netinst.iso', 'debian-13-netinst.iso'],
          ),
          _hit('debian-13.1.0-arm64-netinst.iso', 698 * _kMiB, 2, [
            'the shelf',
          ]),
          _hit('debian-handbook.pdf', _kHandbook, 3, [
            'the shelf',
            'public domain films',
          ]),
          _hit('debian-live-13.1.0-amd64-gnome.iso', 3482 * _kMiB, 4, [
            'the shelf',
          ]),
        ],
      },
    ]
    ..downloads = [
      {
        'id': 2,
        'name': 'osm-europe-extract.pmtiles',
        'size': 912 * _kMiB,
        'state': 'downloading',
        'done': 81,
        'total': 100,
        'error': null,
        'saved': null,
      },
    ]
    ..uploads = [
      {
        'id': '3f9a1c0e7b2d4a68',
        'name': 'debian-13.1.0-amd64-netinst.iso',
        'library': _kOwn,
        'done': 64,
        'total': 100,
        'state': 'downloading',
        'started': 1,
        'seen': 2,
      },
    ];
  return core;
}

void main() {
  setUpAll(() async {
    await _loadFonts();
    File(_kHeroOut).parent.createSync(recursive: true);
  });

  testWidgets('hero', (tester) async {
    tester.view.physicalSize = _kHeroSize;
    tester.view.devicePixelRatio = _kPixelRatio;
    addTearDown(tester.view.reset);

    final history = LogHistory();
    addTearDown(history.dispose);
    final model = LibraryModel(_fixtureCore())..start();

    await tester.pumpWidget(
      RepaintBoundary(
        key: _kShot,
        child: MaterialApp(
          debugShowCheckedModeBanner: false,
          themeMode: ThemeMode.dark,
          theme: appTheme(Brightness.light),
          darkTheme: appTheme(Brightness.dark),
          home: LibraryHome(
            model: model,
            history: history,
            desktop: (pickFolder: () async => null, openFolder: (_) async {}),
          ),
        ),
      ),
    );
    Logger('$kLogName.peer')
      ..info('serving 4 files in 3 libraries')
      ..info('download 3f9a1c0e7b2d4a68 started (2 active)');
    for (var i = 0; i < _kSettles; i++) {
      await tester.pump();
    }

    await tester.enterText(find.byKey(const Key('search-input')), _kQuery);
    await tester.tap(find.byKey(const Key('search')));
    for (var i = 0; i < _kSettles; i++) {
      await tester.pump();
    }

    final shot = tester.renderObject<RenderRepaintBoundary>(find.byKey(_kShot));
    await tester.runAsync(() async {
      final image = await shot.toImage(pixelRatio: _kPixelRatio);
      final png = await image.toByteData(format: ui.ImageByteFormat.png);
      image.dispose();
      File(_kHeroOut).writeAsBytesSync(png!.buffer.asUint8List());
    });
    await tester.pumpWidget(const SizedBox.shrink());
    model.dispose();
  });
}
