import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from deploy_websupport import ROOT, BACKUPS, REDIRECT, deploy, package_files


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
