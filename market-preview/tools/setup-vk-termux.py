#!/usr/bin/env python3
"""Configure MANA VK locally on Termux; never commit or print credentials."""
import getpass
import json
import os
import re
import shutil
import tempfile
import time
from pathlib import Path

os.umask(0o077)
home = Path.home()
app = home / "gid-cloud/mana/market-preview"
source = app / "mana_vk.py"
config = home / ".config/mana/vk.json"
keys = ("MANA_VK_GROUP_ID", "MANA_VK_GROUP_TOKEN", "MANA_VK_WALL_USER_TOKEN", "MANA_VK_CALLBACK_SECRET", "MANA_VK_CONFIRMATION_CODE")
marker = "# MANA_LOCAL_VK_CONFIG_V1"
if not source.is_file() or not (app / "server.py").is_file():
    raise SystemExit("STOP: MANA source not found at " + str(app))
code = source.read_text(encoding="utf-8")
if marker not in code:
    anchor = re.search(r"^GROUP\s*=\s*os\.getenv\(['\"]MANA_VK_GROUP_ID['\"].*$", code, re.M)
    if not anchor:
        raise SystemExit("STOP: unsupported mana_vk.py; no changes made")
    patch = """# MANA_LOCAL_VK_CONFIG_V1
from pathlib import Path as _ManaPath
_mana_vk_config = _ManaPath.home() / '.config/mana/vk.json'
if _mana_vk_config.is_file():
    _mana_vk_values = json.loads(_mana_vk_config.read_text(encoding='utf-8'))
    for _mana_vk_key in ('MANA_VK_GROUP_ID','MANA_VK_GROUP_TOKEN','MANA_VK_WALL_USER_TOKEN','MANA_VK_CALLBACK_SECRET','MANA_VK_CONFIRMATION_CODE'):
        if isinstance(_mana_vk_values.get(_mana_vk_key), str) and _mana_vk_values[_mana_vk_key]:
            os.environ[_mana_vk_key] = _mana_vk_values[_mana_vk_key]
"""
    code = code[:anchor.start()] + patch + code[anchor.start():]
compile(code, str(source), "exec")
existing = json.loads(config.read_text()) if config.exists() else {}
if not isinstance(existing, dict):
    raise SystemExit("STOP: invalid existing configuration")
values = {k: v for k, v in existing.items() if k in keys and isinstance(v, str) and v}
values["MANA_VK_GROUP_ID"] = "238336738"
print("MANA VK setup. Input is hidden. Enter skips optional fields or keeps an existing value.")
for k in keys[1:]:
    value = getpass.getpass(k + (": " if k == keys[1] else " (optional): ")).strip()
    if value:
        values[k] = value
if not values.get(keys[1]):
    raise SystemExit("STOP: group token required; no changes made")
def atomic_write(path, data, mode):
    fd, tmp = tempfile.mkstemp(prefix=".mana-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
config.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
config.parent.chmod(0o700)
backup_dir = home / ".config/mana/backups"
backup_dir.mkdir(mode=0o700, exist_ok=True)
if code != source.read_text(encoding="utf-8"):
    shutil.copy2(source, backup_dir / ("mana_vk.py." + str(time.time_ns())))
atomic_write(config, json.dumps(values), 0o600)
if code != source.read_text(encoding="utf-8"):
    atomic_write(source, code, source.stat().st_mode & 0o777)
print("MANA VK CONFIG: OK")
for k in keys:
    print(k + ": " + ("SET" if values.get(k) else "MISSING"))
print("Restart MANA from GID Cloud. No publication was sent.")
