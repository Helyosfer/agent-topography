import pytest
from conftest import git

BLOCKED = [
    "git add -A", "git add --all", "git add .", "git add ./", "git add -- .", "git add *", "git add src -A", "git add -u",
    "git -C /x add -A", "cd src && git add .", "git status; git add -Av", "sudo git add -A", 'bash -c "git add -A"',
    "git push --force", "git push -f", "git push -uf origin main", "git push --force-with-lease=main origin main",
    "git push origin +main", "git -C /x push --force origin main",
    "git commit --no-verify -m x", "git commit -n -m x", "git commit -nm x", "git commit -anm x", "git commit -am x", "git commit -S -a -m x",
    "git -c core.hooksPath=/dev/null commit -m x",
    "export ANTHROPIC_API_KEY=x", 'echo "export ANTHROPIC_API_KEY=x" >> ~/.bashrc',
    "echo x > locked.txt", "echo x >locked.txt", "echo x >> data/x.csv", "echo x | tee locked.txt",
    "sed -i s/a/b/ data/x.csv", "rm locked.txt", "rm -rf data", "mv locked.txt other.txt", "git mv locked.txt other.txt",
    "cp free.txt locked.txt", "cp /tmp/locked.txt .", "mv /tmp/new.csv data/", "git rm -r data",
]
ALLOWED = [
    "git add src/a.py tests/b.py", "git add ./src/a.py", "git add .gitignore", "git add -u src/a.py", "git add -p src/a.py",
    "git push", "git push -u origin feature/f", "git push origin main:main",
    'git commit -m "docs: never use git add -A"', 'git commit -m "explain the -n flag"', "git commit -m '--no-verify is banned'",
    "git commit --only a.py -m x", "git log -n 5", "git commit -m x && head -n 5 a.txt",
    "cat locked.txt", "cp locked.txt /tmp/copy.txt", "sed -n 1p locked.txt", "echo x > free.txt", "make 2>&1 | tail",
    "cp /tmp/a.txt .", "mv /tmp/a.txt .", "rm -rf build", "rm ~no-such-user/x", "echo x > " + "a" * 5000, "git restore --staged locked.txt", "it's not valid shell",
]


@pytest.mark.parametrize("command", BLOCKED)
def test_the_claude_hook_blocks(env, command):
    out = env.hook("Bash", command=command)
    assert out.returncode == 2, command
    assert out.stderr.startswith("guard")


@pytest.mark.parametrize("command", ALLOWED)
def test_the_claude_hook_allows(env, command):
    out = env.hook("Bash", command=command)
    assert out.returncode == 0, out.stderr


@pytest.mark.parametrize("path, code", [("locked.txt", 2), ("data/x.csv", 2), ("data/new.csv", 2), ("free.txt", 0), ("database.txt", 0)])
def test_the_claude_hook_checks_file_edits(env, path, code):
    assert env.hook("Write", file_path=path).returncode == code


def test_the_channel_is_read_only_while_stop_is_on(env):
    note = str(env.dir("codex", "inbox") / "x.md")
    assert env.hook("Write", file_path=note).returncode == 0
    env.topo("stop")
    assert env.hook("Write", file_path=note).returncode == 2


def commit(env, *paths):
    env.run("guard.py", "install")
    git(env.repo, "add", *paths)
    return git(env.repo, "commit", "-m", "x", check=False)


def test_the_git_hook_allows_an_ordinary_commit(env):
    (env.repo / "free.txt").write_text("changed\n")
    assert commit(env, "free.txt").returncode == 0


@pytest.mark.parametrize("path", ["locked.txt", "data/x.csv", "data/new.csv"])
def test_the_git_hook_refuses_a_change_to_a_protected_file_or_folder(env, path):
    (env.repo / path).write_text("changed\n")
    out = commit(env, path)
    assert out.returncode != 0 and path in out.stderr


def test_the_git_hook_refuses_moving_a_protected_file_away(env):
    git(env.repo, "mv", "locked.txt", "moved.txt")
    out = commit(env, "moved.txt")
    assert out.returncode != 0 and "locked.txt" in out.stderr


def test_install_never_writes_into_a_custom_hooks_folder(env):
    git(env.repo, "config", "core.hooksPath", ".husky")
    out = env.run("guard.py", "install")
    assert out.returncode == 1 and "core.hooksPath" in out.stdout and "pre-commit --config" in out.stdout
    assert not (env.repo / ".husky").exists()


def test_checksums_cover_every_file_of_a_protected_folder(env):
    out = env.run("guard.py", "checksums")
    assert out.returncode == 0
    assert "locked.txt" in out.stdout and "data/x.csv" in out.stdout
