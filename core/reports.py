
from pathlib import Path
from datetime import datetime


class ReportManager:
    """Manage Nexa AI research reports."""

    def __init__(self):
        self.project_root = Path(__file__).resolve().parent.parent
        self.reports_dir = self.project_root / "reports"

        self.reports_dir.mkdir(parents=True, exist_ok=True)

    def list_reports(self):
        """Return all saved report files."""

        reports = []

        for file in self.reports_dir.iterdir():
            if file.is_file() and file.suffix.lower() in (".txt", ".md"):
                reports.append(file)

        return sorted(
            reports,
            key=lambda file: file.stat().st_mtime,
            reverse=True
        )

    def show_reports(self):
        """Display available reports."""

        reports = self.list_reports()

        print("\n========== NEXA AI REPORTS ==========")

        if not reports:
            print("No reports found.")
        else:
            for index, report in enumerate(reports, start=1):
                size = report.stat().st_size
                modified = datetime.fromtimestamp(
                    report.stat().st_mtime
                ).strftime("%Y-%m-%d %H:%M")

                print(f"\n{index}. {report.name}")
                print(f"   Size: {size} bytes")
                print(f"   Modified: {modified}")

        print("\n=====================================")

    def read_report(self, filename):
        """Read a report safely from the reports directory."""

        name = Path(filename)

        if name.name != str(filename):
            raise ValueError("Invalid report filename.")

        if name.suffix.lower() not in (".txt", ".md"):
            raise ValueError("Unsupported report format.")

        report_path = (self.reports_dir / name).resolve()

        if report_path.parent != self.reports_dir.resolve():
            raise ValueError("Invalid report path.")

        if not report_path.is_file():
            print("Report not found.")
            return None

        return report_path.read_text(encoding="utf-8")

    def delete_report(self, filename):
        """Delete a report file after receiving its filename."""

        name = Path(filename)

        if name.name != str(filename):
            raise ValueError("Invalid report filename.")

        if name.suffix.lower() not in (".txt", ".md"):
            raise ValueError("Unsupported report format.")

        report_path = (self.reports_dir / name).resolve()

        if report_path.parent != self.reports_dir.resolve():
            raise ValueError("Invalid report path.")

        if not report_path.is_file():
            return False

        report_path.unlink()
        return True


if __name__ == "__main__":
    manager = ReportManager()
    manager.show_reports()
