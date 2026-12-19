# USPEX Crystal Structure Prediction

CrystEngKit provides an embedded launcher for local USPEX 26.5 evolutionary
crystal-structure searches. The page is available from the Builder's
**Advanced** interface and can reuse an isolated molecular geometry currently
loaded in the Input Builder.

<img src="../../images/wiki/uspex_icon.png" alt="USPEX evolutionary crystal structure prediction icon" width="240">

USPEX is external software and is not distributed by CrystEngKit. A separately
installed and licensed USPEX executable is required.

## Scope

The current integration prepares fixed-composition molecular-crystal searches
using USPEX calculation type `310`. It supports:

- one or more isolated molecular species supplied as complete XYZ frames;
- the number of copies of each molecule per cell;
- selected space groups from 1 through 230;
- enthalpy or density optimization;
- configurable initial and subsequent population sizes;
- generation count, parallel jobs, and cores per job;
- external pressure in GPa;
- one to four MatterSim relaxation stages; and
- MatterSim with optional D3 dispersion.

The launcher can also run an already prepared folder containing `INPUT.txt`
without regenerating its input.

## Configure USPEX

1. Open CrystEngKit **Settings**.
2. Set **USPEX executable** to the local `uspex.exe` or `uspex` program.
3. Save the settings.
4. Switch to **Advanced**, then select **USPEX** on the top toolbar.

CrystEngKit also searches the system `PATH` and common per-user or Program Files
locations. The configured path takes precedence when it points to an existing
file.

## Prepare and run a search

1. Choose a local **Run folder** outside OneDrive.
2. Keep **MatterSim + D3**, choose **MatterSim**, or select
   **Existing INPUT.txt**.
3. For a generated job, select an isolated-molecule `.xyz` file for each
   species and set its copies per cell. **Use Builder geometry** can reuse a
   compatible isolated molecule already open in the Builder.
4. Review the space groups, population, generations, parallelism, pressure,
   relaxation stages, and optimization objective.
5. Select **Run calculation**.

A crystal CIF is not accepted as an isolated molecular input. Extract or supply
one complete molecule as XYZ first. Every XYZ frame is validated for atom count,
element symbols, finite coordinates, and completeness.

## Files and folders

For a generated calculation, the selected empty run folder receives:

- `INPUT.txt` — the generated USPEX input;
- `mol_1.xyz`, `mol_2.xyz`, and so on — one validated file per molecular
  species; and
- `crystengkit_uspex.log` — combined standard output and error output from the
  external USPEX process.

USPEX creates its normal result files in the same run folder. CrystEngKit does
not rename or relocate those files. **Open run folder** opens the active or
configured calculation directory.

Generated jobs require an empty destination so existing results cannot be
silently overwritten. The launcher rejects run folders inside personal or work
OneDrive locations because USPEX calculations should use a local computational
directory. Copy finished results to synchronized storage only after the run has
stopped.

## Monitoring and stopping

The output panel follows `crystengkit_uspex.log` while USPEX is running. Status
changes to **Finished**, **Failed (code)**, or **Stopped** when the process exits.
On Windows, **Stop** terminates the USPEX process tree; on Unix-like systems it
terminates the process group.

Closing CrystEngKit while a calculation is active asks whether USPEX should be
left running. Leaving it running preserves the external process and its log,
but the live CrystEngKit monitor is no longer available.

## Troubleshooting

### USPEX executable is not found

Open **Settings**, select the correct executable, and save. Confirm that the
file exists and that your USPEX installation and license work outside
CrystEngKit.

### The run folder is rejected

Choose a new empty local folder outside OneDrive. For a folder that already
contains a hand-prepared USPEX job, select **Existing INPUT.txt** and confirm
that `INPUT.txt` is present.

### The molecular input is rejected

Use a complete single-frame XYZ file whose first line equals the number of atom
records. Coordinates must be finite numeric values and element symbols must use
normal capitalization such as `C`, `Cl`, or `Fe`.

### The calculation fails after launch

Read `crystengkit_uspex.log` and the USPEX-generated output in the run folder.
Check the external installation, license, MatterSim environment, requested
resources, and the generated `INPUT.txt`. A successful process exit does not by
itself establish that the predicted structures are chemically meaningful.

