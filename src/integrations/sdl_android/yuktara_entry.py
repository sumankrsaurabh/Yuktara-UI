"""Unpack only the application-owned asset and run its original entry point."""
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

def main(archive):
    with TemporaryDirectory(dir=Path(str(archive)).parent) as folder:
        root = Path(folder)
        with ZipFile(str(archive)) as package:
            package.extractall(root)
        sys.path.insert(0, folder)
        try:
            runpy.run_path(str(root / "main.py"), run_name="__main__")
        finally:
            sys.path.remove(folder)
