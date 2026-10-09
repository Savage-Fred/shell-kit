# Credentials · reuse access, keep keys on their device

`sk auth` checks agent availability without displaying credentials.

## The usual SSH path

Use a separate SSH key per device, with a passphrase and the OS keychain/agent.
Install only its **public** key on the destination. Private keys, API tokens,
and full dotfiles do not belong in shell-kit, guides or the scratch stack.

```sh
ssh-add -l                  # local fingerprints; don't post the output
ssh-add ~/.ssh/id_ed25519   # load your chosen existing private key
ssh HOST                   # use your existing SSH config alias
```

On Apple's OpenSSH, `ssh-add --apple-use-keychain KEY` can store the passphrase
in Keychain. That flag is Apple-specific; Linux uses its own agent/keyring.
An iPhone SSH client manages its own keys; follow its device/keychain controls.

## Reattaching tmux after SSH reconnects

An old shell can retain an expired `SSH_AUTH_SOCK`. New tmux windows inherit
the environment refreshed on attach when the server's `update-environment`
includes it. Run `sshrefresh` to update this shell's socket, then `sk auth`.
The helper reads only that value, checks it is a socket, and never evaluates
it as code. If the session has no live socket, it leaves your shell unchanged.
You can also open a new shell with `t window`.

Inspect names only:

```sh
tmux show-options -g update-environment
```

Do not copy a socket path from another device: sockets belong to a host/session.
Do not `eval` a whole environment dump to repair a single stale variable.

## Agent forwarding is a deliberate per-host choice

Forwarding lets the remote host request signatures from your local agent.
It does not copy the key, but that host can use the agent while connected.
Prefer an independent host key or `ProxyJump` for hops. If forwarding is needed,
limit `ForwardAgent yes` to a trusted **Host** block; avoid enabling it for `*`.
Never disable host-key verification to make a shortcut work.

## Git and AI sign-in

Use the OS credential manager or the provider CLI's sign-in flow on each device.
Keep secrets out of remote URLs and avoid global exports in shell startup files.
`sk ask` uses the selected CLI's existing authentication; it does not transfer
credentials between providers or hosts. An expired login needs that CLI's login
flow, not a copied token file.

[OpenSSH agent forwarding](https://man.openbsd.org/ssh_config#ForwardAgent)
· `man ssh-add` documents the flags supported on this machine.
