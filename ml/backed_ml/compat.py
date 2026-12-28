"""Content compatibility independent of UI and documentation revisions."""
from pathlib import Path
from hashlib import sha256


def hashes(root: Path) -> dict[str, str]:
    config = root / 'configs/training.json'
    sources = {config, *root.glob('ml/**/*.py'), *root.glob('lib/engine/**/*.ts'),
               *root.glob('ml/requirements*.txt'), *root.glob('package*.json'),
               root / 'pyproject.toml', root / 'requirements.txt', root / 'scripts/replay.ts',
               root / 'scripts/release_bundle.py'}
    def normalized(p):
        return p.read_bytes().replace(b'\r\n', b'\n')
    h = sha256()
    for path in sorted(sources, key=lambda p: p.relative_to(root).as_posix()):
        h.update(path.relative_to(root).as_posix().encode() + b'\0')
        h.update(sha256(normalized(path)).digest())
    return dict(config_hash=sha256(normalized(config)).hexdigest(), training_hash=h.hexdigest())
