import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'gui'))
from wallpaper_screens import WallpaperScreens, WallpaperScreensError  # noqa: E402

loader = importlib.machinery.SourceFileLoader('refresh_wallpaper', str(ROOT / 'bin/refresh-deepin-wallpaper'))
spec = importlib.util.spec_from_loader(loader.name, loader)
wallpaper = importlib.util.module_from_spec(spec)
loader.exec_module(wallpaper)

JPEG = b'\xff\xd8\xff\xe0' + b'jpeg'


class FakeDesktop:
    def __init__(self, monitors=('eDP-1', 'HDMI-1'), workspaces=2, in_use=None):
        self.names = list(monitors)
        self.count = workspaces
        self.current = dict(in_use or {})
        self.calls = []

    def monitors(self):
        return list(self.names)

    def wallpapers(self):
        return dict(self.current)

    def workspaces(self):
        return self.count

    def apply(self, monitor, workspace, uri):
        self.calls.append((monitor, workspace, uri))


def source(*urls):
    return lambda: iter(wallpaper.candidate('test', url, url) for url in urls)


class ParserTests(unittest.TestCase):
    def test_unsplash_keeps_identifiers_and_requests_4k(self):
        page = ('<img src="https://images.unsplash.com/photo-1?ixid=abc&amp;w=400&amp;ixlib=rb">'
                '<img src="https://images.unsplash.com/photo-1?w=800">')
        items = list(wallpaper.unsplash_from_page(page))
        self.assertEqual(len(items), 1)
        self.assertIn('w=3840', items[0]['url'])
        self.assertIn('ixid=abc', items[0]['url'])
        self.assertEqual(items[0]['key'], 'https://images.unsplash.com/photo-1')

    def test_legacy_used_urls_still_block_the_same_unsplash_photo(self):
        old = 'https://images.unsplash.com/photo-1?ixid=x&auto=format&w=3840&q=90'
        self.assertEqual(wallpaper.photo_key(old), 'https://images.unsplash.com/photo-1')
        bing = 'https://www.bing.com/th?id=OHR.A_UHD.jpg'
        self.assertEqual(wallpaper.photo_key(bing), bing)

    def test_bing_uses_uhd_image(self):
        items = list(wallpaper.bing_from_json({'images': [{'urlbase': '/th?id=OHR.A'}, {}]}))
        self.assertEqual([item['url'] for item in items], ['https://www.bing.com/th?id=OHR.A_UHD.jpg'])

    def test_wallhaven_skips_non_sfw(self):
        items = list(wallpaper.wallhaven_from_json({'data': [
            {'purity': 'sfw', 'path': 'https://w.wallhaven.cc/full/a.jpg'},
            {'purity': 'sketchy', 'path': 'https://w.wallhaven.cc/full/b.jpg'}]}))
        self.assertEqual([item['url'] for item in items], ['https://w.wallhaven.cc/full/a.jpg'])

    def test_commons_keeps_only_large_landscape_photos(self):
        def page(title, width, height, mime='image/jpeg'):
            return {'title': title, 'imageinfo': [{'width': width, 'height': height, 'mime': mime,
                                                   'url': 'https://u/' + title, 'thumburl': 'https://t/' + title}]}
        items = list(wallpaper.commons_from_json({'query': {'pages': {
            '1': page('A', 4000, 2500), '2': page('Retrato', 2000, 3000), '3': page('Pequena', 1200, 600),
            '4': page('Svg', 4000, 2000, 'image/svg+xml'), '5': {'title': 'Sem info'}}}}))
        self.assertEqual([(item['key'], item['url']) for item in items], [('commons:A', 'https://t/A')])

    def test_image_type_comes_from_content(self):
        self.assertEqual(wallpaper.image_extension(JPEG), 'jpg')
        self.assertEqual(wallpaper.image_extension(b'\x89PNG\r\n\x1a\n...'), 'png')
        self.assertEqual(wallpaper.image_extension(b'RIFF1234WEBPVP8 '), 'webp')
        self.assertIsNone(wallpaper.image_extension(b'<html>'))


class WallpapersTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.pictures = self.root / 'Imagens'
        self.desktop = FakeDesktop()
        self.downloads = {}
        fetch = patch.object(wallpaper, 'fetch', side_effect=self.fetch)
        fetch.start()
        self.addCleanup(fetch.stop)
        printer = patch('builtins.print')
        printer.start()
        self.addCleanup(printer.stop)

    def fetch(self, url, timeout=45):
        if url not in self.downloads:
            raise OSError('falha simulada')
        return self.downloads[url]

    def manager(self, *sources):
        return wallpaper.Wallpapers(data_home=self.root / 'data', state_home=self.root / 'state',
                                    config_home=self.root / 'config', pictures=self.pictures,
                                    desktop=self.desktop, sources=sources)

    def per_screen(self):
        path = self.root / 'config/devedu.deepin-configs/wallpaper.json'
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({'format': 1, 'per_screen': True}))

    def test_same_landscape_on_every_screen_and_workspace_by_default(self):
        self.downloads = {'https://a': JPEG + b'a', 'https://b': JPEG + b'b'}
        manager = self.manager(source('https://a', 'https://b'))
        self.assertEqual(manager.run(), 0)
        uris = {call[2] for call in self.desktop.calls}
        self.assertEqual(len(uris), 1)
        self.assertEqual(sorted((m, w) for m, w, _ in self.desktop.calls),
                         [('HDMI-1', 1), ('HDMI-1', 2), ('eDP-1', 1), ('eDP-1', 2)])
        image = Path(uris.pop()[len('file://'):])
        self.assertEqual(image.parent, self.root / 'data/devedu.deepin-configs/wallpapers')
        self.assertEqual(len(list(image.parent.iterdir())), 1)

    def test_per_screen_downloads_one_landscape_for_each_monitor(self):
        self.per_screen()
        self.downloads = {'https://a': JPEG + b'a', 'https://b': JPEG + b'b'}
        self.assertEqual(self.manager(source('https://a', 'https://b')).run(), 0)
        by_monitor = {}
        for monitor, _, uri in self.desktop.calls:
            by_monitor.setdefault(monitor, set()).add(uri)
        self.assertEqual({len(uris) for uris in by_monitor.values()}, {1})
        self.assertNotEqual(by_monitor['eDP-1'], by_monitor['HDMI-1'])

    def test_per_screen_completes_missing_screens_with_downloaded_images(self):
        self.per_screen()
        folder = self.root / 'data/devedu.deepin-configs/wallpapers'
        folder.mkdir(parents=True)
        (folder / 'old.jpg').write_bytes(JPEG + b'old')
        self.downloads = {'https://a': JPEG + b'a'}
        self.assertEqual(self.manager(source('https://a')).run(), 0)
        self.assertEqual(len({uri for _, _, uri in self.desktop.calls}), 2)

    def test_used_and_repeated_photos_are_skipped(self):
        used = self.root / 'state/deepin-wallpaper/used-landscape-urls'
        used.parent.mkdir(parents=True)
        used.write_text('https://used\n')
        folder = self.root / 'data/devedu.deepin-configs/wallpapers'
        folder.mkdir(parents=True)
        (folder / 'same.jpg').write_bytes(JPEG + b'same')
        self.downloads = {'https://used': JPEG + b'used', 'https://same': JPEG + b'same'}
        self.assertEqual(self.manager(source('https://used', 'https://same')).run(), 1)
        self.assertEqual(self.desktop.calls, [])
        self.assertIn('https://same', used.read_text())

    def test_failed_downloads_do_not_touch_the_desktop(self):
        self.downloads = {'https://html': b'<html>'}
        self.assertEqual(self.manager(source('https://html', 'https://missing')).run(), 1)
        self.assertEqual(self.desktop.calls, [])

    def test_migration_moves_only_deepwin_files_not_in_use(self):
        legacy = self.pictures / 'Wallpapers'
        legacy.mkdir(parents=True)
        for name in ('unsplash-photo-1-20260101.jpg', 'landscape-20260101.jpg',
                     'unsplash-photo-in-use.jpg', 'minha-foto.jpg', 'deepin-theme.jpg'):
            (legacy / name).write_bytes(JPEG + name.encode())
        self.desktop.current = {'Primary&&1': 'file://' + str(legacy / 'unsplash-photo-in-use.jpg')}
        self.assertEqual(self.manager().migrate(), 2)
        target = self.root / 'data/devedu.deepin-configs/wallpapers'
        self.assertEqual(sorted(path.name for path in target.iterdir()),
                         ['landscape-20260101.jpg', 'unsplash-photo-1-20260101.jpg'])
        self.assertEqual(sorted(path.name for path in legacy.iterdir()),
                         ['deepin-theme.jpg', 'minha-foto.jpg', 'unsplash-photo-in-use.jpg'])

    def test_migration_waits_when_wallpapers_in_use_are_unknown(self):
        legacy = self.pictures / 'Wallpapers'
        legacy.mkdir(parents=True)
        (legacy / 'landscape-1.jpg').write_bytes(JPEG)
        self.desktop.wallpapers = lambda: (_ for _ in ()).throw(RuntimeError('sem DBus'))
        self.assertEqual(self.manager().migrate(), 0)
        self.assertTrue((legacy / 'landscape-1.jpg').exists())

    def test_migration_never_overwrites_existing_target(self):
        legacy = self.pictures / 'Wallpapers'
        legacy.mkdir(parents=True)
        (legacy / 'landscape-1.jpg').write_bytes(JPEG + b'new')
        target = self.root / 'data/devedu.deepin-configs/wallpapers'
        target.mkdir(parents=True)
        (target / 'landscape-1.jpg').write_bytes(JPEG + b'old')
        self.assertEqual(self.manager().migrate(), 0)
        self.assertEqual((target / 'landscape-1.jpg').read_bytes(), JPEG + b'old')

    def test_explicit_url_is_used_even_if_seen_before(self):
        used = self.root / 'state/deepin-wallpaper/used-landscape-urls'
        used.parent.mkdir(parents=True)
        used.write_text('https://x\n')
        self.downloads = {'https://x': JPEG + b'x'}
        self.assertEqual(self.manager().run('https://x'), 0)
        self.assertEqual(len(self.desktop.calls), 4)

    def test_main_rejects_unknown_arguments(self):
        with patch('sys.stderr'):
            self.assertEqual(wallpaper.main(['--bogus']), 2)


class WallpaperScreensTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.screens = WallpaperScreens(config_home=self.temp.name)

    def test_enable_disable_and_restore_absence(self):
        before = self.screens.capture()
        self.assertFalse(self.screens.enabled())
        self.screens.configure(True)
        self.assertTrue(self.screens.enabled())
        self.assertEqual(json.loads(self.screens.path.read_text()), {'format': 1, 'per_screen': True})
        self.screens.configure(False)
        self.assertFalse(self.screens.path.exists())
        self.screens.configure(True)
        self.screens.restore(before)
        self.assertFalse(self.screens.path.exists())

    def test_disable_keeps_other_user_keys(self):
        self.screens.path.parent.mkdir(parents=True)
        self.screens.path.write_text('{"per_screen": true, "nota": "minha"}')
        self.screens.configure(False)
        self.assertEqual(json.loads(self.screens.path.read_text()), {'per_screen': False, 'nota': 'minha'})

    def test_unreadable_file_is_preserved(self):
        self.screens.path.parent.mkdir(parents=True)
        self.screens.path.write_text('{quebrado')
        with self.assertRaises(WallpaperScreensError):
            self.screens.configure(True)
        self.assertEqual(self.screens.path.read_text(), '{quebrado')


if __name__ == '__main__':
    unittest.main()
