"""#106: repo.no-secrets flags a file with export/dump/backup anywhere in its name, except that it judges data
files in a content folder (or growth.json repo.no_secrets_ok_dirs) by what they hold, not by their name."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fixtures.astro_repo import make_astro_repo  # noqa: E402

from gatelib import CHECKS  # noqa: E402
from gatelib.core import Ctx, run_check  # noqa: E402

KEY = "AKIA" + "ABCDEFGHIJKLMNOP"      # key-shaped, made up


@pytest.fixture
def repo(tmp_path):
    return make_astro_repo(tmp_path / "site")


def check(tmp_path, site, files, **cfg):
    for name, text in files.items():
        f = site / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text)
    project = tmp_path / "project"
    project.mkdir(exist_ok=True)
    c = Ctx(project=project, docs=project / "docs", path="/x", repo=site, ptype="post", key="x",
            cfg={"name": "Tiny", "site_url": "https://tiny.example", "stack": "static", **cfg})
    run_check(c, CHECKS["repo.no-secrets"])
    return c.lines[-1]


def test_a_slug_with_export_in_it_is_not_an_export_file(tmp_path, repo):
    ln = check(tmp_path, repo, {"content/corrections/blog--export-crm-data-2026-11-26.json": '{"fix": "typo"}',
                                "src/content/how-to-export-crm.json": "{}"})
    assert ln.level == "OK", ln.what


def test_a_correction_log_in_the_content_folder_is_read_not_judged_by_its_name(tmp_path, repo):
    assert check(tmp_path, repo, {"content/corrections/export.json": '{"fix": "typo"}'}).level == "OK"
    ln = check(tmp_path, repo, {"content/corrections/export.json": '{"token": "%s"}' % KEY})
    assert ln.level == "FAIL" and "holds a key-shaped string" in ln.what


def test_real_export_names_outside_content_still_fail(tmp_path, repo):
    for i, name in enumerate(("export.json", "data/db-dump.sql", "backup-2026.zip", "customers-export.csv", "db_backup_20241101.sql",
                 "customers-export-2026-11-26.csv", "site-backup.tar.gz", "mysqldump.sql", "data/hubspot-contacts-export-v2.json")):
        ln = check(tmp_path, make_astro_repo(tmp_path / f"r{i}"), {name: "a,b"})
        assert ln.level == "FAIL" and "old export file" in ln.what and name in ln.what, name


def test_a_binary_export_fails_even_in_a_content_folder(tmp_path, repo):
    assert check(tmp_path, repo, {"content/old/backup.zip": "x"}).level == "FAIL"


def test_growth_json_can_name_more_folders(tmp_path, repo):
    files = {"corrections/export-crm-data.json": "{}"}
    assert check(tmp_path, repo, files).level == "FAIL"
    assert check(tmp_path, repo, {}, repo={"no_secrets_ok_dirs": ["corrections"]}).level == "OK"


def test_env_files_still_fail_and_example_files_do_not(tmp_path):
    a = make_astro_repo(tmp_path / "a")
    assert check(tmp_path, a, {".env.local": "A=1"}).level == "FAIL"
    b = make_astro_repo(tmp_path / "b")
    assert check(tmp_path, b, {"cfg/.env.example": "A="}).level == "OK"
