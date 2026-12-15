
import shutil
import zipfile
from pathlib import Path, PurePosixPath
from datetime import datetime


class BackupManager:
    """Create, inspect and safely restore Nexa AI backups."""

    def __init__(self):
        self.project_root = Path(__file__).resolve().parent.parent
        self.backup_dir = self.project_root / "backups"
        self.backup_dir.mkdir(parents=True, exist_ok=True)

    def create_backup(self):
        """Create a ZIP backup of important project data."""

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = self.backup_dir / f"nexa_backup_{timestamp}.zip"

        files_to_backup = [
            self.project_root / "data" / "config.json",
            self.project_root / "data" / "nexa.db",
        ]

        reports_dir = self.project_root / "reports"

        if reports_dir.exists():
            files_to_backup.extend(
                path for path in reports_dir.rglob("*")
                if path.is_file()
                and path.suffix.lower() in {".txt", ".md"}
            )

        added_files = []

        try:
            with zipfile.ZipFile(
                backup_file,
                "w",
                compression=zipfile.ZIP_DEFLATED
            ) as archive:

                for file_path in files_to_backup:
                    if not file_path.is_file():
                        continue

                    relative_path = file_path.relative_to(
                        self.project_root
                    )

                    archive.write(file_path, relative_path.as_posix())
                    added_files.append(relative_path.as_posix())

            if not added_files:
                backup_file.unlink(missing_ok=True)
                print("[WARNING] No files were available for backup.")
                return None

            print("\n[BACKUP SUCCESS]")
            print(f"File: {backup_file.name}")
            print(f"Files included: {len(added_files)}")

            return backup_file

        except (OSError, zipfile.BadZipFile) as error:
            backup_file.unlink(missing_ok=True)
            print(f"[BACKUP ERROR] {error}")
            return None

    def list_backups(self):
        """List available backup files."""

        backups = sorted(
            self.backup_dir.glob("nexa_backup_*.zip"),
            key=lambda path: path.stat().st_mtime,
            reverse=True
        )

        print("\n========== NEXA BACKUPS ==========")

        if not backups:
            print("No backups found.")
            return []

        for index, backup in enumerate(backups, start=1):
            size_kb = backup.stat().st_size / 1024
            print(f"{index}. {backup.name} ({size_kb:.2f} KB)")

        print("==================================")
        return backups

    def _validate_archive(self, backup_file):
        """Validate ZIP integrity and allowed file paths."""

        backup_file = Path(backup_file)

        if not backup_file.is_file():
            print("[ERROR] Backup file not found.")
            return False

        allowed_files = {
            "data/config.json",
            "data/nexa.db",
        }

        try:
            with zipfile.ZipFile(backup_file, "r") as archive:
                if archive.testzip() is not None:
                    print("[ERROR] Backup contains corrupted data.")
                    return False

                names = archive.namelist()

                if not names or len(names) != len(set(names)):
                    print("[ERROR] Backup is empty or contains duplicate paths.")
                    return False

                for name in names:
                    path = PurePosixPath(name)

                    if path.is_absolute() or ".." in path.parts:
                        print("[ERROR] Unsafe path detected.")
                        return False

                    if name in allowed_files:
                        continue

                    if (
                        name.startswith("reports/")
                        and path.suffix.lower() in {".txt", ".md"}
                        and len(path.parts) >= 2
                    ):
                        continue

                    print(f"[ERROR] Unexpected file: {name}")
                    return False

                required = {
                    "data/config.json",
                    "data/nexa.db",
                }

                if not required.issubset(set(names)):
                    print("[ERROR] Required backup files are missing.")
                    return False

            return True

        except (OSError, zipfile.BadZipFile) as error:
            print(f"[VERIFY ERROR] {error}")
            return False

    def verify_backup(self, backup_file):
        """Check backup ZIP integrity and allowed file paths."""

        if self._validate_archive(backup_file):
            print("[BACKUP VERIFIED] Backup integrity is OK.")
            return True

        return False

    def restore_backup(self, backup_file):
        """Restore a verified backup after protecting current data."""

        backup_file = Path(backup_file)

        if not self._validate_archive(backup_file):
            print("[RESTORE CANCELLED] Backup validation failed.")
            return False

        print("\n[RESTORE] Creating a safety backup first...")

        safety_backup = self.create_backup()

        if safety_backup is None:
            print("[RESTORE CANCELLED] Safety backup could not be created.")
            return False

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        staging_dir = self.backup_dir / f".restore_staging_{timestamp}"

        try:
            staging_dir.mkdir(parents=True, exist_ok=False)

            with zipfile.ZipFile(backup_file, "r") as archive:
                for name in archive.namelist():
                    destination = staging_dir.joinpath(
                        *PurePosixPath(name).parts
                    )

                    destination.parent.mkdir(
                        parents=True,
                        exist_ok=True
                    )

                    with archive.open(name, "r") as source:
                        with open(destination, "wb") as target:
                            shutil.copyfileobj(source, target)

            restored_files = []

            for staged_file in staging_dir.rglob("*"):
                if not staged_file.is_file():
                    continue

                relative_path = staged_file.relative_to(staging_dir)
                destination = self.project_root / Path(*relative_path.parts)

                destination.parent.mkdir(parents=True, exist_ok=True)
                staged_file.replace(destination)

                restored_files.append(relative_path.as_posix())

            print("\n[RESTORE SUCCESS]")
            print(f"Files restored: {len(restored_files)}")
            print(f"Safety backup: {safety_backup.name}")
            print("Restart Nexa AI before using restored data.")

            return True

        except (OSError, zipfile.BadZipFile) as error:
            print(f"[RESTORE ERROR] {error}")
            print(f"Safety backup is available: {safety_backup.name}")
            return False

        finally:
            if staging_dir.exists():
                shutil.rmtree(staging_dir, ignore_errors=True)


if __name__ == "__main__":
    manager = BackupManager()

    print("\n========== NEXA BACKUP MANAGER ==========")
    print("1. Create backup")
    print("2. List backups")
    print("3. Verify backup")
    print("4. Restore backup")
    print("0. Exit")

    choice = input("\nSelect an option: ").strip()

    if choice == "1":
        manager.create_backup()

    elif choice == "2":
        manager.list_backups()

    elif choice == "3":
        backups = manager.list_backups()

        if backups:
            number = input("Enter backup number: ").strip()

            if number.isdigit() and 1 <= int(number) <= len(backups):
                manager.verify_backup(backups[int(number) - 1])
            else:
                print("[ERROR] Invalid backup number.")

    elif choice == "4":
        backups = manager.list_backups()

        if backups:
            number = input("Enter backup number: ").strip()

            if number.isdigit() and 1 <= int(number) <= len(backups):
                selected = backups[int(number) - 1]

                print(f"\nSelected: {selected.name}")
                confirmation = input(
                    "Restore this backup? Type RESTORE to confirm: "
                ).strip()

                if confirmation == "RESTORE":
                    manager.restore_backup(selected)
                else:
                    print("[RESTORE CANCELLED]")

            else:
                print("[ERROR] Invalid backup number.")

    elif choice == "0":
        print("Goodbye.")

    else:
        print("[ERROR] Invalid option.")
