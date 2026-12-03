# Smart File Organizer

A beginner-friendly Python application that automatically sorts files into category folders based on their file extensions—available as both a **CLI tool** (`main.py`) and a **Streamlit web app** (`app.py`), with read-only previews, duplicate-filename protection, activity logging, and undo support.

## Features

- **Automatic Extension-Based Sorting**: Groups files into `Images`, `Documents`, `Videos`, `Audio`, `Archives`, `Presentations`, and `Others` using rules defined in `config.py`.
- **Streamlit Web Interface (`app.py`)**: Upload multiple files in your browser, inspect a preview table (filename, extension, destination category), organize into category folders, and download the organized result as a `.zip` archive without accessing your local filesystem.
- **Interactive CLI (`main.py`)**: Preview changes read-only, confirm before moving local files, and undo the last organization run using `logs/history.json`.
- **Duplicate Filename Protection**: Never overwrites existing files; conflicting filenames are automatically renamed (e.g., `photo (1).jpg`).
- **Safe Folder & Error Handling**: Skips existing subfolders and catches file/permission errors gracefully without stopping the rest of the run.
- **Movement History & Logging**: Records CLI moves in `logs/organizer.log` and `logs/history.json`.

## Project Structure

```text
Smart_File_Organizer/
├── app.py                   # Streamlit web interface (upload, preview, ZIP download)
├── main.py                  # Interactive CLI menu and user prompts
├── config.py                # File extension-to-category mapping and get_category()
├── organizer.py             # Folder scanning, previewing, and safe file moving
├── logger.py                # Text logging, JSON history, and undo support
├── requirements.txt         # Web app dependencies (Streamlit)
├── README.md                # Project documentation
└── tests/
    ├── sample_files/        # Safe dummy files for manual testing
    ├── test_organizer.py    # Automated CLI/core unit tests
    └── test_app.py          # Automated web helper unit tests
```

## Technologies Used

- **Python 3.12**
- **Streamlit** — interactive web interface (`app.py`)
- **Python Standard Library** (`pathlib`, `shutil`, `zipfile`, `json`, `logging`, `datetime`, `tempfile`, `unittest`)

## Installation

1. Make sure **Python 3.12** (or newer) is installed:
   ```bash
   python --version
   ```
2. *(Optional — only needed for the Streamlit web interface)* Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
   The CLI application (`main.py`) uses only Python's built-in libraries.

## Usage

### Option A: Streamlit Web App

Start the local web server:

```bash
streamlit run app.py
```

1. Upload one or more files in the browser.
2. Inspect the **Organization Preview** table (Filename, Extension, Destination Category, ZIP Destination).
3. Click **Organize Files** to sort them into category folders and generate a ZIP archive.
4. Click **Download Organized ZIP** to save `organized_files.zip`.

### Option B: CLI Application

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

All 10 automated tests pass successfully, covering CLI preview safety, duplicate-file handling, error handling, file organization, undo functionality, confirmation prompts, and Streamlit web preview/ZIP packaging.

## Future Improvements

- Add a graphical user interface (GUI).
- Support custom file categories.
- Add scheduled automatic file organization.

## Author

Spoorthi Valluri

GitHub: https://github.com/spoorthivalluri
