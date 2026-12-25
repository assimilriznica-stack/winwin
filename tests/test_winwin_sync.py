import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class WinWinSyncTest(unittest.TestCase):
    def setUp(self):
        (ROOT / 'build').mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / 'build')
        self.base = Path(self.temp.name)
        self.remote = self.base / 'remote.git'
        self.seed = self.base / 'seed'
        self.linux = self.base / 'linux'
        self.windows = self.base / 'windows'
        subprocess.run(['git', 'init', '--bare', '--initial-branch=main', str(self.remote)], check=True, capture_output=True)
        subprocess.run(['git', 'init', '--initial-branch=main', str(self.seed)], check=True, capture_output=True)
        self.configure_user(self.seed)
        (self.seed / 'app.txt').write_text('početak\n', encoding='utf-8')
        self.git(self.seed, 'add', '-A')
        self.git(self.seed, 'commit', '-m', 'Početno stanje')
        self.git(self.seed, 'remote', 'add', 'origin', str(self.remote))
        self.git(self.seed, 'push', '-u', 'origin', 'main')
        for clone in (self.linux, self.windows):
            subprocess.run(['git', 'clone', str(self.remote), str(clone)], check=True, capture_output=True)
            self.configure_user(clone)

    def tearDown(self):
        self.temp.cleanup()

    def configure_user(self, repo):
        self.git(repo, 'config', 'user.name', 'WinWin Test')
        self.git(repo, 'config', 'user.email', 'winwin-test@localhost')

    def git(self, repo, *args, check=True):
        return subprocess.run(
            ['git', '-C', str(repo), *args],
            check=check,
            capture_output=True,
            text=True,
            encoding='utf-8',
        )

    def assert_conflict_is_safe(self, local, other, run_launcher):
        (other / 'app.txt').write_text('udaljena izmena\n', encoding='utf-8')
        self.git(other, 'add', '-A')
        self.git(other, 'commit', '-m', 'Udaljena izmena')
        self.git(other, 'push', 'origin', 'main')
        (local / 'app.txt').write_text('lokalna izmena\n', encoding='utf-8')

        result = run_launcher()

        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual((local / 'app.txt').read_text(encoding='utf-8'), 'lokalna izmena\n')
        remote_text = subprocess.run(
            ['git', '--git-dir', str(self.remote), 'show', 'main:app.txt'],
            check=True, capture_output=True, text=True, encoding='utf-8',
        ).stdout
        self.assertEqual(remote_text, 'udaljena izmena\n')
        self.assertFalse((local / '.git' / 'rebase-merge').exists())
        self.assertFalse((local / '.git' / 'rebase-apply').exists())
        self.assertEqual(self.git(local, 'status', '--short').stdout, '')

    def run_windows_launcher(self):
        return subprocess.run(
            [
                'powershell.exe', '-NoLogo', '-NoProfile', '-ExecutionPolicy', 'Bypass',
                '-File', str(ROOT / 'Sinhronizuj-WinWin.ps1'),
                '-RepoPath', str(self.windows), '-RemoteUrl', str(self.remote),
            ],
            capture_output=True,
            text=True,
            encoding='utf-8',
        )

    def run_linux_launcher(self):
        env = os.environ.copy()
        env['WINWIN_REPO'] = self.linux.as_posix()
        env['WINWIN_REMOTE'] = str(self.remote) if os.name == 'nt' else self.remote.as_posix()
        return subprocess.run(
            ['bash', (ROOT / 'Sinhronizuj-WinWin.sh').as_posix()],
            env=env,
            capture_output=True,
            text=True,
            encoding='utf-8',
        )

    @unittest.skipUnless(os.name == 'nt', 'Windows pokretač')
    def test_windows_launcher_syncs_uncommitted_changes_in_both_directions(self):
        (self.linux / 'app.txt').write_text('izmena sa Linuxa\n', encoding='utf-8')
        (self.linux / 'linux.txt').write_text('novo sa Linuxa\n', encoding='utf-8')
        self.git(self.linux, 'add', '-A')
        self.git(self.linux, 'commit', '-m', 'Linux izmena')
        self.git(self.linux, 'push', 'origin', 'main')

        result = self.run_windows_launcher()

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual((self.windows / 'app.txt').read_text(encoding='utf-8'), 'izmena sa Linuxa\n')
        self.assertEqual((self.windows / 'linux.txt').read_text(encoding='utf-8'), 'novo sa Linuxa\n')

        (self.windows / 'app.txt').write_text('izmena sa Windowsa\n', encoding='utf-8')
        (self.windows / 'windows.txt').write_text('novo sa Windowsa\n', encoding='utf-8')
        result = self.run_windows_launcher()

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.git(self.linux, 'pull', '--ff-only', 'origin', 'main')
        self.assertEqual((self.linux / 'app.txt').read_text(encoding='utf-8'), 'izmena sa Windowsa\n')
        self.assertEqual((self.linux / 'windows.txt').read_text(encoding='utf-8'), 'novo sa Windowsa\n')
        windows_head = self.git(self.windows, 'rev-parse', 'HEAD').stdout.strip()
        remote_head = subprocess.run(
            ['git', '--git-dir', str(self.remote), 'rev-parse', 'main'],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
        self.assertEqual(windows_head, remote_head)

    @unittest.skipUnless(os.name == 'nt', 'Windows CMD pokretač')
    def test_windows_cmd_wrapper_runs_sync(self):
        result = subprocess.run(
            [
                'cmd.exe', '/c', str(ROOT / 'Sinhronizuj-WinWin-Windows.cmd'),
                '-RepoPath', str(self.windows), '-RemoteUrl', str(self.remote),
            ],
            input='\r\n',
            capture_output=True,
            text=True,
            encoding='utf-8',
        )

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    @unittest.skipUnless(shutil.which('bash'), 'Bash je potreban za Linux pokretač')
    def test_linux_launcher_syncs_uncommitted_changes_in_both_directions(self):
        (self.linux / 'app.txt').write_text('izmena sa Linuxa\n', encoding='utf-8')
        (self.linux / 'linux.txt').write_text('novo sa Linuxa\n', encoding='utf-8')
        result = self.run_linux_launcher()

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.git(self.windows, 'pull', '--ff-only', 'origin', 'main')
        self.assertEqual((self.windows / 'app.txt').read_text(encoding='utf-8'), 'izmena sa Linuxa\n')
        self.assertEqual((self.windows / 'linux.txt').read_text(encoding='utf-8'), 'novo sa Linuxa\n')

        (self.windows / 'app.txt').write_text('izmena sa Windowsa\n', encoding='utf-8')
        (self.windows / 'windows.txt').write_text('novo sa Windowsa\n', encoding='utf-8')
        self.git(self.windows, 'add', '-A')
        self.git(self.windows, 'commit', '-m', 'Windows izmena')
        self.git(self.windows, 'push', 'origin', 'main')
        result = self.run_linux_launcher()

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual((self.linux / 'app.txt').read_text(encoding='utf-8'), 'izmena sa Windowsa\n')
        self.assertEqual((self.linux / 'windows.txt').read_text(encoding='utf-8'), 'novo sa Windowsa\n')
        linux_head = self.git(self.linux, 'rev-parse', 'HEAD').stdout.strip()
        remote_head = subprocess.run(
            ['git', '--git-dir', str(self.remote), 'rev-parse', 'main'],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
        self.assertEqual(linux_head, remote_head)

    @unittest.skipUnless(os.name == 'nt', 'Windows pokretač')
    def test_windows_launcher_clones_missing_repository(self):
        self.windows = self.base / 'missing-windows'

        result = self.run_windows_launcher()

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual((self.windows / 'app.txt').read_text(encoding='utf-8'), 'početak\n')

    @unittest.skipUnless(shutil.which('bash'), 'Bash je potreban za Linux pokretač')
    def test_linux_launcher_clones_missing_repository(self):
        self.linux = self.base / 'missing-linux'

        result = self.run_linux_launcher()

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual((self.linux / 'app.txt').read_text(encoding='utf-8'), 'početak\n')

    @unittest.skipUnless(os.name == 'nt', 'Windows pokretač')
    def test_windows_launcher_preserves_local_work_on_conflict(self):
        self.assert_conflict_is_safe(self.windows, self.linux, self.run_windows_launcher)

    @unittest.skipUnless(shutil.which('bash'), 'Bash je potreban za Linux pokretač')
    def test_linux_launcher_preserves_local_work_on_conflict(self):
        self.assert_conflict_is_safe(self.linux, self.windows, self.run_linux_launcher)


if __name__ == '__main__':
    unittest.main()
