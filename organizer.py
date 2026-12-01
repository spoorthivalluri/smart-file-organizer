"""Core file-organizing logic for Smart File Organizer."""

from pathlib import Path
import shutil

from config import get_category
from logger import (
    DEFAULT_HISTORY_FILE,
    DEFAULT_LOG_FILE,
    get_logger,
    get_unique_path,
    record_organization,
)


def validate_folder(folder_path):
    """Validate and return a resolved Path for an existing directory."""
    if folder_path is None:
        raise ValueError("Folder path cannot be empty.")

    cleaned = str(folder_path).strip().strip('"').strip("'")
    if not cleaned:
        raise ValueError("Folder path cannot be empty.")

    path = Path(cleaned).expanduser().resolve()
    if not path.exists():
        raise FileNotFoundError(f"Folder does not exist: {path}")
    if not path.is_dir():
        raise NotADirectoryError(f"Path is not a folder: {path}")

    return path


def _reserve_unique_destination(destination, reserved_paths):
    """Find a unique destination Path without overwriting disk files or planned paths."""
    candidate = destination
    counter = 1
    while candidate.exists() or candidate in reserved_paths:
        new_name = f"{destination.stem} ({counter}){destination.suffix}"
        candidate = destination.with_name(new_name)
        counter += 1

    reserved_paths.add(candidate)
    return candidate


def plan_organization(folder_path):
    """Scan ``folder_path`` and build an organization plan without modifying files.

    This function is completely read-only and safe to run as a preview.

    Returns:
        A dict with keys:
        - ``target_folder``: Resolved Path of the scanned folder.
        - ``planned_moves``: List of dicts with ``source``, ``destination``,
          ``category``, and ``renamed``.
        - ``skipped_folders``: List of subfolder Paths that were skipped.
        - ``errors``: List of error messages encountered while scanning.
    """
    target = validate_folder(folder_path)
    planned_moves = []
    skipped_folders = []
    errors = []
    reserved_paths = set()

    # Sort items alphabetically so previews and moves happen in a predictable order.
    items = sorted(target.iterdir(), key=lambda entry: entry.name.lower())

    for item in items:
        try:
            # Skip subfolders so we do not disturb already organized directories.
            if item.is_dir():
                skipped_folders.append(item)
                continue

            if not item.is_file():
                continue

            category = get_category(item.suffix)
            category_folder = target / category
            desired_destination = category_folder / item.name
            safe_destination = _reserve_unique_destination(
                desired_destination, reserved_paths
            )

            planned_moves.append(
                {
                    "source": item,
                    "destination": safe_destination,
                    "category": category,
                    "renamed": safe_destination.name != item.name,
                }
            )
        except OSError as exc:
            errors.append(f"Could not inspect {item.name}: {exc}")

    return {
        "target_folder": target,
        "planned_moves": planned_moves,
        "skipped_folders": skipped_folders,
        "errors": errors,
    }


def organize_folder(
    folder_path,
    history_file=DEFAULT_HISTORY_FILE,
    log_file=DEFAULT_LOG_FILE,
):
    """Organize files in ``folder_path`` into category subfolders.

    Creates category folders automatically, avoids overwriting duplicate
    filenames, skips subfolders, and records moved files for undo support.

    Returns:
        A summary dict with keys: ``target_folder``, ``moved``,
        ``skipped_folders``, and ``errors``.
    """
    plan = plan_organization(folder_path)
    target = plan["target_folder"]
    planned_moves = plan["planned_moves"]
    skipped_folders = plan["skipped_folders"]
    errors = list(plan["errors"])

    if not planned_moves:
        return {
            "target_folder": target,
            "moved": [],
            "skipped_folders": skipped_folders,
            "errors": errors,
        }

    logger = get_logger(log_file)
    for err in errors:
        logger.error("SCAN ERROR: %s", err)

    moved = []
    for item_plan in planned_moves:
        source = item_plan["source"]
        desired_destination = item_plan["destination"]
        category = item_plan["category"]

        try:
            # Create the category folder only when we actually have a file for it.
            desired_destination.parent.mkdir(parents=True, exist_ok=True)
            # Re-check on disk right before moving to guarantee no file is overwritten.
            final_destination = get_unique_path(desired_destination)

            shutil.move(str(source), str(final_destination))
            moved.append(
                {
                    "source": source,
                    "destination": final_destination,
                    "category": category,
                    "renamed": final_destination.name != source.name,
                }
            )
        except (OSError, shutil.Error) as exc:
            error_msg = f"Could not move {source.name}: {exc}"
            errors.append(error_msg)
            logger.error("MOVE ERROR: %s", error_msg)

    record_organization(
        target_folder=target,
        moves=moved,
        history_file=history_file,
        log_file=log_file,
    )

    return {
        "target_folder": target,
        "moved": moved,
        "skipped_folders": skipped_folders,
        "errors": errors,
    }
