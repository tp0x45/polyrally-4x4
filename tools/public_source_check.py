"""Conservative source snapshot scan; not a secret scanner or legal audit."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {'.git', '.venv', 'venv', '__pycache__', 'build', 'dist', '.pytest_cache'}
TEXT = {'.py', '.md', '.json', '.txt', '.yaml', '.yml', '.svg', '.sh', '.ps1', '.toml', '.ini'}
FORBIDDEN = {'.env', 'records.json', 'id_rsa', 'id_ed25519'}
PATTERNS = {
    'private key header': re.compile(r'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----'),
    'GitHub token-shaped string': re.compile(r'\b(?:gh[pousr]_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{40,})\b'),
    'API key-shaped string': re.compile(r'\bsk-(?:proj-)?[A-Za-z0-9_-]{24,}\b'),
    'personal absolute path': re.compile(r'(?:/home/|/Users/|[A-Za-z]:\\Users\\)[A-Za-z0-9_.-]+[/\\]'),
    'email address': re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b'),
}


def check(root):
    root = Path(root)
    findings = []
    count = 0
    for p in sorted(root.rglob('*')):
        rel = p.relative_to(root)
        if any(part in EXCLUDED for part in rel.parts) or not p.is_file():
            continue
        if p.name in FORBIDDEN or p.suffix.lower() in {'.pem', '.key', '.osm', '.pbf', '.gpx', '.geojson', '.exe', '.zip'} or (rel.parts[0] in {'ghosts','lan_replays','performance','screenshots'}):
            findings.append((str(rel), 0, 'review unexpected file'))
        if p.suffix.lower() not in TEXT or p.name == Path(__file__).name:
            continue
        count += 1
        try:
            lines = p.read_text(encoding='utf-8').splitlines()
        except UnicodeError:
            findings.append((str(rel), 0, 'text decoding error')); continue
        for i, line in enumerate(lines, 1):
            for label, pattern in PATTERNS.items():
                if pattern.search(line):
                    findings.append((str(rel), i, label))
    return count, findings


if __name__ == '__main__':
    count, findings = check(ROOT)
    print(f'Scanned {count} text files; {len(findings)} review findings (values are not printed).')
    for file, line, reason in findings:
        print(f'{file}:{line}: {reason}')
    print('Does not examine Git history, images, third-party rights, or every possible secret.')
    raise SystemExit(bool(findings))
