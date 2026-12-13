"""Package source files, charts, and the supplied dataset into a ZIP."""

from __future__ import annotations

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "project_source.zip"
INCLUDED_PATHS = (
    "README.md",
    ".gitignore",
    "requirements.txt",
    "requirements-render.txt",
    "render.yaml",
    "clean_data.py",
    "app.py",
    "build_charts.py",
    "run_insights.py",
    "make_slides.py",
    "package_project.py",
    "public_transport.parquet",
    "templates",
    "static",
    "sql",
)


def main() -> None:
    missing = [item for item in INCLUDED_PATHS if not (ROOT / item).exists()]
    if missing:
        raise FileNotFoundError(
            f"Cannot package missing project paths: {missing}"
        )

    with ZipFile(
        OUTPUT,
        "w",
        compression=ZIP_DEFLATED,
        compresslevel=4,
    ) as archive:
        for item in INCLUDED_PATHS:
            path = ROOT / item
            files = [path] if path.is_file() else sorted(path.rglob("*"))
            for file_path in files:
                if file_path.is_file():
                    archive.write(
                        file_path,
                        file_path.relative_to(ROOT),
                    )
    print(
        f"Created source archive: {OUTPUT} "
        f"({OUTPUT.stat().st_size:,} bytes)"
    )


if __name__ == "__main__":
    main()
