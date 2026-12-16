# Builder workspace architecture

The Builder is the application shell. Its top navigation remains visible while
the central workspace changes between Input, HOMO-LUMO, ESP / VisMap, NCI,
ELF, QTAIM, TD-DFT, Torsion Scan, and Crystal Habit pages. Crystal Habit is shown in
the Advanced interface.

Basic mode presents Input, HOMO-LUMO, ESP / VisMap, NCI, and QTAIM. Advanced
mode retains those pages and adds the specialist ELF, TD-DFT, Torsion Scan, and
Crystal Habit controls. Switching mode changes visibility only; mounted pages
and their current state are preserved.

- The active tool name is shown at the left and its navigation button is
  highlighted.
- Each page is mounted once in the shared content area. Navigation raises the
  selected page instead of destroying and rebuilding it, preserving current
  entries, selections, results, and scroll positions.
- The Input button returns to the Builder page.
- A `.crystengkit-workspace.json` file beside the loaded geometry stores the
  explicit state dictionary published by each tool. Calculation data is not
  copied between projects.
- Confirmations, file choosers, and errors remain ordinary modal dialogs.

PyVista remains a native graphics window. ESP, NCI, ELF, and QTAIM open a narrow
always-on-top visualization-control panel beside the viewer. Controls update the
existing scene in real time. Closing that panel leaves the viewer open, and the
Viewer controls button on the corresponding page restores it. Native window
reparenting is not used.

ELF keeps calculation/source controls on its Builder page and opens 3D
isosurfaces and three-atom 2D slices in the native viewer. Its persistent state
includes the isovalue, opacity, plane indices, slice-axis visibility, atom-label
visibility, and scalar-bar text color. Atom numbering is always 1-based in
wavefunction/cube file order.

Class-based tools expose reusable page components. Compatibility wrappers may
still be used by development or direct-launch entry points, but normal user
navigation is provided by the persistent Builder workspace and one Tk event
loop.

For a starter panel and integration checklist, see the [new-tool template](../tools/NEW_TOOL_TEMPLATE.md).
