"""Automated tests for the Streamlit web app helper functions."""

from dataclasses import dataclass
from io import BytesIO
import unittest
import zipfile

from app import build_preview_rows, organize_uploaded_files_to_zip


@dataclass
class FakeUploadedFile:
    """Lightweight stand-in for Streamlit's UploadedFile in unit tests."""

    name: str
    content: bytes

    @property
    def size(self):
        return len(self.content)

    def getvalue(self):
        return self.content


class TestStreamlitAppHelpers(unittest.TestCase):
    """Verify preview generation, duplicate protection, and ZIP output."""

    def test_empty_upload_returns_empty_preview_and_raises_on_organize(self):
        """Empty uploads should be handled safely without crashing."""
        self.assertEqual(build_preview_rows([]), [])
        with self.assertRaises(ValueError):
            organize_uploaded_files_to_zip([])

    def test_preview_and_zip_categorization_including_unsupported_and_no_ext(self):
        """Uploaded files should be categorized into folders inside the ZIP."""
        files = [
            FakeUploadedFile("photo.JPG", b"img-bytes"),
            FakeUploadedFile("report.pdf", b"pdf-bytes"),
            FakeUploadedFile("unknown.xyz", b"xyz-bytes"),
            FakeUploadedFile("README", b"readme-bytes"),
            FakeUploadedFile("empty.txt", b""),
        ]

        preview = build_preview_rows(files)
        self.assertEqual(len(preview), 5)
        self.assertEqual(preview[0]["Destination Category"], "Images")
        self.assertEqual(preview[1]["Destination Category"], "Documents")
        self.assertEqual(preview[2]["Destination Category"], "Others")
        self.assertEqual(preview[3]["Extension"], "(none)")
        self.assertEqual(preview[3]["Destination Category"], "Others")
        self.assertEqual(preview[4]["Destination Category"], "Documents")

        result = organize_uploaded_files_to_zip(files)
        self.assertEqual(result["total_files"], 5)
        self.assertEqual(result["errors"], [])

        with zipfile.ZipFile(BytesIO(result["zip_bytes"]), "r") as zf:
            names = set(zf.namelist())
            self.assertEqual(
                names,
                {
                    "Images/photo.JPG",
                    "Documents/report.pdf",
                    "Documents/empty.txt",
                    "Others/unknown.xyz",
                    "Others/README",
                },
            )
            self.assertEqual(zf.read("Images/photo.JPG"), b"img-bytes")
            self.assertEqual(zf.read("Documents/empty.txt"), b"")

    def test_duplicate_filenames_are_protected_in_preview_and_zip(self):
        """Duplicate uploaded filenames must both be preserved without overwriting."""
        files = [
            FakeUploadedFile("photo.jpg", b"first-photo"),
            FakeUploadedFile("photo.jpg", b"second-photo"),
        ]

        preview = build_preview_rows(files)
        self.assertFalse(preview[0]["Duplicate Protected"])
        self.assertTrue(preview[1]["Duplicate Protected"])
        self.assertEqual(preview[0]["Planned Path"], "Images/photo.jpg")
        self.assertEqual(preview[1]["Planned Path"], "Images/photo (1).jpg")

        result = organize_uploaded_files_to_zip(files)
        with zipfile.ZipFile(BytesIO(result["zip_bytes"]), "r") as zf:
            names = set(zf.namelist())
            self.assertEqual(names, {"Images/photo.jpg", "Images/photo (1).jpg"})
            self.assertEqual(zf.read("Images/photo.jpg"), b"first-photo")
            self.assertEqual(zf.read("Images/photo (1).jpg"), b"second-photo")


if __name__ == "__main__":
    unittest.main()

