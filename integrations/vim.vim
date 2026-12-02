" Sheila's read-only references. Vim and Neovim; no plugin dependency.
if exists('g:loaded_shell_kit') | finish | endif
let g:loaded_shell_kit = 1
let s:root = expand('~/.local/share/shell-kit')
let s:command = s:root . '/bin/cheat'
let s:owner = 'vim-' . getpid()
" Keep the predecessor's automatic sidebar disabled after installer migration.
augroup CheatsheetAuto
  autocmd!
augroup END

function! ShellKitSheet(topic, auto) abort
  if a:topic !~# '^[A-Za-z0-9_-]\+$'
    echoerr 'Shell-kit: invalid reference name'
    return
  endif
  if a:auto && ((empty($TMUX) && &columns < 120) || index(['desktop', 'macbook'], trim(system(shellescape(s:command) . ' profile'))) < 0)
    return
  endif
  if !empty($TMUX)
    let cmd = shellescape(s:command) . ' ' . (a:auto ? 'auto ' : '') . shellescape(a:topic) . ' ' . shellescape($TMUX_PANE) . ' ' . shellescape(s:owner)
    call system(cmd)
    return
  endif
  let home = win_getid()
  let sheets = filter(getwininfo(), 'v:val.tabnr == tabpagenr() && getwinvar(v:val.winid, "shell_kit", "") != ""')
  for win in sheets
    if getwinvar(win.winid, 'shell_kit') == a:topic
      if !a:auto | call win_execute(win.winid, 'close') | endif
      return
    endif
  endfor
  let path = trim(system(shellescape(s:command) . ' path ' . shellescape(a:topic)))
  if v:shell_error || !filereadable(path)
    echohl WarningMsg | echom 'Shell-kit: reference unavailable: ' . a:topic | echohl None
    return
  endif
  if &columns < 120
    " Manual help in its own tab leaves the edited file untouched.
    tabnew
  elseif empty(sheets)
    execute 'topleft ' . min([80, &columns * 2 / 5]) . 'vnew'
  else
    call win_gotoid(sheets[0].winid)
    belowright new
  endif
  call setline(1, readfile(path))
  let w:shell_kit = a:topic
  setlocal buftype=nofile bufhidden=wipe noswapfile nobuflisted
  if !exists('g:syntax_on') | syntax enable | endif
  if !exists('g:markdown_fenced_languages') | let g:markdown_fenced_languages = ['sh', 'python', 'vim'] | endif
  setlocal filetype=markdown nonumber norelativenumber wrap linebreak
  setlocal readonly nomodifiable winfixwidth
  nnoremap <buffer> q :close<CR>
  normal! gg
  if &columns >= 120 | call win_gotoid(home) | endif
endfunction

function! s:Notice(message) abort
  echohl WarningMsg | echom 'Shell-kit: ' . a:message | echohl None
endfunction

" Named commands work on a phone without function keys or modifier chords.
" A fresh tab keeps the user's layout and changed buffers exactly where they were.
function! s:Help() abort
  let origin = win_getid()
  tabnew
  let w:shell_kit = 'menu'
  let b:shell_kit_origin = origin
  setlocal buftype=nofile bufhidden=wipe noswapfile nobuflisted
  call setline(1, [
        \ 'Sheila: Vim actions',
        \ 'j/k or arrows: choose. Enter: run. q: close.',
        \ '',
        \ ':SkPractice    Learn by editing a disposable scratch tab',
        \ ':SkReplace     Replace literal text; confirm each match',
        \ ':SkSelect paragraph   Select lines until the next blank',
        \ ':SkSelect match       Select up to the next search hit',
        \ ':%SkCopy       Copy the whole file to the clipboard',
        \ ':SkColumns 2   Two views of this file in a new tab',
        \ ':SkColumns 3   Three views in a new tab',
        \ ':SkColumns 4   Four views in a new tab',
        \ ':SkShell       Open a shell; type exit to return',
        \ ':SkRef vim     Open the full Vim reference',
        \ ':SkRef tmux    Open the tmux reference',
        \ '',
        \ 'On your file: select with V, then :SkCopy',
        \ 'to copy selected lines. :SkReplace accepts a range too.',
        \ 'u undoes an edit; Esc cancels a selection.',
        \ 'Vim grammar: operator + motion = action.',
        \ 'Try ciw (change inside word), then . (repeat).'])
  setlocal nomodifiable readonly nonumber norelativenumber wrap linebreak
  nnoremap <silent><buffer> <CR> :call <SID>MenuAction()<CR>
  nnoremap <silent><buffer> q :close<CR>
  normal! 4G
endfunction

function! s:MenuAction() abort
  let action = matchstr(getline('.'), '^:\zs\%(%\)\?Sk\w\+\%( \%(paragraph\|match\|[234]\|vim\|tmux\)\)\?')
  if empty(action) | return | endif
  let origin = get(b:, 'shell_kit_origin', 0)
  if empty(getwininfo(origin))
    call s:Notice('the original window has closed; reopen :SkHelp from your file')
    return
  endif
  close
  call win_gotoid(origin)
  execute action
endfunction

function! s:Practice() abort
  tabnew
  setlocal buftype=nofile bufhidden=wipe noswapfile nobuflisted
  call setline(1, [
        \ 'VIM PLAYGROUND — edit freely; :q closes without saving.',
        \ 'Esc means move. i means type. u means undo.',
        \ '1. Move to a fruit. Type ciw, type pear, then Esc.',
        \ '2. Move to another fruit. Type . to repeat that change.',
        \ 'apple banana apple orange',
        \ '',
        \ '3. On the first line below, try :SkSelect paragraph',
        \ '   Then y to copy, p to put, and u to undo.',
        \ 'first line of a paragraph',
        \ 'second line of a paragraph',
        \ 'last line of a paragraph',
        \ '',
        \ '4. Search /target then Enter. n repeats; N goes back.',
        \ '   From before a target, :SkSelect match stops before it.',
        \ 'start here -> some words -> target -> more words -> target',
        \ '',
        \ '5. :SkReplace asks for literal text and its replacement.',
        \ '   Try a/b with c&d. y=yes, n=no, a=remaining, q=stop.',
        \ 'a/b + a/b + a.b + a[b] (punctuation is literal)',
        \ '',
        \ '6. :SkColumns 2 gives two views in a fresh tab.',
        \ '   In either view, :edit path opens another file.',
        \ '   :wincmd w moves focus; :tabclose returns here.',
        \ '7. :SkShell opens a shell. Type exit to come back.',
        \ '8. :SkHelp opens the action menu; q closes it.',
        \ '',
        \ 'Native building blocks: dw, ciw, ci", vip, ggVG.',
        \ 'Help: :help motion.txt or :SkRef vim.',
        \ 'This is scratch text. :write /your/path saves a copy.'])
  setlocal filetype=text
  normal! gg
endfunction

function! s:Replace(first, last) abort
  if !&modifiable || &readonly
    call s:Notice('open a writable buffer before replacing')
    return
  endif
  call inputsave()
  try
    let before = input('Literal text to find (empty cancels): ')
    if empty(before) | return | endif
    let after = input('Replace with (empty deletes; Ctrl-C cancels): ')
  catch /^Vim:Interrupt$/
    return
  finally
    call inputrestore()
  endtry
  if before =~# '[\r\n]' || after =~# '[\r\n]'
    call s:Notice('find and replacement text must fit on one line')
    return
  endif
  " smagic + escaping keeps replacement literal and visible at confirmation.
  " Protect against gdefault, sticky edcompatible flags and Vi's s/pattern/%/.
  let old_edcompatible = exists('+edcompatible') ? &edcompatible : 0
  let old_cpo = &cpoptions
  try
    if exists('+edcompatible') | set noedcompatible | endif
    set cpoptions-=/
    execute 'keepjumps keeppatterns ' . a:first . ',' . a:last
          \ . 'smagic/\V\C' . escape(before, '\/') . '/'
          \ . escape(after, '\/&~') . '/' . (&gdefault ? '' : 'g') . 'c'
  catch /^Vim\%((\a\+)\)\=:E486:/
    call s:Notice('literal text not found')
  finally
    if exists('+edcompatible') | let &edcompatible = old_edcompatible | endif
    let &cpoptions = old_cpo
  endtry
endfunction

function! s:Select(kind) abort
  if a:kind ==# 'paragraph'
    if getline('.') =~# '^\s*$'
      call s:Notice('move onto a nonblank line first')
      return
    endif
    let blank = search('^\s*$', 'nW')
    normal! V
    call cursor(blank ? blank - 1 : line('$'), 1)
  elseif a:kind ==# 'match'
    if empty(@/)
      call s:Notice('search with /text first')
      return
    endif
    let hit = searchpos(@/, 'nW')
    if !hit[0]
      call s:Notice('no further match below the cursor; search does not wrap')
      return
    endif
    normal! v
    call cursor(hit)
    if &selection !=# 'exclusive'
      if hit[1] > 1
        normal! h
      else
        call cursor(hit[0] - 1, 1)
        normal! $
      endif
    endif
  else
    call s:Notice('use :SkSelect paragraph or :SkSelect match')
  endif
endfunction

function! s:Columns(count) abort
  if a:count !~# '^[234]$'
    call s:Notice('use :SkColumns 2, 3 or 4')
    return
  endif
  if &columns < str2nr(a:count) * 20
    call s:Notice('not enough width; use :tab split for another full-size view')
    return
  endif
  tab split
  for unused in range(2, str2nr(a:count))
    rightbelow vsplit
  endfor
  wincmd =
  wincmd t
  echom 'New tab; :edit FILE in each column. :wincmd w changes focus. :tabclose returns.'
endfunction

function! s:Copy(first, last) abort
  let command = s:root . '/vanilla/clipboard'
  if !executable(command)
    call s:Notice('clipboard helper unavailable; update shell-kit')
    return
  endif
  call system(shellescape(command) . ' copy', join(getline(a:first, a:last), "\n") . "\n")
  if v:shell_error
    call s:Notice('clipboard unavailable; run sk clip help in a shell')
  else
    echom 'Clipboard requested for ' . (a:last - a:first + 1) . ' line(s); the terminal may require permission'
  endif
endfunction

function! s:Topics(lead, line, pos) abort
  return filter(['tmux', 'vim', 'grep', 'aliases', 'git', 'agents', 'learn', 'terminal', 'credentials'], 'stridx(v:val, a:lead) == 0')
endfunction

" A user's commands and key maps always win.
if exists(':SkHelp') != 2
  command SkHelp call <SID>Help()
endif
if exists(':SkPractice') != 2
  command SkPractice call <SID>Practice()
endif
if exists(':SkReplace') != 2
  command -range=% SkReplace call <SID>Replace(<line1>, <line2>)
endif
if exists(':SkSelect') != 2
  command -nargs=1 SkSelect call <SID>Select(<q-args>)
endif
if exists(':SkColumns') != 2
  command -nargs=1 SkColumns call <SID>Columns(<q-args>)
endif
if exists(':SkCopy') != 2
  command -range=% SkCopy call <SID>Copy(<line1>, <line2>)
endif
if exists(':SkShell') != 2
  command SkShell shell
endif
if exists(':SkRef') != 2
  command -nargs=1 -complete=customlist,<SID>Topics SkRef call ShellKitSheet(<q-args>, 0)
endif

function! ShellKitCleanup() abort
  " Quitting the last work window must not leave Vim stranded in help.
  let wins = filter(getwininfo(), 'v:val.tabnr == tabpagenr()')
  let work = filter(copy(wins), 'getwinvar(v:val.winid, "shell_kit", "") == ""')
  if len(work) == 1 && work[0].winid == win_getid()
    for win in wins
      if getwinvar(win.winid, 'shell_kit', '') != ''
        call win_execute(win.winid, 'close')
      endif
    endfor
  endif
endfunction

for [s:key, s:topic] in [['F1','tmux'], ['F2','vim'], ['F3','grep'], ['F4','aliases'], ['F5','git'], ['F6','agents']]
  if empty(maparg('<' . s:key . '>', 'n'))
    execute 'nnoremap <silent> <' . s:key . '> :call ShellKitSheet("' . s:topic . '", 0)<CR>'
  endif
  if empty(maparg('<' . s:key . '>', 'i'))
    execute 'inoremap <silent> <' . s:key . '> <C-O>:call ShellKitSheet("' . s:topic . '", 0)<CR>'
  endif
  if empty(maparg('<' . s:key . '>', 'x'))
    execute 'xnoremap <silent> <' . s:key . '> :<C-U>call ShellKitSheet("' . s:topic . '", 0)<CR>gv'
  endif
endfor
augroup ShellKit
  autocmd!
  autocmd VimEnter * call ShellKitSheet('vim', 1)
  autocmd QuitPre * call ShellKitCleanup()
  autocmd VimLeavePre * if !empty($TMUX) | call system(shellescape(s:command) . ' close-owner ' . shellescape(s:owner)) | endif
augroup END
