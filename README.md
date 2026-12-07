# oh-my-ztty

A small launcher and optional presets for ztty. Open a local window, connect to a persistent remote terminal, and keep your configuration in ordinary text files.

[Website](https://lightjunction.github.io/oh-my-ztty/) · [中文](README.zh-CN.md) · [Install guide](docs/installation.md) · [Performance](docs/performance.md) · [0.2.1 workstation report](docs/reports/workspace-0.2.1.md)

`omztty terminal` runs your installed ztty with its normal configuration. `omztty ssh HOST SESSION` forwards directly to `ztty ssh`; OpenSSH supplies authentication and ztty keeps the remote session. The optional `omztty shell` command opens an independently installed [zrun](https://github.com/LIghtJUNction/zrun); `omztty shell --zsh` selects the Ink zsh preset.

## Install

### Linux installer

For graphical terminals and MCP connections, download [ztty](https://github.com/LIghtJUNction/ztty/releases/latest) and [SSMCP](https://github.com/LIghtJUNction/ssmcp/releases/latest) separately as needed. Download and inspect the suite installer before running it.

```sh
curl -fLO https://raw.githubusercontent.com/LIghtJUNction/oh-my-ztty/main/install.sh
sh install.sh
omztty shell
```

The installer uses the system package on Arch Linux. On other Linux distributions, use `sh install.sh --user` to install the launcher and presets for your account. Install component tools separately as needed. See the [installation guide](docs/installation.md) for package names and optional integrations.

The dotfile generation commands use Python 3.

### Arch Linux (AUR)

Install the [oh-my-ztty-git package](https://aur.archlinux.org/packages/oh-my-ztty-git) with an AUR helper:

```sh
yay -S oh-my-ztty-git
omztty doctor
```

Accept the replacement prompt if migrating from `oh-my-ztty-bin`. Run `omztty update` to rebuild the current package, or include development packages in regular updates with `yay -Syu --devel`. Configuration adoption remains explicit through the commands below. Before removing the package, run `omztty config remove` to restore adopted configurations, then remove it with your package manager. [Installation guide](docs/installation.md#arch-linux-aur) includes the `makepkg` route.

## The suite

| Component | Job |
| --- | --- |
| [ztty](https://github.com/LIghtJUNction/ztty) | Native terminal |
| [zshard](https://github.com/LIghtJUNction/zshard) | Original zsh framework: completion, suggestions, highlighting and lazy plugins |
| [zrc](https://github.com/LIghtJUNction/zrc) | Native Neovim and terminal-tool configuration with one warm Ink palette |
| [zdot](https://github.com/LIghtJUNction/zdot) | `no_std` dotfiles manager with plans, reversible links and explicit Git sync |
| [zfetch](https://github.com/LIghtJUNction/zfetch) | On-demand native system overview, zero crate dependencies |
| [ssmcp](https://github.com/LIghtJUNction/ssmcp) | On-demand MCP workspace connection for AI |
| [zmem](https://github.com/LIghtJUNction/zmem) | System memory pressure, managed background jobs and adaptive Swap |

Rolling packages contain the suite’s scripts and presets. The system package manager or each tool’s standalone installer handles the components and their updates. `BUILD.json` records the suite commit. The [0.2.6 release record](docs/reports/0.2.6/release.zh-CN.md) describes the already published combination. Your Linux distribution supplies zsh. See the [completion reference](docs/completions.md) for command and version coverage.

## System memory

Install zmem independently if you want system memory and Swap management. The suite leaves service setup and local policy to your system.

```sh
omztty memory status --json --processes
omztty memory plan --json
omztty memory run --class background -- cargo build
omztty memory rollback
```

Use `omztty memory setup` to enable an already installed `zmem.service`. [Memory policy and recovery](site/content/memory.md) explain defaults, workload classes and skipped setup.

## Ink preset

A warm graphite, linen and copper palette, generous spacing and a two-line prompt with the path, cached Git branch and command status. The prompt uses zsh builtins; ztty selects installed fonts through its native font reader. [Customize the preset](docs/installation.md#ink-appearance).

The [workstation report](docs/reports/workspace-0.2.1.md) records the deployed Ink configuration, desktop launch chain, broker reuse, recovery steps and acceptance scope.

## Make it your default workspace

### Shell settings and private sync

`omztty setup` guides local initialization, an optional zsh startup hook and a private dotfiles repository under your own GitHub account. Start locally with:

```sh
omztty setup --local --install-rc
omztty env set EDITOR nvim --shared
omztty env set PROJECT_ENDPOINT https://example.invalid
omztty env list
omztty path add ~/.local/bin
omztty path add ~/tools/bin --append
omztty rc add 10-aliases
omztty rc edit 10-aliases
omztty rc check
omztty rc status
```

Shared data and zsh snippets live in `~/.config/oh-my-ztty/profile/shell/`; machine-only environment values default to `~/.config/oh-my-ztty/local/env.tsv`. Values are hidden in lists. The `env file`, `path file` and `rc file NAME` commands print their locations, and the corresponding `edit` commands validate manual changes. PATH rules keep their order and expand `~/` for each machine.

Before Git is enabled, `rc backups` and `rc restore ID` manage local file versions. An independent profile Git repository switches shared shell changes to local commits and stops new snapshots. Use `sync history`, `sync restore REV [PATH]` and an explicit `sync push`; machine-only values stay outside Git. Synchronization accepts allowed text configuration and rejects binary files.

```sh
omztty setup --repo dotfiles
omztty sync status
omztty sync push
omztty update --config-only
omztty update --with-config
```

GitHub setup needs `gh auth login --hostname github.com`; commits need your Git `user.name` and `user.email`. Read the [shell guide](site/content/shell.md) and [private sync guide](site/content/dotfiles.md) for command examples, file formats and recovery.

### Application configuration

Start with `omztty config init`, then place your application files in `files/` and declare their targets in `profile.zdot`. The commands below start a new profile from an independently installed Ink preset.

~~~sh
omztty config init --ink
omztty config plan --json
omztty config apply --backup
~~~

Ink provides settings for zsh, ztty, Neovim, Kitty, Foot, Ghostty, tmux, fzf, bat, ripgrep and Git display. After upgrading, `omztty config refresh` updates the Ink files you have left unchanged. See [configuration and recovery](docs/configuration.md) for mappings and restoration.

## Everyday commands

```sh
omztty terminal        # Open ztty with your normal configuration
omztty ssh host work   # Use a persistent remote ztty session
omztty shell           # Try the shell in your current terminal
omztty info            # Native system overview
omztty doctor          # Check binaries, system dependencies and zmem service
omztty memory          # Inspect memory pressure and Swap
omztty ai context      # Emit explicit shell context
omztty ai connect      # Start ssmcp in your workspace
omztty dot plan --root ~/dotfiles --target "$HOME"  # Preview dotfile changes
omztty update          # Follow the rolling package or upstream sources
omztty uninstall       # Restore configs and remove a per-user installation
```

AI-generated commands are reviewed in the shell input line before execution. The suite does not start an AI model or resident agent at shell startup.

Current source builds also expose startup inspection through zfetch:

```sh
omztty info --boot         # Inspect startup services and configuration paths
omztty info --boot --json  # Read the same startup chain as JSON
```

## Develop together

```sh
git clone --recurse-submodules https://github.com/LIghtJUNction/oh-my-ztty.git
cd oh-my-ztty
python3 scripts/workspace.py status
python3 scripts/workspace.py sync
python3 scripts/workspace.py check
make bundle
```

`make bundle` packages the suite scripts and presets. Use `workspace.py sync` when developing against the component checkouts.

[Development and release guide](CONTRIBUTING.md) covers local checks, source updates and explicit version publication. [Architecture](docs/architecture.md) describes the runtime boundaries and extension interfaces.

MIT license. Performance claims and their measurement conditions belong together; see [the benchmark record](docs/performance.md).
