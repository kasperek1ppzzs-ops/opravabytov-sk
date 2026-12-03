import tempfile
import os
import stat
import unittest
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

from deploy_websupport import (ROOT, BACKUPS, REDIRECT, RECOVERY_MARKER,
                              cleanup_backups, deploy, package_files)


class LocalSFTP:
    """Filesystem-backed substitute for SFTP, with an injectable partial write."""
    def __init__(self, base):
        self.base = Path(base)
        self.fail_once = None
        self.writes = 0

    def path(self, remote):
        return self.base / remote.lstrip("/")

    def normalize(self, path):
        return path

    def lstat(self, path):
        return self.path(path).lstat()

    def mkdir(self, path):
        self.path(path).mkdir()

    def listdir_attr(self, path):
        return [SimpleNamespace(filename=p.name, st_mode=p.lstat().st_mode,
                                st_size=p.lstat().st_size, st_mtime=p.lstat().st_mtime)
                for p in self.path(path).iterdir()]

    def open(self, path, mode):
        if "w" in mode:
            self.writes += 1
            if self.fail_once == path:
                self.fail_once = None
                self.path(path).write_bytes(b"partial upload")
                raise OSError("simulated interrupted transfer")
        return self.path(path).open(mode)

    def remove(self, path):
        self.path(path).unlink()


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.sftp = LocalSFTP(self.temp.name)
        self.sftp.path(ROOT).mkdir(parents=True)
        self.sftp.path(ROOT + "/index.html").write_bytes(b"original page")
        self.sftp.path(ROOT + "/.htaccess").write_bytes(b"original rules")
        self.sftp.path(ROOT + "/unrelated.txt").write_bytes(b"keep")
        self.files = {"index.html": b"new page", ".htaccess": REDIRECT, "assets/new.css": b"new asset"}

    def test_success_and_idempotency(self):
        deploy(self.sftp, self.files, "1-1", verify=lambda: None)
        self.assertEqual(self.sftp.path(ROOT + "/.htaccess").read_bytes(), REDIRECT)
        self.assertEqual(self.sftp.path(ROOT + "/unrelated.txt").read_bytes(), b"keep")
        with ZipFile(self.sftp.path(BACKUPS + "/1-1.zip")) as backup:
            self.assertEqual(backup.read("index.html"), b"original page")
            self.assertIn(b"assets/new.css", backup.read("NEW_FILES.txt"))
        writes = self.sftp.writes
        deploy(self.sftp, self.files, "1-2", verify=lambda: None)
        self.assertEqual(self.sftp.writes, writes)

    def seed_backups(self, count=13):
        self.sftp.path(BACKUPS).mkdir(exist_ok=True)
        for number in range(1, count + 1):
            path = self.sftp.path(f"{BACKUPS}/{number}-1.zip")
            with ZipFile(path, "w") as archive:
                archive.writestr("index.html", f"version {number}")
            os.utime(path, (number, number))

    def test_retention_keeps_ten_and_protects_older_recovery_point(self):
        self.seed_backups()
        self.sftp.path(RECOVERY_MARKER).write_text("1-1.zip")
        manual = self.sftp.path(BACKUPS + "/manual.zip")
        manual.write_bytes(b"manual backup")
        self.sftp.path(BACKUPS + "/999-1.zip").mkdir()
        cleanup_backups(self.sftp)
        actual = {p.name for p in self.sftp.path(BACKUPS).glob('[0-9]*.zip') if p.is_file()}
        self.assertEqual(actual, {"1-1.zip"} | {f"{n}-1.zip" for n in range(5, 14)})
        self.assertEqual(manual.read_bytes(), b"manual backup")
        with ZipFile(self.sftp.path(BACKUPS + "/1-1.zip")) as backup:
            self.assertEqual(backup.read("index.html"), b"version 1")

    def test_retention_without_marker_keeps_legacy_backups(self):
        self.seed_backups()
        cleanup_backups(self.sftp)
        self.assertEqual(len(list(self.sftp.path(BACKUPS).glob('*.zip'))), 13)

    def test_retention_invalid_marker_does_not_delete(self):
        self.seed_backups()
        for marker in ("../escape.zip", "999-9.zip"):
            self.sftp.path(RECOVERY_MARKER).write_text(marker)
            cleanup_backups(self.sftp)
            self.assertEqual(len(list(self.sftp.path(BACKUPS).glob('*.zip'))), 13)

    def test_failed_deployment_never_prunes_or_changes_marker(self):
        self.seed_backups()
        self.sftp.path(RECOVERY_MARKER).write_text("1-1.zip")
        def failed_check():
            raise RuntimeError("HTTP failed")
        with self.assertRaises(RuntimeError):
            deploy(self.sftp, self.files, "20-1", verify=failed_check)
        self.assertEqual(len(list(self.sftp.path(BACKUPS).glob('*.zip'))), 14)
        self.assertEqual(self.sftp.path(RECOVERY_MARKER).read_text(), "1-1.zip")
        self.assert_original()

    def test_successful_deployment_updates_marker_and_prunes(self):
        self.seed_backups()
        deploy(self.sftp, self.files, "20-1", verify=lambda: None)
        self.assertEqual(self.sftp.path(RECOVERY_MARKER).read_text(), "20-1.zip")
        self.assertEqual(len(list(self.sftp.path(BACKUPS).glob('*.zip'))), 10)
        with ZipFile(self.sftp.path(BACKUPS + "/20-1.zip")) as backup:
            self.assertEqual(backup.read("index.html"), b"original page")

    def test_failed_no_change_http_check_does_not_prune(self):
        self.seed_backups()
        self.sftp.path(RECOVERY_MARKER).write_text("1-1.zip")
        with self.assertRaises(RuntimeError):
            deploy(self.sftp, {"index.html": b"original page"}, "20-1",
                   verify=lambda: (_ for _ in ()).throw(RuntimeError("HTTP failed")))
        self.assertEqual(len(list(self.sftp.path(BACKUPS).glob('*.zip'))), 13)

    def test_unsafe_backup_directory_does_not_delete(self):
        self.seed_backups()
        self.sftp.path(RECOVERY_MARKER).write_text("1-1.zip")
        self.sftp.normalize = lambda path: "/unexpected"
        cleanup_backups(self.sftp)
        self.assertEqual(len(list(self.sftp.path(BACKUPS).glob('*.zip'))), 13)

    def test_symbolic_link_entry_is_ignored(self):
        self.seed_backups()
        self.sftp.path(RECOVERY_MARKER).write_text("1-1.zip")
        listed = self.sftp.listdir_attr(BACKUPS)
        listed.append(SimpleNamespace(filename="999-9.zip", st_mode=stat.S_IFLNK,
                                      st_size=1, st_mtime=100))
        self.sftp.listdir_attr = lambda path: listed
        removed = []
        self.sftp.remove = removed.append
        cleanup_backups(self.sftp)
        self.assertEqual(set(removed), {BACKUPS + f"/{n}-1.zip" for n in (2, 3, 4)})

    def test_cleanup_failure_does_not_undo_successful_deployment(self):
        self.seed_backups()
        def refuse_delete(path):
            raise OSError("delete denied")
        self.sftp.remove = refuse_delete
        deploy(self.sftp, self.files, "20-1", verify=lambda: None)
        self.assertEqual(self.sftp.path(ROOT + "/index.html").read_bytes(), b"new page")
        self.assertEqual(self.sftp.path(RECOVERY_MARKER).read_text(), "20-1.zip")
        self.assertTrue(self.sftp.path(BACKUPS + "/20-1.zip").is_file())

    def test_partial_transfer_rolls_back(self):
        self.sftp.fail_once = ROOT + "/index.html"
        with self.assertRaises(RuntimeError):
            deploy(self.sftp, self.files, "2-1", verify=lambda: None)
        self.assert_original()

    def test_failed_live_check_rolls_back(self):
        def failed_check():
            raise RuntimeError("HTTP failed")
        with self.assertRaises(RuntimeError):
            deploy(self.sftp, self.files, "3-1", verify=failed_check)
        self.assert_original()

    def assert_original(self):
        self.assertEqual(self.sftp.path(ROOT + "/index.html").read_bytes(), b"original page")
        self.assertEqual(self.sftp.path(ROOT + "/.htaccess").read_bytes(), b"original rules")
        self.assertFalse(self.sftp.path(ROOT + "/assets/new.css").exists())
        self.assertEqual(self.sftp.path(ROOT + "/unrelated.txt").read_bytes(), b"keep")

    def test_backup_failure_prevents_site_changes(self):
        self.sftp.fail_once = BACKUPS + "/4-1.zip"
        with self.assertRaises(OSError):
            deploy(self.sftp, self.files, "4-1", verify=lambda: None)
        self.assert_original()

    def test_wrong_root_rejected(self):
        self.sftp.normalize = lambda path: "/wrong/web"
        with self.assertRaises(ValueError):
            deploy(self.sftp, self.files, "5-1", verify=lambda: None)
        self.assertEqual(self.sftp.writes, 0)

    def test_archive_rejects_traversal_and_missing_redirect(self):
        archive_path = Path(self.temp.name) / "test.zip"
        for bad_name in ("../escape", ".github/workflows/test.yml", "assets/../../escape"):
            with ZipFile(archive_path, "w") as archive:
                archive.writestr(bad_name, b"bad")
            with self.assertRaises(ValueError):
                package_files(archive_path)
        with ZipFile(archive_path, "w") as archive:
            for name in ("index.html", "404.html", "robots.txt", "sitemap.xml", ".htaccess"):
                archive.writestr(name, b"missing redirect")
        with self.assertRaises(ValueError):
            package_files(archive_path)


if __name__ == "__main__":
    unittest.main()
