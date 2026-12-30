import hashlib
import json
import zipfile

import tomllib
from package import build


def test_update_feed_excludes_older_hosts(tmp_path):
    archive = build(tmp_path)
    assert not (tmp_path / "latest.json").exists()
    feed = tmp_path / "latest-0.4.76.json"
    (entry,) = json.loads(feed.read_text(encoding="utf-8"))
    with zipfile.ZipFile(archive) as bundle:
        manifest = tomllib.loads(bundle.read("hanafubuki-extension.toml").decode())
    assert manifest["engines"]["hanafubuki"] == ">=0.4.76, <0.5"
    assert manifest["update"]["url"].endswith(f"/{feed.name}")
    assert entry["version"] == manifest["version"]
    assert entry["download_url"].endswith(f"/v{entry['version']}/{archive.name}")
    assert entry["sha256"] == hashlib.sha256(archive.read_bytes()).hexdigest()
