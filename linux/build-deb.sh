#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."

VERSION="$(node -p "require('./package.json').version" 2>/dev/null || echo "1.3.0")"
ARCH="all"
PKG="ctrlwheel_${VERSION}_${ARCH}"
STAGE="build/deb/${PKG}"

rm -rf "$STAGE"
mkdir -p \
  "${STAGE}/DEBIAN" \
  "${STAGE}/usr/bin" \
  "${STAGE}/usr/share/ctrlwheel/shared" \
  "${STAGE}/usr/share/applications" \
  "${STAGE}/usr/share/icons/hicolor/256x256/apps"

cp linux/CtrlWheel.py "${STAGE}/usr/share/ctrlwheel/CtrlWheel.py"
cp shared/logic.py "${STAGE}/usr/share/ctrlwheel/shared/logic.py"
cp shared/ui_gtk.py "${STAGE}/usr/share/ctrlwheel/shared/ui_gtk.py"
cp src/CtrlWheel/CtrlWheel.png "${STAGE}/usr/share/icons/hicolor/256x256/apps/ctrlwheel.png"

cat > "${STAGE}/usr/bin/ctrlwheel" <<'EOF'
#!/bin/sh
exec /usr/bin/python3 /usr/share/ctrlwheel/CtrlWheel.py "$@"
EOF

cat > "${STAGE}/usr/share/applications/ctrlwheel.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=CtrlWheel
Comment=Hold Ctrl+V a moment longer to paste as a table, plain text, list, or recent copy
Exec=/usr/bin/ctrlwheel
Icon=ctrlwheel
Terminal=false
Categories=Utility;
StartupNotify=false
EOF

cat > "${STAGE}/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true
fi
if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database -q /usr/share/applications || true
fi
EOF

INSTALLED_SIZE="$(du -sk "${STAGE}/usr" | awk '{print $1}')"

cat > "${STAGE}/DEBIAN/control" <<EOF
Package: ctrlwheel
Version: ${VERSION}
Section: utils
Priority: optional
Architecture: ${ARCH}
Installed-Size: ${INSTALLED_SIZE}
Depends: python3, python3-gi, python3-gi-cairo, python3-xlib, gir1.2-gtk-3.0, gir1.2-ayatanaappindicator3-0.1, xclip
Maintainer: Yury Mikhno / Fork Maintainer
Description: A paste wheel for Ctrl+V (X11)
 Hold Ctrl+V a little longer and translucent circles appear around
 the cursor to paste as a table, plain text, a list, or a recent copy.
EOF

chmod 0755 \
  "${STAGE}/DEBIAN" \
  "${STAGE}/DEBIAN/postinst" \
  "${STAGE}/usr/bin/ctrlwheel" \
  "${STAGE}/usr/share/ctrlwheel/CtrlWheel.py"
chmod 0644 \
  "${STAGE}/DEBIAN/control" \
  "${STAGE}/usr/share/ctrlwheel/shared/logic.py" \
  "${STAGE}/usr/share/ctrlwheel/shared/ui_gtk.py" \
  "${STAGE}/usr/share/applications/ctrlwheel.desktop" \
  "${STAGE}/usr/share/icons/hicolor/256x256/apps/ctrlwheel.png"

mkdir -p dist
rm -f dist/ctrlwheel_*_amd64.deb dist/ctrlwheel_*_all.deb
dpkg-deb --build --root-owner-group "$STAGE" "dist/${PKG}.deb"
echo "Built dist/${PKG}.deb"
ls -lh "dist/${PKG}.deb"
