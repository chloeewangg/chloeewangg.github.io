"""Makes a small copy of each photo in thumbs/, and writes photos.json:
the photos and their sizes, most recently added first. Needs Pillow."""
import hashlib
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".avif"}


def added_times():
    """When each photo was added, according to git history."""
    log = subprocess.run(
        ["git", "-c", "core.quotepath=false", "log", "--diff-filter=A",
         "--no-renames", "--format=@%ct", "--name-only", "--", "photos"],
        cwd=ROOT, capture_output=True, encoding="utf-8", check=True,
    ).stdout
    times, current = {}, 0
    for line in log.splitlines():
        if line.startswith("@"):
            current = int(line[1:])
        elif line:
            times.setdefault(Path(line).name, current)  # newest entry wins
    return times


hashes = {}  # remembers each file's hash while the preview is running


def thumbnail(photo):
    """Returns the photo's small copy and its size, creating it if needed."""
    stat = photo.stat()
    key = (photo.name, stat.st_mtime, stat.st_size)
    if key not in hashes:
        hashes[key] = hashlib.sha1(photo.read_bytes()).hexdigest()[:16]
    small = ROOT / "thumbs" / (hashes[key] + ".webp")
    if not small.exists():
        small.parent.mkdir(exist_ok=True)
        with Image.open(photo) as image:
            image.draft("RGB", (1600, 1600))  # much faster for big JPEGs
            image = ImageOps.exif_transpose(image)  # respect camera rotation
            image.thumbnail((800, 800))
            image.save(small, "WEBP", quality=78)
    with Image.open(small) as image:
        return small.name, image.size


def photo_list():
    times = added_times()
    photos = [p for p in (ROOT / "photos").iterdir() if p.suffix.lower() in EXTENSIONS]
    # Photos not committed yet (local preview) fall back to the file's own date.
    photos.sort(key=lambda p: (times.get(p.name) or p.stat().st_mtime, p.name), reverse=True)
    entries = []
    for photo in photos:
        try:
            small, (width, height) = thumbnail(photo)
        except OSError as error:  # a damaged or unsupported file
            print(f"Skipping {photo.name}: {error}")
            continue
        entries.append({"name": photo.name, "thumb": small, "width": width, "height": height})
    return entries


if __name__ == "__main__":
    entries = photo_list()
    (ROOT / "photos.json").write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")
    used = {entry["thumb"] for entry in entries}
    for old in (ROOT / "thumbs").glob("*.webp"):
        if old.name not in used:
            old.unlink()  # its photo was removed or replaced
