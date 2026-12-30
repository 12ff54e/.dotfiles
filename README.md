# Personal dotfiles

Use Git, a POSIX shell and Python 3.9 or newer. Keep this checkout in place
after installing. The first command below previews the links and the second
installs them.

```sh
./install.sh
./install.sh --apply
```

The installer links `~/.vimrc` and `~/.tmux.conf` to this checkout. The tmux
settings enable the mouse, focus events and vi keys in copy mode.

It also links personal instructions, agent definitions and the remote-write
prompt rule into the Codex home.
It honors `CODEX_HOME` and otherwise uses `~/.codex`. It leaves sign-in state,
command approvals and `config.toml` alone.

## Optional skills and assets

Clone [codex-skills](https://github.com/12ff54e/codex-skills) separately.
Choose the workspace where you want to use the shared assets.

```sh
git clone https://github.com/12ff54e/codex-skills.git "$HOME/codex-skills"
./install.sh --skills "$HOME/codex-skills" --workspace "$HOME/work" --apply
```

The installer uses relative links to the four skill folders. It keeps an
existing installation under the Codex home and otherwise uses
`~/.agents/skills`. The workspace gets a link to the design prompt and a
copy of `eigen.css` so a web server can read it independently.

## Local instructions

Pass `--local PATH` with `--workspace PATH` to include a trusted private
checkout. Its `AGENTS.md.in` extends the global instructions. Tracked files
under its `workspace/` directory map to the selected workspace. A matching
`hosts/<short-hostname>/` directory can supply more guidance. The installer
appends host instructions after the common ones.

Files ending in `.in` become regular files without that suffix. The installer
fills in `@WORKSPACE@` for text and `@WORKSPACE_SH@` for shell commands.
Other workspace files become links. Keep local details in the private
checkout. Edit the source templates and rerun the installer after changes.

If a file conflicts, installation stops before writing. To replace existing
regular files, preview again with `--backup-dir PATH` pointing to a new
directory. Review the list, then repeat with `--apply`. The installer saves
original files under their original paths inside that directory. It leaves
conflicting Vim settings, links and directories alone.
