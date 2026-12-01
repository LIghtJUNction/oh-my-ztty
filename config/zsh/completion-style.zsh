# Complete a unique candidate at once; list ambiguous ones without cycling.
# zshard defers compinit, so styles are set now and widgets fixed up on first use.
unsetopt auto_menu menu_complete
setopt complete_in_word always_to_end auto_list list_ambiguous
zstyle ':completion:*' menu no
zstyle ':completion:*' insert-unambiguous true
# Partial paths such as ~/D/G/oh expand through every unique component.
zstyle ':completion:*' matcher-list 'm:{a-zA-Z}={A-Za-z}' 'r:|[._-]=* r:|=*'
zstyle ':completion:*' list-suffixes true
zstyle ':completion:*' expand prefix suffix
zstyle ':completion:*' accept-exact-dirs false
zstyle ':completion:*' path-completion true
# Shift-Tab opens an explicit selectable menu for ambiguous results.
_omztty_menu_complete() {
  zle -R
  zstyle ':completion:*' menu select
  zle expand-or-complete
  zstyle ':completion:*' menu no
}
zle -N omztty-menu-complete _omztty_menu_complete
bindkey -M emacs '^[[Z' omztty-menu-complete
bindkey -M viins '^[[Z' omztty-menu-complete

# Keep descending while a completed directory has exactly one child directory.
_omztty_complete() {
  emulate -L zsh
  setopt nullglob
  if (( $+functions[_zshard_completion_init] )); then
    _zshard_completion_init || return
  fi
  zle expand-or-complete
  local word dir before
  local -a kids
  integer i
  for (( i = 0; i < 16; ++i )); do
    [[ $LBUFFER == */ && $LBUFFER != *[[:space:]] ]] || break
    word=${(Q)${${(z)LBUFFER}[-1]}}
    dir=${~word}
    [[ -d $dir && -r $dir ]] || break
    kids=( ${dir}*(ND) )
    (( ${#kids} == 1 )) && [[ -d ${kids[1]} ]] || break
    before=$LBUFFER
    zle expand-or-complete
    [[ $LBUFFER != $before ]] || break
  done
}
zle -N omztty-complete _omztty_complete
bindkey -M emacs '^I' omztty-complete
bindkey -M viins '^I' omztty-complete
