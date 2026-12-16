# Linux package staging only. Use ./install.sh for a home installation.
PREFIX ?= /usr
BASE = $(DESTDIR)$(PREFIX)
APP = $(BASE)/lib/8bitdo-linux
DOC = $(BASE)/share/doc/8bitdo-linux

.PHONY: install source
source:
	bash packaging/build.sh source

install:
	install -d "$(BASE)/bin" "$(APP)/bin" "$(APP)/config" "$(APP)/assets"
	install -m755 bin/8bitdo-linux bin/dependencies "$(APP)/bin/"
	install -Dm755 src/button_buddy/wake_helper.py "$(BASE)/libexec/button-buddy-wake-helper"
	ln -sfn ../lib/8bitdo-linux/bin/8bitdo-linux "$(BASE)/bin/8bitdo-linux"
	ln -sfn 8bitdo-linux "$(BASE)/bin/button-buddy"
	ln -sfn 8bitdo-linux "$(BASE)/bin/pudgypad"
	install -d "$(BASE)/share/metainfo"
	install -m644 desktop/*.metainfo.xml "$(BASE)/share/metainfo/"
	bash packaging/install-python.sh "$(APP)"
	python3 -IB packaging/install-web.py "$(APP)"
	install -m644 VERSION "$(APP)/"
	if test -f BUILD_COMMIT; then install -m644 BUILD_COMMIT "$(APP)/"; fi
	install -m644 config/resume-display.conf.example "$(APP)/config/"
	install -Dm644 -t "$(APP)/assets/controllers" assets/controllers/*
	install -d "$(BASE)/lib/systemd/user" "$(BASE)/share/applications" "$(BASE)/share/pixmaps"
	sed 's|@BIN@|$(PREFIX)/bin/8bitdo-linux|' systemd/user/resume-display.service.in > "$(BASE)/lib/systemd/user/resume-display.service"
	install -m644 desktop/8bitdo-linux.desktop "$(BASE)/share/applications/"
	install -m644 assets/8bitdo-linux-icon.png "$(BASE)/share/pixmaps/8bitdo-linux.png"
	ln -sfn ../../../share/pixmaps/8bitdo-linux.png "$(APP)/assets/8bitdo-linux-icon.png"
	install -d "$(BASE)/share/licenses/8bitdo-linux" "$(DOC)/docs" "$(DOC)/assets" "$(DOC)/packaging" "$(DOC)/config"
	install -m644 LICENSE "$(BASE)/share/licenses/8bitdo-linux/"
	install -m644 vendor/python/WAITRESS-LICENSE.txt "$(BASE)/share/licenses/8bitdo-linux/"
	install -m644 README.md CONTRIBUTING.md CHANGELOG.md LICENSE "$(DOC)/"
	install -m644 docs/*.md "$(DOC)/docs/"
	set -e; for section in getting-started controllers customization power troubleshooting development architecture acceptance; do \
		install -Dm644 -t "$(DOC)/docs/$$section" docs/$$section/*.md; \
	done
	install -m644 docs/acceptance/schema.json "$(DOC)/docs/acceptance/"
	install -Dm644 -t "$(DOC)/assets/guides" assets/guides/*.png assets/guides/README.md
	ln -sfn ../../../../lib/8bitdo-linux/assets/controllers "$(DOC)/assets/controllers"
	for image in assets/steam-*.webp; do \
		test -f "$image" || continue; \
		install -m644 "$image" "$(DOC)/assets/" && install -m644 "$image" "$(APP)/assets/" || exit 1; \
	done
	install -m644 assets/*.png "$(DOC)/assets/"
	install -Dm644 assets/mascot/dad.png "$(DOC)/assets/mascot/dad.png"
	install -d "$(APP)/assets/mascot"
	ln -sfn ../../../../share/doc/8bitdo-linux/assets/mascot/dad.png "$(APP)/assets/mascot/dad.png"
	install -m644 config/resume-display.conf.example "$(DOC)/config/"
	install -m644 packaging/README.md "$(DOC)/packaging/"
	install -Dm644 vendor/python/README.md "$(DOC)/vendor/python/README.md"
