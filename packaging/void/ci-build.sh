#!/bin/sh
# Run inside an ephemeral, privileged Void container. /recipe is read-only and
# /output is the directory to export as the workflow artifact.
set -eu

xbps-install -Suy xbps
xbps-install -Sy bash git shadow util-linux ca-certificates

# xbps-src must not run as root. uchroot works in the privileged CI container
# even on runners that restrict unprivileged user namespaces.
useradd -m -s /bin/bash builder
usermod -a -G xbuilder builder
chown root:xbuilder /usr/bin/xbps-uchroot
chmod 4750 /usr/bin/xbps-uchroot

runuser -u builder -- env HOME=/home/builder bash -euc '
    cd "$HOME"
    git clone --depth 1 https://github.com/void-linux/void-packages.git
    cd void-packages
    echo XBPS_CHROOT_CMD=uchroot >> etc/conf
    mkdir -p srcpkgs/faugus-launcher
    cp /recipe/template srcpkgs/faugus-launcher/template
    cp -R /recipe/patches srcpkgs/faugus-launcher/patches
    ./xbps-src binary-bootstrap
    ./xbps-src pkg faugus-launcher
'

# Create a self-contained local repository containing only the resulting
# package, rather than an index referencing other packages from the build.
set -- /home/builder/void-packages/hostdir/binpkgs/faugus-launcher-*.xbps
[ "$#" -eq 1 ] && [ -f "$1" ]
cp "$1" /output/
xbps-rindex -a /output/faugus-launcher-*.xbps
xbps-query -R --repository=/output -f faugus-launcher
xbps-query -R --repository=/output -x faugus-launcher
# Check that runtime dependencies can be resolved against the current Void
# repositories, without installing the GUI application in the build container.
xbps-install -S -n --repository=/output faugus-launcher
