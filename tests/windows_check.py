#!/usr/bin/env python3
"""Check windows/shell-kit.ps1 in a clean PowerShell 7.

Runs `pwsh` when present, or `pwsh.exe` from WSL through interop, always with
-NoProfile so the owner's $PROFILE is never read. The script is loaded the
way README "Windows" documents: as text, with $SHELL_KIT naming the checkout.
Optional tools (rg, fd, GNU coreutils) may or may not be installed, so only
behaviour that does not depend on them is asserted exactly.
"""
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def find_pwsh():
    """Return (argv prefix, runs-on-Windows) or (None, False)."""
    override = os.environ.get('SHELL_KIT_TEST_PWSH')
    if override:
        return [override], override.endswith('.exe')
    for name in ('pwsh', 'pwsh.exe'):
        path = shutil.which(name)
        if not path:
            continue
        # A Microsoft Store install is an app-execution alias under WindowsApps:
        # WSL cannot exec it directly ("Exec format error"), but cmd.exe can.
        if '/WindowsApps/' in path:
            return ['cmd.exe', '/c', 'pwsh.exe'], True
        return [path], name.endswith('.exe')
    return None, False


def native_path(path, windows):
    # pwsh.exe launched from WSL needs Windows paths (\\wsl.localhost\...).
    if not windows:
        return str(path)
    return sp.run(['wslpath', '-w', str(path)], text=True, capture_output=True,
                  check=True).stdout.strip()


def run(pwsh, windows, body):
    script = (
        "$ErrorActionPreference = 'Stop'\n"
        "$SHELL_KIT = '%s'\n"
        "%s\n"
        ". ([scriptblock]::Create((Get-Content -Raw (Join-Path $SHELL_KIT 'windows/shell-kit.ps1'))))\n"
        "%s\n"
    )
    pre, post = body
    text = script % (native_path(ROOT, windows).replace("'", "''"), pre, post)
    done = sp.run(pwsh + ['-NoLogo', '-NoProfile', '-NonInteractive', '-Command', '-'],
                  input=text, text=True, capture_output=True, timeout=120)
    return done.returncode, done.stdout.replace('\r\n', '\n'), done.stderr


FAILURES = []


def check(label, ok, detail=''):
    print(('ok   ' if ok else 'FAIL ') + label)
    if not ok:
        FAILURES.append(label)
        if detail:
            print('     ' + detail.replace('\n', '\n     '))


def main():
    pwsh, windows = find_pwsh()
    if not pwsh:
        print('SKIP: needs pwsh (PowerShell 7)')
        return 0
    try:
        sp.run(pwsh + ['-NoProfile', '-Command', 'exit'], capture_output=True, timeout=60)
    except OSError as e:
        # WSL with interop off (no WSLInterop binfmt entry) finds pwsh.exe on
        # PATH but cannot start it; run this suite from Windows instead.
        print('SKIP: cannot start %s (%s); WSL interop disabled?' % (pwsh[-1], e.strerror))
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        para = Path(tmp) / 'p.txt'
        para.write_text('line one\nneedle here\nstill para\n\nnext para\n')
        para_w = native_path(para, windows).replace("'", "''")

        code, out, err = run(pwsh, windows, ('', "'loaded'"))
        check('loads cleanly when not interactive',
              code == 0 and out.strip().endswith('loaded') and not err.strip(),
              'exit %d\n%s%s' % (code, out, err))

        code, out, err = run(pwsh, windows, ('', "pfind needle '%s'" % para_w))
        check('pfind prints the matching paragraph with line numbers',
              out == '2: needle here\n3: still para\n\n', repr(out) + err)

        code, out, err = run(pwsh, windows, (
            "function ll { 'mine' }\nfunction fif { 'mine too' }", 'll; fif x'))
        check('existing user definitions win', out.split() == ['mine', 'mine', 'too'],
              repr(out) + err)

        sheets = sorted(p.stem for p in (ROOT / 'sheets').glob('*.md'))
        code, out, err = run(pwsh, windows, ('', 'cheat'))
        check('cheat lists the checkout\'s sheets', sorted(out.split()) == sheets,
              repr(out) + err)

        code, out, err = run(pwsh, windows, (
            '', "$ErrorActionPreference = 'Continue'; cheat nosuch 2>&1 | Out-String"))
        check('cheat reports an unknown sheet', "no sheet 'nosuch'" in out, repr(out) + err)

        code, out, err = run(pwsh, windows, ('', 'aliases pf'))
        check('aliases finds shell-kit helpers by substring',
              out.split('\n')[1:2] == ['pfind'], repr(out) + err)

        code, out, err = run(pwsh, windows, ('', 'export SK_T=a=b; $env:SK_T'))
        check('export splits on the first =', out.strip() == 'a=b', repr(out) + err)

        code, out, err = run(pwsh, windows, ('', "type pfind"))
        check('type describes a function like bash',
              out.startswith('pfind: Function'), repr(out) + err)

        if windows or sys.platform == 'win32':
            code, out, err = run(pwsh, windows, ('', "(Get-Alias cat).Definition"))
            gnu_cat = sp.run(pwsh + ['-NoProfile', '-Command', '-'], text=True, capture_output=True,
                             input="(Get-Command cat.exe -All -EA Ignore | ? Source -notlike \"$env:SystemRoot\\*\").Count"
                             ).stdout.strip()
            if gnu_cat and gnu_cat != '0':
                check('cat is the GNU tool when one is installed',
                      out.strip().lower().endswith('cat.exe'), repr(out) + err)
            else:
                check('cat stays Get-Content without a GNU cat', out.strip() == 'Get-Content',
                      repr(out) + err)
    print('\n%s' % ('%d failed: %s' % (len(FAILURES), ', '.join(FAILURES)) if FAILURES else 'all passed'))
    return 1 if FAILURES else 0


if __name__ == '__main__':
    sys.exit(main())
