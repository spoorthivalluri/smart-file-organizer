"""Streamlit web interface for Smart File Organizer.

Reuses the existing categorization and organizing modules while operating
exclusively on user-uploaded files inside an isolated temporary workspace.
Never accesses or modifies files on the visitor's local computer.
"""

from collections import defaultdict
from io import BytesIO
import logging
from pathlib import Path
import tempfile
import zipfile

import streamlit as st

from config import EXTENSION_TO_CATEGORY, get_category
from logger import get_unique_path
from organizer import organize_folder


def format_file_size(size_bytes):
    """Return a human-readable file size string."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes / (1024 * 1024):.2f} MB"


def _sanitize_filename(raw_name):
    """Strip any directory components from an uploaded filename."""
    cleaned = Path(raw_name).name.strip()
    return cleaned or "unnamed_file"


def _build_category_reference():
    """Group configured extensions by category name for sidebar display."""
    grouped = defaultdict(list)
    for ext, category in EXTENSION_TO_CATEGORY.items():
        grouped[category].append(ext)
    return dict(sorted(grouped.items()))


def build_preview_rows(uploaded_files):
    """Build preview table rows for uploaded files without writing to disk.

    Args:
        uploaded_files: Sequence of objects with ``name`` and optional ``size``
            (or ``getvalue()``) attributes.

    Returns:
        A list of dicts containing ``Filename``, ``Extension``,
        ``Destination Category``, ``Planned Path``, and ``Duplicate Protected``.
    """
    if not uploaded_files:
        return []

    rows = []
    reserved_paths = set()

    for uploaded_file in uploaded_files:
        safe_name = _sanitize_filename(uploaded_file.name)
        file_path = Path(safe_name)
        extension = file_path.suffix.lower()
        category = get_category(extension)

        # Simulate duplicate protection matching organizer.py behavior.
        candidate = Path(category) / safe_name
        counter = 1
        while candidate in reserved_paths:
            numbered_name = f"{file_path.stem} ({counter}){file_path.suffix}"
            candidate = Path(category) / numbered_name
            counter += 1
        reserved_paths.add(candidate)

        rows.append(
            {
                "Filename": safe_name,
                "Extension": extension if extension else "(none)",
                "Destination Category": category,
                "Planned Path": candidate.as_posix(),
                "Duplicate Protected": candidate.name != safe_name,
            }
        )

    return rows


def _close_temp_log_handlers(temp_log_path):
    """Close and detach any file handler pointing to the temporary log file."""
    logger = logging.getLogger("smart_file_organizer")
    resolved_target = str(Path(temp_log_path).resolve())
    for handler in list(logger.handlers):
        if (
            isinstance(handler, logging.FileHandler)
            and handler.baseFilename == resolved_target
        ):
            handler.close()
            logger.removeHandler(handler)


def organize_uploaded_files_to_zip(uploaded_files):
    """Organize uploaded files into category folders and package them as a ZIP.

    Uses an isolated temporary directory on the server and returns an in-memory
    ZIP archive along with a summary of the organized files.
    """
    if not uploaded_files:
        raise ValueError("Please upload at least one file before organizing.")

    with tempfile.TemporaryDirectory() as temp_dir:
        temp_root = Path(temp_dir)
        staging_dir = temp_root / "staging"
        staging_dir.mkdir(parents=True, exist_ok=True)
        temp_history = temp_root / "history.json"
        temp_log = temp_root / "organizer.log"

        try:
            # Stage each uploaded file using duplicate-safe names before organizing.
            for uploaded_file in uploaded_files:
                safe_name = _sanitize_filename(uploaded_file.name)
                staged_path = get_unique_path(staging_dir / safe_name)
                staged_path.write_bytes(uploaded_file.getvalue())

            result = organize_folder(
                staging_dir,
                history_file=temp_history,
                log_file=temp_log,
            )
        finally:
            # Release Windows file lock so TemporaryDirectory cleans up cleanly.
            _close_temp_log_handlers(temp_log)

        if result["errors"] and not result["moved"]:
            raise RuntimeError("; ".join(result["errors"]))

        zip_buffer = BytesIO()
        category_counts = defaultdict(int)
        organized_entries = []

        with zipfile.ZipFile(
            zip_buffer, mode="w", compression=zipfile.ZIP_DEFLATED
        ) as archive:
            for moved_item in result["moved"]:
                dest_path = moved_item["destination"]
                category = moved_item["category"]
                relative_path = dest_path.relative_to(staging_dir).as_posix()
                archive.write(dest_path, arcname=relative_path)
                category_counts[category] += 1
                organized_entries.append(
                    {
                        "Filename": dest_path.name,
                        "Category": category,
                        "ZIP Path": relative_path,
                    }
                )

        zip_buffer.seek(0)
        return {
            "zip_bytes": zip_buffer.getvalue(),
            "total_files": len(organized_entries),
            "category_counts": dict(sorted(category_counts.items())),
            "organized_entries": organized_entries,
            "errors": result["errors"],
        }


def _get_upload_signature(uploaded_files):
    """Create a lightweight signature to detect when the uploaded file list changes."""
    return tuple(
        (f.name, getattr(f, "size", None), getattr(f, "file_id", None))
        for f in uploaded_files
    )


def render_sidebar():
    """Render project information and supported file categories in the sidebar."""
    with st.sidebar:
        st.header("Supported Categories")
        st.caption(
            "Files are sorted automatically using the rules in `config.py`. "
            "Any unrecognized extension is placed in **Others**."
        )

        for category, extensions in _build_category_reference().items():
            ext_list = ", ".join(extensions)
            st.markdown(f"**{category}**  \n`{ext_list}`")

        st.divider()
        st.subheader("How It Works")
        st.markdown(
            "1. Upload one or more files.\n"
            "2. Review the preview table.\n"
            "3. Click **Organize Files**.\n"
            "4. Download your organized ZIP archive."
        )
        st.caption(
            "Privacy note: Uploaded files are processed only inside a temporary "
            "session workspace. Your local folders are never accessed."
        )


def main():
    """Render the Streamlit Smart File Organizer web application."""
    st.set_page_config(
        page_title="Smart File Organizer",
        page_icon="🗂️",
        layout="wide",
    )

    render_sidebar()

    st.title("🗂️ Smart File Organizer")
    st.write(
        "Upload multiple files, preview how they will be categorized, and download "
        "a neatly organized ZIP archive with duplicate filename protection."
    )

    uploaded_files = st.file_uploader(
        "Choose files to organize",
        accept_multiple_files=True,
        help="Select one or more files of any type. Unsupported extensions go to 'Others'.",
    )

    if not uploaded_files:
        st.session_state.pop("organized_result", None)
        st.session_state.pop("upload_signature", None)
        st.info(
            "Upload one or more files above to see a live preview of their "
            "destination folders."
        )
        return

    current_signature = _get_upload_signature(uploaded_files)
    if st.session_state.get("upload_signature") != current_signature:
        st.session_state["upload_signature"] = current_signature
        st.session_state.pop("organized_result", None)

    preview_rows = build_preview_rows(uploaded_files)
    unique_categories = len({row["Destination Category"] for row in preview_rows})
    duplicate_count = sum(1 for row in preview_rows if row["Duplicate Protected"])
    total_size = sum(getattr(f, "size", len(f.getvalue())) for f in uploaded_files)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Uploaded Files", len(preview_rows))
    col2.metric("Target Categories", unique_categories)
    col3.metric("Duplicates Protected", duplicate_count)
    col4.metric("Total Size", format_file_size(total_size))

    st.subheader("Organization Preview")
    display_rows = [
        {
            "Filename": row["Filename"],
            "Extension": row["Extension"],
            "Destination Category": row["Destination Category"],
            "ZIP Destination": row["Planned Path"],
        }
        for row in preview_rows
    ]
    st.dataframe(display_rows, width="stretch", hide_index=True)

    if duplicate_count > 0:
        st.warning(
            f"{duplicate_count} duplicate filename(s) detected. They will be "
            "automatically renamed (for example, `file (1).ext`) so nothing is overwritten."
        )

    if st.button("Organize Files", type="primary"):
        try:
            st.session_state["organized_result"] = organize_uploaded_files_to_zip(
                uploaded_files
            )
        except Exception as exc:
            st.session_state.pop("organized_result", None)
            st.error(f"Could not organize files: {exc}")

    organized_result = st.session_state.get("organized_result")
    if organized_result:
        if organized_result["errors"]:
            st.warning(
                "Some files had issues: " + "; ".join(organized_result["errors"])
            )

        st.success(
            f"Successfully organized {organized_result['total_files']} file(s) "
            f"into {len(organized_result['category_counts'])} category folder(s)."
        )

        with st.expander("View Organized Folder Breakdown", expanded=False):
            for category, count in organized_result["category_counts"].items():
                st.write(f"- **{category}/**: {count} file(s)")

        st.download_button(
            label="Download Organized ZIP",
            data=organized_result["zip_bytes"],
            file_name="organized_files.zip",
            mime="application/zip",
            type="primary",
        )


if __name__ == "__main__":
    main()

