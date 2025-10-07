"""
File Organizer Example

This example demonstrates using fs.el to automatically organize files
in a directory by their extensions.

Features:
- Scans a directory for files
- Groups files by extension
- Creates subdirectories for each file type
- Moves files to appropriate folders
- Generates a report of organized files
"""

from el.stdlib.fs import fs
import sys


def organize_directory(source_dir: str, dry_run: bool = True):
    """
    Organize files in a directory by extension.

    Args:
        source_dir: Directory to organize
        dry_run: If True, only print what would be done (don't actually move files)
    """
    print(f"📁 Organizing directory: {source_dir}\n")

    # Check if directory exists
    if not fs.exists(source_dir):
        print(f"❌ Error: Directory '{source_dir}' does not exist!")
        return

    if not fs.is_dir(source_dir):
        print(f"❌ Error: '{source_dir}' is not a directory!")
        return

    # Get all files in the directory
    items = fs.listdir(source_dir)

    # Group files by extension
    files_by_ext = {}
    total_files = 0

    for item in items:
        item_path = fs.join(source_dir, item)

        # Skip directories
        if fs.is_dir(item_path):
            continue

        # Get file extension
        ext = fs.ext(item)
        if not ext:
            ext = "no_extension"
        else:
            ext = ext[1:]  # Remove leading dot

        # Add to group
        if ext not in files_by_ext:
            files_by_ext[ext] = []

        files_by_ext[ext].append(item)
        total_files += 1

    # Print summary
    print(f"Found {total_files} files in {len(files_by_ext)} categories:\n")

    for ext, files in sorted(files_by_ext.items()):
        print(f"  📄 .{ext}: {len(files)} files")

    print()

    # Organize files
    if dry_run:
        print("🔍 DRY RUN - No files will be moved\n")
    else:
        print("✅ Moving files...\n")

    moved_count = 0

    for ext, files in sorted(files_by_ext.items()):
        # Create subdirectory for this extension
        ext_dir = fs.join(source_dir, f"{ext}_files")

        if not dry_run:
            if not fs.exists(ext_dir):
                fs.mkdir(ext_dir)
                print(f"📂 Created directory: {ext_dir}")
        else:
            print(f"📂 Would create directory: {ext_dir}")

        # Move files
        for file in files:
            src = fs.join(source_dir, file)
            dst = fs.join(ext_dir, file)

            if not dry_run:
                fs.move(src, dst)
                print(f"   ➡️  Moved: {file}")
            else:
                print(f"   ➡️  Would move: {file}")

            moved_count += 1

        print()

    # Final summary
    print("=" * 60)
    if dry_run:
        print(f"✨ Would organize {moved_count} files into {len(files_by_ext)} folders")
        print("\nTo actually move files, run with --execute flag")
    else:
        print(f"✨ Successfully organized {moved_count} files into {len(files_by_ext)} folders")


def create_sample_files(demo_dir: str):
    """Create sample files for demonstration."""
    print(f"Creating sample files in {demo_dir}...\n")

    # Create directory
    fs.mkdir(demo_dir, parents=True)

    # Create various file types
    files_to_create = [
        ("document1.txt", "This is a text document"),
        ("document2.txt", "Another text file"),
        ("report.docx", "Binary document content"),
        ("data1.json", '{"key": "value"}'),
        ("data2.json", '{"name": "test"}'),
        ("image1.png", "PNG image data"),
        ("image2.jpg", "JPEG image data"),
        ("script.py", "print('Hello')"),
        ("styles.css", "body { margin: 0; }"),
        ("index.html", "<html><body>Hello</body></html>"),
        ("archive.zip", "ZIP archive data"),
        ("readme", "File without extension"),
    ]

    for filename, content in files_to_create:
        path = fs.join(demo_dir, filename)
        fs.write(path, content)
        print(f"  ✅ Created: {filename}")

    print(f"\n✨ Created {len(files_to_create)} sample files\n")


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python file_organizer.py <directory> [--execute]")
        print()
        print("Options:")
        print("  --execute    Actually move files (default is dry-run)")
        print("  --demo       Create sample files for demonstration")
        print()
        print("Examples:")
        print("  python file_organizer.py ./downloads")
        print("  python file_organizer.py ./downloads --execute")
        print("  python file_organizer.py ./demo --demo --execute")
        return

    directory = sys.argv[1]
    execute = "--execute" in sys.argv
    demo = "--demo" in sys.argv

    # Create demo files if requested
    if demo:
        create_sample_files(directory)
        print()

    # Organize the directory
    organize_directory(directory, dry_run=not execute)


if __name__ == "__main__":
    main()
