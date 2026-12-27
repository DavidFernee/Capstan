#!/bin/zsh -f
# Install Capstan on a Mac with Apple's own processor. Needs nothing but macOS: no Python, no developer tools, no
# administrator's password. tools/mac/pack.py fills in the two values below.
#
#   ./install.zsh [PACK]     PACK: a capstan-macos-arm64.tar.gz already here; without it, it is fetched from ADDRESS
#
# Everything goes into ~/.capstan (or $CAPSTAN_HOME), and nothing else is changed. To remove Capstan, delete that folder.
# The pack is used only if it is the very file this script was made with.
emulate -R zsh
setopt no_unset no_glob no_nomatch pipe_fail
SHA256=@SHA256@
ADDRESS=@ADDRESS@

stop() { print -ru2 -- "Capstan was not installed: $1"; exit 1 }

# All of it is read before any of it runs, so a script cut off on its way does nothing.
main() {
  [[ $(uname -s) == Darwin && $(uname -m) == arm64 ]] || stop "this is for Macs with Apple's own processors"
  local version=$(sw_vers -productVersion)
  (( ${version%%.*} >= 13 )) || stop "it needs macOS 13 or later, and this is $version"
  local to=${CAPSTAN_HOME:-$HOME/.capstan}
  [[ $to == /* ]] || stop "CAPSTAN_HOME must be a full path"
  # Only a folder that this script made is ever replaced.
  [[ ! -e $to && ! -L $to || -f $to/capstan-pack && ! -L $to ]] || stop "$to is already there and is not an installed Capstan"
  mkdir -p -- ${to:h} || stop "${to:h} cannot be made"

  # Beside the place it goes to, so that moving it there is one step.
  work=$(mktemp -d ${to:h}/.capstan-new.XXXXXXXX) || stop "nothing can be written in ${to:h}"
  trap 'rm -rf -- $work' EXIT
  trap 'exit 129' HUP
  trap 'exit 130' INT
  trap 'exit 143' TERM
  if (( $# )); then
    cp -- "$1" $work/pack || stop "$1 cannot be read"
  else
    [[ $ADDRESS == https://* ]] || stop "name the pack: ./install.zsh capstan-macos-arm64.tar.gz"
    print -- "Fetching $ADDRESS"
    curl --proto '=https' --proto-redir '=https' --tlsv1.2 -fsSL --max-filesize 100000000 -o $work/pack -- $ADDRESS || stop "it could not be fetched"
  fi
  local found=$(shasum -a 256 $work/pack)
  [[ ${found%% *} == $SHA256 ]] || stop "the pack is not the one this script was made with (its SHA-256 is ${found%% *})"
  mkdir $work/new && tar -xzf $work/pack -C $work/new --strip-components 1 || stop "the pack cannot be unpacked"

  # It must work here before it takes the place of one that does.
  print -r -- 'int main() { println("hello from Capstan"); return 0; }' >$work/hello.cap
  local said
  said=$(cd $work && ./new/bin/capstan run hello.cap 2>&1) && [[ $said == "hello from Capstan" ]] || stop "it does not work on this Mac: $said"

  if [[ -e $to ]]; then mv -- $to $work/old || stop "the old one cannot be moved"; fi
  if ! mv -- $work/new $to; then
    [[ ! -e $work/old ]] || mv -- $work/old $to
    stop "it cannot be moved to $to"
  fi
  print -r -- "$($to/bin/capstan version) is in $to."
  if [[ :$PATH: != *:$to/bin:* ]]; then
    print -r -- "To use it by name in every new window, add this line to ~/.zshrc:"
    print -r -- "  export PATH=${(q)to}/bin:\$PATH"
  fi
}
main "$@"
