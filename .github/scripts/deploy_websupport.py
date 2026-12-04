"""Deploy the checked website ZIP over SFTP; preserve unrelated hosting files."""

import io
import os
import posixpath
import re
import stat
import sys
from pathlib import PurePosixPath
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.error import HTTPError
from zipfile import ZipFile, ZIP_DEFLATED

HOST = "opravabytov.sk"
ROOT = "/opravabytov.sk/web"
BACKUPS = "/opravabytov.sk/deploy-backups"
BACKUPS_TO_KEEP = 10
BACKUP_NAME = re.compile(r"[0-9]+-[0-9]+\.zip", re.ASCII)
RECOVERY_MARKER = BACKUPS + "/.last-successful-backup"
REDIRECT = b"RewriteRule ^pages/?$ https://opravabytov.sk/ [R=301,L]"


def package_files(path):
    with ZipFile(path) as archive:
        files = {}
        for info in archive.infolist():
            name = info.filename
            parts = PurePosixPath(name).parts
            if name.startswith("/") or ".." in parts or "\\" in name:
                raise ValueError("Unsafe package path")
            if info.is_dir():
                continue
            if stat.S_ISLNK(info.external_attr >> 16):
                raise ValueError("Symlinks are not allowed")
            allowed = (name in {".htaccess", "favicon.ico", "llms.txt", "manifest.json", "robots.txt", "sitemap.xml"}
                       or (len(parts) == 1 and name.endswith(".html"))
                       or (parts and parts[0] in {"assets", "pages", "blogs"}))
            if not allowed or any(p.startswith(".") for p in parts if p != ".htaccess"):
                raise ValueError("Unexpected package file")
            if name in files:
                raise ValueError("Duplicate package file")
            files[name] = archive.read(info)
    if not {".htaccess", "index.html", "404.html", "robots.txt", "sitemap.xml"} <= files.keys():
        raise ValueError("Required website files missing")
    if REDIRECT not in files[".htaccess"]:
        raise ValueError("Required /pages redirect missing")
    return files


def ensure_directory(sftp, path):
    try:
        mode = sftp.lstat(path).st_mode
    except FileNotFoundError:
        ensure_directory(sftp, posixpath.dirname(path))
        sftp.mkdir(path)
        return
    if not stat.S_ISDIR(mode):
        raise ValueError("Deployment path is not a real directory")


def read_existing(sftp, path):
    try:
        mode = sftp.lstat(path).st_mode
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(mode):
        raise ValueError("Refusing to overwrite a non-regular file")
    with sftp.open(path, "rb") as source:
        return source.read()


def write_file(sftp, path, data):
    # SFTP-only hosting: write each file, then verify its complete contents.
    with sftp.open(path, "wb") as target:
        target.write(data)
    with sftp.open(path, "rb") as target:
        if target.read() != data:
            raise RuntimeError("Uploaded file verification failed")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def cleanup_backups(sftp, successful_backup=None):
    """Prune only owned ZIPs after HTTP success, protecting the last recovery point."""
    try:
        try:
            mode = sftp.lstat(BACKUPS).st_mode
        except FileNotFoundError:
            print("Backup retention: no backup directory yet.")
            return
        if not stat.S_ISDIR(mode) or sftp.normalize(BACKUPS) != BACKUPS:
            raise ValueError("Unsafe backup directory")
        marker = read_existing(sftp, RECOVERY_MARKER)
        if successful_backup is not None:
            if not BACKUP_NAME.fullmatch(successful_backup):
                raise ValueError("Invalid backup name")
            # Update the marker only after a successful deployment and HTTP check.
            write_file(sftp, RECOVERY_MARKER, successful_backup.encode("ascii"))
            marker = successful_backup.encode("ascii")
        protected = marker.decode("ascii") if marker is not None else None
        if protected is not None and not BACKUP_NAME.fullmatch(protected):
            raise ValueError("Invalid recovery marker")
        entries = [entry for entry in sftp.listdir_attr(BACKUPS)
                   if BACKUP_NAME.fullmatch(entry.filename) and stat.S_ISREG(entry.st_mode)]
        by_name = {entry.filename: entry for entry in entries}
        if protected is not None and protected not in by_name:
            raise ValueError("Recovery backup missing")
        if len(entries) <= BACKUPS_TO_KEEP:
            print(f"Backup retention: {len(entries)} managed ZIPs; limit {BACKUPS_TO_KEEP}; nothing removed.")
            return
        if protected is None:
            # Legacy backups have no success marker; don't guess which restores the site.
            print("::warning::Backup cleanup skipped: no confirmed recovery marker yet.")
            return
        newest = sorted(entries, key=lambda e: (e.st_mtime, e.filename), reverse=True)
        keep = {protected}
        for entry in newest:
            if len(keep) == BACKUPS_TO_KEEP:
                break
            keep.add(entry.filename)
        removed = 0
        for entry in reversed(newest):
            if entry.filename in keep:
                continue
            path = BACKUPS + "/" + entry.filename
            current = sftp.lstat(path)
            if (not stat.S_ISREG(current.st_mode)
                    or current.st_size != entry.st_size or current.st_mtime != entry.st_mtime):
                raise ValueError("Backup changed during cleanup")
            sftp.remove(path)
            removed += 1
            print("Removed expired deployment backup: " + entry.filename)
        print(f"Backup retention: removed {removed}; kept {len(keep)} including the latest successful recovery backup.")
    except Exception:
        # A retention failure must not roll back an otherwise successful deployment.
        print("::warning::Backup cleanup incomplete or skipped; review backup storage. Website deployment remains successful.")


def smoke_test():
    opener = build_opener(NoRedirect())
    cases = [("https://opravabytov.sk" + p, 200, None) for p in
             ("/", "/rekonstrukcia-bytoveho-jadra.html", "/rekonstrukcia-kupelne.html")]
    cases += [(f"https://{host}{path}", 301, "https://opravabytov.sk/")
              for host in ("opravabytov.sk", "www.opravabytov.sk")
              for path in ("/pages", "/pages/")]
    cases += [(origin + path, 301, "https://opravabytov.sk" + path)
              for origin in ("http://opravabytov.sk", "http://www.opravabytov.sk",
                             "https://www.opravabytov.sk")
              for path in ("/", "/rekonstrukcia-bytoveho-jadra.html",
                           "/rekonstrukcia-kupelne.html", "/robots.txt",
                           "/rekonstrukcia-kupelne.html?utm_source=redirect-check&test=1")]
    for url, expected, location in cases:
        try:
            response = opener.open(Request(url, headers={"User-Agent": "Websupport-deployment-check"}), timeout=20)
        except HTTPError as error:
            response = error
        with response:
            if response.code != expected or (location and response.headers.get("Location") != location):
                raise RuntimeError("Live HTTP verification failed")


def deploy(sftp, files, release, verify=smoke_test):
    # Refuse a wrong/chrooted destination before any write.
    if sftp.normalize(ROOT) != ROOT:
        raise ValueError("Unexpected remote web root")
    for part in ("/opravabytov.sk", ROOT):
        if not stat.S_ISDIR(sftp.lstat(part).st_mode):
            raise ValueError("Remote web root is not a directory")
    if read_existing(sftp, ROOT + "/index.html") is None:
        raise ValueError("Existing site missing at target")
    previous = {}
    for name in sorted(files):
        parent = posixpath.dirname(ROOT + "/" + name)
        # Existing parent paths must not be symlinks.
        while parent != ROOT:
            try:
                if not stat.S_ISDIR(sftp.lstat(parent).st_mode):
                    raise ValueError("Unsafe remote parent")
            except FileNotFoundError:
                pass
            parent = posixpath.dirname(parent)
        previous[name] = read_existing(sftp, ROOT + "/" + name)
    changed = [name for name in files if previous[name] != files[name]]
    if not changed:
        verify()
        print("Website already matches; HTTP checks passed.")
        cleanup_backups(sftp)
        return
    backup = io.BytesIO()
    with ZipFile(backup, "w", ZIP_DEFLATED) as archive:
        for name in changed:
            if previous[name] is not None:
                archive.writestr(name, previous[name])
        archive.writestr("NEW_FILES.txt", "\n".join(n for n in changed if previous[n] is None))
    ensure_directory(sftp, BACKUPS)
    backup_path = BACKUPS + "/" + release + ".zip"
    if read_existing(sftp, backup_path) is not None:
        raise ValueError("Backup already exists")
    write_file(sftp, backup_path, backup.getvalue())
    print("Backup saved outside public web directory: " + backup_path)
    touched = []
    try:
        # Assets first, HTML next, routing configuration last.
        for name in sorted(changed, key=lambda n: (n == ".htaccess", n.endswith(".html"), n)):
            path = ROOT + "/" + name
            ensure_directory(sftp, posixpath.dirname(path))
            touched.append(name)
            write_file(sftp, path, files[name])
        verify()
    except Exception:
        print("Deployment check failed; restoring files changed by this run.")
        failures = []
        for name in reversed(touched):
            try:
                path = ROOT + "/" + name
                if previous[name] is None:
                    sftp.remove(path)
                else:
                    write_file(sftp, path, previous[name])
            except Exception:
                failures.append(name)
        if failures:
            print("Rollback incomplete; use the backup recorded above.")
            raise RuntimeError("Rollback incomplete; restore the recorded backup") from None
        print("Rollback completed.")
        raise RuntimeError("Deployment failed; changed files restored from backup") from None
    print(f"Deployed and verified {len(changed)} files; HTTP checks passed.")
    cleanup_backups(sftp, release + ".zip")


def main():
    import paramiko
    password = os.environ.get("WEBSUPPORT_SFTP_PASSWORD", "")
    if not password:
        raise ValueError("Set the WEBSUPPORT_SFTP_PASSWORD GitHub Actions secret")
    files = package_files("websupport.zip")
    release = os.environ["GITHUB_RUN_ID"] + "-" + os.environ["GITHUB_RUN_ATTEMPT"]
    if not all(c.isdigit() or c == "-" for c in release):
        raise ValueError("Invalid run identifier")
    with paramiko.SSHClient() as client:
        client.load_host_keys(".github/websupport_known_hosts")
        client.connect(HOST, port=22, username="codex.opravabytov.sk.opravabytov.sk",
                       password=password, look_for_keys=False, allow_agent=False,
                       timeout=30, auth_timeout=30, banner_timeout=30)
        with client.open_sftp() as sftp:
            sftp.get_channel().settimeout(60)
            deploy(sftp, files, release)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        # Avoid emitting credentials or server-supplied messages into public logs.
        print(f"Deployment failed ({type(error).__name__}). Check credentials, host key, GEO access and backup status.", file=sys.stderr)
        sys.exit(1)
