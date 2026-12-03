#!/usr/bin/env python3
"""Behavioral tests of private scratch files, clipboard routing and CLI helpers."""
import os
from pathlib import Path
import pty
import shutil
import socket
import stat
import subprocess as sp
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BASH = os.environ.get('SHELL_KIT_TEST_BASH', '/bin/bash')
with tempfile.TemporaryDirectory(prefix='shell-kit-helpers-') as folder:
    base = Path(folder)
    home = base / 'home with spaces'
    home.mkdir()
    bins = base / 'bin'
    bins.mkdir()
    env = dict(os.environ, HOME=str(home), XDG_CACHE_HOME=str(home / 'cache'),
               SHELL_KIT_ROOT=str(ROOT), PATH=str(bins) + os.pathsep + os.environ['PATH'])
    for key in ('SSH_CONNECTION', 'SSH_TTY', 'SSH_AUTH_SOCK', 'TMUX', 'TMUX_PANE',
                'BASH_ENV', 'ENV', 'SHELL_KIT_TERMINAL', 'DISPLAY', 'WAYLAND_DISPLAY'):
        env.pop(key, None)

    def run(*args, data=None, ok=True, extra=None):
        done = sp.run([BASH, str(ROOT / 'vanilla/sk'), *args], input=data,
                      env=dict(env, **(extra or {})), capture_output=True)
        if ok:
            assert done.returncode == 0, (args, done.stdout, done.stderr)
        return done

    # Byte fidelity (including NUL), explicit order and permissions.
    first = b'line one\n\x00line two\n\n'
    a = Path(os.fsdecode(run('tmp', 'push', data=first).stdout.strip()))
    assert a.read_bytes() == first
    assert stat.S_IMODE(a.stat().st_mode) == 0o600
    assert stat.S_IMODE(a.parent.stat().st_mode) == 0o700
    b = Path(os.fsdecode(run('tmp', 'push', data=b'second').stdout.strip()))
    assert run('tmp', 'path').stdout.strip() == os.fsencode(b)
    assert run('tmp', 'list').stdout.splitlines() == [os.fsencode(b), os.fsencode(a)]
    assert run('tmp', 'pop').stdout == b'second' and not b.exists()
    assert run('tmp', 'peek').stdout == first and a.exists()
    assert run('tmp', 'push', str(base / 'missing'), ok=False).returncode
    assert run('tmp', 'peek').stdout == first, 'failed input replaced stack'
    lock = a.parent / '.lock'
    lock.mkdir()
    assert run('tmp', 'pop', ok=False).returncode and a.exists()
    lock.rmdir()
    # Never follow a poisoned item or a private-directory symlink.
    evil = a.parent / '000000002.txt'
    evil.symlink_to(a)
    assert run('tmp', 'pop', ok=False).returncode
    evil.unlink()
    assert run('tmp', 'pop').stdout == first
    assert run('tmp', 'pop', ok=False).returncode
    a.parent.rmdir()
    a.parent.symlink_to(base)
    assert run('tmp', 'push', data=b'nope', ok=False).returncode
    a.parent.unlink()

    def stub(name, body):
        path = bins / name
        path.write_text('#!/bin/sh\n' + body + '\n')
        path.chmod(0o755)
        return path

    env['CAPTURE'] = str(base / 'capture')
    env['ARGS'] = str(base / 'args')
    stub('pbcopy', 'cat > "$CAPTURE"')
    stub('pbpaste', 'cat "$CAPTURE"')
    assert run('clip', 'copy', data=b'clipboard\n').returncode == 0
    assert run('clip', 'paste').stdout == b'clipboard\n'
    stub('tmux', 'printf "%s\\n" "$@" > "$ARGS"; test "$1" != load-buffer || cat "$3" > "$CAPTURE"')
    run('clip', 'copy', data=b'remote', extra={'TMUX': '/tmp/test,1,0', 'SSH_TTY': '/dev/test'})
    assert Path(env['ARGS']).read_text().splitlines()[:2] == ['load-buffer', '-w']
    assert Path(env['CAPTURE']).read_bytes() == b'remote'
    assert run('clip', 'paste', ok=False, extra={'SSH_TTY': '/dev/test'}).returncode
    assert run('clip', 'copy', data=b'private', ok=False,
               extra={'SSH_TTY': '/dev/test', 'TERM_PROGRAM': 'Apple_Terminal'}).returncode
    assert Path(env['CAPTURE']).read_bytes() == b'remote', 'remote copied to host desktop'

    # AI tests never contact providers: verify literal arguments, isolation,
    # success-only stack saves and each provider's supported safe mode flags.
    stub('codex', '''printf '%s\\n' "$@" > "$ARGS"
pwd > "$CAPTURE"
while [ "$#" -gt 0 ]; do
  if [ "$1" = --output-last-message ]; then shift; printf 'answer\\n' > "$1"; fi
  shift
done
exit "${FAKE_RC:-0}"''')
    question = 'How to print $(touch INJECTED) and `date`?'
    answer = run('ask', 'codex', question)
    assert answer.stdout == b'answer\n'
    args = Path(env['ARGS']).read_text()
    assert question in args and '--sandbox\nread-only' in args
    assert '--ignore-user-config' in args and '--ephemeral' in args
    assert Path(env['CAPTURE']).read_text().strip() != str(ROOT)
    assert run('tmp', 'peek').stdout == b'answer\n'
    before = run('tmp', 'list').stdout
    assert run('ask', 'codex', 'fail', ok=False, extra={'FAKE_RC': '7'}).returncode == 7
    assert run('tmp', 'list').stdout == before
    stub('claude', 'printf "%s\\n" "$@" > "$ARGS"; printf "claude answer\\n"')
    assert run('ask', 'claude', '-', data=b'question').stdout == b'claude answer\n'
    assert '--tools\n\n' in Path(env['ARGS']).read_text()
    stub('agy', 'printf "%s\\n" "$@" > "$ARGS"; printf "agy answer\\n"')
    assert run('ask', 'agy', 'question').stdout == b'agy answer\n'
    assert '--mode\nplan\n--sandbox' in Path(env['ARGS']).read_text()
    assert not (ROOT / 'INJECTED').exists()

    # Do not emit terminal control codes from environment diagnostics.
    doctor = run('doctor', extra={'TERM': 'xterm\x1b[2J', 'TERM_PROGRAM': 'unknown'})
    assert b'\x1b' not in doctor.stdout
    assert b'ghostty' in run('term', extra={'TERM_PROGRAM': 'ghostty'}).stdout
    assert b'SSH does not identify' in run('term', extra={'SSH_TTY': '/dev/test', 'TERM_PROGRAM': ''}).stdout
    assert run('agents', '-oProxyCommand=evil', ok=False).returncode
    stub('ps', '''printf '101 1 03:00 4.2 2048 /usr/bin/codex\\n102 1 04:00 0.0 1024 bash\\n' ''')
    proc = run('agents').stdout
    assert b'codex' in proc and b'bash' not in proc and b'2.0' in proc
    stub('ssh', 'printf "%s\\n" "$@" > "$ARGS"')
    run('agents', 'my-mac')
    assert 'BatchMode=yes' in Path(env['ARGS']).read_text()

    repo = base / 'git repo'
    repo.mkdir()
    sp.run(['git', 'init', '-q', str(repo)], check=True)
    git = sp.run([BASH, str(ROOT / 'vanilla/sk'), 'git'], cwd=repo, env=env, capture_output=True)
    assert git.returncode == 0 and b'No commits' in git.stdout
    assert run('git', 'reset', ok=False).returncode

    # Existing shortcuts win; missing tn argument returns rather than exits shell.
    runtime = home / '.local/share/shell-kit-runtime/bin'
    runtime.mkdir(parents=True)
    (home / '.local/share/shell-kit').symlink_to(ROOT)
    (runtime / 'tmux-workspace').symlink_to(ROOT / 'vanilla/tmux-workspace')
    for shell in (BASH, shutil.which('zsh')):
        if not shell:
            print('SKIP zsh integration: zsh absent')
            continue
        fixture = ('alias t="echo mine"; export SHELL_KIT_COMPONENTS=" tmux "; '
                   '. "$SHELL_KIT_ROOT/integrations/shell.sh"; type t; tn; echo survived')
        done = sp.run([shell, '-fic', fixture], env=env, capture_output=True)
        assert done.returncode == 0 and b'mine' in done.stdout and b'survived' in done.stdout, done.stderr
        agent = socket.socket(socket.AF_UNIX)
        agent_path = str(base / ('agent-' + Path(shell).name))
        agent.bind(agent_path)
        try:
            stub('tmux', 'printf "SSH_AUTH_SOCK=%s\\n" "$TEST_SOCKET"')
            command = ('export SHELL_KIT_COMPONENTS=" helpers "; '
                       '. "$SHELL_KIT_ROOT/integrations/shell.sh"; '
                       'sshrefresh; test "$SSH_AUTH_SOCK" = "$TEST_SOCKET"')
            done = sp.run([shell, '-fic', command],
                          env=dict(env, TMUX='/tmp/test,1,0', TEST_SOCKET=agent_path),
                          capture_output=True)
            assert done.returncode == 0, done.stderr
            done = sp.run([shell, '-fic', command],
                          env=dict(env, TMUX='/tmp/test,1,0', TEST_SOCKET='$(touch INJECTED)'),
                          capture_output=True)
            assert done.returncode != 0 and not (ROOT / 'INJECTED').exists()
        finally:
            agent.close()

    # SSH auto-attach is opt-in, registered before attach, once per shell, and
    # never invoked by noninteractive/scp-like commands or nested tmux shells.
    (runtime / 'tmux-workspace').unlink()
    (runtime / 'tmux-workspace').write_text(
        '#!/bin/sh\nprintf "attach %s %s\\n" "$1" "$2" >> "$AUTO_LOG"\n')
    (runtime / 'cheat').write_text(
        '#!/bin/sh\nprintf "%s\\n" "$1" >> "$AUTO_LOG"\n')
    for path in runtime.iterdir():
        path.chmod(0o755)
    auto_log = base / 'auto-log'
    for shell in (BASH, shutil.which('zsh')):
        if not shell:
            continue
        command = ('. "$SHELL_KIT_ROOT/integrations/shell.sh"; '
                   '. "$SHELL_KIT_ROOT/integrations/shell.sh"')
        for flags, changes, attached in [
                ('-fic', {}, True),
                ('-fic', {'SHELL_KIT_NO_AUTO_TMUX': '1'}, False),
                ('-fic', {'SHELL_KIT_AUTO_TMUX': '0'}, False),
                ('-fic', {'TMUX': '/tmp/test,1,0'}, False),
                ('-fic', {'SSH_TTY': ''}, False),
                ('-fc', {}, False)]:
            auto_log.write_text('')
            auto_env = dict(env, SHELL_KIT_COMPONENTS=' references tmux ',
                            SHELL_KIT_AUTO_TMUX='1', SSH_TTY='/dev/test',
                            TERM='xterm-256color', AUTO_LOG=str(auto_log))
            auto_env.update(changes)
            master, slave = pty.openpty()
            try:
                done = sp.run([shell, flags, command], env=auto_env,
                              stdin=slave, stdout=slave, stderr=sp.PIPE, timeout=10)
                assert done.returncode == 0, done.stderr
            finally:
                os.close(master)
                os.close(slave)
            lines = auto_log.read_text().splitlines()
            if attached:
                assert lines == ['register', 'attach open main', 'register'], lines
            else:
                assert not any(line.startswith('attach') for line in lines), lines
print('PASS private scratch, clipboard routing, provider contracts, diagnostics and Bash/Zsh helpers')
