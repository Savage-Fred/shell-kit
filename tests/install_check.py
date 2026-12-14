#!/usr/bin/env python3
"""Exercise component installation with synthetic configs and a minimal PATH."""
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BASH = os.environ.get('SHELL_KIT_TEST_BASH', '/bin/bash')
assert (ROOT / 'install.sh').exists(), 'Bash component installer is missing'

with tempfile.TemporaryDirectory(prefix='shell-kit-install-') as folder:
    home = Path(folder) / 'home with spaces'
    home.mkdir()
    minimal = Path(folder) / 'bin'
    minimal.mkdir()
    for name in ('bash', 'awk', 'cat', 'cmp', 'cp', 'date', 'dirname', 'ln',
                 'mkdir', 'mktemp', 'mv', 'readlink', 'rm', 'stty', 'tail',
                 'chmod', 'grep', 'find', 'sort', 'tr'):
        (minimal / name).symlink_to(BASH if name == 'bash' else shutil.which(name))
    env = dict(os.environ, HOME=str(home), PATH=str(minimal),
               ZDOTDIR=str(home / 'custom zsh'),
               XDG_CONFIG_HOME=str(home / 'custom config'))
    for key in ('TMUX', 'TMUX_PANE', 'BASH_ENV', 'ENV'):
        env.pop(key, None)
    (home / '.bashrc').write_text('alias mine="echo preserved"\n')
    foreign = home / '.codex/skills/tmux-reference'
    def run(*args, ok=True):
        result = sp.run([BASH, str(ROOT / 'install.sh'), *args],
                        env=env, text=True, capture_output=True)
        if ok:
            assert result.returncode == 0, result.stdout + result.stderr
        return result
    args = ('--components', 'helpers,references,skill', '--mode', 'vanilla')
    original = (home / '.bashrc').read_bytes()
    run(*args, '--dry-run')
    assert (home / '.bashrc').read_bytes() == original
    assert not (home / '.local').exists(), 'dry run wrote installation state'
    run(*args, '--yes')
    installed = (home / '.bashrc').read_bytes()
    assert b'alias mine=' in installed
    # A mistyped or unset selection must never silently remove components.
    state = home / '.local/state/shell-kit/install.tsv'
    saved = state.read_bytes()
    for value in ('', ',helpers', 'helpers,', 'helpers,,skill', 'helpers\nreferences'):
        for flag in ('--dry-run', '--yes'):
            result = run('--components', value, flag, ok=False)
            assert result.returncode != 0, (value, flag, result.stdout)
            assert '--components' in result.stderr
            assert state.read_bytes() == saved
            assert (home / '.bashrc').read_bytes() == installed
            assert (home / '.local/share/shell-kit-runtime/bin/cheat').is_symlink()
    backups = home / '.local/state/shell-kit/backups'
    after_install = sorted(path.name for path in backups.iterdir())
    assert len(after_install) == 1, after_install
    backup_dir = backups / after_install[0]
    assert re.match(r'^\d{8}_\d{6}$', backup_dir.name), f"Backup directory {backup_dir.name} is not YYYYMMDD_HHMMSS"
    manifest = backup_dir / 'manifest.txt'
    checksums = backup_dir / 'checksums.sha256'
    assert manifest.is_file() and manifest.stat().st_size > 0, "Manifest missing or empty"
    assert checksums.is_file() and checksums.stat().st_size > 0, "Checksums missing or empty"
    backed_files = [f for f in backup_dir.iterdir() if f.is_file() and f.name not in ('manifest.txt', 'checksums.sha256', 'files.tsv')]
    assert len(backed_files) > 0, "No backed up files found in backup dir"
    for bf in backed_files:
        assert bf.stat().st_size > 0, f"Backed up file {bf} is empty"
    run(*args, '--yes')
    assert (home / '.bashrc').read_bytes() == installed, 'rerun changed config'
    # A rerun that replaces nothing must not leave an empty backup directory.
    assert sorted(path.name for path in backups.iterdir()) == after_install, after_install
    # Old versions used random names. Sort by age, never their lexical names;
    # the fresh timestamped backup must survive migration.
    for index in range(14):
        legacy = backups / 'install.Z{:05d}'.format(index)
        legacy.mkdir()
        os.utime(legacy, (946684800 + index, 946684800 + index))
    (home / '.bashrc').write_bytes(installed + b'# drift\n')
    run(*args, '--yes')
    remaining = sorted(path.name for path in backups.iterdir())
    assert len(remaining) == 10, remaining
    assert 'install.Z00005' not in remaining, remaining
    assert 'install.Z00006' in remaining, remaining
    assert any(name not in after_install and (re.match(r'^\d{8}_\d{6}$', name) or name.startswith('install.20'))
               for name in remaining), remaining
    (home / '.bashrc').write_bytes(installed)
    runtime = home / '.local/share/shell-kit-runtime/bin'
    assert (runtime / 'cheat').exists() and not (runtime / 'tmenu').exists()
    assert not (runtime / 'tsessions').exists(), 'unselected component installed tsessions'
    assert (runtime / 'sk').exists() and not (runtime / 'tmux-workspace').exists()
    # With no pager, a popup would close as soon as cat exits. Keep the sheet
    # in the calling shell's scrollback, even when invoked from inside tmux.
    fake_tmux = minimal / 'tmux'
    fake_tmux.write_text('#!/bin/sh\nexit 99\n')
    fake_tmux.chmod(0o755)
    plain = sp.run([str(runtime / 'cheat'), 'tmux'], env=dict(env, TMUX='test'),
                   text=True, capture_output=True)
    assert plain.returncode == 0, plain.stderr
    assert plain.stdout == (ROOT / 'sheets/tmux.md').read_text(), plain.stdout
    fake_tmux.unlink()
    assert not (home / '.tmux.conf').exists(), 'unselected component installed'
    assert (Path(env['ZDOTDIR']) / '.zshrc').exists()
    assert not (home / '.zshrc').exists(), 'ignored ZDOTDIR'
    shell = sp.run([BASH, '--noprofile', '--norc', '-ic',
                    '. "$HOME/.bash_profile"; type sfind; cheat list'],
                   env=env, text=True, capture_output=True)
    assert shell.returncode == 0 and 'sfind' in shell.stdout, shell.stderr
    assert 'Sheets:' in shell.stdout
    shell = sp.run([BASH, '--noprofile', '--norc', '-ic',
                    '. "$HOME/.bash_profile"; type configs; configs'],
                   env=dict(env, SHELL='/bin/zsh'), text=True, capture_output=True)
    assert shell.returncode == 0 and 'configs is a function' in shell.stdout, shell.stderr
    assert 'bash ' in shell.stdout and '~/.bashrc' in shell.stdout, shell.stdout
    sample = home / 'sample'
    sample.write_text('before\nneedle.*\nafter\n\nother\n')
    pfind = sp.check_output([str(runtime / 'shell-kit-search'), 'pfind',
                            'needle.*', str(sample)], env=env, text=True)
    assert pfind == '2: needle.*\n3: after\n\n', pfind
    definitions = "alias ll='ls -l'\nalias gs='git status'\nremote ()\n{\n    ssh \"$@\"\n}\n"
    for query, expected, absent in [('l', 'll', 'remote'), ('ssh', 'remote', 'll'), ('git', 'gs', 'remote')]:
        result = sp.run([str(runtime / 'shell-kit-search'), 'aliases', query],
                        input=definitions, env=env, text=True, capture_output=True, check=True)
        assert expected in result.stdout and absent not in result.stdout, result.stdout
    # A broken legacy cached tool link must not crash a new installation.
    (runtime / 'tmux').symlink_to(home / 'removed version/tmux')
    run(*args, '--yes')
    if shutil.which('tmux'):
        (minimal / 'tmux').symlink_to(shutil.which('tmux'))
        run('--components', 'tmux', '--mode', 'vanilla', '--yes')
        assert (runtime / 'tsessions').exists(), 'tsessions link missing when tmux selected'
        run('--components', 'references', '--yes')
        assert not (runtime / 'tsessions').exists(), 'deselection left tsessions'
        (minimal / 'tmux').unlink()
    else:
        run('--components', 'references', '--yes')
    assert not (runtime / 'shell-kit-search').exists(), 'deselection left helper'
    assert not (runtime / 'configs').exists(), 'deselection left configs'
    run('--uninstall', '--yes')
    assert (home / '.bashrc').read_bytes() == original
    assert not (runtime / 'cheat').exists()
    assert not (runtime / 'tsessions').exists(), 'uninstall left tsessions'
    foreign.mkdir()
    (foreign / 'mine').write_text('unrelated skill')
    run('--components', 'helpers', '--yes')
    assert (foreign / 'mine').read_text() == 'unrelated skill'
    run('--uninstall', '--yes')
    assert (foreign / 'mine').exists(), 'uninstall removed an unowned component'
    print('PASS: dependency-free install, dry-run, selection, startup, rerun, removal')

with tempfile.TemporaryDirectory(prefix='shell-kit-backup-names-') as folder:
    home = Path(folder)
    env = dict(os.environ, HOME=folder, ZDOTDIR=folder)
    originals = {}
    for name, base in [('.bashrc', 'startup'), ('.zshrc', '0'), ('.bash_profile', 'manifest.txt')]:
        target = home / base
        originals[str(target.resolve())] = data = f'# original {name}\n'.encode()
        target.write_bytes(data)
        (home / name).symlink_to(base)
    sp.run([BASH, str(ROOT / 'install.sh'), '--components', 'helpers', '--yes'],
           env=env, check=True, capture_output=True)
    backup, = (home / '.local/state/shell-kit/backups').iterdir()
    index = dict(row.split('\t') for row in (backup / 'files.tsv').read_text().splitlines())
    assert {target: (backup / slot).read_bytes() for slot, target in index.items()} == originals
    manifest = (backup / 'manifest.txt').read_text().splitlines()
    assert manifest[0].startswith('# shell-kit backup manifest')
    assert [row.split('\t')[:2] for row in manifest[2:]] == [[path, i] for i, path in index.items()]
    if shutil.which('sha256sum'):
        sp.run(['sha256sum', '-c', 'checksums.sha256'], cwd=backup, check=True, capture_output=True)
    print('PASS: symlink targets cannot overwrite numbered backups or their metadata')

with tempfile.TemporaryDirectory(prefix='shell-kit-conflict-') as folder:
    home = Path(folder)
    env = dict(os.environ, HOME=folder, ZDOTDIR=folder,
               XDG_CONFIG_HOME=str(home / '.config'))
    (home / '.bashrc').write_text('untouched\n')
    (home / '.zshrc').write_text('# BEGIN SHELL-KIT\nunterminated\n')
    result = sp.run([BASH, str(ROOT / 'install.sh'), '--components',
                     'helpers', '--yes'], env=env, text=True, capture_output=True)
    assert result.returncode != 0, 'malformed block accepted'
    assert (home / '.bashrc').read_text() == 'untouched\n', 'partial install'
    assert not (home / '.local/share/shell-kit').exists(), 'partial link install'
    print('PASS: malformed existing config is rejected before writes')

if os.geteuid() != 0:
    with tempfile.TemporaryDirectory(prefix='shell-kit-readonly-') as folder:
        home = Path(folder)
        env = dict(os.environ, HOME=folder, ZDOTDIR=folder)
        (home / '.bashrc').write_text('untouched\n')
        (home / '.zshrc').write_text('readonly\n')
        (home / '.zshrc').chmod(0o444)
        result = sp.run([BASH, str(ROOT / 'install.sh'), '--components',
                         'helpers', '--yes'], env=env, text=True, capture_output=True)
        assert result.returncode != 0
        assert (home / '.bashrc').read_text() == 'untouched\n', 'partial readonly install'
        assert not list(home.glob('*.shell-kit.*')), 'temporary config leaked'
        print('PASS: read-only configurations fail before any user config changes')

with tempfile.TemporaryDirectory(prefix='shell-kit-existing-') as folder:
    home = Path(folder)
    config = home / 'xdg config'
    zsh = home / 'zsh config'
    env = dict(os.environ, HOME=folder, XDG_CONFIG_HOME=str(config), ZDOTDIR=str(zsh))
    target = home / 'my actual bashrc'
    target.write_text('alias mine="echo kept"\n')
    target.chmod(0o600)
    (home / '.bashrc').symlink_to(target.name)
    (config / 'nvim').mkdir(parents=True)
    (config / 'nvim/init.lua').write_text('vim.g.original_config = 1\n')
    (home / '.vim').mkdir()
    (home / '.vim/vimrc').write_text('set number\n')
    command = [BASH, str(ROOT / 'install.sh'), '--components',
               'helpers,references,vim', '--mode', 'vanilla', '--yes']
    if not (shutil.which('vim') or shutil.which('nvim')):
        rejected = sp.run(command, env=env, text=True, capture_output=True)
        assert rejected.returncode and 'needs Vim or Neovim' in rejected.stdout
        assert target.read_text() == 'alias mine="echo kept"\n'
        print('SKIP Vim integration: no vim or nvim, verified refusal instead')
        command[3] = 'helpers,references'
    sp.run(command, env=env, check=True, capture_output=True)
    assert (home / '.bashrc').is_symlink(), 'installer replaced a user symlink'
    assert target.stat().st_mode & 0o777 == 0o600
    assert not (home / '.vimrc').exists(), 'installer shadowed existing Vim config'
    if shutil.which('nvim'):
        nvim = sp.run(['nvim', '--headless', '+lua print(vim.g.original_config, vim.g.loaded_shell_kit)', '+qa'],
                      env=env, text=True, capture_output=True)
        assert nvim.returncode == 0 and '1 1' in nvim.stderr, nvim.stderr
    if shutil.which('zsh'):
        result = sp.run(['zsh', '-ic', 'type sfind'], env=env, text=True, capture_output=True)
        assert result.returncode == 0, result.stderr
    sp.run([BASH, str(ROOT / 'install.sh'), '--uninstall', '--yes'],
           env=env, check=True, capture_output=True)
    assert target.read_text() == 'alias mine="echo kept"\n'
    assert (config / 'nvim/init.lua').read_text() == 'vim.g.original_config = 1\n'
    print('PASS: custom config locations, symlinks and permissions')

with tempfile.TemporaryDirectory(prefix='shell-kit-shared-rc-') as folder:
    home = Path(folder)
    env = dict(os.environ, HOME=folder, ZDOTDIR=folder)
    target = home / 'sharedrc'
    target.write_text('alias mine="echo kept"\n')
    for name in ('.bashrc', '.zshrc', '.bash_profile'):
        (home / name).symlink_to(target.name)
    sp.run([BASH, str(ROOT / 'install.sh'), '--components', 'helpers',
            '--mode', 'vanilla', '--yes'], env=env, check=True, capture_output=True)
    notes = home / 'notes'
    (notes / 'needle-dir').mkdir(parents=True)
    (notes / 'log.txt').write_text('before\nthe needle is here\nafter\n\nlater\n')
    for name in ('bash', 'zsh'):
        if shutil.which(name):
            result = sp.run([name, '-ic', 'type sfind'], env=env, text=True, capture_output=True)
            assert result.returncode == 0, result.stderr
            # The helpers keep their documented meaning: sfind searches file
            # contents with a line of context, dfind finds directories by name,
            # pfind prints a match through the next blank line.
            result = sp.run([name, '-ic', 'cd "$HOME/notes" && sfind needle . && echo ---- && dfind needle . '
                             '&& echo ---- && pfind needle log.txt'],
                            env=env, text=True, capture_output=True)
            found, folders, paragraph = (result.stdout + '--------').split('----')[:3]
            assert 'log.txt:2:the needle is here' in found and 'log.txt-1-before' in found, (name, result.stdout, result.stderr)
            assert 'needle-dir' in folders and 'log.txt' not in folders, (name, result.stdout, result.stderr)
            assert '2: the needle is here' in paragraph and '3: after' in paragraph and 'later' not in paragraph, \
                (name, result.stdout, result.stderr)
    assert target.read_text().count('BEGIN SHELL-KIT') == 1
    print('PASS: Bash and Zsh can share the same physical startup file')

with tempfile.TemporaryDirectory(prefix='shell-kit-keeps-mine-') as folder:
    home = Path(folder) / 'home'
    home.mkdir()
    # A controlled PATH: no starship or eza from the developer's machine.
    tools = Path(folder) / 'bin'
    tools.mkdir()
    for name in ('bash', 'zsh', 'ls', 'awk', 'cat', 'cmp', 'cp', 'date', 'dirname', 'ln',
                 'mkdir', 'mktemp', 'mv', 'readlink', 'rm', 'stty', 'tail',
                 'chmod', 'grep', 'find', 'sort', 'tr'):
        found = BASH if name == 'bash' else shutil.which(name)
        if found:
            (tools / name).symlink_to(found)
    env = dict(os.environ, HOME=str(home), ZDOTDIR=str(home), PATH=str(tools))
    for key in ('TMUX', 'TMUX_PANE', 'BASH_ENV', 'ENV', 'SHELL_KIT_COMPONENTS', 'STARSHIP_SHELL'):
        env.pop(key, None)
    custom = ("PS1='MINE> '\nalias ll='echo my-ll'\nalias la='echo my-la'\n"
              "function ls { echo my-ls; }\nfunction sfind { echo my-sfind; }\n")
    (home / '.bashrc').write_text(custom)
    (home / '.zshrc').write_text(custom)
    sp.run([BASH, str(ROOT / 'install.sh'), '--components', 'helpers',
            '--mode', 'vanilla', '--yes'], env=env, check=True, capture_output=True)
    probe = ('echo "PS1=[$PS1]"; alias ll la l; alias ls 2>/dev/null || echo ls-alias-absent; '
             'ls; sfind x')
    for name in ('bash', 'zsh'):
        if (tools / name).exists():
            result = sp.run([str(tools / name), '-ic', probe], env=env, text=True, capture_output=True)
            # Kept: prompt, ll, la, the ls and sfind functions. Filled: the free name l.
            for expected in ('PS1=[MINE> ]', "ll='echo my-ll'", "la='echo my-la'", 'ls-alias-absent',
                             'my-ls', 'my-sfind', "l='ls -l'"):
                assert expected in result.stdout, (name, expected, result.stdout, result.stderr)
    print('PASS: an installed helpers component keeps the existing prompt, aliases and functions')

if shutil.which('nvim'):
    with tempfile.TemporaryDirectory(prefix='shell-kit-legacy-vim-') as folder:
        home = Path(folder)
        env = dict(os.environ, HOME=folder, ZDOTDIR=folder,
                   XDG_CONFIG_HOME=str(home / '.config'))
        (home / '.vimrc').write_text('augroup CheatsheetAuto\n'
            'autocmd VimEnter * let g:legacy_opened = 1\naugroup END\n'
            '" BEGIN SHELL-KIT\naugroup CheatsheetAuto\nautocmd!\naugroup END\n'
            '" END SHELL-KIT\n')
        sp.run([BASH, str(ROOT / 'install.sh'), '--components',
                'references,vim', '--mode', 'vanilla', '--yes'],
               env=env, check=True, capture_output=True)
        result = sp.run(['nvim', '--headless', '-u', str(home / '.vimrc'),
                         '+doautocmd VimEnter', '+lua print(vim.g.legacy_opened or 0)', '+qa'],
                        env=env, text=True, capture_output=True)
        assert result.returncode == 0 and result.stderr.strip() == '0', result.stderr
        print('PASS: migrating Vim keeps the predecessor automatic sidebar disabled')

with tempfile.TemporaryDirectory(prefix='shell-kit-old-install-') as folder:
    home = Path(folder)
    env = dict(os.environ, HOME=folder, ZDOTDIR=folder)
    for key in ('TMUX', 'TMUX_PANE', 'BASH_ENV', 'ENV', 'SHELL_KIT_COMPONENTS'):
        env.pop(key, None)
    (home / '.local/share').mkdir(parents=True)
    (home / '.local/share/shell-kit').symlink_to(ROOT)
    (home / '.bashrc').write_text('. "$HOME/.local/share/shell-kit/integrations/shell.sh"\n')
    result = sp.run([BASH, '-ic', 'cheat list; type sfind; type tmenu'],
                    env=env, text=True, capture_output=True)
    assert result.returncode == 0 and 'Sheets:' in result.stdout, result.stderr
    assert not (home / '.local/state/shell-kit/install.tsv').exists()
    print('PASS: previous installation remains usable before running the new manager')
