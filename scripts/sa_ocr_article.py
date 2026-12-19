"""OCR the screenshots of one Seeking Alpha article (stored in Storage) into one text file,
and upload that text next to the screenshots as `text.md` (data_files kind 'sa_article').

    python scripts/sa_ocr_article.py docs/seekingalpha/articles/<date>_<slug>/ "<title line>"

Screenshots are read in scroll order (the phone's IMG_nnnn number), the status bar and the
audio-player bar are cropped off, and lines repeated where screenshots overlap are dropped.
The text is SA's content: it stays in private Storage, never in this (public) repo.
Needs tesseract (apt-get install -y tesseract-ocr).
"""
import hashlib
import io
import re
import subprocess
import sys

from PIL import Image

sys.path.insert(0, __file__.rsplit("/scripts/", 1)[0])
from seekingalpha_quant.data import supabase_db as db

JUNK = re.compile(r"^(< Search.*|Seeking Alpha\s*[—-]\s*Stock.*|.*Rack-Solid Gro.*|[^A-Za-z0-9]*|[A-Za-z]{0,2})$")


def norm(s):
    return re.sub(r"\W+", "", s.lower())


def ocr_folder(prefix):
    rows = db.select("data_files", {"path": f"like.{prefix}*.png", "select": "path,min_date,year,market"})
    rows.sort(key=lambda r: int(re.search(r"IMG_(\d+)", r["path"])[1]))
    merged = []
    for r in rows:
        im = Image.open(io.BytesIO(db.download(r["path"]))).convert("L")
        w, h = im.size
        im = im.crop((0, int(h * 0.06), w, int(h * 0.91)))
        buf = io.BytesIO()
        im.save(buf, "PNG")
        out = subprocess.run(["tesseract", "-", "-", "--psm", "4"], input=buf.getvalue(),
                             capture_output=True, check=True).stdout.decode()
        lines = [l.rstrip() for l in out.splitlines()]
        tail = {norm(l) for l in merged[-60:] if len(norm(l)) > 12}
        i = 0
        while i < len(lines) and (norm(lines[i]) in tail or len(norm(lines[i])) < 4):
            i += 1
        merged.append(f"\n<!-- {r['path'].rsplit('/', 1)[1]} -->")
        merged += [l for l in lines[i:] if not JUNK.match(l.strip())]
    return rows, re.sub(r"\n{3,}", "\n\n", "\n".join(merged))


def main(prefix, title):
    rows, body = ocr_folder(prefix)
    text = (f"# {title}\n\nOCR (tesseract) of the {len(rows)} screenshots in this folder, in scroll order. "
            "Overlap between screenshots removed automatically; lines hidden behind the phone's status bar "
            "or player bar are missing, and tables/charts come out as fragments. Private copy: do not publish.\n"
            + body)
    data = text.encode()
    path = prefix + "text.md"
    sha = hashlib.sha256(data).hexdigest()
    with db.change_note(f"OCR text of the SA article screenshots in {prefix}"):
        db.upload(path, data, "text/markdown; charset=utf-8")
        assert hashlib.sha256(db.download(path)).hexdigest() == sha
        r0 = rows[0]
        db.upsert("data_files", [dict(path=path, market=r0["market"], kind="sa_article", year=r0["year"],
                                      rows=len(rows), min_date=r0["min_date"], max_date=r0["min_date"], sha256=sha)])
    print(f"{path}: {len(rows)} screenshots, {len(text)} chars")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
