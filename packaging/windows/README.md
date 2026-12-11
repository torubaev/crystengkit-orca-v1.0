# Windows Installers

The full Inno Setup package embeds all repository files needed by the tools.
Checked optional dependencies may be downloaded from their official sources
during post-install setup.
ORCA, Multiwfn, Python, and optional Python packages retain their own separate
installation and licensing requirements. Setup offers Microsoft MPI Runtime as
a checked optional component for parallel ORCA calculations and Open Babel as
a checked optional component for additional molecular file formats. Users can
clear either checkbox. If MPI is skipped or unavailable, CrystEngKit defaults
ORCA inputs to one process.

Download your preferred ORCA version and Windows build from the
[ORCA Forum Filebase](https://orcaforum.kofo.mpg.de/filebase/) and select its
executable in the Builder. Features depend on the chosen ORCA build.

Build the offline installer from the repository root:

```powershell
powershell -ExecutionPolicy Bypass -File packaging\windows\build_installer.ps1 -AllowUnsigned
```

Public releases should be Authenticode-signed by passing
`-CertificateThumbprint`.

Output:

```text
install\releases\v<version>\CrystEngKit-ORCA-Setup-<version>.exe
```

The web installer is a small .NET bootstrapper. It downloads and verifies the
full Inno installer for the same version, then launches that package. The Inno
package is the single installation engine: its stable `AppId` makes the same
package perform either a clean installation or an in-place update.

Build the full installer first, then build the web bootstrapper:

```powershell
powershell -ExecutionPolicy Bypass -File packaging\windows\build_web_installer.ps1 -AllowUnsigned
```

Output:

```text
install\releases\v<version>\CrystEngKit-ORCA-Setup-<version>-web.exe
```

Both builders read `app_metadata\version.json`. Change the version there once
before creating a release; the GUI and package filenames then use the same
`MAJOR.MINOR.PATCH` value.

Release artifacts are grouped under `install\releases\v<version>` so packages
and checksums from different releases do not become mixed.

Publish the full installer, web bootstrapper, and both generated `.sha256`
files in the same GitHub release tagged `v<version>`. The bootstrapper embeds
the full installer's exact release URL and SHA-256 checksum.
