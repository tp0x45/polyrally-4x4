"""Collect installed package notice/license metadata for a build candidate.
Not a complete native-library license audit. Run from the build environment.
"""
from importlib.metadata import distributions
from pathlib import Path
import re
import shutil
import sys


def collect(destination):
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    for dist in sorted(distributions(), key=lambda d: d.metadata.get('Name', 'unknown').lower()):
        name = re.sub(r'[^A-Za-z0-9_.-]', '_', dist.metadata.get('Name', 'unknown'))
        target = destination / name
        target.mkdir(exist_ok=True)
        (target / 'package-metadata.txt').write_text(
            f"Name: {name}\nVersion: {dist.version}\nLicense: {dist.metadata.get('License', '')}\nLicense-Expression: {dist.metadata.get('License-Expression', '')}\n", encoding='utf-8')
        for item in dist.files or ():
            if not any(re.match(r'(?i)^(licen[cs]e|copying|notice|copyright)', part) for part in item.parts):
                continue
            source = Path(dist.locate_file(item))
            if source.is_file() and source.stat().st_size <= 2_000_000:
                safe = re.sub(r'[^A-Za-z0-9_.-]', '_', '__'.join(item.parts))
                shutil.copyfile(source, target / safe)
    (destination / 'REVIEW_REQUIRED.txt').write_text('Package metadata is only an inventory. Inspect the actual bundled native libraries and their distribution obligations before publishing.\n', encoding='utf-8')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python tools/collect_binary_notices.py OUTPUT_DIRECTORY')
    collect(sys.argv[1])
