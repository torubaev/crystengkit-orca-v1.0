"""Embedded launcher for local USPEX 26.5 molecular crystal searches."""

import math
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from shared.tk_helpers import keep_entry_end_visible, load_header_icon


TOOLS_ROOT = Path(__file__).resolve().parents[1]
USPEX_ICON_PATH = TOOLS_ROOT / "images" / "uspex_icon.png"
ABOUT_PURPOSE = (
    "Prepare and run local USPEX evolutionary crystal-structure searches from "
    "CrystEngKit. The launcher builds fixed-composition molecular-crystal inputs, "
    "supports MatterSim with optional D3 dispersion, and monitors the external run."
)


def locate_uspex(configured=""):
    name = "uspex.exe" if os.name == "nt" else "uspex"
    found = shutil.which(name)
    candidates = [Path(configured.strip().strip('"')).expanduser()] if configured.strip() else []
    if found:
        candidates.append(Path(found))
    local = os.environ.get("LOCALAPPDATA")
    if local:
        root = Path(local)
        candidates.extend(sorted(root.glob(f"uspex_sfx/*/uspex_core/{name}"), reverse=True))
        candidates.extend((root / "Programs" / "USPEX" / name, root / "USPEX" / name))
    for key in ("ProgramFiles", "ProgramFiles(x86)"):
        if os.environ.get(key):
            root = Path(os.environ[key])
            candidates.extend(sorted(root.glob(f"USPEX*/{name}"), reverse=True))
    return next((str(p.resolve()) for p in candidates if p.is_file()), "")


def validate_xyz(text):
    lines = text.splitlines()
    atoms = [line.split() for line in lines[2:] if line.strip()]
    try:
        if int(lines[0]) != len(atoms) or not atoms:
            raise ValueError
        for symbol, x, y, z in atoms:
            if not re.fullmatch(r"[A-Z][a-z]?", symbol) or not all(
                math.isfinite(float(value)) for value in (x, y, z)
            ):
                raise ValueError
    except (ValueError, IndexError) as exc:
        raise ValueError("Each molecular input must be one complete XYZ frame.") from exc


def make_input(counts, groups, *, initial, population, generations, parallel, cores, pressure, stages, d3, objective):
    """Serialize the documented local fixed-composition MatterSim workflow."""
    counts = tuple(map(int, counts))
    initial, population, generations, parallel, cores = map(int, (initial, population, generations, parallel, cores))
    if not counts or min(*counts, initial, population, generations, parallel, cores) < 1:
        raise ValueError("Molecule counts, population, generations, jobs and cores must be positive.")
    stages = int(stages)
    if not 1 <= stages <= 4:
        raise ValueError("Choose one to four MatterSim relaxation stages.")
    pressure = float(pressure)
    if not math.isfinite(pressure):
        raise ValueError("Pressure must be a finite number in GPa.")
    symmetry = tuple(dict.fromkeys(map(int, groups.replace(",", " ").split())))
    if any(not 1 <= group <= 230 for group in symmetry):
        raise ValueError("Space groups must be numbers from 1 to 230.")
    objectives = {"Enthalpy": "enthalpy", "Density": "-density"}
    lines = ["USPEX : calculationMethod", "310 : calculationType",
             "% species", " ".join(f"mol_{i}" for i in range(1, len(counts) + 1)), "% EndSpecies",
             "% numSpecies", " ".join(map(str, counts)), "% EndNumSpecies"]
    if symmetry:
        lines += ["% symmetries", " ".join(map(str, symmetry)), "% EndSymmetries"]
    lines += ["% optType", objectives[objective], "% EndOptType",
              f"{initial} : initialPopSize", f"{population} : populationSize",
              f"{generations} : numGenerations", f"{parallel} : numParallelCalcs",
              f"{cores} : coresPerJob", f"{pressure:g} : ExternalPressure",
              "0 : whichCluster", "% abinitioCode", " ".join(["0"] * stages), "% ENDabinit",
              "mattersim : potential", f"{int(d3)} : d3"]
    return "\n".join(lines) + "\n"


class UspexPanel(ttk.Frame):
    def __init__(self, parent, executable_var, current_geometry):
        super().__init__(parent, padding=12, style="Panel.TFrame")
        self.executable_var = executable_var
        self.current_geometry = current_geometry
        self.process = None
        self.job_dir = None
        self.log_offset = 0
        self.stopping = False
        if os.name == "nt":
            local = Path("C:/UT/ORCA/uspex")
            default = local if local.is_dir() else Path(os.environ.get("LOCALAPPDATA", Path.home())) / "CrystEngKit" / "USPEX"
        else:
            default = Path.home() / "CrystEngKit" / "USPEX"
        self.folder = tk.StringVar(value=str(default / "new_search"))
        self.backend = tk.StringVar(value="MatterSim + D3")
        self.objective = tk.StringVar(value="Enthalpy")
        self.status = tk.StringVar(value="Ready")
        self.parameters = {}
        self.sources = []
        self.builder_source = ""
        self.columnconfigure(0, weight=1)
        self.rowconfigure(4, weight=1)

        ttk.Label(self, text="USPEX Crystal Structure Prediction", style="Title.TLabel").grid(sticky="w")
        setup = ttk.LabelFrame(self, text="Calculation", padding=8)
        setup.grid(row=1, column=0, sticky="ew", pady=(8, 4))
        setup.columnconfigure(1, weight=1)
        ttk.Label(setup, text="Run folder").grid(row=0, column=0, sticky="w")
        folder_entry = ttk.Entry(setup, textvariable=self.folder)
        keep_entry_end_visible(folder_entry, self.folder)
        folder_entry.grid(row=0, column=1, sticky="ew", padx=6)
        ttk.Button(setup, text="Browse…", command=self._browse_folder).grid(row=0, column=2)
        ttk.Label(setup, text="Energy backend").grid(row=1, column=0, sticky="w", pady=(6, 0))
        selector = ttk.Combobox(setup, textvariable=self.backend, state="readonly", values=(
            "MatterSim + D3", "MatterSim", "Existing INPUT.txt",
        ))
        selector.grid(row=1, column=1, sticky="w", padx=6, pady=(6, 0))
        selector.bind("<<ComboboxSelected>>", self._update_backend)

        self.molecular = ttk.LabelFrame(self, text="Fixed composition · molecular crystal (310)", padding=8)
        self.molecular.grid(row=2, column=0, sticky="ew", pady=4)
        self.molecular.columnconfigure(1, weight=1)
        self.species_frame = ttk.Frame(self.molecular)
        self.species_frame.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.species_frame.columnconfigure(1, weight=1)
        ttk.Label(self.species_frame, text="Isolated molecule (XYZ)").grid(row=0, column=1, sticky="w")
        ttk.Label(self.species_frame, text="Copies/cell").grid(row=0, column=2)
        self._add_species()
        species_actions = ttk.Frame(self.molecular)
        species_actions.grid(row=1, column=0, columnspan=2, sticky="w", pady=4)
        ttk.Button(species_actions, text="Add species", command=self._add_species).pack(side="left")
        ttk.Button(species_actions, text="Use Builder geometry", command=self.use_builder_source).pack(side="left", padx=6)
        parameters = ttk.Frame(self.molecular)
        parameters.grid(row=2, column=0, columnspan=2, sticky="ew")
        for i, (key, label, default_value) in enumerate((
            ("groups", "Space groups (numbers)", "1 2 4 7 14 19"),
            ("initial", "Initial population", "6"), ("population", "Population", "6"),
            ("generations", "Generations", "3"), ("parallel", "Parallel jobs", "2"),
            ("cores", "Cores per job", "1"), ("pressure", "Pressure (GPa)", "0"),
            ("stages", "Relaxation stages (1–4)", "4"),
        )):
            row, col = divmod(i, 4)
            var = self.parameters[key] = tk.StringVar(value=default_value)
            field = ttk.Frame(parameters)
            field.grid(row=row, column=col, sticky="w", padx=(0, 12), pady=3)
            ttk.Label(field, text=label).pack(anchor="w")
            ttk.Entry(field, textvariable=var, width=20 if key == "groups" else 10).pack(anchor="w")
        objective = ttk.Frame(parameters)
        objective.grid(row=2, column=0, sticky="w")
        ttk.Label(objective, text="Optimize").pack(anchor="w")
        ttk.Combobox(objective, textvariable=self.objective, values=("Enthalpy", "Density"),
                     state="readonly", width=12).pack(anchor="w")
        ttk.Label(self.molecular, text="MatterSim relaxes atomic coordinates. Supply each species as an isolated molecule.").grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(5, 0))

        actions = ttk.Frame(self)
        actions.grid(row=3, column=0, sticky="ew", pady=4)
        self.run_button = tk.Button(actions, text="Run calculation", command=self.start, bg="#1e3a5f",
                                    fg="#f8fafc", activebackground="#2a4b75", activeforeground="#f8fafc",
                                    disabledforeground="#d7e1ee", relief="flat", padx=10, pady=4,
                                    font=("Segoe UI", 9, "bold"))
        self.run_button.pack(side="left")
        self.stop_button = ttk.Button(actions, text="Stop", command=self.stop, state="disabled")
        self.stop_button.pack(side="left", padx=6)
        ttk.Button(actions, text="Open run folder", command=self._open_folder).pack(side="left")
        ttk.Label(actions, textvariable=self.status).pack(side="left", padx=10)
        self.output = tk.Text(self, height=9, wrap="word", state="disabled", font=("Consolas", 9))
        self.output.grid(row=4, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.output.yview)
        scrollbar.grid(row=4, column=1, sticky="ns")
        self.output.configure(yscrollcommand=scrollbar.set)

    def _add_species(self):
        row = ttk.Frame(self.species_frame)
        row.grid(column=1, columnspan=3, sticky="ew", pady=2)
        row.columnconfigure(0, weight=1)
        path, count = tk.StringVar(), tk.StringVar(value="1")
        entry = ttk.Entry(row, textvariable=path)
        keep_entry_end_visible(entry, path)
        entry.grid(row=0, column=0, sticky="ew")
        ttk.Entry(row, textvariable=count, width=8).grid(row=0, column=1, padx=6)
        ttk.Button(row, text="Browse…", command=lambda: self._browse_species(path)).grid(row=0, column=2)
        if self.sources:
            ttk.Button(row, text="Remove", command=lambda: self._remove_species(row, path, count)).grid(row=0, column=3)
        self.sources.append((path, count))

    def _remove_species(self, row, path, count):
        self.sources.remove((path, count))
        row.destroy()

    def _browse_species(self, var):
        filename = filedialog.askopenfilename(parent=self, filetypes=[("Molecular XYZ", "*.xyz"), ("All files", "*")])
        if filename:
            var.set(filename)

    def use_builder_source(self, quiet=False):
        try:
            source, _ = self.current_geometry()
            if not source:
                raise ValueError("Open an isolated molecular geometry in the Input Builder first.")
            path = self.sources[0][0]
            if not quiet or not path.get() or path.get() == self.builder_source:
                path.set(source)
                self.builder_source = source
        except (OSError, ValueError) as exc:
            if not quiet:
                messagebox.showerror("Builder geometry", str(exc), parent=self)

    def _browse_folder(self):
        folder = filedialog.askdirectory(parent=self, initialdir=str(Path(self.folder.get()).parent))
        if folder:
            self.folder.set(folder)

    def _update_backend(self, _event=None):
        if self.backend.get() == "Existing INPUT.txt":
            self.molecular.grid_remove()
        else:
            self.molecular.grid()

    def _prepare(self, folder):
        for name in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
            root = os.environ.get(name)
            if root and folder.is_relative_to(Path(root).resolve()):
                raise ValueError("Choose a local run folder outside OneDrive.")
        if self.backend.get() == "Existing INPUT.txt":
            if not (folder / "INPUT.txt").is_file():
                raise ValueError("Choose a prepared USPEX folder containing INPUT.txt.")
            return
        xyz_inputs, counts = [], []
        for index, (path, count) in enumerate(self.sources):
            filename = path.get().strip()
            if not filename:
                raise ValueError("Select an isolated molecular geometry for each species.")
            if Path(filename).suffix.lower() == ".xyz":
                text = Path(filename).read_text(encoding="utf-8-sig")
            elif index == 0:
                source, text = self.current_geometry()
                if source != filename or Path(source).suffix.lower() == ".cif":
                    raise ValueError("For a crystal CIF, first supply an isolated molecule as XYZ.")
            else:
                raise ValueError("Additional species must be XYZ files.")
            validate_xyz(text)
            xyz_inputs.append(text)
            counts.append(count.get())
        parameters = {name: var.get() for name, var in self.parameters.items()}
        data = make_input(counts, **parameters, d3=self.backend.get().endswith("+ D3"), objective=self.objective.get())
        if folder.exists() and any(folder.iterdir()):
            raise ValueError("Choose an empty folder for a generated run, or select Existing INPUT.txt.")
        folder.mkdir(parents=True, exist_ok=True)
        for i, text in enumerate(xyz_inputs, 1):
            (folder / f"mol_{i}.xyz").write_text(text, encoding="utf-8")
        (folder / "INPUT.txt").write_text(data, encoding="ascii")

    def start(self):
        if self.process is not None and self.process.poll() is None:
            return
        try:
            program = locate_uspex(self.executable_var.get())
            if not program:
                raise ValueError("Set the USPEX executable in Launcher settings.")
            if not self.folder.get().strip():
                raise ValueError("Choose a run folder.")
            folder = Path(self.folder.get()).expanduser().resolve()
            self._prepare(folder)
            self.executable_var.set(program)
            self.job_dir = folder
            self.log_offset = 0
            self.stopping = False
            with (folder / "crystengkit_uspex.log").open("ab") as log:
                self.log_offset = log.tell()
                self.process = subprocess.Popen(
                    [program, "--new"], cwd=folder, stdout=log, stderr=subprocess.STDOUT,
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
                    start_new_session=os.name != "nt",
                )
            self._append(f"Running USPEX in {folder}\n")
            self.status.set("Running")
            self.run_button.configure(state="disabled")
            self.stop_button.configure(state="normal")
            self.after(400, self._poll)
        except (OSError, ValueError) as exc:
            messagebox.showerror("USPEX", str(exc), parent=self)

    def _append(self, text):
        self.output.configure(state="normal")
        self.output.insert("end", text)
        self.output.see("end")
        self.output.configure(state="disabled")

    def _poll(self):
        code = self.process.poll()
        with (self.job_dir / "crystengkit_uspex.log").open("rb") as log:
            log.seek(self.log_offset)
            data = log.read()
            self.log_offset = log.tell()
        if data:
            self._append(data.decode("utf-8", errors="replace"))
        if code is None:
            self.after(400, self._poll)
            return
        self.status.set("Stopped" if self.stopping else "Finished" if code == 0 else f"Failed ({code})")
        self.run_button.configure(state="normal")
        self.stop_button.configure(state="disabled")

    def stop(self):
        if self.process is None or self.process.poll() is not None:
            return
        self.stopping = True
        try:
            if os.name == "nt":
                subprocess.Popen(["taskkill", "/PID", str(self.process.pid), "/T", "/F"],
                                 creationflags=subprocess.CREATE_NO_WINDOW)
            else:
                os.killpg(self.process.pid, signal.SIGTERM)
        except OSError as exc:
            self.stopping = False
            messagebox.showerror("USPEX stop", str(exc), parent=self)

    def prepare_for_parent_close(self):
        return self.process is None or self.process.poll() is not None or messagebox.askyesno(
            "USPEX job running", "Close the Builder and leave USPEX running?", parent=self,
        )

    def open_about_window(self):
        win = tk.Toplevel(self)
        win.title("About USPEX")
        win.transient(self.winfo_toplevel())
        box = ttk.Frame(win, padding=16)
        box.pack(fill="both", expand=True)
        box.columnconfigure(1, weight=1)

        icon = load_header_icon(USPEX_ICON_PATH, max_size=144)
        if icon is not None:
            win.about_icon = icon
            ttk.Label(box, image=icon).grid(row=0, column=0, rowspan=6, sticky="n", padx=(0, 16))

        ttk.Label(box, text="USPEX Crystal Structure Prediction", font=("Segoe UI", 13, "bold")).grid(
            row=0, column=1, sticky="w"
        )
        ttk.Label(box, text=ABOUT_PURPOSE, justify="left", wraplength=440).grid(
            row=1, column=1, sticky="w", pady=(8, 0)
        )
        ttk.Separator(box, orient="horizontal").grid(row=2, column=1, sticky="ew", pady=(12, 8))
        ttk.Label(box, text="External software", font=("Segoe UI", 9, "bold")).grid(
            row=3, column=1, sticky="w"
        )
        ttk.Label(
            box,
            text="A separately installed and licensed USPEX executable is required.",
            justify="left",
            wraplength=440,
        ).grid(row=4, column=1, sticky="w", pady=(3, 0))
        ttk.Button(box, text="Close", command=win.destroy).grid(row=5, column=1, sticky="e", pady=(14, 0))

    def _open_folder(self):
        folder = self.job_dir or Path(self.folder.get()).expanduser()
        if not folder.is_dir():
            messagebox.showinfo("USPEX", "The run folder does not exist yet.", parent=self)
        elif os.name == "nt":
            os.startfile(folder)
        else:
            subprocess.Popen(["open" if os.sys.platform == "darwin" else "xdg-open", str(folder)])
