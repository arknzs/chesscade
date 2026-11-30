"""Publish a completed package and retain the three most recent older versions."""
import msilib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = {"Chesscade.exe", "Chesscade-Setup.msi"}


def package_version(folder):
    if {p.name for p in folder.iterdir()} not in (FILES, FILES | {"Chesscade-Setup.exe"}):
        raise ValueError(f"Unexpected package contents: {folder}")
    db = msilib.OpenDatabase(str(folder / "Chesscade-Setup.msi"), msilib.MSIDBOPEN_READONLY)
    view = db.OpenView("SELECT `Value` FROM `Property` WHERE `Property`='ProductVersion'")
    view.Execute(None)
    version = view.Fetch().GetString(1)
    view.Close()
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError(f"Invalid package version: {version}")
    return version


def discard(folder):
    package_version(folder)
    for artifact in folder.iterdir():
        artifact.unlink()
    folder.rmdir()


def publish(root):
    latest, legacy = root / "latest", root / "legacy"
    incoming, previous = root / "build/package", root / "build/previous-package"
    version = package_version(incoming)
    legacy.mkdir(exist_ok=True)

    def archive_previous():
        old = package_version(previous)
        dest = legacy / old
        if old == package_version(latest) or dest.exists():
            discard(previous)
        else:
            previous.rename(dest)

    if previous.exists():
        if latest.exists():
            archive_previous()
        else:
            previous.rename(latest)
    if latest.exists():
        latest.rename(previous)
    try:
        incoming.rename(latest)
    except OSError:
        if previous.exists():
            previous.rename(latest)
        raise
    if previous.exists():
        archive_previous()
    archives = sorted((p for p in legacy.iterdir() if p.is_dir() and re.fullmatch(r"\d+\.\d+\.\d+", p.name)),
                      key=lambda p: tuple(map(int,p.name.split("."))), reverse=True)
    kept = 0
    for folder in archives:
        if folder.name == version or kept >= 3:
            discard(folder)
        else:
            kept += 1


if __name__ == "__main__":
    publish(ROOT)
