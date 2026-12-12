"""Compare both native-import reports against the exact files in a distribution.

python asset_compare.py GALLERY check-43.json check-52.json summary.json [gui.json]
"""
import hashlib
import json
from pathlib import Path
import sys


def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def compare(folder, old, new, dest, gui=None):
    reports = [read(old), read(new)]
    assert all(d["status"]=="PASS" and d["cases"]==100 for d in reports)
    for d in reports:
        assert len({r["thumbnail"]["sha256"] for r in d["verified"]}) == 100
    rows = json.loads((folder/"catalog.js").read_text(encoding="utf8").split("=",1)[1].strip().rstrip(";"))
    assert [r["id"] for r in rows] == [f"{i:03}" for i in range(1,101)]
    branches = [{r["id"]:r for r in result["verified"]} for result in reports]
    counts = {}
    photo_errors = []
    divergence = []
    for row in rows:
        key = row["id"]
        a,b = (cases[key] for cases in branches)
        digest = hashlib.sha256((folder/row["file"]).read_bytes()).hexdigest()
        assert digest == a["file_sha256"] == b["file_sha256"], key
        image_digest = hashlib.sha256((folder/row["image"]).read_bytes()).hexdigest()
        assert image_digest == a["gallery_image_sha256"] == b["gallery_image_sha256"], key
        assert a["name"] == b["name"] == row["asset"], key
        assert a["kind"] == b["kind"] == row["kind"], key
        assert a["thumbnail"]["sha256"] == b["thumbnail"]["sha256"], key
        photo_errors.append(a["thumbnail"]["gallery_rgb_mae_8bit"])
        fields = ("vertices","faces","nodes","links","lights","objects",
                  "instanced_objects","visible_meshes","enabled_lights")
        for field in fields:
            if a.get(field) != b.get(field):
                divergence.append({"id":key,"field":field, reports[0]["runtime"]:a.get(field),reports[1]["runtime"]:b.get(field)})
        counts[row["kind"]] = counts.get(row["kind"],0)+1
    if gui:
        ui = read(gui)
        assert ui["status"]=="PASS"
        for r in ui["drops"]:
            assert r["file_sha256"] == branches[0][r["id"]]["file_sha256"]
    record = {"status":"PASS","assets":len(rows),"by_kind":counts,"native_versions":[d["runtime"] for d in reports],
              "every_final_file_matches_both_input_hashes":True,
              "every_custom_thumbnail_identical_between_blender_versions":True,
              "gallery_photo_mae_8bit_range":[min(photo_errors),max(photo_errors)],
              "cross_version_count_differences":divergence,
              "gui_verified_ids":[r["id"] for r in ui["drops"]] if gui else []}
    dest.write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n", encoding="utf8")
    print(json.dumps(record,ensure_ascii=False))


if __name__ == "__main__":
    compare(*(Path(v).resolve() for v in sys.argv[1:]))
