# Installation

## Requirements

The suite installs the launcher, shell presets and completions. Its package build uses Git and Python 3.11 or newer. Install zsh 5.9 or newer. Install native [zrun](https://github.com/LIghtJUNction/zrun) for the default shell, or use `omztty shell --zsh` for the zsh preset.

For graphical sessions, download and install [ztty](https://github.com/LIghtJUNction/ztty/releases/latest) separately. For MCP connections, download and install [SSMCP](https://github.com/LIghtJUNction/ssmcp/releases/latest) separately. Make both commands available on PATH. These integrations are optional.

Install `zfetch-project-z` (or `zfetch-project-z-bin`) for system information on Arch. The launcher resolves zfetch, zdot and zmem through PATH. For richer zsh integration, install Project Z [zshard](https://github.com/LIghtJUNction/zshard) separately and set `ZSHARD_HOME` if its files are outside `/usr/share/zshard`. The zsh preset otherwise uses native zsh completion. For `config init --ink` and `config refresh`, install [Project Z zrc](https://github.com/LIghtJUNction/zrc) profiles and set `OMZTTY_INK_PROFILE` to the directory containing `profile.zdot` if the profile is outside `/usr/share/project-z/zrc/profiles/ink`. Profile deployment needs standalone [zdot](https://github.com/LIghtJUNction/zdot).

## Arch Linux (AUR)

Install the [oh-my-ztty-git package](https://aur.archlinux.org/packages/oh-my-ztty-git) with an AUR helper:

```sh
yay -S oh-my-ztty-git
omztty doctor
omztty shell
```

With Git and Arch's `base-devel` tools installed, the package can also be built directly:

```sh
git clone https://github.com/LIghtJUNction/oh-my-ztty.git
cd oh-my-ztty/packaging/aur/oh-my-ztty-git
makepkg -si
```

Pacman owns the launcher at `/usr/bin/omztty` and presets under `/usr/share/oh-my-ztty`. Upgrading removes the old private `/usr/lib/oh-my-ztty/bin`. Accept the replacement prompt if migrating from `oh-my-ztty-bin`. Update directly with `omztty update` or include development packages in regular updates:

```sh
yay -Syu --devel
```

If you adopted the application profile, run `omztty config refresh` after upgrading. This updates defaults you have not changed. Use the package manager to remove the runtime.

If an older per-user installation is also on your PATH, use `/usr/bin/omztty` to select the package explicitly.

Restore adopted configurations before removing the package:

```sh
omztty config remove
sudo pacman -R oh-my-ztty-git
```

## Install per user

Use the installer to keep the suite under your own account. Download it as a file, then run it:

```sh
curl -fLO https://raw.githubusercontent.com/LIghtJUNction/oh-my-ztty/main/install.sh
sh install.sh --user
~/.local/bin/omztty doctor
```

The installer packages the current suite scripts, verifies the archive, then installs under `${XDG_DATA_HOME:-$HOME/.local/share}/oh-my-ztty`.

Commands go into `~/.local/bin` by default. You can use the absolute launcher path to initialize configuration and save its PATH entry:

```sh
~/.local/bin/omztty setup --local
~/.local/bin/omztty path add "$HOME/.local/bin"
~/.local/bin/omztty rc install
```

Open a new zsh session to load it. For the current shell, add the directory once:

```sh
export PATH="$HOME/.local/bin:$PATH"
```

An unrelated existing `omztty` executable stops installation. The installer links `omztty` and removes legacy tool symlinks it owns.

## System memory manager

Install zmem independently for memory and Swap management. `omztty memory status` queries the installed tool. Use `omztty memory setup` to enable an existing `zmem.service`. For an explicit per-user installation that also enables the existing service, run `sh install.sh --user --memory-manager`.

See [memory policy and recovery](memory.md) for defaults, workload classes and AI output.

## Local and remote terminals

```sh
omztty terminal
omztty ssh my-server work
omztty ssh --terminal my-server work
omztty ssh --list my-server
```

The terminal commands execute the installed ztty and preserve its arguments, configuration, shell and broker selection. The remote server needs ztty; OpenSSH uses your existing SSH aliases, identities and host verification. `Ctrl+]` detaches from a terminal attachment while the remote session remains available. Use `omztty ssh --help` for the options supported by your installed version.

`omztty shell` starts the independent native zrun shell in the current terminal. Install zrun separately, or choose `omztty shell --zsh` for the optional zsh preset. To open that preset in a new window explicitly, run `omztty terminal -e omztty shell --zsh`. Terminal and SSH commands do not require zrun.

Adopt the Ink profile using the configuration steps below. The launcher does not select a second terminal configuration or create a private broker address. Your login shell and startup files remain under your control.

## Set up your own shell settings

Run the setup wizard after installation:

```sh
omztty setup
```

It prepares the standard profile, offers to connect your ordinary zsh startup file and can create a private GitHub dotfiles repository under your signed-in account. The remote step is optional; `omztty setup --local` prepares local configuration without it.

Manage settings directly from the command line:

```sh
omztty env set EDITOR nvim --shared
omztty path add "$HOME/.local/bin"
omztty rc add aliases
omztty rc edit aliases
omztty rc check
```

The [shell guide](shell.md) explains the values, file paths, manual editing and version history. The [dotfiles guide](dotfiles.md#synchronize-the-suite-profile) covers private synchronization and restoring configuration on another machine.

Once the profile has its own Git repository, shared shell changes made by these commands become local commits. Run `omztty sync history` to inspect them and `omztty sync push` when you want to upload them. Git mode stops new file snapshots; machine-specific values and the home rc startup block remain local.

## Adopt the default workspace

Ink provides the suite's zsh, terminal and editor defaults. To use Ink, initialize a new profile before running shell setup, then inspect and apply it.

```sh
omztty config init --ink
omztty config plan --json
omztty config apply --backup
omztty config status
```

`--backup` saves existing files before replacing them with managed links. `omztty config remove` restores those originals. The [configuration guide](configuration.md) explains each profile, personal settings and the optional Git display include.

Open a new zsh session after adoption. Editable files live under `${XDG_CONFIG_HOME:-$HOME/.config}/oh-my-ztty/profile`. The journal and backups live under `${XDG_STATE_HOME:-$HOME/.local/state}/zdot/oh-my-ztty`. HOME adoption requires an absolute `XDG_CONFIG_HOME` within HOME; roots outside HOME are rejected.

Suite upgrades preserve the editable profile. Run `omztty config refresh` after upgrading to update files that still match their shipped defaults. Custom edits, added files and deliberately removed files are preserved.

Personal completion files belong in `${XDG_CONFIG_HOME:-$HOME/.config}/oh-my-ztty/completions/`. The preset registers that directory for on-demand loading. It stays outside the runtime and survives updates and uninstallation.

## System overview

Run `omztty info` to display system information through the installed zfetch utility. `omztty zfetch` invokes the same tool directly. The shell does not run it automatically.

## Install options

Choose another absolute command directory or omit the desktop entry:

```sh
sh install.sh --bin-dir "$HOME/bin" --no-desktop
```

A new installation creates a desktop entry by default. `--no-desktop` disables it; `--desktop` enables it again. When neither option is supplied, repeat installations and updates preserve the last successful choice.

Disabling an existing installation removes only desktop links that still point to this suite. Replacement files and foreign links are preserved. Enabling the entry stops if an unrelated file or link already occupies its path.

Personal shell configuration belongs outside the release directory. See [configuration](configuration.md) before adding aliases, themes or plugins.

## Offline installation

Download an archive and its matching `.sha256` file from the same published release. The x86_64 example below uses [this release](https://github.com/LIghtJUNction/oh-my-ztty/releases/tag/v0.3.0).

```sh
sh install.sh --from ./oh-my-ztty-0.3.0-linux-x86_64.tar.gz
```

Use the aarch64 archive on ARM64. If you have already obtained the digest from the release record, the installer's `--sha256` option can supply it instead of a sidecar file.

## Update or reinstall

For a per-user installation:

```sh
omztty update
```

To update the profile from your own configured Git repository, select a configuration update explicitly:

```sh
omztty update --config-only
omztty update --with-config
```

`--config-only` pulls the profile without changing the runtime. `--with-config` updates a per-user suite and pulls its profile. The profile must have a clean Git working tree and a fast-forward update available. Use `omztty sync status` to inspect local edits first.

If you adopted a home profile, run `omztty config refresh` after updating to receive changes to unmodified shipped defaults. Upgrade the AUR runtime through your AUR helper; its profile can still be updated with `omztty update --config-only`.

To change the desktop entry choice during an update, select one option:

```sh
omztty update --no-desktop
omztty update --desktop
```

Updates retain the desktop-entry choice saved by your last successful installation. Either option above changes that choice after the update succeeds.

A `current` link selects the active suite runtime. Updates remove unused verified runtimes and preserve any runtime still referenced by live processes or a profile baseline.

Before activation, the installer prepares an audited completion cache. A failed preparation leaves the previous version active. Reinstalling the same archive verifies the existing files; it preserves and reports an installed version that has been modified.

## Uninstall

For a per-user installation:

```sh
omztty uninstall
```

Uninstallation restores the adopted `omztty config` home profile before removing the runtime. Failed restoration or inconsistent deployment records preserve the installation for recovery. After restoration, suite-owned installation files and links are removed; personal profiles, additions, completion files and history are retained.

Independent repositories deployed through `omztty dot` have a separate lifecycle. Use [zdot remove](dotfiles.md#remove-a-deployment) first if you also want to restore those deployments.
