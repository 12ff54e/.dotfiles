"""Install personal dotfiles and optional workspace instructions."""

import argparse
import os
from pathlib import Path
import shlex
import shutil
import socket
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parent
HOME = Path.home()
CODEX = Path(os.environ.get("CODEX_HOME") or HOME / ".codex").expanduser().resolve()


def absolute(value):
    return Path(value).expanduser().resolve()


def render(template, workspace):
    text = template.read_text(encoding="utf-8")
    return text.replace("@WORKSPACE_SH@", shlex.quote(str(workspace))).replace(
        "@WORKSPACE@", str(workspace)
    ).encode()


def add_local_files(plan, local, workspace):
    """Append host guidance after common guidance. Only install tracked files."""
    host = socket.gethostname().split(".")[0]
    roots = [local, local / "hosts" / host]
    paths = subprocess.check_output(
        ["git", "ls-files", "-z", "--", "workspace", f"hosts/{host}/workspace"],
        cwd=local,
    )
    if not (local / "AGENTS.md.in").is_file() or not paths:
        raise SystemExit("Expected a local checkout with AGENTS.md.in and workspace files.")

    global_file = CODEX / "AGENTS.md"
    plan[global_file] = plan[global_file].read_bytes()
    for root in roots:
        extra = root / "AGENTS.md.in"
        if extra.is_file():
            plan[global_file] += b"\n" + render(extra, workspace)

        for raw in paths.split(b"\0"):
            source = local / os.fsdecode(raw)
            if not source.is_relative_to(root / "workspace"):
                continue
            dest = workspace / source.relative_to(root / "workspace")
            if source.is_symlink() or not source.is_file():
                raise SystemExit(f"Expected a regular source file at {source}")
            if source.suffix == ".in":
                dest = dest.with_suffix("")
                content = render(source, workspace)
                if dest in plan and dest.name == "AGENTS.md":
                    content = plan[dest] + b"\n" + content
                plan[dest] = content
            else:
                plan[dest] = source


def make_plan(args):
    # Paths become relative links, bytes become regular files.
    plan = {
        HOME / ".vimrc": ROOT / ".vimrc",
        HOME / ".tmux.conf": ROOT / ".tmux.conf",
        CODEX / "AGENTS.md": ROOT / "codex/AGENTS.md",
    }
    for folder, pattern in (("agents", "*.toml"), ("rules", "git-remote-writes.rules")):
        for source in sorted((ROOT / "codex" / folder).glob(pattern)):
            plan[CODEX / folder / source.name] = source

    if args.skills:
        for name in (
            "qzhong-cpp-style", "qzhong-figure-style", "qzhong-optimize", "qzhong-slide-style"
        ):
            source = args.skills / "skills" / name
            if not (source / "SKILL.md").is_file():
                raise SystemExit(f"Missing skill in {source}")
            legacy = CODEX / "skills" / name
            dest = HOME / ".agents" / "skills" / name
            if legacy.exists() or legacy.is_symlink():
                if dest.exists() or dest.is_symlink():
                    raise SystemExit(f"Two installed copies of {name}. Review {legacy} and {dest}.")
                dest = legacy
            plan[dest] = source

    if args.workspace:
        # A web server may have no access to the user's home directory.
        plan[args.workspace / "eigen.css"] = (ROOT / "assets/eigen.css").read_bytes()
        plan[args.workspace / "site-design-prompt.txt"] = ROOT / "assets/site-design-prompt.txt"
    if args.local:
        add_local_files(plan, args.local, args.workspace)
    return plan


def install(args):
    changes, backups, conflicts = {}, [], []
    for dest, value in make_plan(args).items():
        link = isinstance(value, Path)
        if link and not value.exists():
            raise SystemExit(f"Missing source {value}")
        # A standalone install links the public file. Combining it with
        # private guidance replaces only that link and leaves the source intact.
        owned_link = (args.local and dest == CODEX / "AGENTS.md" and dest.is_symlink()
                      and dest.resolve() == (ROOT / "codex/AGENTS.md").resolve())
        if dest.is_symlink() and link and dest.resolve() == value.resolve():
            continue
        if dest.is_file() and not dest.is_symlink():
            if not link and dest.read_bytes() == value:
                continue
            if args.backup_dir and dest != HOME / ".vimrc" and not (link and value.is_dir()):
                backups.append(dest)
            else:
                conflicts.append(dest)
        elif not owned_link and (dest.exists() or dest.is_symlink()):
            conflicts.append(dest)
        changes[dest] = value
        print(f"link {dest} -> {value}" if link else f"write {dest}")

    if conflicts:
        for dest in conflicts:
            print(f"Conflict at {dest}")
        raise SystemExit("No files changed. Review the conflicts first.")
    if backups:
        if args.backup_dir.exists() or args.backup_dir.is_symlink():
            raise SystemExit("Choose a new backup directory.")
        print(f"Back up {len(backups)} existing files under {args.backup_dir}")
    if args.local:
        scratch = args.workspace / "tmp"
        if scratch.exists() and not scratch.is_dir():
            raise SystemExit(f"Expected a directory at {scratch}")
        if not scratch.exists():
            print(f"create {scratch}")
    if not args.apply:
        print("Preview only. Pass --apply to install.")
        return

    if backups:
        args.backup_dir.mkdir(parents=True, mode=0o700)
        for dest in backups:
            backup = args.backup_dir / dest.relative_to(dest.anchor)
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dest, backup)

    for dest, value in changes.items():
        dest.parent.mkdir(parents=True, exist_ok=True)
        # Prepare each replacement on its destination filesystem for atomic rename.
        with tempfile.TemporaryDirectory(dir=dest.parent) as staging:
            new = Path(staging) / dest.name
            if isinstance(value, Path):
                new.symlink_to(os.path.relpath(value, dest.parent.resolve()))
            else:
                new.write_bytes(value)
                new.chmod(0o644 if dest.name == "eigen.css" else 0o600)
            new.replace(dest)
    if args.local:
        (args.workspace / "tmp").mkdir(exist_ok=True)
    print(f"Installed {len(changes)} files and links.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skills", type=absolute, help="path to the codex-skills checkout")
    parser.add_argument("--workspace", type=absolute, help="workspace for shared assets")
    parser.add_argument("--local", type=absolute, help="trusted private checkout for workspace guidance")
    parser.add_argument("--backup-dir", type=absolute, help="back up and replace conflicting regular files")
    parser.add_argument("--apply", action="store_true", help="apply the previewed changes")
    args = parser.parse_args()
    if args.local and not args.workspace:
        parser.error("--local requires --workspace")
    os.umask(0o077)
    install(args)


if __name__ == "__main__":
    main()
