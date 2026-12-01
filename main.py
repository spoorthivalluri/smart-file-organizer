"""Command-line menu for Smart File Organizer."""

from logger import get_last_run, undo_last_organization
from organizer import organize_folder, plan_organization


def print_menu():
    """Display the main menu options to the user."""
    print("\n=== Smart File Organizer ===")
    print("1. Preview organization")
    print("2. Organize files")
    print("3. Undo the last organization")
    print("4. Exit")


def ask_folder_path():
    """Prompt the user to enter a folder path."""
    return input("Enter the folder path (for example, tests/sample_files): ").strip()


def ask_confirmation(prompt):
    """Ask a yes/no question and return True only for 'y' or 'yes'."""
    answer = input(f"{prompt} (yes/no): ").strip().lower()
    return answer in {"y", "yes"}


def print_plan(plan, heading="Preview"):
    """Print the list of planned file moves without modifying any files."""
    target = plan["target_folder"]
    planned_moves = plan["planned_moves"]
    skipped_folders = plan["skipped_folders"]
    errors = plan["errors"]

    print(f"\n--- {heading}: {target} ---")
    if not planned_moves:
        print("No loose files found to organize.")
    else:
        for item in planned_moves:
            source_name = item["source"].name
            dest_rel = f"{item['category']}/{item['destination'].name}"
            note = " [renamed to avoid overwrite]" if item["renamed"] else ""
            print(f"  {source_name} -> {dest_rel}{note}")

    print(f"Files to organize: {len(planned_moves)}")
    print(f"Subfolders skipped: {len(skipped_folders)}")

    if errors:
        print("Warnings/Errors while scanning:")
        for error in errors:
            print(f"  - {error}")


def handle_preview():
    """Run a read-only preview of how files in a folder would be organized."""
    folder_path = ask_folder_path()
    try:
        plan = plan_organization(folder_path)
    except (ValueError, FileNotFoundError, NotADirectoryError, OSError) as exc:
        print(f"\nError: {exc}")
        return

    print_plan(plan, heading="Preview (Read-Only)")


def handle_organize():
    """Preview changes, require confirmation, and then organize the folder."""
    folder_path = ask_folder_path()
    try:
        plan = plan_organization(folder_path)
    except (ValueError, FileNotFoundError, NotADirectoryError, OSError) as exc:
        print(f"\nError: {exc}")
        return

    print_plan(plan, heading="Planned Organization")
    if not plan["planned_moves"]:
        return

    if not ask_confirmation("\nAre you sure you want to move these files?"):
        print("Organization cancelled. No files were moved.")
        return

    result = organize_folder(plan["target_folder"])
    print(f"\nDone! Moved {len(result['moved'])} file(s).")
    if result["skipped_folders"]:
        print(f"Skipped {len(result['skipped_folders'])} subfolder(s).")
    if result["errors"]:
        print("Some files could not be moved:")
        for error in result["errors"]:
            print(f"  - {error}")


def handle_undo():
    """Show the last organization run, require confirmation, and undo it."""
    last_run = get_last_run()
    if not last_run:
        print("\nNothing to undo. No previous organization history was found.")
        return

    target = last_run.get("target_folder", "Unknown folder")
    move_count = len(last_run.get("moves", []))
    timestamp = last_run.get("timestamp", "Unknown time")

    print("\n--- Last Organization ---")
    print(f"Folder:    {target}")
    print(f"Timestamp: {timestamp}")
    print(f"Files:     {move_count}")

    if not ask_confirmation("\nAre you sure you want to undo this organization?"):
        print("Undo cancelled. No files were moved.")
        return

    result = undo_last_organization()
    print(f"\n{result['message']}")
    print(f"Files restored: {len(result['restored'])}")

    if result["skipped"]:
        print("Skipped items:")
        for item in result["skipped"]:
            print(f"  - {item}")

    if result["errors"]:
        print("Errors during undo:")
        for error in result["errors"]:
            print(f"  - {error}")


def main():
    """Run the interactive menu loop."""
    while True:
        print_menu()
        choice = input("Choose an option (1-4): ").strip()

        if choice == "1":
            handle_preview()
        elif choice == "2":
            handle_organize()
        elif choice == "3":
            handle_undo()
        elif choice == "4":
            print("\nGoodbye!")
            break
        else:
            print("\nInvalid choice. Please enter 1, 2, 3, or 4.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n\nExiting Smart File Organizer.")
