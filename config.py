"""Configuration for mapping file extensions to folder categories."""

# This dictionary acts like a lookup table.
# Each key (on the left) is a lowercase file extension.
# Each value (on the right) is the folder name where that file type belongs.
EXTENSION_TO_CATEGORY = {
    # Images
    ".jpg": "Images",
    ".jpeg": "Images",
    ".png": "Images",
    ".gif": "Images",
    # Documents
    ".pdf": "Documents",
    ".docx": "Documents",
    ".doc": "Documents",
    ".txt": "Documents",
    # Videos
    ".mp4": "Videos",
    ".mkv": "Videos",
    ".avi": "Videos",
    # Audio
    ".mp3": "Audio",
    ".wav": "Audio",
    # Archives
    ".zip": "Archives",
    ".rar": "Archives",
    ".7z": "Archives",
    # Presentations
    ".pptx": "Presentations",
    ".ppt": "Presentations",
}


def get_category(extension):
    """Return the category folder name for a given file extension."""
    # Convert the extension to lowercase so ".JPG" and ".jpg" match the same rule.
    # .strip() removes any accidental extra spaces around the text.
    normalized_ext = extension.strip().lower()

    # If someone passes "jpg" without a dot, add the leading "." so it still matches.
    if normalized_ext and not normalized_ext.startswith("."):
        normalized_ext = f".{normalized_ext}"

    # .get(key, default) looks up the extension in our dictionary.
    # If the extension isn't found, it safely returns "Others" instead of crashing.
    return EXTENSION_TO_CATEGORY.get(normalized_ext, "Others")
