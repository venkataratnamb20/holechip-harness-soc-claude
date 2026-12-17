"""Unit and property tests for the Bash command analyser (npu_harness.shellguard)."""

from __future__ import annotations

import shlex

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import shellguard as sg


def writes(command: str) -> tuple[str, ...]:
    return sg.analyse(command).writes


def approvals(command: str) -> tuple[str, ...]:
    return sg.analyse(command).approvals


def opaque(command: str) -> tuple[tuple[str, str, str], ...]:
    return tuple((o.label, o.text, o.cwd) for o in sg.analyse(command).opaque)


def words(command: str) -> tuple[tuple[str, ...], ...]:
    lexed = sg.lex(command)
    return tuple(tuple(t.text for t in part) for part in sg.split_commands(lexed.tokens))


# ------------------------------------------------------------------ lexer


def test_lex_splits_simple_commands_and_keeps_redirections():
    assert words('echo a > b.md && sed -i s/x/y/ "docs/a b.md"\nrm -f x; cat <<EOF\nbody\nEOF') == (
        ("echo", "a", ">", "b.md"),
        ("sed", "-i", "s/x/y/", "docs/a b.md"),
        ("rm", "-f", "x"),
        ("cat", "<<", "EOF"),
    )


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("a 'b c' \"d e\" f\\ g", ("a", "b c", "d e", "f g")),
        ("r''m x", ("rm", "x")),
        ('"r"m x', ("rm", "x")),
        ("\\rm x", ("rm", "x")),
        ("echo a\\\nb", ("echo", "ab")),
        ('echo "a\\"b\\$c"', ("echo", 'a"b$c')),
        ("echo $'a\\x41\\n'", ("echo", "aA\n")),
        ("echo $'bad\\", ("echo", "bad\\")),
        ("echo x#y # comment > f", ("echo", "x#y")),
        ("echo ${HOME}/x", ("echo", "${HOME}/x")),
        ("echo ${unclosed", ("echo", "${unclosed")),
        ("cmd 2>&1", ("cmd", ">&", "1")),
        ("cmd {fd}>x", ("cmd", ">", "x")),
        ("a |& b", ("a",)),
    ],
)
def test_lex_quote_removal(command, expected):
    assert words(command)[0] == expected


def test_lex_operators_and_redirections():
    kinds = [(t.kind, t.text) for t in sg.lex("a && b || c ;; d >> e <<< f <> g &>> h").tokens]
    assert ("op", "&&") in kinds and ("op", "||") in kinds and ("op", ";;") in kinds
    assert ("redir", ">>") in kinds and ("redir", "<<<") in kinds and ("redir", "<>") in kinds
    assert ("redir", "&>>") in kinds


def test_lex_collects_command_substitutions():
    lexed = sg.lex('echo $(rm a) "$(rm b)" `rm c` "`rm d`" <(rm e) >(rm f) $((1+2))')
    assert lexed.substitutions == ("rm a", "rm b", "rm c", "rm d", "rm e", "rm f", "(1+2)")
    assert lexed.balanced


def test_lex_nested_substitution_with_quotes_and_parens():
    lexed = sg.lex("echo $(echo ')' \"(\" \\) $(rm x))")
    assert lexed.substitutions == ("echo ')' \"(\" \\) $(rm x)",)


def test_lex_heredoc_bodies_attach_to_the_delimiter():
    lexed = sg.lex("cat <<'EOF' > out\nrm a\nEOF\npython3 - <<-X\n\tprint(1)\n\tX\necho done")
    bodies = [t.body for t in lexed.tokens if t.body is not None]
    assert bodies == ["rm a\n", "\tprint(1)\n"]
    assert words("cat <<'EOF' > out\nrm a\nEOF\necho done")[1] == ("echo", "done")


def test_lex_here_string_body():
    token = [t for t in sg.lex("python3 <<< 'print(1)'").tokens if t.body is not None]
    assert token[0].body == "print(1)"


def test_lex_unterminated_heredoc_takes_the_rest():
    lexed = sg.lex("cat <<EOF\nrm a\nrm b")
    assert [t.body for t in lexed.tokens if t.body] == ["rm a\nrm b"]


@pytest.mark.parametrize(
    "command", ["echo 'open", 'echo "open', "echo $(open", "echo `open", "echo $(echo 'x"]
)
def test_lex_reports_unbalanced_quotes(command):
    assert not sg.lex(command).balanced


# ----------------------------------------------------------------- writes


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("echo hi > docs/a.md", ("docs/a.md",)),
        ("echo hi >> docs/a.md", ("docs/a.md",)),
        ("echo hi >| docs/a.md", ("docs/a.md",)),
        ("make 2>err.log &> all.log", ("err.log", "all.log")),
        ("cmd 2>&1", ()),
        ("cmd >&-", ()),
        ("cmd &> 1", ("1",)),
        ("cmd >& out.log", ("out.log",)),
        ("cmd <> rw.txt", ("rw.txt",)),
        ("cat < docs/a.md", ()),
        ("cat docs/a.md | tee -a docs/b.md docs/c.md", ("docs/b.md", "docs/c.md")),
        ("sed -i 's/a/b/' docs/srs.md", ("docs/srs.md",)),
        ("sed --in-place -e s/a/b/ docs/srs.md", ("docs/srs.md",)),
        ("sed --in-place=.bak s/a/b/ docs/srs.md", ("docs/srs.md",)),
        ("sed -Ei s/a/b/ x.md", ("x.md",)),
        ("sed -i.bak -e s/a/b/ -f prog.sed x.md", ("x.md",)),
        ("sed -l 5 -i s/a/b/ x.md -- -y.md", ("x.md", "-y.md")),
        ("sed --expression=s/a/b/ --line-length 3 -i x.md", ("x.md",)),
        ("sed --expression s/a/b/ --posix --in-place x.md", ("x.md",)),
        ("sed s/a/b/ docs/srs.md", ()),
        ("perl -pi -e 's/a/b/' docs/srs.md", ("docs/srs.md",)),
        ("perl -i.bak x.md", ("x.md",)),
        ("perl -e 'print 1' x.md", ()),
        ("ruby -i -pe 'x' a.md", ("a.md",)),
        ("cp a.md docs/b.md", ("docs/b.md",)),
        ("cp -t docs a.md b.md", ("docs",)),
        ("cp --target-directory=docs a.md", ("docs",)),
        ("cp a.md", ()),
        ("rsync --remove-source-files a.md /tmp/", ("a.md", "/tmp/")),
        ("install -d docs/x docs/y", ("docs/x", "docs/y")),
        ("mv -f docs/a.md /tmp/a.md", ("docs/a.md", "/tmp/a.md")),
        ("ln -s docs/a.md /tmp/l", ("docs/a.md", "/tmp/l")),
        ("rm -rf -- -docs", ("-docs",)),
        ("truncate -s 0 docs/a.md", ("0", "docs/a.md")),
        ("dd if=/dev/zero of=docs/a.md bs=1", ("docs/a.md",)),
        ("touch docs/a.md", ("docs/a.md",)),
        ("chmod 000 docs/a.md", ("000", "docs/a.md")),
        ("vim -es -c wq docs/a.md", ("wq", "docs/a.md")),
        ("sponge docs/a.md", ("docs/a.md",)),
        ("sudoedit docs/a.md", ("docs/a.md",)),
        ("gzip docs/a.md", ("docs/a.md",)),
        ("gzip -c docs/a.md", ()),
        ("sort -o docs/a.md x", ("docs/a.md",)),
        ("sort x", ()),
        ("awk -i inplace '{print}' a.md b.md", ("a.md", "b.md")),
        ("gawk --include=inplace -v x=1 -F, '{print}' a.md", ("a.md",)),
        ("awk -f prog.awk -i inplace a.md", ("a.md",)),
        ("awk '{print}' a.md", ()),
        ("curl -sSo docs/a.md https://x.test/a", ("docs/a.md",)),
        ("curl --output=docs/a.md -D h.txt https://x.test", ("docs/a.md", "h.txt")),
        ("curl -O https://x.test/dir/file.md?x=1", ("file.md",)),
        ("curl https://x.test", ()),
        ("wget -O docs/a.md https://x.test", ("docs/a.md",)),
        ("wget -P docs https://x.test/a.md", ("docs",)),
        ("wget https://x.test/a/b.md", ("b.md",)),
        ("wget https://x.test/", ("index.html",)),
        ("tar xf a.tar -C docs", ("docs",)),
        ("tar -xzf a.tgz --directory=docs", ("docs",)),
        ("tar --extract --file a.tar", (".",)),
        ("tar czf out.tgz docs", ("out.tgz",)),
        ("tar -cf - docs", ()),
        ("tar -tf a.tar", ()),
        ("unzip -o a.zip -d docs", ("docs",)),
        ("unzip a.zip", (".",)),
        ("unzip -l a.zip", ()),
        ("patch docs/a.md < p.diff", ("docs/a.md",)),
        ("patch -p1 -d docs < p.diff", ("docs",)),
        ("patch -p1 -o out.md < p.diff", ("out.md",)),
        ("patch --dry-run docs/a.md < p.diff", ()),
        ("find docs -name x -delete", ("docs",)),
        ("find -L docs other -type f -delete", ("docs", "other")),
        ("find -name x -delete", (".",)),
        ("find docs -exec rm {} \\;", ("docs",)),
        ("find docs -execdir sed -i s/a/b/ {} +", ("docs",)),
        ("find docs -exec grep x {} \\;", ()),
        ("find docs -exec cp {} /tmp \\;", ("/tmp",)),
        ("find docs -fprint list.txt", ("list.txt",)),
        ("find docs -exec rm", ()),
        ("find docs -name x", ()),
        ("git checkout -- docs/a.md", ("docs/a.md",)),
        ("git checkout main", ("main",)),
        ("git checkout -b new", ()),
        ("git -C sub restore --source HEAD docs/a.md", ("sub/docs/a.md",)),
        ("git --no-pager -c a=b reset --hard HEAD~1", (".",)),
        ("git reset HEAD docs/a.md", ()),
        ("git clean -fdx", (".",)),
        ("git clean -n", ()),
        ("git clean -f -- docs", ("docs",)),
        ("git stash", (".",)),
        ("git stash pop", (".",)),
        ("git stash list", ()),
        ("git rm docs/a.md", ("docs/a.md",)),
        ("git apply p.diff", (".",)),
        ("git apply --check p.diff", ()),
        ("git status", ()),
        ("git", ()),
        ("sudo -u root rm docs/a.md", ("docs/a.md",)),
        ("sudo -e docs/a.md", ("docs/a.md",)),
        ("sudo -u root -e docs/a.md", ("docs/a.md",)),
        ("env -C docs env FOO=1 rm a.md", ("docs/a.md",)),
        ("env -C docs -C sub rm a.md", ("sub/a.md",)),
        ("doas -u root rm a", ("a",)),
        ("FOO=1 env BAR=2 rm docs/a.md", ("docs/a.md",)),
        ("env -C docs rm a.md", ("docs/a.md",)),
        ("env --chdir=docs rm a.md", ("docs/a.md",)),
        ("env -u X -i rm a", ("a",)),
        ("env -S 'rm a'", ("a",)),
        ("timeout 5 rm a", ("a",)),
        ("timeout -s KILL --kill-after=1 5 rm a", ("a",)),
        ("nice -n 10 rm a", ("a",)),
        ("nice -5 rm a", ("a",)),
        ("ionice -c 3 rm a", ("a",)),
        ("stdbuf -oL -e0 tee a", ("a",)),
        ("chronic nohup setsid unbuffer command exec time rm a", ("a",)),
        ("command -v rm", ()),
        ("exec -a name rm a", ("a",)),
        ("time -p rm a", ("a",)),
        ("/usr/bin/time -o t.txt ls", ("t.txt",)),
        ("busybox rm a", ("a",)),
        ("xargs -a /dev/null -I{} rm a", ("a",)),
        ("flock /tmp/l rm a", ("/tmp/l", "a")),
        ("flock -w 5 /tmp/l -c 'rm a'", ("/tmp/l", "a")),
        ("watch -n 1 rm a", ("a",)),
        ("su root -c 'rm a'", ("a",)),
        ("runuser -u root -- rm a", ("a",)),
        ("script -q -c 'rm a' /dev/null", ("a",)),
        ("if rm a; then rm b; else rm c; fi", ("a", "b", "c")),
        ("! rm a", ("a",)),
        ("{ rm a; }", ("a",)),
        ("{ echo x; } > a", ("a",)),
        ("(rm a)", ("a",)),
        ("echo $(rm a) `rm b`", ("a", "b")),
        ('echo "$(rm a)"', ("a",)),
        ("cat <(rm a)", ("a",)),
        ("bash -c 'rm docs/a.md && echo ok'", ("docs/a.md",)),
        ("bash -lc 'rm a'", ("a",)),
        ("sh -ec 'rm a'", ("a",)),
        ("bash -o pipefail --norc -c 'rm a'", ("a",)),
        ("bash --rcfile x -c 'rm a'", ("a",)),
        ("zsh -c", ()),
        ("bash <<EOF\nrm a\nEOF", ("a",)),
        ("sh -s <<< 'rm a'", ("a",)),
        ("sh - <<< 'rm a'", ("a",)),
        ("python3", ()),
        ("eval 'rm a' '&&' rm b", ("a", "b")),
        ("eval", ()),
        ("/usr/bin/rm docs/a.md", ("docs/a.md",)),
        ("cat docs/a.md; ls docs", ()),
        ("> docs/a.md", ("docs/a.md",)),
        ("FOO=1 > docs/a.md", ("docs/a.md",)),
        ("cat > notes.md <<'EOF'\nrm docs/a.md\nEOF", ("notes.md",)),
        ("git commit -m 'echo x > docs/a.md'", ()),
        ("FOO=1", ()),
        ("sudo -u", ()),
        ("timeout", ()),
        ("", ()),
    ],
)
def test_write_targets(command, expected):
    assert writes(command) == expected


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("F=docs/a.md; echo x > $F", ("docs/a.md",)),
        ("export F=docs/a.md; rm ${F}", ("docs/a.md",)),
        ("declare -x F=docs; rm $F/a.md", ("docs/a.md",)),
        ("echo x > $PWD/docs/a.md", ("./docs/a.md",)),
        ("cd docs && echo x > ${PWD}/a.md", ("docs/a.md",)),
        ("echo x > $HOME/a ${HOME}/b", ("~/a",)),
        ("cd docs/requirements && echo x > srs.md", ("docs/requirements/srs.md",)),
        ("cd docs; cd requirements; rm srs.md", ("docs/requirements/srs.md",)),
        ("cd /abs; rm a", ("/abs/a",)),
        ("cd -P docs; rm a", ("docs/a",)),
        ("cd; rm a", ("~/a",)),
        ("cd ~/x; rm a", ("~/x/a",)),
        ("cd ..; rm a", ("../a",)),
        ("pushd docs; rm a; popd; rm b", ("docs/a", "b")),
        ("popd; rm b", ("b",)),
        ("cd docs; echo x > ~/a /abs/b", ("~/a",)),
        ("G=npu; echo x > $G-$UNSET", ("npu-$UNSET",)),
        ("cd docs; cd -; rm a", ("docs/a",)),
        ("F=docs/a.md; unset F; rm $F", ("$F",)),
        ("F=docs/a.md; read -r F; rm $F", ("$F",)),
    ],
)
def test_variables_and_directories(command, expected):
    assert writes(command) == expected


# ----------------------------------------------------------------- opaque


@pytest.mark.parametrize(
    ("command", "label", "text"),
    [
        ("python3 -c \"open('a','w')\" x", "a python3 program", "open('a','w') x"),
        ("python3 -Bc 'print(1)'", "a python3 program", "print(1)"),
        ("python3 -W ignore -c'print(1)'", "a python3 program", "print(1)"),
        ("python3 - <<'EOF'\nopen('a','w')\nEOF", "a python3 program", "open('a','w')\n"),
        ("python3 <<< 'x=1'", "a python3 program", "x=1"),
        ("python3 tools/x.py docs/a.md", "a python3 program", "tools/x.py docs/a.md"),
        ("node -e 'fs.writeFileSync(1)'", "a node program", "fs.writeFileSync(1)"),
        ("node --eval=x", "a node program", "x"),
        ("node --require m --eval 'y()'", "a node program", "y()"),
        ("lua -e 'os.remove(1)'", "a lua program", "os.remove(1)"),
        ("ruby -e 'File.write(1)'", "a ruby program", "File.write(1)"),
        ("perl -ne 'print' a.md", "a perl program", "print a.md"),
        ("php -r 'x();'", "a php program", "x();"),
        ("awk '{print > \"f\"}' a.md", "an awk program", '{print > "f"}'),
        ("sed -n '1w out' a.md", "a sed script", "1w out"),
        ("bash tools/run.sh docs", "a bash script", "tools/run.sh docs"),
        ("source tools/env.sh", "a sourced script", "tools/env.sh"),
        (". tools/env.sh", "a sourced script", "tools/env.sh"),
    ],
)
def test_interpreter_programs_are_opaque(command, label, text):
    assert opaque(command)[0][:2] == (label, text)


def test_interpreter_cwd_follows_cd():
    assert opaque("cd docs && python3 -c 'x'")[0][2] == "docs"


@pytest.mark.parametrize(
    "command",
    [
        "for f in docs/*; do rm $f; done",
        'rm "$TARGET"',
        "echo x > `pwd`/a",
        "$CMD docs/a.md",
        'eval "$CMD"',
        "echo 'unterminated > docs/a.md",
        "xargs rm < list.txt",
        "find docs | xargs -0 sed -i s/a/b/",
    ],
)
def test_unresolved_commands_scan_the_whole_command(command):
    assert any(item.text == command for item in sg.analyse(command).opaque)


def test_deep_nesting_is_opaque():
    command = "rm a"
    for _ in range(sg.MAX_DEPTH + 2):
        command = f"bash -c {shlex.quote(command)}"
    intent = sg.analyse(command)
    assert intent.writes == () and intent.opaque[0].label == "deeply nested commands"


def test_sed_without_write_command_is_not_opaque():
    assert sg.analyse("sed -n '/shall/p' docs/a.md").opaque == ()
    assert sg.analyse("awk '/shall/' docs/a.md").opaque == ()
    assert sg.analyse("cat docs/a.md | grep x").opaque == ()


# --------------------------------------------------------------- approvals


@pytest.mark.parametrize(
    ("command", "needs_approval"),
    [
        ("npu-gate record G1 --decision pass --reviewer me", True),
        ('"${CLAUDE_PLUGIN_ROOT}/bin/npu-gate" record G2 --decision waive', True),
        ("python3 bin/npu-gate record G1 --decision pass", True),
        ("python3 -I /opt/p/bin/npu-gate record G1", True),
        ("npu-state eco open --paths docs/a.md --reason r", True),
        ("npu-state eco close ECO-001", True),
        ("npu-state init --project p --force", True),
        ("npu-state set --pdk sky130", True),
        ("npu-state as-of S4 2026-12-16", True),
        ("npu-state as-of S4 today --json", True),
        ("npu-state as-of S5 --clear", True),
        ("npu-state begin S4 --command /npu:arch --as-of today", True),
        ("npu-state begin S4 --command /npu:arch --as-of=2026-12-16", True),
        # argparse accepts unique option prefixes, so the guard must too
        ("npu-state as-of S5 --cle", True),
        ("npu-state begin S4 --command /npu:arch --as today", True),
        ("npu-state begin S4 --command /npu:arch --as-=today", True),
        ("npu-state init --project p --forc", True),
        ("npu-state as-of", False),
        ("npu-state as-of S4 --json", False),
        ("npu-state as-of S4 --js", False),
        ("npu-state begin S4 --command /npu:arch", False),
        ("npu-state init --project p --as-of 2026-07-01", False),
        (
            "python3 -c \"from npu_harness.cli_state import main; main(['as-of','S4','today'])\"",
            True,
        ),
        ("python3 -c \"from npu_harness.cli_state import main; main(['as-of','S4'])\"", False),
        (
            "python3 -c \"from npu_harness.cli_state import main; main(['begin','S4','--as'])\"",
            True,
        ),
        ("npu-state init --project p", False),
        ("npu-gate check G1", False),
        ("npu-gate approve-docs G1 --reviewer me", False),
        ("python3 -m npu_harness.cli_gate approve-docs G2 --dry-run", False),
        ("npu-gate approve-docs G1 && npu-gate record G1 --decision pass", True),
        ("npu-state show && npu-trace validate", False),
        ("npu-state eco", False),
        ("npu-state eco list", False),
        ("bash -c 'npu-gate record G0 --decision pass'", True),
        ("timeout 30 npu-gate record G2", True),
        ("nice npu-gate record G2", True),
        ("bash -lc 'npu-gate record G2'", True),
        ("sh -ec 'npu-state eco open --paths a --reason r'", True),
        ("eval 'npu-gate record G2'", True),
        ("echo G2 | xargs -I{} npu-gate record {}", True),
        ("G=npu-gate; $G record G2", True),
        ("PYTHONPATH=lib python3 -m npu_harness.cli_gate record G2", True),
        ("python3 -m npu_harness.cli_state eco close ECO-001", True),
        ("python3 -m npu_harness.cli_gate check G2", False),
        ("python3 -m json.tool x", False),
        ("python3 -c \"from npu_harness.cli_gate import main; main(['record','G2'])\"", True),
        ("python3 -c \"import npu_harness.cli_state as s; s.main(['eco','open'])\"", True),
        ("python3 -c \"from npu_harness.cli_state import main; main(['init','--force'])\"", True),
        ("python3 -c \"from npu_harness.cli_state import main; main(['set','--pdk','x'])\"", True),
        ("python3 -c \"from npu_harness.cli_state import main; main(['show'])\"", False),
        ("$CMD record G2 # npu-gate", True),
        ("echo 'npu-gate record G2' > notes.md", False),
    ],
)
def test_approvals(command, needs_approval):
    assert bool(approvals(command)) is needs_approval


# ---------------------------------------------------------------- properties

_path = st.from_regex(r"[A-Za-z0-9_./ -]{1,24}", fullmatch=True).filter(
    lambda p: p.strip() and not p.startswith("-")
)


@given(_path, st.sampled_from([">", ">>", ">|"]))
def test_quoted_redirect_target_round_trips(path, operator):
    assert writes(f"echo hello {operator} {shlex.quote(path)}") == (path,)


@given(_path)
def test_reading_commands_never_write(path):
    quoted = shlex.quote(path)
    for command in (f"cat {quoted}", f"grep -n x {quoted}", f"head {quoted} | wc -l"):
        assert writes(command) == ()
        assert sg.analyse(command).opaque == ()


@given(st.lists(_path, min_size=1, max_size=4), st.sampled_from([";", "&&", "||", "|", "\n"]))
def test_separators_split_into_independent_commands(paths, separator):
    command = f" {separator} ".join(f"rm {shlex.quote(p)}" for p in paths)
    assert writes(command) == tuple(dict.fromkeys(paths))
    assert len(sg.split_commands(sg.lex(command).tokens)) == len(paths)


@given(_path, st.sampled_from(["timeout 3", "nice", "nohup", "env A=1", "sudo", "command"]))
def test_wrappers_do_not_hide_writes(path, wrapper):
    assert writes(f"{wrapper} rm {shlex.quote(path)}") == (path,)
    assert writes(f"bash -c {shlex.quote(f'{wrapper} rm {shlex.quote(path)}')}") == (path,)


@given(st.text(max_size=80))
def test_analyse_never_crashes(command):
    intent = sg.analyse(command)
    assert isinstance(intent.writes, tuple) and isinstance(intent.approvals, tuple)


@given(st.text(alphabet="ab'\"$()`\\<>|&;{} \n#=-", max_size=60))
def test_analyse_never_crashes_on_shell_punctuation(command):
    sg.analyse(command)


def test_input_nested_beyond_the_recursion_limit_is_opaque():
    command = '$("' * 3000 + "rm docs/a.md"
    intent = sg.analyse(command)
    assert intent.opaque[0].label == "a command nested too deeply to analyse"
    assert intent.opaque[0].text == command


def test_a_heredoc_at_the_very_end_has_an_empty_body():
    tokens = sg.lex("python3 <<EOF").tokens
    assert tokens[-1] == sg.Token("word", "EOF", "")
    assert sg.analyse("python3 <<EOF").opaque == ()
