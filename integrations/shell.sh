# Source from interactive Bash or Zsh. Existing user definitions win.
# shellcheck shell=bash
case $- in *i*) ;; *) return 0 2>/dev/null || exit 0 ;; esac
export SHELL_KIT_ROOT="$HOME/.local/share/shell-kit"
case ":$PATH:" in *":$HOME/.local/share/shell-kit-runtime/bin:"*) ;; *) export PATH="$HOME/.local/share/shell-kit-runtime/bin:$PATH" ;; esac
if [ ! -f "$HOME/.local/state/shell-kit/install.tsv" ]; then
    # Keep an existing installation usable until the owner runs the new manager.
    case ":$PATH:" in *":$SHELL_KIT_ROOT/bin:"*) ;; *) export PATH="$SHELL_KIT_ROOT/bin:$PATH" ;; esac
fi
case "${SHELL_KIT_COMPONENTS- helpers references tmux }" in *' helpers '*)

_sk_helpers=""
if [ -d "${SHELL_KIT_ROOT-}/helpers" ]; then
    _sk_helpers="$SHELL_KIT_ROOT/helpers"
elif [ -n "${BASH_SOURCE-}" ] && [ -d "$(dirname "$BASH_SOURCE")/../helpers" ]; then
    _sk_helpers="$(cd -P -- "$(dirname "$BASH_SOURCE")/../helpers" && pwd)"
fi
if [ -n "$_sk_helpers" ]; then
    [ -r "$_sk_helpers/functions.sh" ] && . "$_sk_helpers/functions.sh"
    [ -r "$_sk_helpers/aliases.sh" ] && . "$_sk_helpers/aliases.sh"
    [ -r "$_sk_helpers/prompt.sh" ] && . "$_sk_helpers/prompt.sh"
fi

if ! type aliases >/dev/null 2>&1; then
    function aliases {
        { alias; typeset -f; } | command shell-kit-search aliases "${1-}"
    }
fi
if ! typeset -f configs >/dev/null 2>&1 && ! alias configs >/dev/null 2>&1; then
    function configs {
        local _sk_login=0 _sk_shell _sk_binary
        if [ -n "${BASH_VERSION-}" ]; then
            _sk_shell=bash; _sk_binary=$BASH
            shopt -q login_shell && _sk_login=1
        else
            _sk_shell=zsh; _sk_binary=$(command -v zsh) || _sk_binary=zsh
            [[ -o login ]] && _sk_login=1
        fi
        CONFIGS_SHELL=$_sk_shell CONFIGS_BINARY=$_sk_binary CONFIGS_LOGIN=$_sk_login \
            CONFIGS_ZDOTDIR=${ZDOTDIR:-$HOME} command configs "$@"
    }
fi
if ! type sfind >/dev/null 2>&1; then
    function sfind { command shell-kit-search sfind "$@"; }
fi
if ! type dfind >/dev/null 2>&1; then
    function dfind { command shell-kit-search dfind "$@"; }
fi
if ! type pfind >/dev/null 2>&1; then
    function pfind { command shell-kit-search pfind "$@"; }
fi
if ! type fif >/dev/null 2>&1; then
    function fif {
        local query="${1:-}"
        local target="${2:-.}"
        [ -n "$query" ] || { printf 'Usage: fif PATTERN [DIR]\n' >&2; return 0; }
        local pager="cat"
        if [ -t 1 ] && command -v less >/dev/null 2>&1; then pager="less -R"; fi
        if command -v rg >/dev/null 2>&1; then
            command rg --line-number --color=auto -- "$query" "$target" 2>/dev/null | $pager || true
        else
            command grep -r -n -H -- "$query" "$target" 2>/dev/null | $pager || true
        fi
    }
fi
if ! type sshrefresh >/dev/null 2>&1; then
    function sshrefresh {
        # tmux refreshes its session environment on attach, not existing shells.
        # Read one value literally: never eval tmux's environment output.
        local _sk_agent
        if [ -z "${TMUX-}" ]; then
            printf 'sshrefresh: run inside your reattached tmux session\n' >&2
            return 1
        fi
        _sk_agent=$(command tmux show-environment SSH_AUTH_SOCK 2>/dev/null) || return 1
        case $_sk_agent in
            SSH_AUTH_SOCK=*) _sk_agent=${_sk_agent#SSH_AUTH_SOCK=} ;;
            *) printf 'sshrefresh: this session has no SSH agent\n' >&2; return 1 ;;
        esac
        if [ ! -S "$_sk_agent" ]; then
            printf 'sshrefresh: the session agent socket is unavailable\n' >&2
            return 1
        fi
        export SSH_AUTH_SOCK=$_sk_agent
        printf 'SSH agent socket refreshed from this tmux session.\n'
    }
fi
;; esac
case "${SHELL_KIT_COMPONENTS- helpers references tmux }" in *' tmux '*)
if ! type t >/dev/null 2>&1; then
    function t { command tmux-workspace "$@"; }
fi
if ! type tn >/dev/null 2>&1; then
    function tn {
        if command -v tmux-workspace >/dev/null 2>&1; then command tmux-workspace new "$@"
        elif command -v tsessions >/dev/null 2>&1; then command tsessions new "$@"
        elif [ -n "${TMUX-}" ]; then
            command tmux new-session -d -s "${1:?usage: tn NAME}" && command tmux switch-client -t "$1"
        else command tmux new-session -s "${1:?usage: tn NAME}"; fi
    }
fi
if ! type tk >/dev/null 2>&1; then
    function tk {
        if command -v tsessions >/dev/null 2>&1; then command tsessions kill "${1:?usage: tk PATTERN | SESSION:WINDOW}"
        else printf 'tk: needs tsessions; re-run shell-kit install.sh\n' >&2; return 1; fi
    }
fi
if ! type tfreeze >/dev/null 2>&1; then
    function tfreeze {
        if command -v tsessions >/dev/null 2>&1; then command tsessions freeze "${1:?usage: tfreeze PATTERN}"
        else printf 'tfreeze: needs tsessions; re-run shell-kit install.sh\n' >&2; return 1; fi
    }
fi
if ! type tthaw >/dev/null 2>&1; then
    function tthaw {
        if command -v tsessions >/dev/null 2>&1; then command tsessions thaw "${1:?usage: tthaw PATTERN}"
        else printf 'tthaw: needs tsessions; re-run shell-kit install.sh\n' >&2; return 1; fi
    }
fi
if ! type tl >/dev/null 2>&1; then
    function tl {
        if command -v tsessions >/dev/null 2>&1; then command tsessions list "$@"
        elif [ "$#" -gt 0 ]; then
            printf 'tl: searching needs tsessions; re-run shell-kit install.sh\n' >&2
            return 1
        else command tmux list-sessions; fi
    }
fi
if ! type ta >/dev/null 2>&1; then
    function ta {
        if command -v tmux-workspace >/dev/null 2>&1; then
            if [ "$#" -eq 0 ]; then command tmux-workspace
            else command tmux-workspace attach "$@"; fi
        elif command -v tsessions >/dev/null 2>&1; then command tsessions attach "$@"
        elif [ -n "${TMUX-}" ]; then command tmux switch-client -t "${1:?usage: ta NAME}"
        else command tmux attach-session -t "${1:?usage: ta NAME}"; fi
    }
fi
if ! type td >/dev/null 2>&1; then
    function td { command tmux detach-client; }
fi
;; esac
case "${SHELL_KIT_COMPONENTS- helpers references tmux }" in *' references '*)
function _sk_tmux { command cheat tmux; }
function _sk_vim { command cheat vim; }
function _sk_grep { command cheat grep; }
function _sk_aliases { command cheat aliases; }
function _sk_git { command cheat git; }
function _sk_agents { command cheat agents; }
if [ -n "${BASH_VERSION-}" ]; then
  if [ "${BASH_VERSINFO[0]}" -lt 4 ]; then
    # Bash 3.2 bind -x cannot execute the longer terminal F-key sequences.
    bind -x '"\C-x1":_sk_tmux'
    bind -x '"\C-x2":_sk_vim'
    bind -x '"\C-x3":_sk_grep'
    bind -x '"\C-x4":_sk_aliases'
    bind -x '"\C-x5":_sk_git'
    bind -x '"\C-x6":_sk_agents'
    bind '"\eOP":"\C-x1"'
    bind '"\eOQ":"\C-x2"'
    bind '"\eOR":"\C-x3"'
    bind '"\eOS":"\C-x4"'
    bind '"\e[11~":"\C-x1"'
    bind '"\e[12~":"\C-x2"'
    bind '"\e[13~":"\C-x3"'
    bind '"\e[14~":"\C-x4"'
    bind '"\e[15~":"\C-x5"'
    bind '"\e[17~":"\C-x6"'
  else
    bind -x '"\eOP":_sk_tmux'
    bind -x '"\eOQ":_sk_vim'
    bind -x '"\eOR":_sk_grep'
    bind -x '"\eOS":_sk_aliases'
    bind -x '"\e[11~":_sk_tmux'
    bind -x '"\e[12~":_sk_vim'
    bind -x '"\e[13~":_sk_grep'
    bind -x '"\e[14~":_sk_aliases'
    bind -x '"\e[15~":_sk_git'
    bind -x '"\e[17~":_sk_agents'
  fi
else
    zle -N _sk_tmux
    zle -N _sk_vim
    zle -N _sk_grep
    zle -N _sk_aliases
    zle -N _sk_git
    zle -N _sk_agents
    for _sk_map in emacs viins vicmd; do
        bindkey -M "$_sk_map" '\eOP' _sk_tmux
        bindkey -M "$_sk_map" '\eOQ' _sk_vim
        bindkey -M "$_sk_map" '\eOR' _sk_grep
        bindkey -M "$_sk_map" '\eOS' _sk_aliases
        bindkey -M "$_sk_map" '\e[11~' _sk_tmux
        bindkey -M "$_sk_map" '\e[12~' _sk_vim
        bindkey -M "$_sk_map" '\e[13~' _sk_grep
        bindkey -M "$_sk_map" '\e[14~' _sk_aliases
        bindkey -M "$_sk_map" '\e[15~' _sk_git
        bindkey -M "$_sk_map" '\e[17~' _sk_agents
    done
    unset _sk_map
fi
command cheat register
;; esac

case "${SHELL_KIT_COMPONENTS- helpers references tmux }" in *' tmux '*)
if [ "${SHELL_KIT_AUTO_TMUX-0}" = 1 ] && [ "${SHELL_KIT_NO_AUTO_TMUX-0}" != 1 ] &&
   [ -z "${_SK_AUTO_TMUX_DONE-}${TMUX-}" ] && [ -n "${SSH_CONNECTION-}${SSH_TTY-}" ] &&
   [ -t 0 ] && [ -t 1 ] && [ "${TERM-dumb}" != dumb ]; then
    # Register the client first. One attempt per shell, never exec: detach
    # returns to the SSH prompt and a second source does not attach again.
    _SK_AUTO_TMUX_DONE=1
    command tmux-workspace open "${SHELL_KIT_TMUX_SESSION:-main}" ||
        printf 'Automatic tmux attach failed; use t when ready.\n' >&2
fi
;; esac
