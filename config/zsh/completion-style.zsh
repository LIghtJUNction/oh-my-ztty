[[ ${ZSHARD_COMPLETION:-lazy} != off ]] || return 0

unsetopt menu_complete
setopt auto_menu complete_in_word always_to_end auto_list list_ambiguous
zstyle ':completion:*' menu select=2
zstyle ':completion:*' insert-unambiguous true
zstyle ':completion:*' matcher-list '' 'm:{a-zA-Z}={A-Za-z}' 'r:|[._-]=* r:|=*'
zstyle ':completion:*' list-suffixes true
zstyle ':completion:*' expand prefix suffix
zstyle ':completion:*' path-completion true
zstyle ':completion:*' accept-exact-dirs true
zstyle ':completion:*' group-name ''
zstyle ':completion:*:descriptions' format '%F{cyan}%d%f'

_omztty_complete() {
    if (( $+functions[_zshard_completion_init] )); then
        _zshard_completion_init || return
    fi
    if [[ $KEYS == $'\e[Z' ]]; then
        zle menu-select
    else
        zle expand-or-complete
    fi
}
zle -N omztty-complete _omztty_complete
for _omztty_keymap in emacs viins; do
    bindkey -M "$_omztty_keymap" '^I' omztty-complete
    bindkey -M "$_omztty_keymap" '^[[Z' omztty-complete
done
unset _omztty_keymap
bindkey -M menuselect '^I' menu-complete
bindkey -M menuselect '^[[Z' reverse-menu-complete
bindkey -M menuselect '^M' accept-line
bindkey -M menuselect '^[' send-break
