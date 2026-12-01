# Smart File Organizer

A beginner-friendly Python application that automatically sorts loose files in a folder into category subfolders based on their file extensions—with a read-only preview mode, duplicate-filename protection, activity logging, and undo support.

## Features

- **Automatic Extension-Based Sorting**: Groups files into `Images`, `Documents`, `Videos`, `Audio`, `Archives`, `Presentations`, and `Others` using rules defined in `config.py`.
- **Read-Only Preview Mode**: Inspect where every file will go before any folders are created or files are moved.
- **Confirmation Prompts**: Asks for explicit `yes/no` confirmation before moving files or undoing changes.
- **Duplicate Filename Protection**: Never overwrites existing files; conflicting filenames are automatically renamed (e.g., `photo (1).jpg`).
- **Safe Folder & Error Handling**: Skips existing subfolders and catches file/permission errors gracefully without stopping the rest of the run.
- **Movement History & Undo**: Records every move in `logs/organizer.log` and `logs/history.json` so you can undo the last organization run.

## Project Structure

```text
Smart_File_Organizer/
├── main.py                  # Interactive CLI menu and user prompts
├── config.py                # File extension-to-category mapping and get_category()
├── organizer.py             # Folder scanning, previewing, and safe file moving
├── logger.py                # Text logging, JSON history, and undo support
├── README.md                # Project documentation
└── tests/
    ├── sample_files/        # Safe dummy files for manual testing
    └── test_organizer.py    # Automated unit tests
```

## Technologies Used

- **Python 3.12** (uses built-in standard library modules only—no third-party packages required)
- `pathlib` — cross-platform file and directory path handling
- `shutil` — safe file moving
- `json` — storing movement history for undo support
- `logging` — writing human-readable activity logs
- `datetime` — timestamping organization runs
- `unittest` & `tempfile` — automated testing

## Installation

1. Make sure **Python 3.12** (or newer) is installed:
   ```bash
   python --version
   ```
2. Open a terminal in the `Smart_File_Organizer` folder. No `pip install` steps are needed because the project uses only Python's built-in libraries.

## Usage

Start the interactive menu by running:

```bash
python main.py
```

You will see four options:

1. **Preview organization** — Enter a folder path (for example, `tests/sample_files`) to see a read-only preview of where each file will be placed.
2. **Organize files** — Enter a folder path, review the planned moves, and type `yes` to confirm moving the files into category folders.
3. **Undo the last organization** — Review the details of your most recent organization run and type `yes` to move those files back to their original locations.
4. **Exit** — Close the program.

### Customizing Categories

To add or change file extensions, edit the `EXTENSION_TO_CATEGORY` dictionary in `config.py`.

## Running Tests

Run the automated test suite from the project root:

```bash
python -m unittest discover -s tests -v
```
## Test Results

All 7 automated tests pass successfully, covering preview safety, duplicate-file handling, error handling, file organization, undo functionality, and confirmation prompts.

## Future Improvements

- Add a graphical user interface (GUI).
- Support custom file categories.
- Add scheduled automatic file organization.

## Author

Spoorthi Valluri

GitHub: https://github.com/spoorthivalluri
