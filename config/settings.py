import json
import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]


def get_settings_path():
    override = os.environ.get("APEX_POS_SETTINGS_PATH")
    if override:
        return Path(override).expanduser().resolve()
    return ROOT_DIR / "config" / "settings.json"


CONFIG_PATH = get_settings_path()

DEFAULT_SETTINGS = {
    "business_name": "Apex POS",
    "database_path": "database/apex_pos.db",
    "language": "es",
    "theme": "light",
    "ticket_size": "80",
    "backup_path": "backups",
    "iva_enabled": False,
    "iva_rate": 16.0,
}


def load_settings():
    settings_path = get_settings_path()
    if not settings_path.exists():
        save_settings(DEFAULT_SETTINGS)
        return DEFAULT_SETTINGS.copy()

    try:
        data = json.loads(settings_path.read_text(encoding="utf-8"))
        merged = DEFAULT_SETTINGS.copy()
        merged.update(data)
        return merged
    except (json.JSONDecodeError, OSError):
        return DEFAULT_SETTINGS.copy()


def save_settings(settings):
    settings_path = get_settings_path()
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    settings_path.write_text(json.dumps(settings, indent=2, ensure_ascii=False), encoding="utf-8")
    return settings


def get_database_path():
    override = os.environ.get("APEX_POS_DATABASE_PATH")
    if override:
        path = Path(override).expanduser()
        if not path.is_absolute():
            return str((ROOT_DIR / path).resolve())
        return str(path.resolve())

    settings = load_settings()
    db_path = settings.get("database_path", "database/apex_pos.db")
    if not Path(db_path).is_absolute():
        return str((ROOT_DIR / db_path).resolve())
    return str(Path(db_path).resolve())
