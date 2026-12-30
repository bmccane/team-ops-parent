install: scripts/yt

scripts/yt: @${HOME}/.local.bin
	cp -rp scripts/yt ${HOME}/.local/bin
