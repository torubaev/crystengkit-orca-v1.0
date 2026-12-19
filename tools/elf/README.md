# Electron Localization Function tool

CrystEngKit's ELF tool generates and visualizes Electron Localization Function
data from an existing wavefunction. It is available as an Advanced Builder page
and as a standalone tool.

## Inputs and generation

- Open a `.wfx` or `.wfn` wavefunction, then choose **Generate ELF** to run the
  configured Multiwfn executable.
- Open an existing `.cub` or `.cube` ELF file to visualize it without ORCA or
  Multiwfn.
- Builder-launched sessions prefer the wavefunction belonging to the selected
  completed ORCA job. A manual file selection is preserved when Builder context
  changes.
- The editable wavefunction dropdown retains the seven most recently used
  existing `.wfx`/`.wfn` files and removes duplicate paths.
- Each Multiwfn calculation uses a separate run directory and retains stdout and
  stderr logs. The result is accepted only when the scalar grid is complete,
  finite, and consistent with the ELF range, then saved as `<job>_elf.cub`.

## Visualization

The graphics open in a dedicated native PyVista window with a separate controls
panel.

### 3D isosurface

- The initial isovalue is 0.85.
- Isovalue and opacity can be changed without regenerating the cube.
- The molecular model and optional 1-based atom-number labels are drawn from the
  coordinates stored in the cube.

### 2D plane slice

- Enter or pick three distinct, noncollinear atoms using 1-based cube-file
  indices.
- The slice uses a fixed 0–1 ELF color range.
- **Show slice axis box** is off by default.
- **Show atom labels** is on by default; clearing it removes all atom labels in
  both visualization modes.
- **Show molecule on 2D slice** is on by default and can be cleared to display
  only the scalar slice. It does not affect the 3D molecular overlay.
- **Scale text color** selects white or black scalar-bar title and numbers.
- Duplicate or nearly collinear atom selections are rejected. For a nearly
  linear contact, select the two contact atoms and a nearby off-axis atom.

The active view can be saved as PNG or copied to the Windows image clipboard.
The validated ELF cube can also be copied
to another location. Display-only changes never rerun Multiwfn.

## Interpretation note

ELF is a dimensionless localization descriptor, normally between 0 and 1. Its
appearance depends on the wavefunction, method, basis, grid, isovalue, and slice
definition. An ELF maximum or basin is not, by itself, a bond order, interaction
energy, or proof of a conventional chemical bond.
