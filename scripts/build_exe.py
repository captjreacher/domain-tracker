import hashlib
import platform
import shutil
import subprocess
import sys
from pathlib import Path


def sha256sum(path: Path) -> str:
    """Return SHA256 checksum of the given file."""
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    dist_root = repo_root / 'dist'
    os_name = {
        'Windows': 'windows',
        'Darwin': 'macos',
        'Linux': 'linux',
    }.get(platform.system(), platform.system().lower())
    build_dir = dist_root / os_name
    build_dir.mkdir(parents=True, exist_ok=True)

    exe_name = 'dotcomseekr.exe' if platform.system() == 'Windows' else 'dotcomseekr'

    cmd = [
        sys.executable,
        '-m',
        'PyInstaller',
        '--onefile',
        '--name', 'dotcomseekr',
        'dotcomseekr_gui.py',
        '--distpath', str(build_dir),
    ]
    subprocess.check_call(cmd, cwd=repo_root)

    assets = [
        'config.json',
        'dotcomseekr logo.ico',
        'Picture1.ico',
        'backend_logic.py',
        'config_utils.py',
        'email_sender.py',
        'settings_window.py',
        'help_window.py',
        'print_window.py',
    ]

    for name in assets:
        src = repo_root / name
        if src.exists():
            shutil.copy(src, build_dir / src.name)

    exe_path = build_dir / exe_name
    checksum = sha256sum(exe_path)
    with open(exe_path.with_suffix(exe_path.suffix + '.sha256'), 'w', encoding='utf-8') as fh:
        fh.write(f"{checksum}  {exe_path.name}\n")


if __name__ == '__main__':
    main()
