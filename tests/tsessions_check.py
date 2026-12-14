#!/usr/bin/env python3
"""Session search/resolve checks against an isolated tmux server."""
import os
from pathlib import Path
import shlex
import shutil
import subprocess as sp
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = str(ROOT / 'vanilla/tsessions')
# Honour the runner's shell so a Bash 3.2 regression cannot hide behind a pass.
BASH = os.environ.get('SHELL_KIT_TEST_BASH', '/bin/bash')


def main():
    with tempfile.TemporaryDirectory(prefix='shell-kit-sessions-') as folder:
        home = Path(folder)
        (home / 'widgets').mkdir()
        env = dict(os.environ, HOME=folder, TMUX_TMPDIR=folder,
                   PYTHONDONTWRITEBYTECODE='1')
        env.pop('TMUX', None)
        env.pop('TMUX_PANE', None)
        # Never touch the owner's real scope unit.
        scope = 'shell-kit-test-%d' % os.getpid()
        env['SHELL_KIT_TMUX_SCOPE'] = scope

        def run(*args):
            return sp.run([BASH, SCRIPT, *args], env=env, text=True,
                          capture_output=True)

        def tm(*args, check=True):
            return sp.run(['tmux', *args], env=env, text=True,
                          capture_output=True, check=check)

        empty = run('list')
        assert empty.returncode == 1, 'empty server must fail'
        assert 'No sessions yet' in empty.stderr, empty.stderr

        try:
            tm('new-session', '-d', '-s', 'alpha', '-c', folder)
            tm('new-session', '-d', '-s', 'alpha-two', '-c', folder)
            tm('new-session', '-d', '-s', 'beta', '-c', str(home / 'widgets'))
            time.sleep(0.3)  # let the panes settle so formats report a command

            listed = run('list')
            assert listed.returncode == 0, listed.stderr
            for name in ('alpha', 'alpha-two', 'beta'):
                assert name in listed.stdout, listed.stdout

            filtered = run('list', 'alpha')
            assert 'beta' not in filtered.stdout, filtered.stdout

            # Exact name beats a prefix that also matches a longer name.
            exact = run('which', 'alpha')
            assert exact.returncode == 0, exact.stderr
            assert exact.stdout.strip() == 'alpha', exact.stdout

            # Delimiter handling under LC_ALL=C must not sanitize tabs to underscores.
            c_env = dict(env, LC_ALL='C')
            c_run = lambda *args: sp.run([BASH, SCRIPT, *args], env=c_env, text=True,
                                         capture_output=True)
            c_exact = c_run('which', 'alpha')
            assert c_exact.returncode == 0, c_exact.stderr
            assert c_exact.stdout.strip() == 'alpha', c_exact.stdout
            c_listed = c_run('list')
            assert c_listed.returncode == 0, c_listed.stderr
            assert 'alpha' in c_listed.stdout and 'alpha-two' in c_listed.stdout

            # Guard HOME under set -u in render() when HOME is unset.
            no_home_env = dict(env)
            no_home_env.pop('HOME', None)
            no_home = sp.run([BASH, SCRIPT, 'list'], env=no_home_env, text=True,
                             capture_output=True)
            assert no_home.returncode == 0, no_home.stderr

            # A prefix matching two names must refuse instead of guessing.
            ambiguous = run('which', 'al')
            assert ambiguous.returncode == 1, ambiguous.stdout
            assert 'Several sessions match' in ambiguous.stderr, ambiguous.stderr

            # Working directory is searchable across windows and ignores mobile
            # help panes (@shell_kit) when choosing the displayed work context.
            by_path = run('which', 'widgets')
            assert by_path.returncode == 0, by_path.stderr
            assert by_path.stdout.strip() == 'beta', by_path.stdout
            help_pane = tm('new-window', '-P', '-F', '#{pane_id}', '-t', 'beta:',
                           '-n', 'help:tmux', '-c', folder).stdout.strip()
            tm('set-option', '-p', '-t', help_pane, '@shell_kit', 'tmux')
            time.sleep(0.2)
            assert run('which', 'widgets').stdout.strip() == 'beta'
            assert 'widgets' in run('list', 'beta').stdout
            tm('kill-pane', '-t', help_pane)

            # A pattern is data: awk -v would eat its backslash escapes.
            escaped = run('list', 'a\\lpha')
            assert 'warning' not in escaped.stderr, escaped.stderr
            assert escaped.returncode == 1, escaped.stdout

            # --help has to survive the subcommand tl/ta inject ahead of it.
            helped = run('list', '--help')
            assert helped.returncode == 0, helped.stderr
            assert 'usage:' in helped.stdout, helped.stdout

            # Only tmux can say which session is last; without a client, say so.
            # TMUX names the socket, so it must point at this isolated server.
            socket = tm('display-message', '-p', '#{socket_path}').stdout.strip()
            env['TMUX'] = '%s,0,0' % socket
            stranded = run('attach')
            env.pop('TMUX')
            assert stranded.returncode == 1, stranded.stdout
            assert 'No previous session' in stranded.stderr, stranded.stderr

            missing = run('which', 'nosuchsession')
            assert missing.returncode == 1, missing.stdout
            assert 'No session matches' in missing.stderr, missing.stderr
            # The failure still shows what is available.
            assert 'alpha' in missing.stderr, missing.stderr
            # An exact name wins over one that differs only in case.
            tm('new-session', '-d', '-s', 'Proj')
            tm('new-session', '-d', '-s', 'proj')
            assert run('which', 'proj').stdout.strip() == 'proj'
            assert run('which', 'Proj').stdout.strip() == 'Proj'
            assert run('which', 'PROJ').returncode == 1, 'case-only match must be ambiguous'
            tm('kill-session', '-t', '=Proj')
            tm('kill-session', '-t', '=proj')
            # ...and is compared as text: awk alone would find "1" == "01".
            tm('new-session', '-d', '-s', '1')
            tm('new-session', '-d', '-s', '01')
            assert run('which', '1').stdout.strip() == '1'
            tm('kill-session', '-t', '=1')
            tm('kill-session', '-t', '=01')

            # attach hands tmux an exact target for a name, a pattern and
            # SESSION:WINDOW, and switches instead inside tmux.
            shim = home / 'shim'
            shim.mkdir()
            calls = home / 'attach.log'
            (shim / 'tmux').write_text(
                '#!/bin/sh\nfor a in "$@"; do case $a in attach-session|switch-client) '
                'printf "%%s\\n" "$*" >> "%s"; exit 0;; esac; done\nexec "%s" "$@"\n'
                % (calls, shutil.which('tmux')))
            (shim / 'tmux').chmod(0o755)
            shim_env = dict(env, PATH='%s:%s' % (shim, env.get('PATH', '')))

            def attach(*args, **extra):
                calls.write_text('')
                done = sp.run([BASH, SCRIPT, 'attach', *args], env=dict(shim_env, **extra),
                              text=True, capture_output=True)
                assert done.returncode == 0, done.stderr
                return calls.read_text().strip()

            tm('new-session', '-d', '-s', 'work-old')
            assert attach('alpha') == 'attach-session -t =alpha'
            assert attach('widgets') == 'attach-session -t =beta'
            assert attach('work:1') == 'attach-session -t =work:1', 'must not prefix-match work-old'
            assert attach('=alpha:0') == 'attach-session -t =alpha:0'
            assert attach('beta', TMUX='%s,0,0' % socket) == 'switch-client -t =beta'
            tm('kill-session', '-t', '=work-old')
            # tmux normally accepts a unique prefix or glob for the window,
            # and defaults to the active window if the target ends with ':'.
            tm('new-session', '-d', '-s', 'project', '-n', 'keep')
            tm('new-window', '-t', 'project:1', '-n', 'second')
            tm('new-session', '-d', '-s', 'other', '-n', 'keep')
            tm('new-window', '-t', 'other:1', '-n', 'second')
            for target in [':second', ':1', '=:second']:
                refused = run('kill', target)
                assert refused.returncode and 'Missing session name' in refused.stderr, target
            assert tm('list-windows', '-t', 'other', '-F', '#{window_name}').stdout.split() == [
                'keep', 'second']
            tm('kill-session', '-t', '=other')
            for target in ['project:sec', 'project:sec*', 'project:', '=project',
                           'project:=', 'project:.0', '=project:sec']:
                assert run('kill', target).returncode != 0, target
            assert run('kill', 'project', 'second').returncode != 0
            # The shell wrapper must not discard an unquoted second word.
            wrapper = sp.run([BASH, '--noprofile', '--norc', '-ic',
                              '. "$1"; tk project second', 'bash', str(ROOT / 'integrations/shell.sh')],
                             env=dict(env, SHELL_KIT_COMPONENTS=' tmux ',
                                      PATH=str(ROOT / 'vanilla') + os.pathsep + env['PATH']),
                             text=True, capture_output=True)
            assert wrapper.returncode and 'usage: tsessions kill' in wrapper.stderr, wrapper.stderr
            assert tm('list-windows', '-t', 'project', '-F', '#{window_name}').stdout.split() == [
                'keep', 'second']
            assert run('kill', '=project:second').returncode == 0
            tm('new-window', '-t', 'project:1', '-n', 'replacement')
            assert run('kill', 'project:1').returncode == 0
            assert tm('list-windows', '-t', 'project', '-F', '#{window_name}').stdout.strip() == 'keep'
            tm('kill-session', '-t', '=project')
            # HOME abbreviation must respect a path boundary: a sibling
            # directory sharing the HOME prefix is not inside HOME.
            sibling = Path(str(home) + 'ow')
            sibling.mkdir()
            try:
                tm('new-session', '-d', '-s', 'outside', '-c', str(sibling))
                time.sleep(0.3)  # the pane reports its directory once the shell starts
                shown = run('list', 'outside')
                assert '~ow' not in shown.stdout, shown.stdout
                assert str(sibling) in shown.stdout, shown.stdout
            finally:
                sibling.rmdir()
            # Creating the server through the scoped runner must leave it in
            # its own cgroup, so the terminal dying cannot take it along.
            # Containers can ship systemd-run without a user manager. Match
            # the runner's probe and exercise plain tmux on those hosts too.
            can_scope = (shutil.which('systemd-run') and shutil.which('systemctl')
                         and sp.run(['systemctl', '--user', 'show-environment'], env=env,
                                    stdout=sp.DEVNULL, stderr=sp.DEVNULL).returncode == 0)
            tm('kill-server', check=False)
            time.sleep(0.3)
            made = run('run', 'new-session', '-d', '-s', 'scoped')
            assert made.returncode == 0, made.stderr
            time.sleep(0.5)
            assert tm('list-sessions', '-F', '#{session_name}').stdout.strip() == 'scoped'
            if can_scope:
                pid = tm('list-sessions', '-F', '#{pid}').stdout.strip().splitlines()[0]
                if sys.platform == 'linux':
                    cgroup = Path('/proc/%s/cgroup' % pid).read_text()
                    assert scope in cgroup, cgroup
                # Starting another server when the base scope unit is already
                # active must not stop the live server in that scope.
                other_tmp = home / 'other-sock'
                other_tmp.mkdir()
                other_env = dict(env, TMUX_TMPDIR=str(other_tmp))
                try:
                    second = sp.run([BASH, SCRIPT, 'run', 'new-session', '-d', '-s', 'second-srv'],
                                    env=other_env, text=True, capture_output=True)
                    assert second.returncode == 0, second.stderr
                    assert 'scoped' in tm('list-sessions', '-F', '#{session_name}').stdout
                finally:
                    sp.run(['tmux', 'kill-server'], env=other_env, capture_output=True)
                # Restarting with the same scope unit must cleanly clear any lingering unit.
                tm('kill-server', check=False)
                time.sleep(0.3)
                restarted = run('run', 'new-session', '-d', '-s', 'scoped-restarted')
                assert restarted.returncode == 0, restarted.stderr
                # Opting out must fall back to a plain, unscoped tmux.
                tm('kill-server', check=False)
                time.sleep(0.3)
                env['SHELL_KIT_TMUX_SCOPE'] = 'off'
                plain = run('run', 'new-session', '-d', '-s', 'unscoped')
                assert plain.returncode == 0, plain.stderr
                time.sleep(0.4)
                pid = tm('list-sessions', '-F', '#{pid}').stdout.strip().splitlines()[0]
                if sys.platform == 'linux':
                    assert scope not in Path('/proc/%s/cgroup' % pid).read_text()
                env['SHELL_KIT_TMUX_SCOPE'] = scope
            else:
                print('SKIP systemd scopes: no usable user manager, tested plain tmux fallback')

            # Suspending must reach the work, not the idle pane shell: job
            # control gives each job its own process group.
            tm('kill-server', check=False)
            time.sleep(0.3)
            # A login shell may reset PATH and hide a user-local tmux from
            # the nested freeze command. Keep the test runner's toolchain.
            tm('new-session', '-d', '-s', 'busy', BASH, '--noprofile', '--norc', '-i')
            time.sleep(0.4)
            tm('send-keys', '-t', 'busy', 'sleep 600', 'Enter')
            time.sleep(1.0)
            pane = tm('list-panes', '-s', '-t', 'busy', '-F', '#{pane_pid}').stdout.strip()
            kid = sp.run(['ps', '-eo', 'pid,ppid'], text=True, capture_output=True).stdout
            child = [l.split()[0] for l in kid.splitlines()[1:]
                     if len(l.split()) > 1 and l.split()[1] == pane]
            assert child, 'no child process in the pane'
            state = lambda: sp.run(['ps', '-o', 'state=', '-p', child[0]],
                                   text=True, capture_output=True).stdout.strip()[:1]
            assert state() == 'S', state()
            frozen = run('freeze', 'busy')
            assert frozen.returncode == 0, frozen.stderr
            for _ in range(30):
                if state() == 'T':
                    break
                time.sleep(0.1)
            assert state() == 'T', 'freeze did not stop the work: ' + state()
            assert run('thaw', 'busy').returncode == 0
            for _ in range(30):
                if state() == 'S':
                    break
                time.sleep(0.1)
            assert state() == 'S', 'thaw did not resume the work: ' + state()

            # Freezing the session you are in must not stop this script or the
            # caller that ran it (here a nested bash -c, like an agent tool).
            marker = home / 'self-freeze.done'
            tm('send-keys', '-t', '=busy:', 'C-c', '')
            time.sleep(0.3)
            nested = '%s freeze busy; echo $? > %s' % (
                shlex.join([BASH, SCRIPT]), shlex.quote(str(marker)))
            tm('send-keys', '-t', '=busy:', shlex.join([BASH, '-c', nested]), 'Enter')
            for _ in range(50):
                if marker.exists() and marker.read_text().strip():
                    break
                time.sleep(0.1)
            assert marker.exists() and marker.read_text().strip() == '0', \
                'freezing the current session stopped tsessions itself'

            # A window target keeps the session exact instead of prefix-matching.
            tm('new-session', '-d', '-s', 'work-old')
            tm('new-window', '-t', '=work-old:')
            assert run('kill', 'work:1').returncode != 0, 'tk work:1 matched work-old'
            count = tm('list-windows', '-t', '=work-old:', '-F', '#{window_index}').stdout.split()
            assert len(count) == 2, count
            tm('kill-session', '-t', '=work-old')

            # Auto-named numeric sessions (0, 1) must not be confused with
            # window index 0 of the most recent session when freezing.
            tm('new-session', '-d', '-s', '0')
            tm('new-session', '-d', '-s', '1')
            time.sleep(0.3)
            tm('send-keys', '-t', '=0:', 'sleep 600', 'Enter')
            tm('send-keys', '-t', '=1:', 'sleep 600', 'Enter')
            time.sleep(0.8)
            pane0 = tm('list-panes', '-s', '-t', '=0:', '-F', '#{pane_pid}').stdout.strip()
            pane1 = tm('list-panes', '-s', '-t', '=1:', '-F', '#{pane_pid}').stdout.strip()
            kid_num = sp.run(['ps', '-eo', 'pid,ppid'], text=True, capture_output=True).stdout
            child0 = [l.split()[0] for l in kid_num.splitlines()[1:]
                      if len(l.split()) > 1 and l.split()[1] == pane0]
            child1 = [l.split()[0] for l in kid_num.splitlines()[1:]
                      if len(l.split()) > 1 and l.split()[1] == pane1]
            assert child0 and child1, (child0, child1)
            state_of = lambda p: sp.run(['ps', '-o', 'state=', '-p', p],
                                        text=True, capture_output=True).stdout.strip()[:1]
            assert run('freeze', '0').returncode == 0
            for _ in range(30):
                if state_of(child0[0]) == 'T':
                    break
                time.sleep(0.1)
            assert state_of(child0[0]) == 'T', 'numeric session 0 was not frozen'
            assert state_of(child1[0]) == 'S', 'numeric session 1 was frozen instead of 0'
            assert run('thaw', '0').returncode == 0
            tm('kill-session', '-t', '=0')
            tm('kill-session', '-t', '=1')

            # Non-empty pattern required for kill, freeze, and thaw
            for act in ('kill', 'freeze', 'thaw'):
                no_arg = run(act)
                assert no_arg.returncode == 1, f'{act} without arguments must fail'
                assert f'usage: tsessions {act} PATTERN' in no_arg.stderr, no_arg.stderr

            # Colon target kills window without killing session
            tm('new-window', '-t', 'busy', '-n', 'subwin')
            time.sleep(0.3)
            assert 'subwin' in tm('list-windows', '-t', 'busy', '-F', '#{window_name}').stdout
            kill_win = run('kill', 'busy:subwin')
            assert kill_win.returncode == 0, kill_win.stderr
            assert 'subwin' not in tm('list-windows', '-t', 'busy', '-F', '#{window_name}').stdout

            # Killing removes exactly the named session.
            tm('new-session', '-d', '-s', 'keepme')
            time.sleep(0.3)
            killed = run('kill', 'busy')
            assert killed.returncode == 0, killed.stderr
            remaining = tm('list-sessions', '-F', '#{session_name}').stdout.split()
            assert 'busy' not in remaining, remaining
            assert 'keepme' in remaining, remaining
        finally:
            tm('kill-server', check=False)
            if shutil.which('systemctl'):
                sp.run(['systemctl', '--user', 'stop', scope + '.scope'],
                       capture_output=True)
    print('tsessions checks passed')
    return 0


if __name__ == '__main__':
    sys.exit(main())
