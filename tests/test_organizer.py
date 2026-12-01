"""Automated tests for Smart File Organizer."""

from io import StringIO
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from config import get_category
from logger import get_last_run, undo_last_organization
import main as cli_main
from organizer import organize_folder, plan_organization


SAMPLE_FILENAMES = [
    "photo.jpg",
    "document.pdf",
    "notes.txt",
    "video.mp4",
    "song.mp3",
    "archive.zip",
    "presentation.pptx",
    "unknown.xyz",
]


class TestSmartFileOrganizer(unittest.TestCase):
    """Test preview, organization, duplicate safety, error handling, undo, and CLI."""

    def setUp(self):
        """Create a temporary workspace with sample files and isolated log files."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.target = self.root / "sample_folder"
        self.target.mkdir()

        for filename in SAMPLE_FILENAMES:
            (self.target / filename).write_text(f"content of {filename}", encoding="utf-8")

        self.log_dir = self.root / "logs"
        self.history_file = self.log_dir / "history.json"
        self.log_file = self.log_dir / "organizer.log"

    def tearDown(self):
        """Clean up temporary files and close logger handlers if attached."""
        import logging

        logger = logging.getLogger("smart_file_organizer")
        for handler in list(logger.handlers):
            handler.close()
            logger.removeHandler(handler)
        self.temp_dir.cleanup()

    def test_preview_is_completely_read_only(self):
        """Preview should plan all categories without creating folders or moving files."""
        plan = plan_organization(self.target)

        self.assertEqual(len(plan["planned_moves"]), len(SAMPLE_FILENAMES))
        self.assertEqual(plan["skipped_folders"], [])
        self.assertEqual(plan["errors"], [])

        # Confirm nothing was created or moved on disk.
        self.assertFalse(self.log_dir.exists())
        for filename in SAMPLE_FILENAMES:
            self.assertTrue((self.target / filename).is_file())
            category = get_category(Path(filename).suffix)
            self.assertFalse((self.target / category).exists())

    def test_organize_skips_subfolders_and_moves_files(self):
        """Organize should move loose files by category and leave subfolders untouched."""
        existing_subfolder = self.target / "MyProjects"
        existing_subfolder.mkdir()
        nested_file = existing_subfolder / "keep_me.txt"
        nested_file.write_text("do not move", encoding="utf-8")

        result = organize_folder(
            self.target,
            history_file=self.history_file,
            log_file=self.log_file,
        )

        self.assertEqual(len(result["moved"]), len(SAMPLE_FILENAMES))
        self.assertEqual(result["skipped_folders"], [existing_subfolder])
        self.assertEqual(result["errors"], [])

        # Verify expected category destinations.
        self.assertTrue((self.target / "Images" / "photo.jpg").is_file())
        self.assertTrue((self.target / "Documents" / "document.pdf").is_file())
        self.assertTrue((self.target / "Documents" / "notes.txt").is_file())
        self.assertTrue((self.target / "Videos" / "video.mp4").is_file())
        self.assertTrue((self.target / "Audio" / "song.mp3").is_file())
        self.assertTrue((self.target / "Archives" / "archive.zip").is_file())
        self.assertTrue((self.target / "Presentations" / "presentation.pptx").is_file())
        self.assertTrue((self.target / "Others" / "unknown.xyz").is_file())

        # Subfolder and its contents must remain untouched.
        self.assertTrue(nested_file.is_file())
        self.assertEqual(nested_file.read_text(encoding="utf-8"), "do not move")

        # History and log should be saved.
        last_run = get_last_run(self.history_file)
        self.assertIsNotNone(last_run)
        self.assertEqual(len(last_run["moves"]), len(SAMPLE_FILENAMES))
        self.assertTrue(self.log_file.is_file())

    def test_duplicate_filename_never_overwrites(self):
        """Existing destination files must be preserved by renaming incoming duplicates."""
        images_dir = self.target / "Images"
        images_dir.mkdir()
        existing_photo = images_dir / "photo.jpg"
        existing_photo.write_text("original image", encoding="utf-8")

        result = organize_folder(
            self.target,
            history_file=self.history_file,
            log_file=self.log_file,
        )

        self.assertEqual(result["errors"], [])
        self.assertEqual(existing_photo.read_text(encoding="utf-8"), "original image")

        renamed_photo = images_dir / "photo (1).jpg"
        self.assertTrue(renamed_photo.is_file())
        self.assertEqual(
            renamed_photo.read_text(encoding="utf-8"),
            "content of photo.jpg",
        )

    def test_undo_restores_files_without_overwriting(self):
        """Undo should move files back and avoid overwriting newer files at source."""
        organize_folder(
            self.target,
            history_file=self.history_file,
            log_file=self.log_file,
        )

        # Simulate a new file placed at the original location before undo.
        new_photo = self.target / "photo.jpg"
        new_photo.write_text("brand new photo", encoding="utf-8")

        undo_result = undo_last_organization(
            history_file=self.history_file,
            log_file=self.log_file,
        )

        self.assertTrue(undo_result["success"])
        self.assertEqual(len(undo_result["restored"]), len(SAMPLE_FILENAMES))
        self.assertEqual(undo_result["errors"], [])

        # Existing new photo must not be overwritten.
        self.assertEqual(new_photo.read_text(encoding="utf-8"), "brand new photo")
        self.assertTrue((self.target / "photo (1).jpg").is_file())
        self.assertEqual(
            (self.target / "photo (1).jpg").read_text(encoding="utf-8"),
            "content of photo.jpg",
        )

        # Other files are back at their exact original paths and empty category folders removed.
        self.assertTrue((self.target / "document.pdf").is_file())
        self.assertFalse((self.target / "Documents").exists())
        self.assertIsNone(get_last_run(self.history_file))

    def test_invalid_folder_raises_clear_errors(self):
        """Non-existent paths and file paths should raise appropriate exceptions."""
        with self.assertRaises(FileNotFoundError):
            plan_organization(self.root / "does_not_exist")

        with self.assertRaises(NotADirectoryError):
            plan_organization(self.target / "photo.jpg")

        with self.assertRaises(ValueError):
            plan_organization("   ")

    def test_move_error_is_handled_safely(self):
        """An error moving one file should be reported without stopping other files."""
        real_move = shutil.move

        def flaky_move(src, dst):
            if Path(src).name == "video.mp4":
                raise PermissionError("Simulated locked file")
            return real_move(src, dst)

        with patch("organizer.shutil.move", side_effect=flaky_move):
            result = organize_folder(
                self.target,
                history_file=self.history_file,
                log_file=self.log_file,
            )

        self.assertEqual(len(result["errors"]), 1)
        self.assertIn("video.mp4", result["errors"][0])
        self.assertTrue((self.target / "video.mp4").is_file())
        self.assertEqual(len(result["moved"]), len(SAMPLE_FILENAMES) - 1)

    def test_cli_requires_confirmation_before_moving(self):
        """Menu option 2 must cancel cleanly when user answers 'no'."""
        user_inputs = ["2", str(self.target), "no", "4"]
        with patch("builtins.input", side_effect=user_inputs), patch(
            "sys.stdout", new_callable=StringIO
        ) as fake_out:
            cli_main.main()

        output = fake_out.getvalue()
        self.assertIn("Organization cancelled", output)
        for filename in SAMPLE_FILENAMES:
            self.assertTrue((self.target / filename).is_file())


if __name__ == "__main__":
    unittest.main()

