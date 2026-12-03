# git · see the state, then change it

**F5** toggle this sheet · F1 tmux · F2 vim · F3 grep · F4 aliases\
F6 agents\
Read `status` and `diff` before every commit. Check the branch you are on.

## Reach first

`sk git` shows status. `sk git diff`, `staged`, `log`, `branches`, `worktrees`
and `undo` provide focused views; `undo` shows reflog without changing files.
Learn the native commands below as you use these shortcuts.

```sh
git status -sb          # short status + branch and ahead/behind counts
git diff                # unstaged changes
git diff --staged       # what a commit would actually record
git add -p              # stage by hunk; review as you go
git commit              # opens $EDITOR for the message
git push                # send the current branch
git pull --ff-only      # refuse a surprise merge commit
git log --oneline -10   # recent history, one line each
```

`-sb` is the fastest orientation: branch, tracking, and every changed path.

## See what changed

```sh
git diff --stat                 # files and +/- counts, no content
git diff origin/main...HEAD     # your work since the fetched base
git diff HEAD~1 -- path/to/file # one file, against the previous commit
git show HEAD                   # the last commit, message and patch
git log -p -- path/to/file      # every change to one file
git log --oneline --graph --all # branch topology
```

Two dots compare endpoints; three dots compare against the merge base.\
`--` separates paths from revisions when a name could be either.

## Branches

```sh
git switch main                 # change branch
git switch -c feature/thing     # create and change
git switch -                    # back to the previous branch
git branch -vv                  # local branches, tracking and last commit
git branch -d old-branch        # delete; refuses if unmerged
git fetch --prune               # update remotes, drop deleted ones
```

`switch` and `restore` replace the overloaded `checkout`; both still work.

For concurrent work, make a separate checkout without moving the current one:

```sh
git fetch origin
git worktree add -b fix/issue ../fix-issue origin/main
git worktree list
```

## Undo, in increasing severity

```sh
git restore path                # discard unstaged changes to a file
git restore --staged path       # unstage, keep the edit
git commit --amend              # rewrite the last commit
git revert <sha>                # new commit undoing an old one
git reset --soft HEAD~1         # undo the commit, keep changes staged
git reset --hard <sha>          # DISCARDS working tree; no undo
```

`revert` is the safe choice on anything already pushed. Before `--hard`,
stash uncommitted work with `git stash push -u` or commit it. A commit SHA
or reflog entry only recovers commits, not discarded working-tree edits.

## Recover from a mistake

```sh
git reflog                      # every HEAD position, including "lost" ones
git reset --hard HEAD@{2}       # return to where you were two moves ago
git restore --source=<sha> path # one file, as of that commit
```

Reflog keeps unreferenced commits for about 90 days: a bad reset is
usually recoverable. [Official reference](https://git-scm.com/docs)

## Stash

```sh
git stash push -m 'wip: parser' # set aside tracked changes
git stash push -u               # include untracked files
git stash list                  # what is set aside
git stash pop                   # reapply the newest and drop it
git stash apply stash@{1}       # reapply an older one, keep it
```

## Find the commit that did it

```sh
git log -S 'functionName'       # commits that added or removed that text
git log -G 'regex'              # commits whose diff matches a pattern
git blame -- path/to/file       # last commit to touch each line
git blame -L 40,60 -- file      # only those lines
```

`-S` counts occurrences, `-G` matches the patch text; `-S` is usually what
you want when hunting where something appeared or vanished.

## Before you push

```sh
git log --oneline origin/main..HEAD   # what you are about to send
git diff origin/main...HEAD           # the whole change, as reviewed
git push                              # send the reviewed branch
```

Avoid rewriting shared history. If a force push is necessary on your own
branch, use `--force-with-lease` after fetching; it rejects a changed remote.
