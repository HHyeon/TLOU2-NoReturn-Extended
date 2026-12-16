"""Offline tests. Set NRE_TEST_GAME to also compare real builds without installing."""
import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import main
from no_return_percent import SIEGE, package
from profile_build import BASE, ROSTERS, TIMER, TITLE, HUD, build, settings


EXPECTED = {
    BASE: 'ef900fece1e335136e0cb5b533f693f8d165746672ca6912e6811ee42068dd22',
    ROSTERS: 'c0213080e0cb615c69d14ddf978731cbf3a07727b80ee951cec308165c4aad20',
    TIMER: '9bb5e5c6a35d5233bef60ce182efba23bd524acbd0e79acd5de866dba443349f',
    TITLE: 'bd51662c42ed89a59353f497e389674c5cd354a0d63a1395b2624bb6514f018d',
    HUD: 'c225a2eb364880e9a88b4eb63aaeb6675be900f0b143f20ce947c744afceff46',
}


def fake_build(game, folder, percent, factor, title, hud):
    folder.mkdir(exist_ok=True)
    files = {}
    for name in EXPECTED:
        if (name==TITLE and not title) or (name==HUD and not hud):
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

    def test_hud_only_for_five_waves(self):
        for pct, enabled in ((25,False),(50,True),(75,True),(100,False)):
            with self.subTest(percent=pct):
                main.run('install',self.game,percent=pct,title=False)
                self.assertEqual((self.active/HUD).exists(),enabled)
                self.assertEqual(main.inspect(self.active)['hud'],enabled)
                main.run('verify',self.game)

    def test_upgrade_from_pre_hud_manifest(self):
        main.run('install',self.game,hud=False)
        path = self.active/main.MANIFEST
        info = json.loads(path.read_text())
        del info['hud']
        path.write_text(json.dumps(info))
        main.run('verify',self.game)
        main.run('install',self.game)
        self.assertTrue((self.active/HUD).exists())
        main.run('install',self.game,hud=False)
        self.assertEqual(main.inspect(self.active)['files'],info['files'])

    def test_hud_conflict_and_opt_out(self):
        self.mods.mkdir()
        other = self.mods/'other-hud.psarc'
        other.write_bytes(package({},{main.HUD_RESOURCE:b'custom'}))
        with self.assertRaisesRegex(ValueError,'Conflicting HUD'):
            main.run('install',self.game)
        main.run('install',self.game,hud=False)
        main.run('verify',self.game)
        self.assertFalse((self.active/HUD).exists())
        self.assertTrue(other.is_file())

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
        def local_build(unused, folder, percent, factor, title, hud):
            return build(game,folder,percent,factor,title,hud)
        with patch.object(main,'build',side_effect=local_build):
            main.run('install',self.game)
            self.assertEqual(main.inspect(self.active)['files'],EXPECTED)
            main.run('verify',self.game)
            main.run('uninstall',self.game)
            self.assertFalse(self.active.exists())
        custom = build(game,self.game/'custom',100,'0.5',False)
        self.assertEqual(set(custom),{BASE,ROSTERS,TIMER})
        self.assertNotEqual(custom[TIMER],EXPECTED[TIMER])
        original_hud = build(game,self.game/'opt-out',50,'0.5',True,False)
        self.assertEqual(original_hud,{k:v for k,v in EXPECTED.items() if k!=HUD})


if __name__ == '__main__':
    unittest.main()
