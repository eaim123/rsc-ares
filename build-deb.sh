#!/bin/bash

set -euo pipefail

APP="rsc-brutelab"
VERSION="0.1.0"
ARCH="amd64"

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
BUILD_ROOT="$PROJECT_DIR/build-deb"
PACKAGE_ROOT="$BUILD_ROOT/${APP}_${VERSION}_${ARCH}"
DIST_DIR="$PROJECT_DIR/dist"

APP_ROOT="$PACKAGE_ROOT/opt/rsc-brutelab"
APP_DIR="$APP_ROOT/app"
WHEEL_DIR="$APP_ROOT/wheels"

BIN_DIR="$PACKAGE_ROOT/usr/bin"
DESKTOP_DIR="$PACKAGE_ROOT/usr/share/applications"
ICON_DIR="$PACKAGE_ROOT/usr/share/icons/hicolor/256x256/apps"
DEBIAN_DIR="$PACKAGE_ROOT/DEBIAN"

DEB="$DIST_DIR/${APP}_${VERSION}_${ARCH}.deb"

echo "============================================"
echo "RSC BRUTELAB - BUILD DEB"
echo "============================================"

echo
echo "===== LIMPIANDO BUILD ANTERIOR ====="

rm -rf "$BUILD_ROOT"

mkdir -p \
    "$APP_DIR" \
    "$WHEEL_DIR" \
    "$BIN_DIR" \
    "$DESKTOP_DIR" \
    "$ICON_DIR" \
    "$DEBIAN_DIR" \
    "$DIST_DIR"

echo
echo "===== COPIANDO APLICACIÓN ====="

cp \
    "$PROJECT_DIR/pyproject.toml" \
    "$PROJECT_DIR/README.md" \
    "$APP_DIR/"

cp -a \
    "$PROJECT_DIR/rsc_brutelab" \
    "$APP_DIR/"

echo
echo "===== LIMPIANDO ARCHIVOS DE DESARROLLO ====="

find "$APP_DIR" \
    -type d \
    -name '__pycache__' \
    -prune \
    -exec rm -rf {} +

find "$APP_DIR" \
    -type f \
    \( \
        -name '*.pyc' \
        -o -name '*.pyo' \
        -o -name '*.backup-*' \
        -o -name '*.before-*' \
        -o -name '*~' \
    \) \
    -delete

echo
echo "===== PREPARANDO DEPENDENCIAS PYTHON ====="

BUILD_VENV="$BUILD_ROOT/.build-venv"

python3 -m venv "$BUILD_VENV"

"$BUILD_VENV/bin/python" \
    -m pip install \
    --upgrade pip

"$BUILD_VENV/bin/python" \
    -m pip download \
    --only-binary=:all: \
    --dest "$WHEEL_DIR" \
    "typer==0.27.1" \
    "rich==15.0.0" \
    "PySide6==6.11.2" \
    "paramiko==5.0.0"

echo
echo "===== CFFI PARA PYTHON 3.11 - 3.14 ====="

for PYVER in 311 312 313 314
do
    "$BUILD_VENV/bin/python" \
        -m pip download \
        --only-binary=:all: \
        --no-deps \
        --implementation cp \
        --python-version "$PYVER" \
        --abi "cp$PYVER" \
        --platform manylinux_2_17_x86_64 \
        --dest "$WHEEL_DIR" \
        "cffi==2.1.1"
done

rm -rf "$BUILD_VENV"

echo
echo "===== LANZADOR CLI ====="

cat > "$BIN_DIR/rsc-brutelab" <<'LAUNCHER'
#!/bin/sh

export PYTHONPATH="/opt/rsc-brutelab/app${PYTHONPATH:+:$PYTHONPATH}"

exec /opt/rsc-brutelab/venv/bin/python \
    -c 'from rsc_brutelab.cli.main import app; app()' \
    "$@"
LAUNCHER

chmod 755 "$BIN_DIR/rsc-brutelab"

echo
echo "===== LANZADOR GUI ====="

cat > "$BIN_DIR/rsc-brutelab-gui" <<'LAUNCHER'
#!/bin/sh

export PYTHONPATH="/opt/rsc-brutelab/app${PYTHONPATH:+:$PYTHONPATH}"

exec /opt/rsc-brutelab/venv/bin/python \
    -c 'from rsc_brutelab.gui.launcher import main; main()'
LAUNCHER

chmod 755 "$BIN_DIR/rsc-brutelab-gui"

echo
echo "===== LANZADOR GUI DEBUG ====="

cat > "$BIN_DIR/rsc-brutelab-gui-debug" <<'LAUNCHER'
#!/bin/sh

export PYTHONPATH="/opt/rsc-brutelab/app${PYTHONPATH:+:$PYTHONPATH}"

exec /opt/rsc-brutelab/venv/bin/python \
    -c 'from rsc_brutelab.gui.main import main; main()'
LAUNCHER

chmod 755 "$BIN_DIR/rsc-brutelab-gui-debug"

echo
echo "===== DESKTOP ENTRY ====="

cat > "$DESKTOP_DIR/rsc-brutelab.desktop" <<'DESKTOP'
[Desktop Entry]
Version=1.0
Type=Application
Name=RSC BruteLab
GenericName=Authentication Laboratory
Comment=Multi-Protocol Authentication Laboratory
Exec=rsc-brutelab-gui
Icon=rsc-brutelab
Terminal=false
Categories=Education;Network;Security;
StartupNotify=true
Keywords=RSC;BruteLab;Authentication;SSH;FTP;Security;Laboratory;
DESKTOP

chmod 644 "$DESKTOP_DIR/rsc-brutelab.desktop"

echo
echo "===== ICONO ====="

cp \
    "$PROJECT_DIR/rsc_brutelab/assets/rsc-brutelab.png" \
    "$ICON_DIR/rsc-brutelab.png"

chmod 644 "$ICON_DIR/rsc-brutelab.png"

echo
echo "===== CONTROL ====="

cat > "$DEBIAN_DIR/control" <<EOF
Package: rsc-brutelab
Version: $VERSION
Section: education
Priority: optional
Architecture: $ARCH
Maintainer: Eddy Infante M
Depends: python3 (>= 3.11), python3-venv, libxcb-cursor0
Description: RSC BruteLab - Multi-Protocol Authentication Laboratory
 Herramienta educativa para realizar pruebas controladas de
 autenticacion sobre servicios y objetivos autorizados.
 .
 Forma parte de la familia de herramientas educativas RSC.
EOF

chmod 644 "$DEBIAN_DIR/control"

echo
echo "===== POSTINST ====="

cat > "$DEBIAN_DIR/postinst" <<'POSTINST'
#!/bin/sh

set -e

APP_ROOT="/opt/rsc-brutelab"
VENV="$APP_ROOT/venv"
WHEEL_DIR="$APP_ROOT/wheels"

echo "Configurando entorno Python de RSC BruteLab..."

if [ ! -x /usr/bin/python3 ]; then
    echo "ERROR: Python 3 no está disponible."
    exit 1
fi

if [ ! -d "$WHEEL_DIR" ]; then
    echo "ERROR: no se encontraron las dependencias de RSC BruteLab."
    exit 1
fi

rm -rf "$VENV"

/usr/bin/python3 -m venv "$VENV"

"$VENV/bin/python" \
    -m pip install \
    --no-index \
    --find-links="$WHEEL_DIR" \
    "typer==0.27.1" \
    "rich==15.0.0" \
    "PySide6==6.11.2" \
    "paramiko==5.0.0"

chmod 755 /usr/bin/rsc-brutelab
chmod 755 /usr/bin/rsc-brutelab-gui
chmod 755 /usr/bin/rsc-brutelab-gui-debug

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database \
        /usr/share/applications \
        >/dev/null 2>&1 || true
fi

if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache \
        -f \
        -t \
        /usr/share/icons/hicolor \
        >/dev/null 2>&1 || true
fi

echo "RSC BruteLab configurado con:"
"$VENV/bin/python" --version

exit 0
POSTINST

chmod 755 "$DEBIAN_DIR/postinst"

echo
echo "===== POSTRM ====="

cat > "$DEBIAN_DIR/postrm" <<'POSTRM'
#!/bin/sh

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database \
        /usr/share/applications \
        >/dev/null 2>&1 || true
fi

if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache \
        -f \
        -t \
        /usr/share/icons/hicolor \
        >/dev/null 2>&1 || true
fi

exit 0
POSTRM

chmod 755 "$DEBIAN_DIR/postrm"

echo
echo "===== PERMISOS ====="

find "$APP_ROOT" -type d -exec chmod 755 {} \;
find "$APP_DIR" -type f -exec chmod 644 {} \;
find "$WHEEL_DIR" -type f -exec chmod 644 {} \;

echo
echo "===== CONSTRUYENDO DEB ====="

rm -f "$DEB"

dpkg-deb --build \
    "$PACKAGE_ROOT" \
    "$DEB"

echo
echo "===== SHA-256 ====="

sha256sum "$DEB" \
    | tee "$DEB.sha256"

echo
echo "============================================"
echo "OK - RSC BRUTELAB DEB CREADO"
echo "============================================"

ls -lh \
    "$DEB" \
    "$DEB.sha256"

echo
echo "===== INFORMACIÓN DEL PAQUETE ====="

dpkg-deb -I "$DEB" \
    | grep -E \
    ' Package:| Version:| Architecture:| Depends:| Description:'

echo
echo "===== COMPROBAR AUSENCIA DE VENV PRECONSTRUIDO ====="

if dpkg-deb -c "$DEB" \
    | grep -Eq \
    '/venv/|python3\.13|python3\.14|site-packages'
then
    echo "ERROR: el paquete contiene un venv Python preconstruido."
    exit 1
else
    echo "OK: no existe venv Python preconstruido."
fi

echo
echo "===== COMPROBAR BACKUPS ====="

if dpkg-deb -c "$DEB" \
    | grep -E \
    'backup-|before-|__pycache__|\.pyc'
then
    echo "ERROR: se encontraron archivos de desarrollo."
    exit 1
else
    echo "OK: no se empaquetaron backups ni cache Python."
fi

echo
echo "===== WHEELS ====="

dpkg-deb -c "$DEB" \
    | grep '/opt/rsc-brutelab/wheels/'

echo
echo "============================================"
echo "RSC BRUTELAB $VERSION LISTO PARA PROBAR"
echo "============================================"
