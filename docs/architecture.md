# Architecture

oh-my-ztty integrates independently installed Project Z tools. The package ships the launcher, presets and completions. Development can use Git submodules and the source lock to test an exact combination of component sources.

## Runtime

| Component | Work it owns | When it runs |
| --- | --- | --- |
| ztty | Terminal window, rendering and PTY | While its broker is running; detached sessions may outlive windows |
| Native zrun | Parse shell commands, own session state and dispatch named tasks | Default shell and terminal |
| System zsh | Parse the zsh preset, plugins and snippets | Explicit `--zsh` sessions, management commands and `omztty ai ask` |
| zshard | Prompt, completion, editing hooks and plugin loading | Inside the existing zsh process |
| zrc | Native Neovim and terminal-tool configuration | Read by the corresponding application |
| zdot | Planning and managing dotfile links; explicit Git sync | For a requested command |
| zfetch | Native system overview | Only for `omztty info` or `omztty zfetch` |
| ssmcp | Authenticated MCP workspace connection | After an explicit connection command |
| zmem | Memory pressure policy, managed background scopes and Swap lifecycle | As an independently installed system service |

The shell startup path does not download plugins, run zfetch, call an AI provider or launch a suite daemon. Completion initialization is deferred; optional plugins declare how they load. The prompt uses shell state and local files.

## Native code and dependencies

The new zdot library and executable use Rust `no_std`, with Project Z's `zclap` parser configured without its default `std` feature. Its Linux backend uses direct system calls. Development scripts and tests run outside that production dependency graph.

zshard is written in zsh. ztty is written in assembly and built with ASMR for Linux x86-64. It implements the X11 and Wayland protocols directly, with no linked runtime libraries; the operating system supplies fonts and the display server. ssmcp uses the Rust standard library and networking dependencies. These are separate processes; ssmcp's runtime starts on demand.

zrc supplies Lua for Neovim 0.11+ and each application's native configuration format. Its configuration is read inside those applications, with no separate configuration daemon. zfetch is a native Rust `no_std` utility with no crate dependencies; its system overview is an explicit command, not a shell-startup banner.

This boundary matters when measuring memory: report the terminal, shell and an active MCP client separately, then state which processes are included in any total.

zmem has a zero-dependency Rust `no_std` policy library and a Linux adapter using the standard library and system tools. Its state and policy are exposed as JSON for AI clients.

## Installation

Arch installs the launcher directly as `/usr/bin/omztty`. It keeps private helper scripts in `/usr/lib/oh-my-ztty` and presets and completions in `/usr/share/oh-my-ztty`. A per-user install keeps a version below the XDG data directory and selects it with a `current` link. Launchers use independently installed commands.

The launcher supplies a separate `ZDOTDIR` for trying the shell. `omztty config init` creates an empty profile for user-declared mappings. `init --ink` starts a new profile with the independently installed defaults from zrc. `plan` previews the mappings and `apply --backup` uses zdot to deploy them into HOME.

The profile and personal additions live under `${XDG_CONFIG_HOME:-$HOME/.config}/oh-my-ztty`. Personal completions use its `completions/` directory, outside the versioned runtime. HOME adoption supports an absolute `XDG_CONFIG_HOME` within HOME; configuration roots outside HOME are rejected. The journal and backups use `${XDG_STATE_HOME:-$HOME/.local/state}/zdot/oh-my-ztty`.

Uninstallation restores the adopted `omztty config` profile before removing the runtime. Failed restoration or inconsistent deployment records preserve the installation for recovery. Independent profiles deployed through `omztty dot` keep their separate lifecycle. See [configuration and recovery](configuration.md).

The installer verifies the archive and content manifest before activating it. `BUILD.json` records the suite commit. The package does not compile component source trees or run system service setup automatically.

## Extension points

**Shell plugins** are ordinary reviewed zsh files. zshard exposes immediate, deferred and first-use loading. Completion functions and editing hooks stay close to the shell's own interfaces. Remote plugin installation is an explicit Git operation pinned to a commit; sourcing a plugin executes its code.

**AI tools** use small, explicit context records and an on-demand MCP connection. A proposed command can be put into the editing buffer for review. It is not executed as a side effect of receiving a suggestion. API keys, environment values and the full command history are not a default context payload.

**Terminal and native extensions** remain in the upstream ztty and ssmcp projects, which use Project Z's plugin interfaces. Their upstream projects document their interfaces and installation.

**Application profiles** come from zrc. They share the Ink palette while keeping application-native files editable. Neovim uses native packages and explicit local extensions; the profile does not install applications or language servers.

**Dotfile profiles** are text manifests. A profile maps a repository-relative source to a target-relative destination. zdot computes the plan before making links, refuses conflicts by default, and supports an explicit backup option. Removing a profile checks link ownership.

## Versioning

The suite and its components have independent semantic versions. A suite release records the commit used to produce its launcher and presets. Source synchronization and release publication are separate operations. Normal shell startup uses the installed versions.

Routine checks run locally. Manual validation workflows support another environment when needed. Tag workflows produce release artifacts, and the Pages workflow publishes the static website. The independent dotfile generation commands use Python 3 and the native zdot planner.
