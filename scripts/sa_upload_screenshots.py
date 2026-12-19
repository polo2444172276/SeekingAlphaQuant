"""Upload article screenshots to private Storage, numbered in scroll order (IMG number).

    python scripts/sa_upload_screenshots.py <date YYYY-MM-DD> <slug> IMG_7196=/path/a.png IMG_7197=/path/b.png ...

Files go to docs/seekingalpha/articles/<date>_<slug>/NN_IMG_nnnn.png with a data_files row
(kind 'sa_article'); each upload is verified by download. Numbering continues after files
already in the folder; a file whose sha256 is already there is skipped.
"""
import hashlib
import re
import sys

sys.path.insert(0, __file__.rsplit("/scripts/", 1)[0])
from seekingalpha_quant.data import supabase_db as db


def main(date, slug, items):
    prefix = f"docs/seekingalpha/articles/{date}_{slug}/"
    have = db.select("data_files", {"path": f"like.{prefix}*.png", "select": "path,sha256"})
    shas = {r["sha256"] for r in have}
    n = max([int(re.match(r"(\d+)", r["path"].rsplit("/", 1)[1])[1]) for r in have] or [0])
    pairs = sorted((kv.split("=", 1) for kv in items), key=lambda p: int(re.search(r"\d+", p[0])[0]))
    with db.change_note(f"SA article screenshots: {date} {slug}"):
        for name, path in pairs:
            data = open(path, "rb").read()
            sha = hashlib.sha256(data).hexdigest()
            if sha in shas:
                print("skip (already stored)", name)
                continue
            n += 1
            p = f"{prefix}{n:02d}_{name}.png"
            db.upload(p, data, "image/png")
            assert hashlib.sha256(db.download(p)).hexdigest() == sha
            db.upsert("data_files", [dict(path=p, market="US", kind="sa_article", year=int(date[:4]), rows=1,
                                          min_date=date, max_date=date, sha256=sha)])
            shas.add(sha)
            print("stored", p)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
