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
    assert info == gitinfo.GitInfo(head, False, (), head)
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

    assert gitinfo.inspect(tmp_path, ("docs/",), fake) == gitinfo.GitInfo(
        "a" * 40, False, (), "a" * 40
    )


# ---------------------------------------------------------------- nested projects (E1/I1/N2)


@pytest.fixture
def nested(tmp_path, monkeypatch):
    """A repo whose project lives in examples/demo/, with a later unrelated commit."""
    for key, value in {
        "GIT_AUTHOR_NAME": "Tester",
        "GIT_AUTHOR_EMAIL": "tester@example.invalid",
        "GIT_COMMITTER_NAME": "Tester",
        "GIT_COMMITTER_EMAIL": "tester@example.invalid",
    }.items():
        monkeypatch.setenv(key, value)
    top = tmp_path / "plugin"
    project = top / "examples" / "demo"
    (project / "docs" / "product-research").mkdir(parents=True)
    (project / "docs" / "product-research" / "a.md").write_text("a\n")
    (top / "README.md").write_text("plugin\n")
    git(top, "init", "-q")
    git(top, "add", ".")
    git(top, "commit", "-q", "-m", "project")
    touched = git(top, "rev-parse", "HEAD").stdout.strip()
    (top / "other.txt").write_text("another agent's work\n")
    git(top, "add", ".")
    git(top, "commit", "-q", "-m", "unrelated")
    return top, project, touched


def test_nested_project_records_the_latest_commit_that_touched_it(nested):
    top, project, touched = nested
    head = git(top, "rev-parse", "HEAD").stdout.strip()
    info = gitinfo.inspect(project, ("docs/product-research/",))
    assert info.commit == touched and info.head == head and info.nested
    assert info.behind_head and not info.dirty
    assert gitinfo.to_record(info) == {"commit": touched, "dirty": False}
    assert info.path == "examples/demo"


def test_nested_dirty_counts_only_the_project_documents(nested):
    top, project, _ = nested
    (top / "other.txt").write_text("changed outside the project\n")
    assert not gitinfo.inspect(project, ("docs/product-research/",)).dirty
    (project / "docs" / "product-research" / "a.md").write_text("edited\n")
    info = gitinfo.inspect(project, ("docs/product-research/",))
    assert info.dirty and info.changed == ("examples/demo/docs/product-research/a.md",)


def test_tag_lands_on_the_recorded_commit(nested):
    top, project, touched = nested
    info = gitinfo.inspect(project, ("docs/",))
    assert gitinfo.create_tag(project, "npu/demo/G1", "G1 passed", info.commit) == "npu/demo/G1"
    assert git(top, "rev-list", "-n", "1", "npu/demo/G1").stdout.strip() == touched


def test_a_nested_project_without_a_commit_has_no_commit(nested):
    top, _, _ = nested
    fresh = top / "examples" / "fresh"
    fresh.mkdir()
    (fresh / "x.md").write_text("x\n")
    info = gitinfo.inspect(fresh, ("docs/",))
    assert info.commit == "" and info.nested and info.behind_head


def test_the_project_at_the_top_level_is_not_nested(repo):
    info = gitinfo.inspect(repo, ("docs/",))
    assert not info.nested and not info.behind_head and info.path == ""
    assert info.commit == info.head


def test_a_failing_toplevel_query_counts_as_not_nested(tmp_path):
    answers = {
        ("rev-parse", "--is-inside-work-tree"): (0, "true\n"),
        ("rev-parse", "HEAD"): (0, "b" * 40 + "\n"),
        ("rev-parse", "--show-toplevel"): (1, "fatal"),
    }

    def fake(args, cwd):
        return answers.get(tuple(args[:2]), (0, ""))

    info = gitinfo.inspect(tmp_path, ("docs/",), fake)
    assert info.commit == "b" * 40 and not info.nested


@pytest.mark.parametrize("top", ["\n", "/somewhere/else\n"])
def test_an_empty_or_unrelated_toplevel_counts_as_not_nested(tmp_path, top):
    answers = {
        ("rev-parse", "--is-inside-work-tree"): (0, "true\n"),
        ("rev-parse", "HEAD"): (0, "c" * 40 + "\n"),
        ("rev-parse", "--show-toplevel"): (0, top),
    }

    def fake(args, cwd):
        return answers.get(tuple(args[:2]), (0, ""))

    info = gitinfo.inspect(tmp_path, ("docs/",), fake)
    assert not info.nested and info.path == "" and info.commit == "c" * 40


def test_a_failing_rev_list_leaves_no_commit(tmp_path):
    (tmp_path / "sub").mkdir()
    answers = {
        ("rev-parse", "--is-inside-work-tree"): (0, "true\n"),
        ("rev-parse", "HEAD"): (0, "d" * 40 + "\n"),
        ("rev-parse", "--show-toplevel"): (0, f"{tmp_path}\n"),
        ("rev-list", "-1"): (128, "fatal"),
    }

    def fake(args, cwd):
        return answers.get(tuple(args[:2]), (0, ""))

    info = gitinfo.inspect(tmp_path / "sub", ("docs/",), fake)
    assert info.nested and info.path == "sub" and info.commit == ""
