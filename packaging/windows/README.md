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
Setup reuses the registered installation mode and directory for existing
1.1.x installations, including earlier all-users installations. For a clean
installation, the recommended mode is the current user.

Build the full installer first, then build the web bootstrapper:

```powershell
powershell -ExecutionPolicy Bypass -File packaging\windows\build_web_installer.ps1 -AllowUnsigned
```

Output:

```text
install\releases\v<version>\CrystEngKit-ORCA-Setup-<version>-web.exe
```

Both builders read `app_metadata\version.json`. For the CrystEngKit 2.1
transition, keep `2.1.0` in that file, the GitHub tag, and the package filenames
so the updater in older installations can find the release. The app and setup
display `2.1`. The new updater also accepts two-part tags such as `v2.2`.
The 1.1.18 updater checks the original numbered GitHub repository. Preserve
that endpoint through the GitHub repository rename or make the transition
release available there as well.

Release artifacts are grouped under `install\releases\v<version>` so packages
and checksums from different releases do not become mixed.

Publish the full installer, web bootstrapper, and both generated `.sha256`
files in the same GitHub release tagged `v<version>`. The bootstrapper embeds
the full installer's exact release URL and SHA-256 checksum.

## External programs and Windows Setup

In the Builder's **Settings**, click a blue program name to open the official download page. Hover over the name to see the address and what the program is used for. Settings stays open so you can return and select the executable after installation. Set the Crystal Habit-specific paths under **Advanced → Crystal Habit → Program paths**.

- **OCC / CrystalClear:** The optional **Download and install OCC 0.9.7 for Crystal Habit Simulation** task downloads the 19.5 MB archive from the [official OCC release](https://github.com/peterspackman/occ/releases/tag/v0.9.7), verifies its SHA-256, and extracts it beside the bundled `Run-CrystalClear.ps1` launcher. The extracted distribution takes about 88 MB. CrystalClear runs as `occ cg` and requires no separate download. Existing compatible OCC installations in `Documents\OCC-CrystalClear` are reused.
- **Open Babel and Microsoft MPI:** Setup already offers optional installation tasks. Open Babel downloads the official installer; Microsoft MPI is installed through winget.
- **ORCA and USPEX:** Obtain them from the providers using the [ORCA account and license process](https://www.faccts.de/docs/orca/6.1/tutorials/first_steps/install.html#register-for-download) and [USPEX registration](https://uspex-team.org/lab/uspex/downloads).
- **CrystoGen and CGAspects:** Follow the [vendor's download and license-key process](https://crystogen.org/download), then set their paths in Crystal Habit. These are separate programs from OCC / CrystalClear.
- **Multiwfn:** Use the [project download page](https://www.umsyar.com/multiwfn/download.html) to review its terms and choose the Windows archive, then select the executable in Builder Settings.
