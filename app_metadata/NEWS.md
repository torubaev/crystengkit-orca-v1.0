# CrystEngKit news

## CrystEngKit 2.1

- **Crystal Habit Simulation.** Use a CIF to simulate solvent-dependent crystal growth and visualize the predicted morphology. Saved projects can be reopened and resumed.
- **Electron Localization Function (ELF).** Generate ELF cubes from wavefunction files with Multiwfn or open existing ELF cubes. Inspect 3D isosurfaces and 2D slices.
- **USPEX integration.** Launch and monitor crystal structure prediction jobs from the Builder using a separately installed USPEX executable.
- **Native xTB pre-optimization before DFT.** Pre-optimize the geometry before the main ORCA DFT calculation, with options for hydrogen-only relaxation or restricted geometry.
- **Improved import from ChemDraw.** The Builder can now import 2D CDXML/CDXM drawings directly and generate a starting geometry for inspection and optimization. Binary CDX still uses Open Babel.
- **ChatGPT Assistant sidebar.** Sign in with your ChatGPT account to ask about CrystEngKit, get a brief ORCA progress update with **Share Output Tail**, or review and apply proposed changes to the input preview.

See the [CrystEngKit 2.1 release](https://github.com/torubaev/crystengkit-orca/releases/tag/v2.1.0) for the Windows installers, Linux archive, and checksums.

## Version 1.1.18 — August 29, 2026

CrystEngKit-ORCA 1.1.18 expands TD-DFT workflows and improves calculation reliability, portability, and visualization.

### What is new

- Complete, restart-safe TD-DFT/TDA absorption and emission workflows with explicit geometry and wavefunction handoffs.
- Improved TD-DFT post-processing, root selection, NTO generation, spectra, and visualization controls.
- MPI-aware ORCA setup with safe serial fallbacks and adaptive process and memory defaults.
- A more responsive Builder during calculations, with clearer monitoring and failure diagnostics.
- Consistent molecule styling and rendering across PyVista-based viewers.
- Improved Linux portability, packaging validation, and application metadata handling.

### Installation

Download either installer from the [v1.1.18 release page](https://github.com/torubaev/crystengkit-orca/releases/tag/v1.1.18):

- The full installer contains the application files.
- The web installer downloads and verifies the matching full installer.

Projects and user settings are preserved when updating an existing installation.

---

This page is the shared startup-news page for CrystEngKit releases. It can be updated without rebuilding the installers.
