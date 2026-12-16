"""Offline tests. Set NRE_TEST_GAME to also compare real builds without installing."""
import contextlib
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import main
from no_return_percent import SIEGE, package
from profile_build import BASE, ROSTERS, TIMER, TITLE, build, settings


EXPECTED = {
    BASE: 'ef900fece1e335136e0cb5b533f693f8d165746672ca6912e6811ee42068dd22',
    ROSTERS: 'c0213080e0cb615c69d14ddf978731cbf3a07727b80ee951cec308165c4aad20',
    TIMER: '9bb5e5c6a35d5233bef60ce182efba23bd524acbd0e79acd5de866dba443349f',
    TITLE: 'bd51662c42ed89a59353f497e389674c5cd354a0d63a1395b2624bb6514f018d',
}


def fake_build(game, folder, percent, factor, title):
    folder.mkdir(exist_ok=True)
    files = {}
    for name in EXPECTED:
        if name==TITLE and not title:
            continue
        contents = f'{name}-{percent}-{factor}'.encode()
        (folder/name).write_bytes(contents)
        files[name] = main.hashlib.sha256(contents).hexdigest()
    return files


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.game = Path(tmp.name)/'테스트 Game'
        self.game.mkdir()
        self.mods = self.game/'mods'
        self.active = self.mods/main.NAME
        for name in ('winmm.dll','endure_and_survive.asi','tlou-ii.exe'):
            (self.game/name).touch()
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        stack.enter_context(patch.object(main,'build',side_effect=fake_build))
        self.closed = stack.enter_context(patch.object(main,'require_closed'))

    def test_settings(self):
        self.assertEqual(settings(50,'0.5'),(5,25))
        self.assertEqual(settings(100,'0'),(6,0))
        for args in [(0,'1'),(-1,'1'),(50,'-1'),(99999,'1')]:
            with self.assertRaises(ValueError):
                settings(*args)

    def test_cycle(self):
        main.run('install',self.game)
        main.run('verify',self.game)
        main.run('install',self.game)
        self.assertFalse((self.game/'NoReturnExtended-backups').exists())
        main.run('install',self.game,percent=75,title=False)
        self.assertFalse((self.active/TITLE).exists())
        main.run('verify',self.game)
        main.run('uninstall',self.game)
        self.assertFalse(self.active.exists())
        backups = self.game/'NoReturnExtended-backups'
        self.assertEqual(sorted(main.inspect(p)['percent'] for p in backups.iterdir()),[50,75])
        self.assertTrue((self.game/'winmm.dll').exists())

    def test_no_overwrite(self):
        main.run('install',self.game)
        (self.active/BASE).write_bytes(b'changed')
        for action in ('install','verify','uninstall'):
            with self.assertRaisesRegex(ValueError,'File changed'):
                main.run(action,self.game)
        self.assertEqual((self.active/BASE).read_bytes(),b'changed')

    def test_conflicting_archive(self):
        self.mods.mkdir()
        other = self.mods/'other.psarc'
        other.write_bytes(package({SIEGE:b'test'}))
        with self.assertRaisesRegex(ValueError,'Conflicting archive'):
            main.run('install',self.game)
        self.assertFalse(self.active.exists())

    def test_running(self):
        self.closed.side_effect = ValueError('running')
        with self.assertRaisesRegex(ValueError,'running'):
            main.run('install',self.game)
        self.assertFalse(self.active.exists())

    def test_rollback(self):
        main.run('install',self.game)
        original = Path.rename
        def fail_activation(path, target):
            if path.parent.name.startswith('nre-stage-'):
                raise OSError('interrupted activation')
            return original(path,target)
        with patch.object(Path,'rename',fail_activation), self.assertRaises(OSError):
            main.run('install',self.game,percent=75)
        self.assertEqual(main.inspect(self.active)['percent'],50)

    @unittest.skipUnless(os.getenv('NRE_TEST_GAME'),'requires local Steam game files')
    def test_real_files(self):
        game = Path(os.environ['NRE_TEST_GAME'])
        # Only the archive reader sees the actual game path. Installation
        # and recovery run inside the temporary directory with loader stubs.
        def local_build(unused, folder, percent, factor, title):
            return build(game,folder,percent,factor,title)
        with patch.object(main,'build',side_effect=local_build):
            main.run('install',self.game)
            self.assertEqual(main.inspect(self.active)['files'],EXPECTED)
            main.run('verify',self.game)
            main.run('uninstall',self.game)
            self.assertFalse(self.active.exists())
        custom = build(game,self.game/'custom',75,'0.5',False)
        self.assertEqual(set(custom),{BASE,ROSTERS,TIMER})
        self.assertNotEqual(custom[TIMER],EXPECTED[TIMER])


if __name__ == '__main__':
    unittest.main()
