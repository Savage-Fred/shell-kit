#!/usr/bin/env python3
"""Private, searchable guides in both modes; no live config or tmux server."""
import os
from pathlib import Path
import shutil
import stat
import subprocess as sp
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BASH = os.environ.get('SHELL_KIT_TEST_BASH', '/bin/bash')

with tempfile.TemporaryDirectory(prefix='shell-kit-reference-') as folder:
    home = Path(folder) / 'home with spaces'
    home.mkdir()
    config = home / 'private config'
    personal = config / 'shell-kit/sheets'
    minimal = Path(folder) / 'bin'
    minimal.mkdir()
    for name in ('bash', 'awk', 'cat', 'dirname', 'mkdir', 'mktemp', 'mv',
                 'rm', 'sort', 'tr'):
        (minimal / name).symlink_to(BASH if name == 'bash' else shutil.which(name))
    installed = home / '.local/share/shell-kit'
    installed.parent.mkdir(parents=True)
    installed.symlink_to(ROOT)
    env = dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(config),
               PATH=str(minimal))
    for key in ('TMUX', 'TMUX_PANE', 'BASH_ENV', 'ENV', 'VISUAL', 'EDITOR'):
        env.pop(key, None)
    original = (ROOT / 'sheets/vim.md').read_bytes()

    def run(*args, mode='vanilla', input=None, ok=True, extra=None):
        command = ([BASH, str(ROOT / 'vanilla/cheat')] if mode == 'vanilla'
                   else [sys.executable, str(ROOT / 'bin/cheat-enhanced')])
        result = sp.run([*command, *args], input=input, text=True,
                        capture_output=True, env=dict(env, **(extra or {})),
                        timeout=15)
        if ok:
            assert result.returncode == 0, (args, result.stdout, result.stderr)
        else:
            assert result.returncode != 0, (args, result.stdout, result.stderr)
        return result

    for mode in ('vanilla', 'enhanced'):
        assert run('path', 'vim', mode=mode).stdout.strip() == str(ROOT / 'sheets/vim.md')
        run('path', '../vim', mode=mode, ok=False)
        run('path', 'vim/../../bad', mode=mode, ok=False)
        assert run('list', mode=mode).stdout.startswith('Sheets:')
        run('search', mode=mode, ok=False)
        run('edit', mode=mode, ok=False)
    assert not config.exists(), 'Read-only discovery created config state'

    editor = home / 'editor with spaces'
    editor.write_text('#!/bin/bash\nprintf "%s\\n" "$@" > "$HOME/editor-args"\n')
    editor.chmod(0o755)
    run('edit', 'vim', extra={'VISUAL': str(editor)})
    private = personal / 'vim.md'
    assert private.read_bytes() == original
    assert stat.S_IMODE(private.stat().st_mode) == 0o600
    assert stat.S_IMODE(personal.stat().st_mode) == 0o700
    assert (home / 'editor-args').read_text().strip() == str(private)
    private.write_text('# My Vim\nPRIVATE needle.* [literal] \\n\n\x1b]52;c;INJECT\x07\n')
    (personal / 'phone.md').write_text('# Phone\x1b]52;c;TITLE\x07\nneedle.* goes here\n')
    (personal / 'bad name.md').write_text('# Must not be indexed\n')
    for mode in ('vanilla', 'enhanced'):
        assert run('path', 'vim', mode=mode).stdout.strip() == str(private)
        result = run('search', 'needle.*', mode=mode).stdout
        assert 'vim:2:' in result and 'phone:2:' in result, result
        assert 'vim:1:' not in result, result
        assert 'vim:2:' in run('search', '\\n', mode=mode).stdout
        assert run('search', 'does-not-match', mode=mode).stdout == ''
        listing = run('list', mode=mode).stdout
        assert 'My Vim' in listing and 'bad name' not in listing
        assert '\x1b' not in listing and '\x07' not in listing
        assert listing.count('My Vim') == 1, listing
        run('edit', 'vim', mode=mode, extra={'EDITOR': str(editor)})
        assert private.read_text().startswith('# My Vim'), 'Edit reset an override'
    assert 'PRIVATE' in run('view', 'vim').stdout
    assert '\x1b' not in run('view', 'vim').stdout

    # Simple editor arguments never go through shell expansion.
    (minimal / 'fake-editor').symlink_to(editor)
    run('edit', 'fresh', extra={'EDITOR': 'fake-editor -f $(touch NEVER) *'})
    assert (home / 'editor-args').read_text().splitlines() == [
        '-f', '$(touch', 'NEVER)', '*', str(personal / 'fresh.md')]
    assert (personal / 'fresh.md').read_text() == '# fresh\n\n'

    for mode in ('vanilla', 'enhanced'):
        run('pin', 'vim', mode=mode)
        run('pin', 'phone', mode=mode)
        listing = run('list', mode=mode).stdout.splitlines()
        assert 'phone' in listing[1] and 'vim' in listing[2], listing
        run('pin', 'phone', mode=mode)
        assert (personal / '.pins').read_text().splitlines() == ['phone', 'vim']
        run('unpin', 'phone', mode=mode)
        assert 'vim' in run('list', mode=mode).stdout.splitlines()[1]
        run('pin', '../tmux', mode=mode, ok=False)
        assert stat.S_IMODE((personal / '.pins').stat().st_mode) == 0o600
    # Ignore invalid, duplicate, and removed topics in the optional order file.
    (personal / '.pins').write_text('vim\nvim\n../../escape\nmissing\nphone\n')
    listing = run('list').stdout
    assert listing.count('My Vim') == 1 and 'missing' not in listing
    assert 'PRIVATE' in run('menu', input='1\n').stdout
    assert 'PRIVATE' in run('menu', input='/needle.*\n9999999999999\n00\nvim\n').stdout
    assert 'PRIVATE' in run('menu', input='01\n').stdout
    assert run('menu', input='q\n').stdout == ''
    assert run('menu', input='').stdout == ''
    assert run('menu', mode='enhanced', input='q\n').stdout == ''
    assert run('menu', input='/\nq\n').returncode == 0

    # Neither symlinks nor hard links may redirect edit into a bundled guide.
    private.unlink()
    private.symlink_to(ROOT / 'sheets/vim.md')
    run('edit', 'vim', extra={'EDITOR': str(editor)}, ok=False)
    private.unlink()
    fixture = Path(folder) / 'fixture'
    (fixture / 'vanilla').mkdir(parents=True)
    (fixture / 'sheets').mkdir()
    shutil.copyfile(ROOT / 'vanilla/reference-library', fixture / 'vanilla/reference-library')
    (fixture / 'sheets/vim.md').write_bytes(original)
    os.link(fixture / 'sheets/vim.md', private)
    result = sp.run([BASH, str(fixture / 'vanilla/reference-library'), 'edit', 'vim'],
                    text=True, capture_output=True, env=dict(env, EDITOR=str(editor)))
    assert result.returncode != 0 and 'hard link' in result.stderr, result.stderr
    private.unlink()
    assert (ROOT / 'sheets/vim.md').read_bytes() == original
    # Relative XDG paths are invalid per the XDG convention; use HOME fallback.
    run('edit', 'local', extra={'XDG_CONFIG_HOME': 'relative', 'EDITOR': str(editor)})
    assert (home / '.config/shell-kit/sheets/local.md').exists()

    # Phone/manual window routing uses no percentage-sized popup; roomy desktop
    # routing retains the native popup. Stub commands keep the live server safe.
    tmux = minimal / 'tmux'
    tmux.write_text('#!/bin/bash\n'
                    'if [ "$1" = display-message ]; then\n'
                    '  printf \'$1|@1|%%1|||%s\\n\' "${TEST_SIZE:-40|20}"\n'
                    'elif [ "$1" = list-panes ]; then exit 0\n'
                    'else printf "%s\\n" "$@" > "$HOME/tmux-args"; fi\n')
    tmux.chmod(0o755)
    less = minimal / 'less'
    less.write_text('#!/bin/bash\nexit 0\n')
    less.chmod(0o755)
    for size, profile, command in [('40|20', 'desktop', 'new-window'),
                                   ('180|50', 'phone', 'new-window'),
                                   ('180|50', 'desktop', 'display-popup')]:
        run('vim', extra={'TMUX': 'isolated-stub', 'TEST_SIZE': size,
                          'CHEAT_CLIENT': profile})
        assert (home / 'tmux-args').read_text().splitlines()[0] == command

print('PASS: private overrides, literal search, pin order, phone menu, safe editing')
print(sp.check_output([BASH, '-c', 'printf "Bash %s\\n" "$BASH_VERSION"'], text=True).strip())
