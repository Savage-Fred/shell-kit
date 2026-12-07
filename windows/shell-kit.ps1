# shell-kit for PowerShell 7 on Windows: the helpers, aliases and F1-F6 sheets,
# plus the bash habits a Windows prompt lacks. Load it from $PROFILE (README
# "Windows"). Rules match integrations/shell.sh: existing user definitions win,
# missing optional tools degrade quietly, nothing is installed.
#
# $SHELL_KIT may name the checkout. It is required when this file is run as
# text from \\wsl.localhost (RemoteSigned refuses to dot-source scripts from
# that share, and $PSScriptRoot is empty for text-run scripts).

$SHELL_KIT = if ($SHELL_KIT) { $SHELL_KIT } elseif ($PSScriptRoot) { Split-Path $PSScriptRoot } else { '' }

# A name is free when nothing claims it, or only PowerShell's own look-alike
# does: an alias to a Verb-Noun cmdlet, or the built-in mkdir function (the
# only built-in function these names hit). Anything the owner defined first is
# left alone, however it was defined: a missing source file does not mean
# built-in, since functions typed or run as text have none either.
# global: the helpers below call these at run time, long after this file ran.
# Drive lookups, not Get-Command: an unknown name makes Get-Command scan every
# installed module, which cost ~1 s of startup across these checks.
function global:_sk_free([string]$Name) {
    $f = Get-Item "Function:$Name" -ErrorAction Ignore
    if ($f) { return $Name -eq 'mkdir' -and -not $f.ScriptBlock.File -and -not $f.Module }
    $a = Get-Item "Alias:$Name" -ErrorAction Ignore
    if ($a) { return $a.Definition -match '^[A-Za-z]+-[A-Za-z]+$' }
    return $true
}

# First real executable for NAME outside the Windows directory. System32 sits
# earlier on PATH than scoop/winget/Git, so a bare `sort` or `find` would run
# Windows' own unrelated tools. Git for Windows ships GNU find/diff/xargs in
# usr\bin without putting it on PATH, so that folder is the fallback.
function global:_sk_exe([string]$Name) {
    if ($global:SkExe -and $global:SkExe.ContainsKey($Name)) { return $global:SkExe[$Name] }
    $hit = Get-Command $Name -CommandType Application -All -ErrorAction Ignore |
        Where-Object { $_.Source -notlike "$env:SystemRoot\*" } |
        Select-Object -First 1 -ExpandProperty Source
    if ($hit) { return $hit }
    if ($IsWindows) {
        $git = Join-Path $env:ProgramFiles "Git\usr\bin\$Name.exe"
        if (Test-Path $git) { return $git }
    }
}

# One PATH scan for every tool looked up below, with plain file checks.
# Get-Command costs ~35 ms per name on a long PATH, and ~600 ms batched when
# names are missing; this loop is a few ms. Load-time only: helpers called
# later do a live lookup.
$SkGnu = 'cat', 'cp', 'mv', 'rm', 'rmdir', 'sort', 'tee', 'sleep', 'echo', 'pwd', 'mkdir', 'touch',
         'head', 'tail', 'wc', 'cut', 'tr', 'uniq', 'date', 'diff', 'find', 'xargs'
$SkWsl = 'tn', 'ta', 'tl', 'td', 'tk', 'tfreeze', 'tthaw', 'tmenu', 'tmux', 'pgp'
$global:SkExe = @{}
$SkDirs = @($env:PATH -split [IO.Path]::PathSeparator | Where-Object { $_ -and $_ -notlike "$env:SystemRoot*" })
$SkExt = if ($IsWindows) { '.exe' } else { '' }
if ($IsWindows) { $SkDirs += Join-Path $env:ProgramFiles 'Git\usr\bin' }
foreach ($n in $SkGnu + $SkWsl + @('ls', 'eza', 'starship')) {
    $global:SkExe[$n] = $null
    foreach ($d in $SkDirs) {
        $p = Join-Path $d "$n$SkExt"
        if ([IO.File]::Exists($p)) { $global:SkExe[$n] = $p; break }
    }
}

# ------------------------------------------------- bash-like line editing
# Profiles can run before the host imports PSReadLine, so test for a console
# rather than for the module. Redirected `pwsh -c` runs would error on these.
$SkInteractive = $Host.Name -eq 'ConsoleHost' -and -not [Console]::IsInputRedirected -and -not [Console]::IsOutputRedirected
if ($SkInteractive) {
    Import-Module PSReadLine
    Set-PSReadLineOption -EditMode Emacs -BellStyle None       # readline's defaults
    Set-PSReadLineKeyHandler -Key Tab -Function Complete       # common prefix, list on 2nd Tab
}

# ------------------------------------------- GNU tools over the look-alikes
# Aliases outrank functions and PATH, so PowerShell's must go before a real
# `rm -rf` or `ls -la` can run. Only when the real tool is installed.
if ($IsWindows) {
    foreach ($n in $SkGnu) {
        $exe = _sk_exe $n
        if ($exe -and (_sk_free $n)) {
            Remove-Item "Alias:$n", "Function:$n" -Force -ErrorAction Ignore
            Set-Alias $n $exe -Force -Option AllScope -Scope Global
        }
    }
}

# helpers/aliases.sh: directory listings, eza first. --color on every form
# because bash re-expands `ll` -> `ls -la` -> `ls --color=auto -la`.
if (_sk_exe eza) {
    $SkLs = @{ ls = ''; ll = '-la'; l = '-l'; la = '-a'; lt = '--tree' }
    $SkLsCmd = _sk_exe eza
} elseif (_sk_exe ls) {
    $SkLs = @{ ls = '--color=auto'; ll = '--color=auto -la'; l = '--color=auto -l'; la = '--color=auto -a' }
    $SkLsCmd = _sk_exe ls
}
if ($SkLs) {
    foreach ($n in $SkLs.Keys) {
        if (_sk_free $n) {
            Remove-Item "Alias:$n" -Force -ErrorAction Ignore
            Set-Item "Function:global:$n" ([scriptblock]::Create("& '$SkLsCmd' $($SkLs[$n]) @args"))
        }
    }
}

# ------------------------------------------------ bash builtins pwsh lacks
if (_sk_free which) {
    function global:which {
        param([Parameter(Mandatory)][string]$Name, [switch]$All)
        $found = Get-Command $Name -All:$All -ErrorAction SilentlyContinue
        if (-not $All) { $found = $found | Select-Object -First 1 }
        foreach ($c in $found) {
            if ($c.CommandType -eq 'Application') { $c.Source }
            else { "$($c.Name): $($c.CommandType) -> $("$($c.Definition)".Trim())" }
        }
    }
}
# PowerShell's `type` is cat; the sheets teach bash's `type` / `type -a`.
if (_sk_free type) {
    Remove-Item Alias:type -Force -ErrorAction Ignore
    function global:type { if ($args[0] -eq '-a') { which $args[1] -All } else { which $args[0] } }
}
if (_sk_free export) {
    function global:export { foreach ($kv in $args) { $k, $v = "$kv" -split '=', 2; Set-Item "env:$k" $v } }
}

# ------------------------------------------------------------- helpers
# fif PATTERN [DIR]: rg|grep -> fzf with a bat preview; plain matches when piped.
if (_sk_free fif) {
    function global:fif {
        param([string]$Query, [string]$Dir = '.')
        if (-not $Query) { Write-Host 'Usage: fif PATTERN [DIR]'; return }
        $rg = _sk_exe rg
        if ([Console]::IsOutputRedirected -or -not (_sk_exe fzf)) {
            if ($rg) { & $rg --line-number -- $Query $Dir } else { Select-String -Path "$Dir\*" -Pattern $Query -Recurse:$false }
            return
        }
        $preview = if (_sk_exe bat) { 'bat --style=numbers --color=always --highlight-line {2} -- {1}' } else { 'type {1}' }
        # Search from inside DIR: a C:\ path would put a colon in fzf's ':' fields.
        Push-Location $Dir
        try {
            & $rg --color=always --line-number --no-heading --smart-case -- $Query . |
                fzf --ansi --delimiter : --preview $preview `
                    --preview-window 'up,60%,border-bottom,+{2}+3/3,~3'
        } finally { Pop-Location }
    }
}
# sfind TEXT [DIR]: literal text, full paths, one line of context.
if (_sk_free sfind) {
    function global:sfind {
        param([Parameter(Mandatory)][string]$Text, [string]$Dir = '.')
        $root = (Resolve-Path $Dir).ProviderPath
        if (_sk_exe rg) { rg --fixed-strings --line-number --with-filename --context 1 --color=auto -- $Text $root }
        else { Get-ChildItem $root -Recurse -File | Select-String -SimpleMatch $Text -Context 1 }
    }
}
# dfind PART [DIR]: directories by partial name.
if (_sk_free dfind) {
    function global:dfind {
        param([Parameter(Mandatory)][string]$Part, [string]$Dir = '.')
        $root = (Resolve-Path $Dir).ProviderPath
        if (_sk_exe fd) { fd --type d --hidden --exclude .git -i -- $Part $root }
        else {
            Get-ChildItem $root -Recurse -Directory -Force -ErrorAction Ignore |
                Where-Object { $_.FullName -notmatch '[\\/]\.git([\\/]|$)' -and $_.Name -like "*$Part*" } |
                ForEach-Object FullName
        }
    }
}
# pfind TEXT FILE: from each match through the next blank line.
if (_sk_free pfind) {
    function global:pfind {
        param([Parameter(Mandatory)][string]$Text, [Parameter(Mandatory)][string]$File)
        $emit = $false; $n = 0
        foreach ($line in [IO.File]::ReadLines((Resolve-Path -LiteralPath $File).ProviderPath)) {
            $n++
            if ($line -match '^\s*$') { if ($emit) { '' }; $emit = $false; continue }
            if ($emit -or $line.Contains($Text)) { $emit = $true; "${n}: $line" }
        }
    }
}
# aliases [QUERY] [-All]: definitions from $PROFILE and shell-kit. One letter =
# name prefix; longer = name or body substring. -All adds PowerShell's own.
if (_sk_free aliases) {
    function global:aliases {
        param([string]$Query = '', [switch]$All)
        # Module aliases carry a Source; PowerShell's own point at Verb-Noun cmdlets.
        $cmds = Get-Command -CommandType Alias, Function | Where-Object {
            $All -or ($_.CommandType -eq 'Function' -and ($_.ScriptBlock.File -eq $PROFILE -or $_.Name -in $global:SK_NAMES)) -or
                     ($_.CommandType -eq 'Alias' -and -not $_.Source -and $_.Definition -notmatch '^[A-Za-z]+-[A-Za-z]+$') }
        foreach ($c in $cmds | Sort-Object Name -Unique) {
            $body = "$($c.Definition)".Trim()
            $hit = if ($Query.Length -eq 1) { $c.Name.StartsWith($Query, 'OrdinalIgnoreCase') }
                   else { $c.Name -like "*$Query*" -or $body -like "*$Query*" }
            if ($hit) { "`n$($c.Name)"; $body }
        }
    }
}
# cheat [NAME]: the sheets in this checkout; no name lists them.
if (_sk_free cheat) {
    function global:cheat {
        param([string]$Name)
        $dir = if ($env:SHELL_KIT_SHEETS) { $env:SHELL_KIT_SHEETS } else { Join-Path $SHELL_KIT 'sheets' }
        if (-not $Name) { (Get-ChildItem $dir -Filter *.md).BaseName; return }
        $sheet = Join-Path $dir "$Name.md"
        if (-not (Test-Path $sheet)) { Write-Error "no sheet '$Name' in $dir"; return }
        if (_sk_exe bat) { bat --language=md --paging=always --style=plain $sheet }
        elseif (_sk_exe less) { less $sheet }
        else { Get-Content $sheet }
    }
}
# F1-F6, as on the shell side. Runs inside the key handler so the typed line survives.
if ($SkInteractive) {
    $i = 1
    foreach ($sheet in 'tmux', 'vim', 'grep', 'aliases', 'git', 'agents') {
        $sb = [scriptblock]::Create("cheat $sheet; [Microsoft.PowerShell.PSConsoleReadLine]::InvokePrompt()")
        Set-PSReadLineKeyHandler -Chord "F$i" -ScriptBlock $sb -Description "shell-kit: cheat $sheet"
        $i++
    }
}

# ------------------------------------------------ Linux-only tools, via WSL
# tmux and gpg have no native Windows build, so these run the shell-kit
# functions inside WSL from the current folder. `bash -ic` loads the WSL
# ~/.bashrc, where shell-kit defines them. $env:SHELL_KIT_WSL_DISTRO picks a
# distribution other than the default.
if ($IsWindows -and (Get-Command wsl.exe -ErrorAction Ignore)) {
    function global:_sk_wsl {
        $d = if ($env:SHELL_KIT_WSL_DISTRO) { @('-d', $env:SHELL_KIT_WSL_DISTRO) } else { @() }
        wsl.exe @d --cd (Get-Location).ProviderPath -e bash -ic '"$@"' _ @args
    }
    foreach ($n in $SkWsl) {
        if ((_sk_free $n) -and -not (_sk_exe $n)) {
            Set-Item "Function:global:$n" ([scriptblock]::Create("_sk_wsl $n @args"))
        }
    }
}

# --------------------------------------------------------------- prompt
# helpers/prompt.sh: starship when installed, the existing prompt otherwise.
# Starship's prompt lives in a dynamic module named starship; skip if it's set up.
$SkStarship = _sk_exe starship
if ($SkStarship -and (Get-Command prompt).Source -ne 'starship') {
    Invoke-Expression (& $SkStarship init powershell)
}

# What `aliases` lists as shell-kit's: text-run functions have no source file.
$global:SK_NAMES = @('which', 'type', 'export', 'fif', 'sfind', 'dfind', 'pfind', 'aliases', 'cheat',
                     'ls', 'll', 'l', 'la', 'lt', 'tn', 'ta', 'tl', 'td', 'tk', 'tfreeze', 'tthaw', 'tmenu', 'tmux', 'pgp')
Remove-Variable n, d, p, SkDirs, SkExt, exe, i, sheet, sb, SkLs, SkLsCmd, SkStarship, SkInteractive, SkGnu, SkWsl -ErrorAction Ignore
$global:SkExe = $null   # tools installed after startup must be found by a live lookup
