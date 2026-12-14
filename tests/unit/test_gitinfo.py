"""Tests for the git facts gate records keep (npu_harness.gitinfo), on real temp repos."""

from __future__ import annotations

import subprocess

import pytest

from npu_harness import gitinfo


@pytest.fixture
def repo(tmp_path, monkeypatch):
    for key, value in {
        "GIT_AUTHOR_NAME": "Tester",
        "GIT_AUTHOR_EMAIL": "tester@example.invalid",
        "GIT_COMMITTER_NAME": "Tester",
        "GIT_COMMITTER_EMAIL": "tester@example.invalid",
    }.items():
        monkeypatch.setenv(key, value)
    root = tmp_path / "repo"
    (root / "docs" / "product-research").mkdir(parents=True)
    (root / "docs" / "product-research" / "a.md").write_text("a\n")
    git(root, "init", "-q")
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "init")
    return root


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True)


def test_inspect_a_clean_repo(repo):
    info = gitinfo.inspect(repo, ("docs/product-research/",))
    head = git(repo, "rev-parse", "HEAD").stdout.strip()
    assert info == gitinfo.GitInfo(head, False, ())
    assert gitinfo.to_record(info) == {"commit": head, "dirty": False}


def test_inspect_reports_uncommitted_documents(repo):
    (repo / "docs" / "product-research" / "a.md").write_text("changed\n")
    (repo / "docs" / "product-research" / "new.md").write_text("new\n")
    (repo / "notes.txt").write_text("not a document\n")
    info = gitinfo.inspect(repo, ("docs/product-research/",))
    assert info.dirty
    assert info.changed == ("docs/product-research/a.md", "docs/product-research/new.md")


def test_inspect_outside_a_work_tree_or_without_commits(tmp_path):
    assert gitinfo.inspect(tmp_path, ("docs/",)) is None
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    assert gitinfo.inspect(tmp_path, ("docs/",)) is None


def test_tags_free_names_and_reopen_suffixes(repo):
    assert gitinfo.free_tag(repo, "npu/p/G1", reopened=False) == "npu/p/G1"
    assert gitinfo.create_tag(repo, "npu/p/G1", "G1 passed") == "npu/p/G1"
    assert git(repo, "cat-file", "-t", "npu/p/G1").stdout.strip() == "tag"
    assert gitinfo.free_tag(repo, "npu/p/G1", reopened=False) == "npu/p/G1-r1"
    assert gitinfo.free_tag(repo, "npu/p/G2", reopened=True) == "npu/p/G2-r1"
    gitinfo.create_tag(repo, "npu/p/G1-r1", "again")
    assert gitinfo.free_tag(repo, "npu/p/G1", reopened=True) == "npu/p/G1-r2"
    assert gitinfo.create_tag(repo, "npu/p/G1", "duplicate") is None
    assert gitinfo.create_tag(repo, "bad..name", "x") is None


def test_run_git_handles_a_missing_binary(monkeypatch, tmp_path):
    def boom(*args, **kwargs):
        raise FileNotFoundError("git")

    monkeypatch.setattr(gitinfo.subprocess, "run", boom)
    assert gitinfo.run_git(("status",), tmp_path) == (127, "git")
    assert gitinfo.inspect(tmp_path, ("docs/",)) is None


def test_inspect_with_an_injected_runner(tmp_path):
    answers = {
        ("rev-parse", "--is-inside-work-tree"): (0, "true\n"),
        ("rev-parse", "HEAD"): (0, "a" * 40 + "\n"),
    }

    def fake(args, cwd):
        return answers.get(tuple(args[:2]), (1, "fatal"))

    assert gitinfo.inspect(tmp_path, ("docs/",), fake) == gitinfo.GitInfo("a" * 40, False, ())
