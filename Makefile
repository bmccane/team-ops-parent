SHELL := /bin/bash
.DEFAULT_GOAL := install
.PHONY: install
.ONESHELL:
export MAKEFILE_LIST

# Run via this Makefile's location, not the caller's working directory.
install:
	set -euo pipefail
	makefile="$$MAKEFILE_LIST"
	root="$$(cd -- "$$(dirname -- "$$makefile")" && pwd -P)"
	status="$$(git -C "$$root" status --porcelain=v1 --untracked-files=normal)"
	if [[ -n "$$status" ]]; then
		printf '%s\n' 'ERROR: source checkout has tracked or untracked changes; installation refused.' >&2
		exit 1
	fi
	entry="$$(git -C "$$root" ls-files --stage -- scripts/yt)"
	if [[ "$$entry" != '100755 '* ]] || [[ ! -f "$$root/scripts/yt" ]] || [[ ! -x "$$root/scripts/yt" ]]; then
		printf '%s\n' 'ERROR: scripts/yt must be a tracked executable.' >&2
		exit 1
	fi
	if [[ -z "$${HOME:-}" ]]; then
		printf '%s\n' 'ERROR: HOME is not set.' >&2
		exit 1
	fi
	dest="$$HOME/.local/bin/yt"
	if [[ -L "$$dest" ]] || { [[ -e "$$dest" ]] && [[ ! -f "$$dest" ]]; }; then
		printf '%s\n' 'ERROR: destination must be a regular file or absent (not a symlink).' >&2
		exit 1
	fi
	if [[ -e "$$dest" ]] && [[ ! "$$root/scripts/yt" -nt "$$dest" ]]; then
		printf 'Skipped: %s (destination is equal or newer)\n' "$$dest"
	else
		mkdir -p -- "$${dest%/*}"
		cp -p -- "$$root/scripts/yt" "$$dest"
		printf 'Installed: %s\n' "$$dest"
	fi
