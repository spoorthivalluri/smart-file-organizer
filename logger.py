"""Logging and movement-history management for Smart File Organizer.

This module saves two kinds of records inside the ``logs/`` folder:
1. ``organizer.log`` - a human-readable text log of actions and errors.
2. ``history.json`` - a structured list of organization runs so the user
   can safely undo the most recent organization.
"""

from datetime import datetime
import json
import logging
from pathlib import Path
import shutil

# Store logs inside the project directory so we never clutter user folders.
PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_LOG_DIR = PROJECT_ROOT / "logs"
DEFAULT_LOG_FILE = DEFAULT_LOG_DIR / "organizer.log"
DEFAULT_HISTORY_FILE = DEFAULT_LOG_DIR / "history.json"


def get_logger(log_file=DEFAULT_LOG_FILE):
    """Create and return a configured logger that writes to ``log_file``."""
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("smart_file_organizer")
    logger.setLevel(logging.INFO)

    # Avoid adding duplicate handlers if get_logger() is called multiple times.
    resolved_target = str(log_path.resolve())
    has_handler = any(
        isinstance(handler, logging.FileHandler)
        and handler.baseFilename == resolved_target
        for handler in logger.handlers
    )
    if not has_handler:
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


def get_unique_path(path):
    """Return a non-overwriting Path by adding ' (1)', ' (2)', etc. if needed."""
    candidate = Path(path)
    if not candidate.exists():
        return candidate

    counter = 1
    while True:
        new_name = f"{candidate.stem} ({counter}){candidate.suffix}"
        numbered_candidate = candidate.with_name(new_name)
        if not numbered_candidate.exists():
            return numbered_candidate
        counter += 1


def load_history(history_file=DEFAULT_HISTORY_FILE):
    """Load the list of saved organization runs from JSON."""
    history_path = Path(history_file)
    if not history_path.exists():
        return []

    try:
        with history_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def _save_history(runs, history_file=DEFAULT_HISTORY_FILE):
    """Write the list of organization runs back to JSON."""
    history_path = Path(history_file)
    history_path.parent.mkdir(parents=True, exist_ok=True)
    with history_path.open("w", encoding="utf-8") as file:
        json.dump(runs, file, indent=2)


def get_last_run(history_file=DEFAULT_HISTORY_FILE):
    """Return the most recent organization run dictionary, or None if empty."""
    runs = load_history(history_file)
    return runs[-1] if runs else None


def record_organization(
    target_folder,
    moves,
    history_file=DEFAULT_HISTORY_FILE,
    log_file=DEFAULT_LOG_FILE,
):
    """Save a completed organization run to history and the text log.

    Args:
        target_folder: Path of the folder that was organized.
        moves: List of dicts or tuples containing ``source`` and ``destination``.
        history_file: Path to the JSON history file.
        log_file: Path to the text log file.
    """
    if not moves:
        return

    logger = get_logger(log_file)
    serialized_moves = []

    for move in moves:
        source = str(Path(move["source"]))
        destination = str(Path(move["destination"]))
        serialized_moves.append({"source": source, "destination": destination})
        logger.info("MOVED: %s -> %s", source, destination)

    runs = load_history(history_file)
    runs.append(
        {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "target_folder": str(Path(target_folder)),
            "moves": serialized_moves,
        }
    )
    _save_history(runs, history_file)


def _remove_empty_category_folders(folder_paths, target_folder):
    """Remove category folders created during organization if they are now empty."""
    target_resolved = Path(target_folder).resolve()
    for folder in folder_paths:
        try:
            resolved = folder.resolve()
            # Only remove direct/sub folders inside target_folder, never target_folder itself.
            if resolved != target_resolved and folder.is_dir() and not any(folder.iterdir()):
                folder.rmdir()
        except OSError:
            # Ignore folders that are not empty or cannot be removed.
            pass


def undo_last_organization(
    history_file=DEFAULT_HISTORY_FILE,
    log_file=DEFAULT_LOG_FILE,
):
    """Restore files from the most recent organization run back to their original paths.

    Never overwrites existing files: if a file already exists at the original
    location, a numbered suffix is used instead.

    Returns:
        A summary dict with keys: ``success``, ``message``, ``target_folder``,
        ``restored``, ``skipped``, and ``errors``.
    """
    runs = load_history(history_file)
    if not runs:
        return {
            "success": False,
            "message": "No previous organization history found to undo.",
            "target_folder": None,
            "restored": [],
            "skipped": [],
            "errors": [],
        }

    logger = get_logger(log_file)
    last_run = runs.pop()
    target_folder = Path(last_run["target_folder"])
    moves = last_run.get("moves", [])

    restored = []
    skipped = []
    errors = []
    touched_folders = set()

    # Undo in reverse order so everything unwinds cleanly.
    for move in reversed(moves):
        original_path = Path(move["source"])
        current_path = Path(move["destination"])

        if not current_path.exists():
            msg = f"Missing file (skipped): {current_path}"
            skipped.append(msg)
            logger.warning("UNDO SKIPPED: %s", msg)
            continue

        try:
            original_path.parent.mkdir(parents=True, exist_ok=True)
            # Protect any file that may already exist at the original path.
            restore_target = get_unique_path(original_path)
            touched_folders.add(current_path.parent)
            shutil.move(str(current_path), str(restore_target))
            restored.append({"from": current_path, "to": restore_target})
            logger.info("UNDONE: %s -> %s", current_path, restore_target)
        except (OSError, shutil.Error) as exc:
            error_msg = f"Failed to restore {current_path.name}: {exc}"
            errors.append(error_msg)
            logger.error("UNDO ERROR: %s", error_msg)

    _remove_empty_category_folders(touched_folders, target_folder)
    _save_history(runs, history_file)

    return {
        "success": True,
        "message": f"Undo completed for {target_folder}.",
        "target_folder": target_folder,
        "restored": restored,
        "skipped": skipped,
        "errors": errors,
    }
