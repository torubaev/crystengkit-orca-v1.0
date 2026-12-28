# CrystEngKit: From CIF files to ESP, NCI, ELF, and QTAIM plots in a few clicks — a practical suite for supramolecular chemistry and crystal engineering computations.

<img title="" src="images/wiki/CpFe(CO)2X_DITFB_COVER_1000x1300.png" alt="Journal cover art example with molecular visualization" width="207"> <img title="" src="images/wiki/ZfK_C2H2I2_COVER.png" alt="Journal cover art example for crystal engineering" width="203"> <img title="" src="images/wiki/jctcce.2014.10.issue-2.largecover.jpg" alt="Journal issue cover with computational chemistry artwork" width="204">

<img title="" src="images/wiki/pccp_esp_cover.png" alt="Journal cover art example with ESP map visualization" width="206"> <img title="" src="images/wiki/open202100067-toc-0001-m.png" alt="Journal cover art example with crystal engineering visualization" width="204">

*ESP maps, NCI plots, BCP/bonding paths, and HOMO-LUMO shapes are not only illustrations of your work but also good ideas for journal cover art*.

## Table of Contents

- [Overview](README.md#overview)
- [Installation and Requirements](README.md#installation-and-requirements)
- [Starting the Suite](README.md#starting-the-suite)
- [Tools](README.md#tools)
- [How to Use the Tools](README.md#how-to-use-the-tools)
- [Glossary](README.md#glossary)
- [Examples and Benchmark Data](README.md#examples-and-benchmark-data)
- [Troubleshooting](README.md#troubleshooting)
- [How to cite CrystEngKit](README.md#how-to-cite-crystengkit)
- [Repository contents](README.md#repository-contents)
- [Notes](README.md#notes)

## Overview

CrystEngKit is a practical GUI suite for basic quantum-chemical computations and visualization in supramolecular chemistry and crystal engineering. It helps experimental researchers:

- prepare ORCA/Gaussian input files;
- run ORCA calculations;
- monitor results; and
- turn finished calculations into figures and summary text.

Typical input formats are:

- `.xyz` files;
- existing ORCA `.inp` files;
- `.cif` files from single-crystal X-ray diffraction, publications, or the Cambridge Structural Database (CSD)[^csd];
- 3D `.mol`, `.sdf`, or `.sd` files; and
- ChemDraw `.cdxml`, `.cdxm`, or binary `.cdx` files.

CDXML/CDXM files are imported natively from either stored `xyz` coordinates or ordinary 2D ChemDraw coordinates. The native 2D reader expands implicit hydrogens and produces a starting geometry that must be inspected and optimized. Binary CDX uses Open Babel. Generic `.inp` files are treated as ORCA inputs, not Gaussian inputs.

The suite is built around widely used, freely available academic/freeware programs. ORCA[^orca-site] is used for quantum-chemical calculations. Multiwfn[^multiwfn-site] is used for:

- wavefunction analysis;
- ESP, NCI, and ELF cube generation; and
- QTAIM critical-point analysis.

CrystEngKit does not replace these programs; it provides a practical shell that helps experimental chemists make the first steps into quantum-chemical calculations and convert results into:

- publication-ready images;
- tables; and
- text.
![CrystEngKit](images/wiki/crystengkit_v1.0_1.png)
CrystEngKit is intended to run with Python 3.9 or newer on:

- Windows;
- Linux; and
- macOS.

The Orca Input Builder checks for installed Python interpreters on startup and uses the newest suitable Python it finds for companion tools such as:

- ESP;
- NCI;
- ELF; and
- QTAIM viewers.

ORCA, Multiwfn, and optional external tools must still be installed in versions suitable for your operating system.
![Orca Input builder](images/wiki/orca-input_1.png)

The main GUI is the **ORCA Input Builder**[^orca]. It can:

- read molecular structures from `.cif`, `.xyz`, ORCA `.inp`, 3D MOL/SDF files, ChemDraw CDXML/CDXM/CDX files, Gaussian input files, and external ORCA/Gaussian `.out` / `.log` files
- prepare ORCA and Gaussian[^gaussian] input files
- run ORCA and show live output
- organize saved ORCA inputs into named, persistent job queues and run them sequentially
- use the ChatGPT Assistant sidebar to ask about CrystEngKit, interpret ORCA output, and review proposed input edits;
- generate manuscript-ready computation summaries for experimental sections and supporting information
- configure DFT jobs or choose [native GFN-xTB methods](#native-xtb-methods) in the Input Builder for single-point energies and geometry optimization with ORCA 6.1 or newer;
- configure TD-DFT/TDA absorption and emission calculations, UV-Vis spectra, and natural transition orbitals
- launch HOMO-LUMO, ESP, NCI, ELF, QTAIM, TD-DFT, Crystal Habit, USPEX, and interaction-energy calculations and visualizations.

![Orca Input builder. Intermolecular computation section](images/wiki/orca-input_2.png)

## Installation and Requirements

### Recommended: Windows web installer

For most Windows users, use the web `.exe` installer from the latest GitHub release:

<https://github.com/torubaev/crystengkit-orca/releases>

Download `CrystEngKit-ORCA-Setup-2.1.0-web.exe` for CrystEngKit 2.1, run it, and follow the setup window. The installer:

- prepares CrystEngKit;
- checks for Python and the required Python packages; and
- looks for ORCA and Multiwfn on your computer.

The same release package handles both installation and updating. The small web
EXE downloads and SHA-256-verifies the full versioned installer. If the stable
CrystEngKit application identity is already registered, setup performs an
in-place update; otherwise it creates a new installation. Program files are
updated while projects, user configuration, and the compatible managed `.venv`
remain in place. The environment checker adds only requirements that are
missing from the installed release.

Installed builds provide **Update** on the startup screen and in **About**. It
checks the latest GitHub release, requires a published SHA-256 digest or
checksum asset, downloads the web installer, and closes Builder only after the
verified external updater starts. Development Git checkouts are never
overwritten by this action.

If Windows warns about running a downloaded app, check that the file came from the official release page above before continuing. If your institution blocks downloaded installers, ask your local IT support to approve the file from the GitHub release page.

CrystEngKit uses external chemistry programs that must be installed separately:

- **[ORCA](https://orcaforum.kofo.mpg.de/filebase/)**, for quantum-chemical calculations
- Choose the ORCA version and platform build you need from the Filebase, then select its executable in the Builder. The Builder checks executable identity without pinning a version. Available methods and keywords depend on the selected build.
- **[orca_2aim](https://orcaforum.kofo.mpg.de/filebase/)**, from the ORCA package, for creating wavefunction files
- **[Multiwfn](http://sobereva.com/multiwfn/)**, for ESP, NCI, ELF, and QTAIM analysis

The installer does not install ORCA or Multiwfn, because they have their own official download pages and license terms. If the installer reports that one of them is missing, install it from the official source and run the installer again. On Windows, setup offers Open Babel 3.1.1 as a checked optional component for additional molecular formats and Microsoft MPI Runtime as a checked optional component for parallel ORCA calculations; either checkbox can be cleared. If MPI is skipped or cannot be installed, CrystEngKit automatically defaults generated ORCA inputs to one process.

### Manual installation

Use manual installation only if the web installer is not suitable for your computer, or if you are installing on Linux or macOS.

You need:

- **Python 3.9 or newer**
- the Python packages listed in `requirements.txt`
- **[Open Babel](https://openbabel.org/)** for binary CDX and additional molecular formats
- **[ORCA](https://orcaforum.kofo.mpg.de/filebase/)**, **[orca_2aim](https://orcaforum.kofo.mpg.de/filebase/)**, and **[Multiwfn](http://sobereva.com/multiwfn/)** for the full ESP, NCI, ELF, and QTAIM workflow

After downloading or cloning the repository, run the checker.

On Windows:

```bash
install\install.bat
```

On macOS or Linux:

```bash
sh install/run_checker.sh
```

If you prefer to install the Python packages yourself:

```bash
pip install -r requirements.txt
```

or:

```bash
pip install numpy pyvista matplotlib periodictable gemmi Pillow
```

When the checker finishes, start the main program as described below.

## Starting the Suite

Launch the main ORCA Builder with:

```bash
python tools/Orca_input/orca_input.py
```

Or double-click the `tools/Orca_input/orca_input.py` file.

At startup, the Builder displays a short splash while checking the local tool
environment and may show a repository-maintained notice. Notices can be
dismissed individually; failure to retrieve online notice data does not prevent
the Builder from opening.

## Tools

The Builder's top navigation changes the central workspace between:

- **Input**;
- **HOMO LUMO**;
- **ESP map**;
- **NCI plot**;
- **QTAIM CP**;
- **ELF** (Advanced interface);
- **TD-DFT**; and
- **Crystal Habit** (Advanced interface); and
- **USPEX** (Advanced interface).

**Basic interface** presents the everyday calculation and analysis controls:
Input, HOMO-LUMO, ESP, NCI, and QTAIM. **Advanced interface** keeps all Basic
controls and adds the specialist ELF, TD-DFT, Crystal Habit, and USPEX pages.
Changing the interface mode does not discard loaded structures, settings, or
results.

The active
tool is highlighted and its name is shown at the left. Tool pages remain mounted
while you switch, so the following remain available during the session:

- loaded files;
- selections;
- results; and
- scroll positions.

The **Input** button returns to
the Builder without closing the active analysis page.

Molecular graphics use native PyVista viewer windows for:

- ESP;
- NCI;
- ELF; and
- QTAIM.

the visualization controls open in a narrow always-on-top panel beside the
viewer. Changes are applied to the displayed model in real time. Closing the
control panel does not close the viewer; use **Viewer controls** on the tool page
to show it again. File choosers, confirmations, and error messages may still
appear as ordinary dialogs.

### ORCA Input Builder

![ORCA Input Builder main working window](images/wiki/orca-input_1.png)

The main working window can:

- prepare ORCA input files from `.cif`, `.xyz`, existing `.inp`, or external ORCA/Gaussian `.out` / `.log` files;
- run ORCA;
- monitor the output;
- generate computation summaries; and
- prepare dimer intermolecular-interaction jobs.

When an external output file is loaded, the Builder extracts the Cartesian coordinates printed in that output:

- the final optimized geometry for optimization jobs; or
- the printed input geometry for single-point jobs.

#### Edit, synchronize, save, and convert input

When the file in the Builder's browser field changes, **Show input** and
**Show summary** load that project. Summary lookup uses matching job files.
When an ORCA output is selected, **Show input** can load its matching input.

`Show input` displays the editable input text. For a loaded ORCA or Gaussian
input, manual text edits remain authoritative while the Builder controls stay
unchanged. Changing a Builder-owned control regenerates the input after a short
delay and can replace manual text edits, so make control changes first and then
apply any hand-written keywords. For an input generated from a structure file
such as `.cif` or `.xyz`, use `Save input as...` before making final manual
edits, reopen the saved engine input, and then edit it without changing Builder
controls.

`Save input as...` uses the destination extension to choose the output engine:

- `.inp` saves or converts to ORCA;
- `.gjf`, `.com`, `.gau`, and `.gjc` save or convert to Gaussian; and
- saving to the same engine preserves the current text unchanged.

Changing the `Program` selector alone does not convert a loaded input.
Conversion occurs only when saving to an extension belonging to the other
engine, and conversion notes or warnings are written to the monitor. Always
review converted keywords because the two programs do not have one-to-one
syntax for every feature.

The same converter can be used without the GUI:

```console
python tools/Orca_input/input_format_converter.py source.gjf output.inp
python tools/Orca_input/input_format_converter.py source.inp output.gjf
```

The right panel uses one large shared text window with a `Show input` / `Job monitor` switch. During a run, `Show input` displays the exact input being executed without regenerating or replacing it. `Job monitor` shows:

- live output;
- estimated stage progress; and
- elapsed time.

The monitor also provides:

- output and folder access;
- summary display;
- queue controls; and
- ChatGPT Assistant sidebar with one-click ORCA progress updates and reviewable input edits.

Calculation summaries are evidence-based: the Builder reads the executed ORCA
output to verify normal termination, the method and basis reported by ORCA, and
whether optimization, frequencies, TD-DFT, or single-point work actually ran.
This prevents stale GUI defaults from being presented as executed settings. The
summary also records available analysis files and produces publication-oriented
computational details with references. Normal termination confirms completion,
not scientific suitability.

Active jobs are recorded in the user configuration folder. If the Builder is closed while ORCA continues, reopening it offers to reconnect to the verified process; **Reconnect** provides the same action manually. A reconnected queue pauses after its current calculation.

Before rerunning a successfully completed job, the Builder warns that all same-basename result files may be overwritten and recommends a next unused name, such as `filename_01.inp` or `filename_02.inp`. Accepting the recommendation opens a Save As dialog prefilled with that name; ORCA starts only after the user saves the copied input under the suggested or another unused name. Choosing overwrite opens a second **ATTENTION — Are you sure?** confirmation.

The Builder tries to generate `.wfn` and `.wfx` files automatically after every successful ORCA run. For older calculations, use `Generate WFN/WFX` when the matching `.out` and `.gbw` files are available.

#### Native xTB methods

The Builder's native xTB selector is supported only with **ORCA 6.1 or newer**;
earlier ORCA releases do not provide these native methods. Check **or Native
xTB** beside **Basis set** and choose a built-in method. The default is
`Native-XTB2`. The other choices are `Native-XTB1`,
`Native-spXTB1`, and `Native-spXTB2`. These are semiempirical electronic
methods. Uncheck the box to return to your previous functional and basis
settings. The Builder runs only ORCA’s built-in xTB methods. Choose a Native xTB
method before running an xTB calculation.
See the [ORCA 6.1 manual](https://orca-manual.mpi-muelheim.mpg.de/contents/modelchemistries/semiempirical.html)
for the executable setup and compatible solvent keywords.

The Builder suppresses basis sets, RIJCOSX, DFT grids, and separate dispersion
corrections for recognized xTB methods. It retains the DFT settings for when
you switch back. Use these methods for energy or geometry optimization jobs.
The Builder currently rejects frequency, TD-DFT, NMR, and density/ESP targets
with these methods. PES scans and full native xTB interaction runs are unverified.

#### Native xTB pre-optimization before DFT

Set **Pre-optimization** above **Calculation Setup** to a native xTB method, then
choose the DFT method and job type as usual. The default is **None**. This
workflow requires ORCA 6.1 or newer and a single ORCA input with an inline XYZ
block. It runs from **Run ORCA**.

The Builder first optimizes all atoms with the selected native xTB method. Select
**Constrain all atoms except hydrogens** to freeze non-hydrogen atoms during this stage. After
convergence, it writes a separate input for the main calculation using the
optimized coordinates and the original DFT settings. Choose how DFT proceeds under **Calculation Targets**:

| DFT target | What happens to the pre-optimized geometry |
| --- | --- |
| **Constrain all / SP** | Calculates the DFT energy with every atom at its xTB-preoptimized position. |
| **Constrain all atoms except hydrogens** | Optimizes the hydrogens at the DFT level while keeping heavy atoms at their xTB-preoptimized positions. |
| **Geometry optimization** | Starts a DFT optimization from the xTB-preoptimized geometry. Any atom left free in the DFT input can move. |

The pre-optimization constraints apply to the xTB stage. The constraints under
**Calculation Targets** apply to the DFT stage. If **Intermolecular
interactions** is enabled, the follow-up uses the geometry from the completed
DFT stage.

If the pre-optimization fails or does not converge, the main
calculation does not start. The original input is preserved.

**Restricted geometry** lets atoms relax near their starting positions during
Native xTB pre-optimization. It applies a harmonic positional restraint of
0.10 Hartree/bohr² and requires SciPy in the Builder's Python environment.
It is a separate option from hydrogen-only relaxation. Only the converged
coordinates are passed to the main calculation. The restraint strength does
not set a maximum displacement. In a Native-XTB2 water test, the largest
displacement was about 0.05 Å. Actual displacements depend on the structure.

#### ChemDraw CDXML/CDXM import

The Builder natively reads ChemDraw .CDXML files. The structure must be
checked in **Structure preview** before calculation.

### TD-DFT Setup, Analysis, and Visualization

The TD-DFT workspace can prepare one calculation or run a complete absorption-to-emission workflow. It reuses these settings from Input:

- molecular structure;
- functional and basis set;
- dispersion correction;
- solvent;
- charge and multiplicity;
- constraints; and
- ORCA executable.

The TD-DFT page supplies:

- the TD-DFT/TDA choice;
- number of roots;
- target state; and
- solver settings.

#### Choosing `NRoots` and `MaxDim`

`NRoots` is the number of excited states requested (for example, `5` asks ORCA
to calculate S1-S5 for a singlet calculation). `MaxDim` controls the maximum
iterative solver space available for finding those states: a larger value can
help difficult cases converge, but it also increases memory use and often the
calculation time. CrystEngKit defaults to `NRoots = 5` and automatically sets
`MaxDim = 4 × NRoots` (`20` for five roots). Changing `NRoots` recalculates
`MaxDim`; the field remains editable for experienced users who need to tune the
solver manually.

The complete workflow runs one required calculation at a time:

```text
Starting molecular structure
    -> S0 geometry optimization
    -> optional S0 frequency check
    -> vertical absorption at the optimized S0 geometry
    -> optimization of the selected S1/Sn state
    -> vertical emission at the optimized excited-state geometry
    -> results and provenance report
```

To start, use **Run complete workflow...** and:

- choose a project directory;
- review the summary; and
- confirm.

A later stage starts only after the preceding stage terminates normally and produces its required geometry and `.gbw` wavefunction. Any of the following stops the sequence instead of launching downstream jobs:

- a failed optimization;
- a missing file;
- an important imaginary frequency; or
- an inconsistent method.

Every generated TD-DFT/TDA job requests natural transition orbitals. After absorption or emission finishes, load its `.out` in **Post-processing**, select a state, and use **Generate all analyses** to prepare the NTO hole/electron cubes and the other supported density analyses. Spectrum tables and plots do not require Multiwfn; NTO cube generation requires the matching `.gbw` and a validated Multiwfn executable.

<details>
<summary><strong>More details: inputs, outputs, continuation, and safeguards</strong></summary>

#### Starting inputs

For a new workflow, first load and inspect a molecular `.cif`, `.xyz`, or another supported structure in the Builder. The complete workflow reads the current Builder geometry and method directly; it does not require a second copy of those settings in TD-DFT.

Complete TD-DFT workflows always start from the molecular geometry currently loaded in Builder (`.cif`, `.xyz`, or another accepted geometry source) and write every stage into the newly selected project folder. Drop-in continuation from an external `.out` is disabled to prevent another molecule, geometry, or wavefunction from being mixed into the project. Existing `.out` files can still be loaded in **Post-processing** for analysis, but they cannot become a workflow starting stage.

#### Calculation sequence

- `01_S0_opt`: optimizes the electronic ground-state geometry.
- `02_S0_freq`: optionally checks that the optimized S0 structure is a minimum. A substantial imaginary frequency changes the workflow to `NEEDS_REVIEW`.
- `03_absorption`: calculates vertical excited states at the optimized S0 geometry without `Opt`.
- `04_S1_opt`: optimizes the selected excited-state root starting from the optimized S0 geometry. For another selected root, the same stage represents Sn rather than necessarily S1.
- `05_emission`: calculates vertical emission at the optimized excited-state geometry without reusing the S0 geometry.

All principal stages use one consistent set of applicable settings:

- functional;
- basis set and auxiliary basis;
- dispersion correction;
- RIJCOSX choice;
- solvent treatment;
- grid;
- SCF setting; and
- TD-DFT/TDA choice.

Geometry and wavefunction handoffs are explicit: S0 products feed absorption and excited-state optimization, and excited-state products feed emission.

#### Project outputs

Each numbered directory contains, where applicable:

- the stage-specific `.inp`;
- the `.out`;
- the `.gbw`; and
- the extracted geometry.

The project also contains:

```text
config.yaml
workflow_status.json
input/initial_geometry.xyz
results/<compound>_<functional>_<basis>_<solvent>_<tda-or-td-dft>_absorption-states.csv
results/<compound>_<functional>_<basis>_<solvent>_<tda-or-td-dft>_emission-summary.csv
results/<compound>_<functional>_<basis>_<solvent>_<tda-or-td-dft>_workflow-summary.json
results/<compound>_<functional>_<basis>_<solvent>_<tda-or-td-dft>_workflow-summary.csv
results/<compound>_<functional>_<basis>_<solvent>_<tda-or-td-dft>_provenance.json
restarts/
```

`workflow_status.json` records these states:

- `NOT_STARTED`;
- `RUNNING`;
- `COMPLETED`;
- `FAILED`; or
- `NEEDS_REVIEW`.

Completed calculations are not silently overwritten. Failed or interrupted artifacts are preserved under `restarts/` before regeneration.

#### Processes and memory

Workflow stages are always sequential, but each individual ORCA job may use several processes. `Processes = 1` runs serially and does not require an MPI launcher. Values above 1 require a working ORCA-compatible `mpiexec` installation. `MaxCore` is specified in MB per process, so the approximate requested memory increases with the number of processes.

#### Analysis outputs

Post-processing reads the following from a completed TD-DFT/TDA output:

- excitation energies;
- wavelengths;
- oscillator strengths; and
- printed orbital contributions.

When the required source files and external tools are available, it can export:

- state tables;
- broadened spectra;
- images and screenshots;
- NTO hole/electron cubes;
- difference and transition densities; and
- attachment/detachment results.

TD-DFT calculation and analysis filenames carry the calculation identity:

```text
<compound>_<functional>_<basis>_[solvent]_<tda-or-td-dft>_<calculation-or-artifact>.<extension>
```

Examples include:

- `B-OH_CAM-B3LYP_def2-SVP_CHLOROFORM_tda_absorption.out`;
- `B-OH_CAM-B3LYP_def2-SVP_CHLOROFORM_tda_absorption_uv-vis-spectrum.png`; and
- `B-OH_CAM-B3LYP_def2-SVP_CHLOROFORM_tda_absorption_NTO-pair.png`.

The solvent part is omitted for gas-phase calculations. Export dialogs suggest these traceable names but still allow them to be edited before saving.

</details>

### Crystal Habit Builder



Crystal Habit Builder runs solvent-dependent crystal-morphology calculations from a CIF. It uses **OCC (Open Computational Chemistry)** to run CrystalClear for interaction and facet energetics, then CrystalGrower/CrystoGen for kinetic Monte Carlo growth simulations and CGAspects for morphology inspection. Ordinary ORCA Input Builder jobs use ORCA.
![alt text](orca_suite_advanced.png)

The tool is available in the Input Builder's **Advanced** interface and reuses the CIF currently loaded in the Builder. See the [Crystal Habit Builder README](tools/crystal_habit/README.md) for setup and calculation details.

#### Install OCC for Crystal Habit on Windows

In Windows Setup, leave **Download and install OCC 0.9.7 for Crystal Habit Simulation** selected. Setup downloads the official archive (19.5 MB), checks its SHA-256, and extracts the executable and its data beside the bundled CrystalClear launcher. A working installation in the original `Documents\OCC-CrystalClear` location is reused. The installer itself does not contain the OCC archive.

For a source checkout or offline setup, install it manually:

1. Download `occ-0.9.7-windows-x86_64.tar.xz` from the [official OCC v0.9.7 release](https://github.com/peterspackman/occ/releases/tag/v0.9.7).
2. Copy [`Run-CrystalClear.ps1`](tools/crystal_habit/occ-crystalclear-package/Run-CrystalClear.ps1) to `Documents\OCC-CrystalClear`. Extract the archive there so `occ-0.9.7-windows-x86_64\bin\occ.exe` and `occ-0.9.7-windows-x86_64\share\occ` sit beneath the same folder as the launcher script. Keep the full archive layout. The launcher sets `OCC_DATA_PATH` for its runs.
3. In **Advanced → Crystal Habit → Program paths**, browse to `Run-CrystalClear.ps1` if it is in a different folder. The read-only **OCC executable** field shows the path the launcher will use and whether the file was found. Configure CrystoGen and CGAspects there for the full workflow.

The main Builder's **Settings** also shows the resolved OCC executable. The **About** window identifies OCC as the engine for CrystalClear.

Method references:

- [CrystalClear: Spackman *et al.*, *Chemical Science* 2023](https://doi.org/10.1039/D2SC06761G)
- [CrystalGrower/CrystoGen: Hill *et al.*, *Chemical Science* 2021](https://doi.org/10.1039/D0SC05017B)

### USPEX Crystal Structure Prediction

<img src="images/wiki/uspex_icon.png" alt="USPEX evolutionary crystal structure prediction icon" width="240">

The Advanced interface includes an embedded launcher for local USPEX 26.5
molecular-crystal searches. It can prepare fixed-composition `INPUT.txt` jobs,
reuse an isolated molecular geometry from the Input Builder, run MatterSim with
optional D3 dispersion, monitor the external process, and reopen the run folder.
A separately installed and licensed USPEX executable is required; configure its
path in **Settings** before starting a search. Generated calculations must use a
local run folder outside OneDrive. See the [USPEX tool README](tools/uspex/README.md)
for the supported workflow, files, safeguards, and troubleshooting.

### HOMO-LUMO Plotter

![HOMO-LUMO energy diagram tool](images/wiki/orca_homo-lumo_2.png)

Creates frontier-orbital energy diagrams[^frontier-orbitals] from ORCA/Gaussian output or pasted orbital energies. For finished ORCA jobs, it can also:

- generate MO cube files with `orca_plot`;
- render HOMO/LUMO surface images; and
- collect saved orbital views into a table.

![HOMO-LUMO molecular orbital surface table](images/wiki/orca_homo-lumo_3.png)

MO-surface tools use capped-sticks molecule rendering by default and provide optional colored wireframe or ball-and-stick overlays. In the table, each saved MO tile can be reopened with its saved:

- camera;
- style; and
- scale.

The `Use view for all` button applies the selected tile's saved orientation and zoom/scale to every MO surface in the current table.

### ESP / VisMap

Creates electrostatic-potential maps on electron-density surfaces[^esp]. 
![ESP map visualization in VisMap](images/wiki/orca_vismap_output_1.png)

Resulting ESP map Image

![ESP map](images/wiki/orca_vismap_output_2.png)

This version is based on the original VisMap code by aaan1s (<https://github.com/aaan1s/VisMap>) and adapts it for this suite with a GUI for:

- ESP data generation and plotting;
- extrema plotting; and
- PyVista visualization instead of Mayavi.

It uses wavefunction files such as:

- `.wfn`;
- `.wfx`; or
- `.fchk`.

Click **ESP map** to check for matching density and ESP cubes. When cubes
exist, the prompt defaults to reuse and generates only the missing cube.
Choose **No** to regenerate both, or **Cancel** to stop. If neither exists,
the tool generates both. The extrema panel includes a **Live Multiwfn output**
pane that displays the engine log as it arrives.

When the ESP map viewer opens, its visualization-control panel opens beside it. Use the panel to adjust:

- surface;
- molecule style;
- colors;
- range;
- opacity; and
- image output.

Changes appear immediately in PyVista. If the panel is closed, **Viewer controls** restores it.

### NCI Plotter

![NCI plotter visualization of noncovalent interaction surfaces](images/wiki/orca_nci_output_1.png)

Creates noncovalent-interaction surfaces[^nci] from `.wfn` or `.wfx` files. It is useful for visualizing:

- weak contacts;
- attractive regions; and
- repulsive regions in molecular associates.

It can also open the NCI + QTAIM overlay viewer when matching topology files are available.

NCI looks for an existing RDG and sign(λ₂)ρ cube pair before generating cubes.
During generation, the status shows the current stage and elapsed time.

The NCI viewer uses the same side-by-side control arrangement. Surface and
molecule controls update the existing PyVista scene in real time; NCI opacity
changes only the interaction surface, not the molecular model.

### Electron Localization Function (ELF)

The ELF tool generates an Electron Localization Function cube from an existing
`.wfx` or `.wfn` wavefunction through the configured Multiwfn executable. It can
also open an existing ELF Gaussian cube directly, without rerunning ORCA or
Multiwfn. From the Builder, the tool adopts the matching completed-job
wavefunction when one is available; **Generate WFN/WFX** can prepare one from a
matching ORCA `.gbw` file. The editable wavefunction dropdown retains the seven
most recently used existing `.wfx`/`.wfn` files for quick reuse.

The dedicated native PyVista viewer provides two views of the same validated
cube:

- a 3D ELF isosurface, initially at ELF = 0.85, with adjustable isovalue and opacity;
- a 2D slice through three distinct, noncollinear atoms entered with 1-based
  coordinate-file indices or selected in the viewer.

The 2D slice uses a fixed ELF range of 0–1. **Show slice axis box** is off by
default to keep exported figures uncluttered. **Show atom labels** is on by
default and displays the 1-based cube/wavefunction indices; clear it to remove
all atom labels. **Scale text color** changes the scalar-bar title and numbers
between white and black so they remain legible against the plotted slice.
**Show molecule on 2D slice** can remove the molecular overlay from the slice
without changing the 3D view. **Copy image** places the current PyVista view on
the Windows image clipboard.
Changing display options does not rerun Multiwfn. The displayed 3D or 2D view
can be saved as PNG, and the validated ELF cube can be copied separately.

ELF is dimensionless and normally ranges from 0 to 1. It describes localization
within the chosen electronic-structure model; an ELF feature is not by itself a
bond order, interaction energy, or proof of a chemical bond.

### QTAIM Critical Points Viewer

![QTAIM critical points viewer](images/wiki/orca_qtaim_1.png)

Shows these QTAIM critical points[^qtaim] from `.wfn` or `.wfx` files and Multiwfn QTAIM output:

- bond;
- ring; and
- cage critical points.

The visualization settings include separate `Strong interaction CPs` and `Weak interaction CPs` checkboxes for BCP filtering, plus `CP energy` with `kJ/mol` or `kcal/mol` labels when `CPprop.txt` provides the required values. The color swatches in the visualization settings are clickable and can be used to change CP and QTAIM bond-path colors.

Use **Intermolecular BCPs / paths** and **Intramolecular BCPs / paths**
to filter contacts independently. Use **Manual BCP management** to edit the
BCP list or remove selected entries or an index range.

QTAIM visualization controls are kept in the narrow panel beside the PyVista
viewer. Filtering, colors, labels, sizes, and display choices update the current
scene without rebuilding the tool page. Use **Viewer controls** to restore a
closed panel.

![QTAIM critical point visualization settings](images/wiki/orca_qtaim_2.png)

### NCI + QTAIM Overlay

![NCI and QTAIM overlay visualization](images/wiki/orca_qtaim_nci_overlay.png)

Combines the following in one PyVista view:

- molecular structure;
- NCI surface;
- QTAIM bond critical points; and
- bond paths.

Use it when the NCI and QTAIM output files have already been generated for the same structure.

## How to Use the Tools

### Build and Run an ORCA Job

1. Load a supported structure file in the Builder.

   Files read directly include:

   - native `.xyz` and `.cif` files;
   - ORCA `.inp` files;
   - 3D `.mol`, `.sdf`, and `.sd` files; and
   - ChemDraw `.cdxml` and `.cdxm` files.

   Gaussian files with ordinary Cartesian coordinates are also supported:

   - `.gjf`;
   - `.com`;
   - `.gau`; and
   - `.gjc`.

   Binary `.cdx` uses Open Babel. CDXML/CDXM, including 2D-only ChemDraw XML, use the native reader. External ORCA/Gaussian `.out` / `.log` files can also be imported; the Builder extracts the Cartesian coordinates printed in the output file and uses them as the starting structure for new input generation or follow-up processing.
   
   ![ORCA Input Builder job setup window](images/wiki/orca-input_1.png)

2. Check the geometry with `Structure preview` if needed. The preview opens in a compact PyVista window with a black background. Imported structures should be inspected before calculation.
   
   ![Structure preview window for checking imported geometry](images/wiki/orca-input_viewer_1.png)

3. Choose the calculation setup:

   - functional;
   - basis set;
   - dispersion correction;
   - solvent, or gas phase if no solvent is chosen or entered;
   - charge; and
   - multiplicity.

4. Choose the target calculation, such as:

   - single-point energy;
   - optimization;
   - frequencies;
   - ESP package;
   - TD-DFT;
   - NMR; or
   - dimer interaction energy.

5. Use `Show input` in the shared right panel to generate or refresh the current input text, review it, then use `Save input as...`.

6. Click `Run Orca`. The shared right panel switches automatically to `Job monitor`, where the following are available:

   - live output;
   - status and progress;
   - elapsed time;
   - output-folder buttons;
   - summary display; and
   - monitor clearing.

   To view an existing or generated summary, click `Show summary`; the text is shown in the `Job monitor` view.

### Run ORCA Job Queues

`Run Orca` runs only the input currently selected in the Builder; it does not
start pending queue entries. Use `Add to Queue` to save the current input and
add it to the active queue, then open `Queue Jobs` and click `Run Queue` to run
pending entries sequentially. The initial `Default` queue can be used directly;
creating a named queue is optional.

Queues are currently intended for ordinary ORCA input jobs. Run an
intermolecular interaction-energy workflow individually with `Run Orca` so its
fragment assignments, monomer and counterpoise calculations, and final report
remain attached to the active dimer workflow. Finish that workflow before
loading and running the next dimer.

The queue manager can:

- create and select named queues;
- save and load queue files;
- remove selected entries;
- reset finished entries to `queued`;
- clear the active queue;
- run the active queue; and
- autosave the current queue state.

Jobs run sequentially and retain one of these statuses:

- queued;
- running;
- done;
- failed; or
- stopped.

Queue state is stored in JSON so an interrupted list can be inspected or
resumed after restarting the Builder. The monitor history is retained while the
queue advances and ends with a status summary for the active queue.

### Use the ChatGPT Assistant sidebar

Click the **ChatGPT** logo at the right end of the Builder toolbar, then click **Continue with ChatGPT** and authorize CrystEngKit in your browser. Sign-in uses your ChatGPT account and requires no API key. The connection lasts for the current Builder session.

- **Ask about CrystEngKit or plan a calculation.** Type a question and press **Enter** or click **Send**. Use **Shift+Enter** for a new line. The assistant uses excerpts from this README to answer questions about CrystEngKit.
- **Check a calculation's progress.** Click **Share Output Tail** for a brief update on the job stage, signs of convergence or trouble, and an estimate of remaining time when the output supports one. To ask your own question, such as “Why did this calculation crash?”, check **Share latest job output tail** and send it.
- **Edit an ORCA input.** Click **Show input**, check **Share current input preview**, and request a specific change, such as removing a solvent molecule whose atoms you have identified. Review the proposed diff, then click **Apply** to update the input preview. Use **Save input as** to write the edited file.

Sharing sends the selected input preview or the last part of the job output to OpenAI along with your question. These excerpts may contain molecular coordinates, file paths, or unpublished results. Keep the sharing boxes clear when you only want to ask about the software. **Share Output Tail** sends the output excerpt immediately.

### Configure and Analyze a TD-DFT Job

#### Complete workflow: short version

1. Load the starting structure in the Builder and verify the molecule with **Structure preview**.
2. Set these options in the Builder:

   - functional;
   - basis;
   - dispersion;
   - solvent;
   - charge and multiplicity;
   - grid;
   - TightSCF; and
   - RIJCOSX.
3. Enable **TD-DFT / UV-Vis** and select **TD-DFT** in the top navigation.
4. Choose:

   - TD-DFT or TDA;
   - the number of roots; and
   - the target state/root.

   The root count defaults to `5`. `MaxDim` starts as `4 × NRoots` and is
   recalculated whenever the root count changes. `MaxDim` remains editable, so
   an experienced user can override the suggested value before generating the input.
   NTO preparation is enabled automatically for vertical calculations.
5. Choose whether to validate S0 with a separate frequency calculation. Set `Processes = 1` for a serial ORCA installation, or use more processes only when MPI is configured.
6. Click **Run complete workflow...**, then:

   - choose a project directory;
   - review the summary; and
   - confirm.

7. Let the program run these stages sequentially:

   - S0 optimization;
   - optional frequencies;
   - absorption;
   - excited-state optimization; and
   - emission.

   If a required stage fails or needs review, the workflow stops.

8. Load the completed absorption or emission `.out` in **Post-processing** to:

   - plot the spectrum;
   - export states; and
   - generate NTO or density analyses.

For a single manually configured TD-DFT job instead of the full sequence, use **Show ORCA Block** to synchronize exactly one `%tddft` block with the Builder and run it normally.

### Make Figures After a Calculation
![****ORCA TERMINATED NORMALLY****](images/wiki/orca_finish.png)
Use the top-panel buttons after the ORCA job finishes:

The currently active tool is highlighted in the top panel, and its name appears on the left side of the panel, so you can always see which workspace is open.

![ORCA Input Builder top panel analysis buttons](images/wiki/orca_top_panel_1.png)
- `HOMO LUMO` for orbital energy diagrams and, from ORCA `.out` / `.gbw` pairs, MO surface images and contact sheets
- `ESP map` for electrostatic-potential surfaces
- `NCI plot` for RDG / sign(lambda2)rho noncovalent-interaction surfaces
- `ELF` for 3D localization isosurfaces and arbitrary three-atom 2D slices
- `QTAIM CP` for critical-point inspection

These analyses require real wavefunction files such as `.wfn` or `.wfx`:

- ESP;
- NCI;
- ELF; and
- QTAIM.

In CrystEngKit they are generated automatically by default after the ORCA job finishes. If an older project does not contain them, load or select the corresponding ORCA output and click `Generate WFN/WFX`; this uses `orca_2aim` and requires the matching `.gbw` file to be present.

MO surface rendering requires:

- a finished ORCA `.out` file;
- its matching `.gbw` file; and
- `orca_plot` from the ORCA installation.

For consistent MO surface figures, orient and zoom one saved contact-sheet tile, press `S` in the MO viewer to save it, then use `Use view for all` from that tile to regenerate the rest of the current contact sheet with the same view and scale.

### Dimer Interaction Energy

1. Load a dimer structure file.

2. Enable `Intermolecular interaction energy (dimer)` by checking the respective checkbox.

3. Assign fragments automatically or manually.

4. Use the viewer to check the fragment assignment.
   
   ![Dimer fragment assignment in the structure viewer](images/wiki/orca-input_viewer_3.png)

5. Choose **Geometry optimization** or **Constrain all / SP**. The two
   **Rigid** checkboxes apply only to dimer optimization:

   | Fragment A | Fragment B | What can move during optimization |
   | --- | --- | --- |
   | Unchecked | Unchecked | Both fragments can translate, rotate, and relax internally. |
   | Checked | Unchecked | A can translate and rotate as a rigid body. B can also relax internally. |
   | Unchecked | Checked | B can translate and rotate as a rigid body. A can also relax internally. |
   | Checked | Checked | Both fragments can translate and rotate. Each retains its internal geometry. |

   Rigid fragments can change their separation and orientation. The Builder
   writes atom-level fragment labels and a `RigidFrags` directive. Assign
   both fragments before generating the input and use an ORCA build that
   supports the directive. **Constrain all / SP** takes precedence over
   both checkboxes and evaluates the input geometry without moving any atom.

   Relaxed binding analysis is separate from frozen-geometry interaction
   energy. The optional ΔH and ΔG calculations are experimental and off by
   default in Advanced mode.

6. Click `Run Orca` to run this dimer individually. The workflow evaluates
   the dimer and the two isolated monomers at the dimer geometry. For
   compatible electronic methods, it also runs both ghost-basis monomer
   jobs. Native xTB skips those jobs. The monitor shows the current
   subjob and available SCF output.

7. Review the final summary for the available raw energies and the
   frozen-geometry interaction energy, ΔE = E(AB) − E(A) − E(B).
   When both ghost-basis jobs succeed, the summary also reports BSSE and
   the counterpoise-corrected interaction energy. Differences are given in
   Eh, kcal/mol, and kJ/mol. Available results remain visible if a subjob
   fails. The summary also lists tool-use records from the output.

For distinct contacts extracted from a crystal, use single-point calculations
on the experimental geometries when the goal is to compare those observed
contacts. An unconstrained gas-phase dimer optimization can translate or rotate
the fragments into the same nearby minimum and erase the distinction between
stacking, hydrogen-bonded, or other starting motifs. If an optimized geometry
is required, inspect the final structure and use constraints where necessary
before evaluating its interaction energy.

   ![ORCA dimer interaction energy output summary](images/wiki/orca-output_3.png)
As a practical check, BSSE counterpoise-corrected intermolecular energies produced by the Builder for S22 examples at B3LYP/def2-SVP showed good agreement with the S22 reference values. The good agreement with the S22 reference values supports the consistency of the computational script logic of CrystEngKit ORCA Input Builder, rather than serving as a direct comparison to the higher-level S22 benchmark methodology. The BEGDB S22 reference values are based on MP2/CBS extrapolation from cc-pVTZ to cc-pVQZ plus a CCSD(T) correction in a modified cc-pVTZ basis set: http://www.begdb.org/index.php?action=oneDataset&id=4&state=show&order=ASC&by=name_m&method=

### Modeling of Solvation Effects

The `Solvent` field adds an implicit-solvent model. For ORCA, the Builder uses the SMD model[^smd] through the `%cpcm` block[^pcm]. Choose a solvent from the dropdown menu, or use `Other solvent...` for a custom ORCA-recognized solvent name.

## Glossary

This short glossary explains the quantum-chemistry terms that appear in the Builder. It is not meant to replace a textbook; it is a quick practical guide to what the options mean before you click `Run Orca`.

### Main Calculation Types

**Single-point energy**  
A calculation of the energy and electronic structure at one fixed geometry. The atoms do not move. Use it when you trust the geometry and want the energy or properties at that structure. FACCTs: [Basic calculation settings](https://www.faccts.de/docs/orca/6.1/manual/contents/essentialelements/basics.html).

**Geometry optimization**  
A calculation that moves the atoms to find a nearby low-energy structure. In practical terms, ORCA changes the geometry step by step until the forces become small. Wiki: [Energy minimization](https://en.wikipedia.org/wiki/Energy_minimization). FACCTs: [Geometry optimizations](https://www.faccts.de/docs/orca/6.1/manual/contents/structurereactivity/optimizations.html).

**Frequencies / thermochemistry**  
A vibrational-frequency calculation. It is used to check whether an optimized structure is a minimum and to estimate thermochemical quantities such as enthalpy and Gibbs free energy. Wiki: [Molecular vibration](https://en.wikipedia.org/wiki/Molecular_vibration). FACCTs: [Vibrational frequencies](https://www.faccts.de/docs/orca/6.1/manual/contents/structurereactivity/frequencies.html).

**TD-DFT / UV-Vis**  
Time-dependent DFT is commonly used to estimate electronic excitations and UV-Vis absorption bands. Wiki: [Time-dependent density functional theory](https://en.wikipedia.org/wiki/Time-dependent_density_functional_theory). FACCTs: [Excited states via RPA, CIS, TD-DFT and SF-TDA](https://www.faccts.de/docs/orca/6.1/manual/contents/spectroscopyproperties/tddft.html).

**NMR calculation**  
A calculation of NMR-related properties such as nuclear shielding, which can be converted or compared with chemical shifts. Wiki: [Nuclear magnetic resonance spectroscopy](https://en.wikipedia.org/wiki/Nuclear_magnetic_resonance_spectroscopy). FACCTs: [Nuclear Magnetic Resonance parameters](https://www.faccts.de/docs/orca/6.1/manual/contents/spectroscopyproperties/nmr.html).

### Method Setup

**DFT**  
Density functional theory is a widely used quantum-chemistry approach where the electron density is the central quantity. Wiki: [Density functional theory](https://en.wikipedia.org/wiki/Density_functional_theory). FACCTs: [Density Functional Theory](https://www.faccts.de/docs/orca/6.1/manual/contents/modelchemistries/DensityFunctionalTheory.html).

**Functional**  
The chosen DFT approximation, such as B3LYP, PBE0, or wB97X-D. The functional strongly affects energies, geometries, noncovalent interactions, and predicted properties. Wiki: [Density functional theory](https://en.wikipedia.org/wiki/Density_functional_theory). FACCTs: [Density Functional Theory](https://www.faccts.de/docs/orca/6.1/manual/contents/modelchemistries/DensityFunctionalTheory.html).

**Basis set**  
The mathematical functions used to describe molecular orbitals. Larger basis sets usually give better accuracy but take more time. Wiki: [Basis set in quantum chemistry](https://en.wikipedia.org/wiki/Basis_set_(chemistry)). FACCTs: [Basis sets](https://www.faccts.de/docs/orca/6.1/manual/contents/essentialelements/basisset.html).

**Dispersion correction**  
An added correction for London dispersion interactions, which are important for crystal packing, pi-stacking, halogen bonding, and many weak contacts. Wiki: [London dispersion force](https://en.wikipedia.org/wiki/London_dispersion_force). FACCTs: [Dispersion corrections](https://www.faccts.de/docs/orca/6.1/manual/contents/modelchemistries/dispersioncorrections.html).

**Charge**  
The total charge of the molecule or molecular assembly. A neutral molecule usually has charge `0`; a cation might be `+1`; an anion might be `-1`. Wiki: [Electric charge](https://en.wikipedia.org/wiki/Electric_charge). FACCTs: [Input of coordinates](https://www.faccts.de/docs/orca/6.1/manual/contents/essentialelements/coordinates.html).

**Multiplicity**  
The spin state of the system. Closed-shell organic molecules are usually singlets with multiplicity `1`. Radicals and metal complexes may require other values. Wiki: [Multiplicity in quantum chemistry](https://en.wikipedia.org/wiki/Multiplicity_(chemistry)). FACCTs: [Input of coordinates](https://www.faccts.de/docs/orca/6.1/manual/contents/essentialelements/coordinates.html).

**SCF**  
Self-consistent field procedure. This is the iterative process used to solve the electronic structure. If SCF does not converge, the calculation cannot reliably finish. Wiki: [Self-consistent field](https://en.wikipedia.org/wiki/Self-consistent_field). FACCTs: [Self-Consistent-Field](https://www.faccts.de/docs/orca/6.1/manual/contents/essentialelements/scf.html).

**Tight SCF**  
A stricter SCF convergence setting. It asks ORCA to converge the electronic structure more carefully, which is often useful for cleaner final energies and post-processing. FACCTs: [SCF convergence settings](https://www.faccts.de/docs/orca/6.1/manual/contents/essentialelements/scf.html).

**ORCA grid**  
The numerical integration grid used in DFT calculations. A finer grid can improve accuracy and stability, but it increases calculation time. FACCTs: [Numerical integration grids](https://www.faccts.de/docs/orca/6.1/manual/contents/essentialelements/numericalintegration.html).

**RIJCOSX**  
An ORCA approximation that can speed up hybrid DFT calculations. For many routine calculations, it gives a useful speed improvement with very small practical loss of accuracy. FACCTs: [Resolution-of-the-Identity](https://www.faccts.de/docs/orca/6.1/manual/contents/essentialelements/RI.html).

### Solvent and Environment

**Implicit solvent**  
A calculation where the solvent is represented as a continuous medium instead of explicit solvent molecules. This is useful when you want approximate solution effects without building many solvent molecules. Wiki: [Implicit solvation](https://en.wikipedia.org/wiki/Implicit_solvation). FACCTs: [Implicit solvation](https://www.faccts.de/docs/orca/6.1/manual/contents/essentialelements/solvationmodels.html).

**CPCM / PCM**  
A common family of continuum solvent models. In ORCA, CPCM settings are often used as part of the solvent setup. Wiki: [Polarizable continuum model](https://en.wikipedia.org/wiki/Polarizable_continuum_model). FACCTs: [Implicit solvation](https://www.faccts.de/docs/orca/6.1/manual/contents/essentialelements/solvationmodels.html).

**SMD**  
A solvation model commonly used for solution-phase DFT calculations. In the Builder, selecting a solvent for ORCA uses the SMD route through the `%cpcm` block when appropriate. Wiki: [Solvent model](https://en.wikipedia.org/wiki/Solvent_model). FACCTs: [The SMD solvation model](https://www.faccts.de/docs/orca/6.1/manual/contents/essentialelements/solvationmodels.html).

### Orbitals and Plots

**HOMO**  
Highest occupied molecular orbital. It is the highest-energy orbital that contains electrons. Wiki: [HOMO/LUMO](https://en.wikipedia.org/wiki/HOMO_and_LUMO). FACCTs: [Orbital and density plots](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/plots.html).

**LUMO**  
Lowest unoccupied molecular orbital. It is the lowest-energy orbital that is empty in the ground-state electron configuration. Wiki: [HOMO/LUMO](https://en.wikipedia.org/wiki/HOMO_and_LUMO). FACCTs: [Orbital and density plots](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/plots.html).

**HOMO-LUMO gap**  
The energy difference between the HOMO and LUMO. It is often used as a rough descriptor of electronic softness, reactivity, or optical/electronic behavior, but it should not be overinterpreted alone. Wiki: [HOMO/LUMO](https://en.wikipedia.org/wiki/HOMO_and_LUMO). FACCTs: [Orbital and density plots](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/plots.html).

**ESP / MEP**  
Electrostatic potential, also called molecular electrostatic potential. It helps visualize electron-rich and electron-poor regions on a molecular surface. This is useful for discussing hydrogen bonding, halogen bonding, electrophilic/nucleophilic regions, and molecular recognition. Wiki: [Electric potential](https://en.wikipedia.org/wiki/Electric_potential). FACCTs: [Electrostatic potentials](https://www.faccts.de/docs/orca/6.1/tutorials/prop/esp.html).

**Electron-density surface**  
A molecular surface defined by a chosen electron-density value. Wiki: [Electron density](https://en.wikipedia.org/wiki/Electron_density). FACCTs: [Orbital and density plots](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/plots.html).

**Extrema plotting**  
Marking local minima and maxima of the electrostatic potential. These points can help identify likely attractive or repulsive regions around a molecule.

### NCI Analysis

**NCI**  
Noncovalent interaction analysis. It helps visualize weak interactions such as hydrogen bonds, halogen bonds, pi-stacking, dispersion contacts, and steric repulsion. Wiki: [Non-covalent interactions index](https://en.wikipedia.org/wiki/Non-covalent_interactions_index).

**RDG**  
Reduced density gradient. In NCI plotting, an RDG isosurface is colored by a density-related quantity to show attractive, weak, and repulsive regions. Wiki: [Non-covalent interactions index](https://en.wikipedia.org/wiki/Non-covalent_interactions_index).

**sign(lambda2)rho**  
A common NCI coloring quantity. Negative values are usually associated with attractive interactions, values near zero with weak van der Waals contacts, and positive values with steric repulsion. Interpret the colors together with the structure and chemical context. Wiki: [Non-covalent interactions index](https://en.wikipedia.org/wiki/Non-covalent_interactions_index).

### QTAIM Analysis

**QTAIM**  
Quantum Theory of Atoms in Molecules. It analyzes the topology of the electron density and is often used to discuss bonding, bond paths, and critical points. Wiki: [Atoms in molecules](https://en.wikipedia.org/wiki/Atoms_in_molecules). FACCTs: [Utility programs](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/index_utilitiesvisualization.html).

**Critical point**  
A point in the electron density where the gradient is zero. Different kinds of critical points correspond to nuclei, bonds, rings, or cages. Wiki: [Atoms in molecules](https://en.wikipedia.org/wiki/Atoms_in_molecules).

**BCP**  
Bond critical point. In QTAIM, a BCP is often discussed in connection with a bond path between atoms. Its presence should be interpreted chemically, not treated as automatic proof of a conventional bond. Wiki: [Atoms in molecules](https://en.wikipedia.org/wiki/Atoms_in_molecules).

**Strong and weak interaction CPs**  
In the QTAIM viewer, BCPs can be filtered as strong or weak interactions using local CP properties such as H(r), |V|/G, the Laplacian, and rho when available.

**CP energy labels**  
The `CP energy` checkbox shows an energy label for selected CPs, using 0.5V(r) when Multiwfn exports V(r), with units chosen as kJ/mol or kcal/mol.

**RCP and CCP**  
Ring critical point and cage critical point. These appear in ring-like or cage-like topological features of the electron density. Wiki: [Atoms in molecules](https://en.wikipedia.org/wiki/Atoms_in_molecules).

**Bond path**  
A path through the electron density connecting atoms through a bond critical point. Bond paths are useful for visual discussion of QTAIM results. Wiki: [Atoms in molecules](https://en.wikipedia.org/wiki/Atoms_in_molecules).

### Dimer and Interaction-Energy Terms

**Dimer**  
A pair of molecules or molecular fragments treated together in one calculation. In crystal-engineering work, this is often used to study a contact or molecular pair from a crystal structure. Wiki: [Dimer](https://en.wikipedia.org/wiki/Dimer_(chemistry)). FACCTs: [Counterpoise corrections](https://www.faccts.de/docs/orca/6.1/manual/contents/essentialelements/counterpoise.html).

**Fragment A / Fragment B**  
The two parts of a dimer. Correct fragment assignment matters because interaction energies and counterpoise correction depend on which atoms belong to each fragment. FACCTs: [Fragment specification](https://www.faccts.de/docs/orca/6.1/manual/contents/essentialelements/fragmentation.html).

**Interaction energy**  
The energy difference between the dimer and the separated fragments, usually computed to estimate how strongly two fragments interact. Wiki: [Interaction energy](https://en.wikipedia.org/wiki/Interaction_energy). FACCTs: [Counterpoise corrections](https://www.faccts.de/docs/orca/6.1/manual/contents/essentialelements/counterpoise.html).

**Binding energy**  
Often used similarly to interaction energy, but the exact meaning depends on whether geometry relaxation, thermal terms, and basis-set corrections are included. Always check what definition is being used. Wiki: [Binding energy](https://en.wikipedia.org/wiki/Binding_energy).

**BSSE**  
Basis-set superposition error. It occurs when fragments in a dimer artificially benefit from each other's basis functions, making the interaction look too strong. Wiki: [Basis set superposition error](https://en.wikipedia.org/wiki/Basis_set_superposition_error). FACCTs: [Counterpoise corrections](https://www.faccts.de/docs/orca/6.1/manual/contents/essentialelements/counterpoise.html).

**Counterpoise correction**  
A correction used to estimate and reduce BSSE in interaction-energy calculations. Wiki: [Basis set superposition error](https://en.wikipedia.org/wiki/Basis_set_superposition_error). FACCTs: [Counterpoise corrections](https://www.faccts.de/docs/orca/6.1/manual/contents/essentialelements/counterpoise.html).

**Ghost atoms / ghost basis**  
Basis functions placed on atoms that are not actually present as nuclei/electrons in a fragment calculation. They are used in counterpoise correction. FACCTs: [Counterpoise corrections](https://www.faccts.de/docs/orca/6.1/manual/contents/essentialelements/counterpoise.html).

**Relaxation energy**  
The energy change associated with allowing a fragment or complex to relax from one geometry to another. It helps distinguish frozen-geometry interaction from geometry-relaxed binding.

**Delta H and Delta G**  
Changes in enthalpy and Gibbs free energy. These require thermochemical information from frequency calculations and are more expensive than a simple electronic interaction energy. Wiki: [Enthalpy](https://en.wikipedia.org/wiki/Enthalpy) and [Gibbs free energy](https://en.wikipedia.org/wiki/Gibbs_free_energy). FACCTs: [Vibrational frequencies](https://www.faccts.de/docs/orca/6.1/manual/contents/structurereactivity/frequencies.html).

## Examples and Benchmark Data

The `benchmark_sets/S22_NCI_benchmark_set/` folder contains the S22 benchmark structures for training, testing, and evaluation of CrystEngKit calculations. The S22 data are provided as reference examples, not as newly generated CrystEngKit results. The `examples/` folder is currently left empty and reserved for future examples.

When using S22 or other BEGDB-derived benchmark data, cite both the original paper(s) attached to the respective BEGDB record and the BEGDB database paper itself[^begdb].

## Troubleshooting

### ORCA does not start

Check:

- `Settings` -> ORCA executable path
- whether the selected executable exists and is accessible; custom ORCA executable filenames are supported

### HOMO-LUMO button does not work

Check:

- that a valid ORCA output exists
- that the HOMO-LUMO script path in `Settings` is correct

For MO surface images, also check:

- that the matching `.gbw` file is next to the ORCA `.out` file
- that `orca_plot` is available from the ORCA installation
- that `numpy`, `pyvista`, and `Pillow` are installed

### ESP map does not work

Check:

- that the ORCA run produced a usable `.wfn`, `.wfx`, or `.fchk` file
- that `orca_2aim` and Multiwfn are available
- that the ESP script path and Python command are correct

For older ORCA outputs without `.wfn` / `.wfx`, click `Generate WFN/WFX` in the Builder. The matching `.gbw` file must be in the same folder as the `.out` file.

### NCI plot does not work

Check:

- that the ORCA run produced a usable `.wfn` or `.wfx` file
- that Multiwfn is available and selected in the NCI Plotter
- that the NCI Plotter script path and Python command are correct
- that the Multiwfn command template matches your installed Multiwfn version

### QTAIM CP does not work

Check:

- that the ORCA run produced a usable `.wfn` or `.wfx` file
- that Multiwfn is available and selected in the QTAIM Critical Points Viewer
- that the QTAIM CP script path and Python 3.9+ command are correct in `Settings`
- that Multiwfn is able to complete the QTAIM critical-point search for your structure
- that the selected file is from a completed calculation, not a failed or unfinished job

### ELF generation or viewing does not work

Check:

- that the selected `.wfx` or `.wfn` belongs to the intended completed job;
- that Multiwfn is installed and selected before generating a new ELF cube;
- that the generated cube is complete and its values are finite and within the ELF range;
- that three distinct, noncollinear atom indices were selected for a 2D slice; and
- that `numpy` and `pyvista` are installed for visualization.

An existing valid ELF cube can be opened without ORCA or Multiwfn. If an ELF
window was already open while the program was updated, restart CrystEngKit so
the viewer loads the new code and controls.

### Structure preview does not open

Check:

- `numpy`
- `pyvista`
- `matplotlib`
- `periodictable`

### Interaction calculation finishes only partly

This can happen when:

- frozen interaction jobs succeed
- but a later relaxed or thermodynamic follow-up job fails

In that case, the summary should still preserve the successful interaction terms and report a crash note.

### TD-DFT spectrum or NTO analysis is unavailable

Check that the selected file is a completed ORCA TD-DFT/TDA `.out`. Spectrum plotting needs parsed excited-state energies and oscillator strengths. NTO generation additionally needs:

- the matching `.gbw`;
- a validated Multiwfn executable; and
- ORCA output produced with the module's NTO defaults.

Use `Refresh files` after copying associated files beside the output. A status marked disabled is intentional when the required files or a release-verified workflow are unavailable.

### ChatGPT sidebar sign-in, output, or input edits

- **Sign-in times out.** Select **Continue with ChatGPT** again and complete authorization within 45 seconds. Closing the sidebar ends a pending sign-in. If a source checkout reports a missing sign-in dependency, install `PyJWT[crypto]` in the Python environment that runs the Builder.
- **A progress reply lacks context.** The sidebar receives the latest output tail. If the relevant warning or stage is earlier in the file, open the full `.out` and include the relevant lines in your question.
- **Apply is unavailable.** Share the current input preview and ask for a specific edit. The proposal must match the preview unambiguously. If the preview changed since the proposal was made, ask for a fresh edit before applying.

## How to cite CrystEngKit

If CrystEngKit is useful for preparing calculations, analyzing ORCA/Multiwfn results, or making figures for a manuscript or supporting information, please cite the GitHub software repository:

Torubaev, Y. *CrystEngKit-ORCA: practical GUI tools for ORCA and Multiwfn calculations in supramolecular chemistry and crystal engineering*, version 1.0; GitHub, 2026. <https://github.com/torubaev/crystengkit-orca>

For EndNote, Zotero, Mendeley, or other bibliography managers, import the RIS file: [docs/crystengkit-orca.ris](docs/crystengkit-orca.ris).

## Repository contents

Typical root structure:

```text
README.md
LICENSE
docs/
  build_gpt_knowledge.py         # rebuilds the custom-GPT knowledge bundle
  gpt_knowledge/                 # upload-ready user-assistant reference files
images/                         # README/wiki screenshots and figures
install/
examples/                       # reserved for future examples
benchmark_sets/
  S22_NCI_benchmark_set/
tools/
  images/                       # shared tool icons
  Orca_input/
  TD_DFT/
  HOMO_LUMO/
  VisMap_5.0/
  NCI_plot/
  NCI_QTAIM_overlay/
  qtaim-cp/
  crystal_habit/
  uspex/
  shared/
```

## References

[^csd]: C. R. Groom, I. J. Bruno, M. P. Lightfoot and S. C. Ward, *The Cambridge Structural Database*, Acta Cryst. B, 2016, 72, 171–179. DOI: [10.1107/S2052520616003954](https://doi.org/10.1107/S2052520616003954)

[^orca]: Neese, F.; Wennmohs, F.; Becker, U.; Riplinger, C. The ORCA quantum chemistry program package. *J. Chem. Phys.* **2020**, *152*, 224108. https://doi.org/10.1063/5.0004608; Neese, F. Software Update: The ORCA Program System—Version 6.0. *WIREs Comput. Mol. Sci.* **2025**, *15*, e70019. https://doi.org/10.1002/wcms.70019

[^orca-site]: Official ORCA downloads: https://orcaforum.kofo.mpg.de/filebase/

[^gaussian]: Frisch, M. J.; Trucks, G. W.; Schlegel, H. B.; Scuseria, G. E.; Robb, M. A.; Cheeseman, J. R.; Scalmani, G.; Barone, V.; Petersson, G. A.; Nakatsuji, H.; et al. *Gaussian 16*, Revision C.01; Gaussian, Inc.: Wallingford, CT, 2016. https://gaussian.com/citation/

[^multiwfn]: Lu, T.; Chen, F. Multiwfn: A multifunctional wavefunction analyzer. *J. Comput. Chem.* **2012**, *33*, 580–592. https://doi.org/10.1002/jcc.22885

[^multiwfn-site]: Official Multiwfn site: http://sobereva.com/multiwfn

[^esp]: Politzer, P.; Murray, J. S. The fundamental nature and role of the electrostatic potential in atoms and molecules. *Theor. Chem. Acc.* **2002**, *108*, 134–142. https://doi.org/10.1007/s00214-002-0363-9; Murray, J. S.; Politzer, P. The electrostatic potential: an overview. *WIREs Comput. Mol. Sci.* **2011**, *1*, 153–163. https://doi.org/10.1002/wcms.19

[^frontier-orbitals]: Fukui, K. Role of frontier orbitals in chemical reactions. *Science* **1982**, *218*, 747–754. https://doi.org/10.1126/science.218.4574.747

[^nci]: Johnson, E. R.; Keinan, S.; Mori-Sánchez, P.; Contreras-García, J.; Cohen, A. J.; Yang, W. Revealing noncovalent interactions. *J. Am. Chem. Soc.* **2010**, *132*, 6498–6506. https://doi.org/10.1021/ja100936w; Contreras-García, J.; Johnson, E. R.; Keinan, S.; Chaudret, R.; Piquemal, J.-P.; Beratan, D. N.; Yang, W. NCIPLOT: A program for plotting noncovalent interaction regions. *J. Chem. Theory Comput.* **2011**, *7*, 625–632. https://doi.org/10.1021/ct100641a

[^qtaim]: Bader, R. F. W. A quantum theory of molecular structure and its applications. *Chem. Rev.* **1991**, *91*, 893–928. https://doi.org/10.1021/cr00005a013; Bader, R. F. W. *Atoms in Molecules: A Quantum Theory*; Oxford University Press: Oxford, 1990.

[^pcm]: Cossi, M.; Rega, N.; Scalmani, G.; Barone, V. Energies, structures, and electronic properties of molecules in solution with the C-PCM solvation model. *J. Comput. Chem.* **2003**, *24*, 669–681. https://doi.org/10.1002/jcc.10189; Tomasi, J.; Mennucci, B.; Cammi, R. Quantum mechanical continuum solvation models. *Chem. Rev.* **2005**, *105*, 2999–3093. https://doi.org/10.1021/cr9904009

[^smd]: Marenich, A. V.; Cramer, C. J.; Truhlar, D. G. Universal solvation model based on solute electron density and on a continuum model of the solvent defined by the bulk dielectric constant and atomic surface tensions. *J. Phys. Chem. B* **2009**, *113*, 6378–6396. https://doi.org/10.1021/jp810292n

[^dft]: Hohenberg, P.; Kohn, W. Inhomogeneous electron gas. *Phys. Rev.* **1964**, *136*, B864–B871. https://doi.org/10.1103/PhysRev.136.B864; Kohn, W.; Sham, L. J. Self-consistent equations including exchange and correlation effects. *Phys. Rev.* **1965**, *140*, A1133–A1138. https://doi.org/10.1103/PhysRev.140.A1133

[^basis-sets]: Weigend, F.; Ahlrichs, R. Balanced basis sets of split valence, triple zeta valence and quadruple zeta valence quality for H to Rn: Design and assessment of accuracy. *Phys. Chem. Chem. Phys.* **2005**, *7*, 3297–3305. https://doi.org/10.1039/B508541A

[^dispersion]: Grimme, S.; Antony, J.; Ehrlich, S.; Krieg, H. A consistent and accurate ab initio parametrization of density functional dispersion correction (DFT-D) for the 94 elements H–Pu. *J. Chem. Phys.* **2010**, *132*, 154104. https://doi.org/10.1063/1.3382344; Grimme, S.; Ehrlich, S.; Goerigk, L. Effect of the damping function in dispersion corrected density functional theory. *J. Comput. Chem.* **2011**, *32*, 1456–1465. https://doi.org/10.1002/jcc.21759; Caldeweyher, E.; Ehlert, S.; Hansen, A.; Neugebauer, H.; Spicher, S.; Bannwarth, C.; Grimme, S. A generally applicable atomic-charge dependent London dispersion correction. *J. Chem. Phys.* **2019**, *150*, 154122. https://doi.org/10.1063/1.5090222

[^orca-runtypes]: Neese, F. *ORCA Manual*, Release 6.1; FACCTs GmbH, 2026. https://www.faccts.de/docs/orca/6.1/manual/

[^tddft]: Runge, E.; Gross, E. K. U. Density-functional theory for time-dependent systems. *Phys. Rev. Lett.* **1984**, *52*, 997–1000. https://doi.org/10.1103/PhysRevLett.52.997

[^scf]: Roothaan, C. C. J. New developments in molecular orbital theory. *Rev. Mod. Phys.* **1951**, *23*, 69–89. https://doi.org/10.1103/RevModPhys.23.69; Roothaan, C. C. J. Self-consistent field theory for open shells of electronic systems. *Rev. Mod. Phys.* **1960**, *32*, 179–185. https://doi.org/10.1103/RevModPhys.32.179

[^rijcosx]: Izsák, R.; Neese, F. An overlap fitted chain of spheres exchange method. *J. Chem. Phys.* **2011**, *135*, 144105. https://doi.org/10.1063/1.3646921; Helmich-Paris, B.; de Souza, B.; Neese, F.; Izsák, R. An improved chain of spheres for exchange algorithm. *J. Chem. Phys.* **2021**, *155*, 104109. https://doi.org/10.1063/5.0058766

[^counterpoise]: Boys, S. F.; Bernardi, F. The calculation of small molecular interactions by the differences of separate total energies. Some procedures with reduced errors. *Mol. Phys.* **1970**, *19*, 553–566. https://doi.org/10.1080/00268977000101561

[^begdb]: Řezáč, J.; Jurečka, P.; Riley, K. E.; Černý, J.; Valdes, H.; Pluháčková, K.; Berka, K.; Řezáč, T.; Pitoňák, M.; Vondrášek, J.; Hobza, P. *Collect. Czech. Chem. Commun.* **2008**, *73*, 1261-1270. http://dx.doi.org/10.1135/cccc20081261 ; http://cccc.uochb.cas.cz/73/10/1261/
