# Void Linux package

This template builds the **upstream 2.6.4 release**, not the current checkout.
It downloads the release archive, verifies its SHA-256 checksum, and applies
the included patches. The package is not published in a repository by this project. You can build it locally or
download a GitHub Actions artifact as described below.

Install `git`, clone [void-packages](https://github.com/void-linux/void-packages)
and bootstrap its build environment as an unprivileged user. From the root of
this checkout, for example:

```sh
sudo xbps-install -S git
git clone https://github.com/void-linux/void-packages.git
cd void-packages
./xbps-src binary-bootstrap
mkdir -p srcpkgs/faugus-launcher
cp ../packaging/void/template srcpkgs/faugus-launcher/template
cp -R ../packaging/void/patches srcpkgs/faugus-launcher/patches
./xbps-src pkg faugus-launcher
sudo xbps-install --repository="$PWD/hostdir/binpkgs" faugus-launcher
```

The last command installs from the local XBPS repository and resolves the
remaining dependencies from your configured Void repositories. Run
`faugus-launcher` or launch it from the applications menu. To remove it, run
`sudo xbps-remove faugus-launcher`. For more information about bootstrapping,
architectures, and maintaining local packages, see the
[void-packages manual](https://github.com/void-linux/void-packages/blob/master/Manual.md).

## Removed features

The Void package removes the embedded Epic Games sign-in and What's New
release-notes dialog from upstream 2.6.4, so WebKitGTK 6.0 is not required.
You cannot sign in or switch Epic accounts inside this build; existing signed-in
Epic accounts can still be used. (GOG in upstream 2.6.4 is a separate launcher,
not the embedded GOG integration present in this checkout.)

Windows games also require a compatible runner and graphics drivers; these are
outside this package and depend on your system and games.

## GitHub Actions artifact

The **Build Void Linux package** workflow runs when the Void packaging files
or the checkout source/tests change and can also be started manually from the
Actions tab. It builds the
version pinned in the template with the included Void patches, not the selected
branch's application source.
The `faugus-launcher-void-x86_64` artifact contains the XBPS package and its
local repository index for x86_64 glibc Void. It is not a signed public
repository or a GitHub release asset.

After downloading and extracting the artifact on a compatible Void system,
install from the extracted directory:

```sh
sudo xbps-install -S --repository="$PWD" faugus-launcher
```

The build runs in a privileged container on an ephemeral GitHub-hosted runner
because `xbps-src` requires a chroot and mount namespaces. Do not use this
workflow with untrusted code on a persistent self-hosted runner.
