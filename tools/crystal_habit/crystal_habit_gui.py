from __future__ import annotations

import ctypes
from ctypes import wintypes
from difflib import get_close_matches
import hashlib
import html
import json
import os
from pathlib import Path
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk


APP_TITLE = "Crystal Habit Builder"
APP_DIR = Path(__file__).resolve().parent


def crystalclear_occ_executable(script: Path) -> Path:
    return script.parent / "occ-0.9.7-windows-x86_64" / "bin" / "occ.exe"


def validate_smd_solvents(occ_exe: Path, solvents: list[str], prompt=None) -> list[str]:
    database = occ_exe.parent.parent / "share" / "occ" / "solvent" / "smd.json"
    try:
        data = json.loads(database.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not data:
            raise ValueError("Expected a nonempty solvent database.")
    except (OSError, ValueError) as exc:
        raise ValueError(f"Cannot verify SMD solvent names in {database}: {exc}") from exc
    names = {name.casefold(): name for name in data}
    if prompt is not None:
        corrected = []
        for solvent in solvents:
            while solvent.casefold() not in names:
                matches = get_close_matches(solvent.casefold(), names, n=3)
                replacement = prompt(solvent, [names[key] for key in matches])
                if replacement is None:
                    raise InterruptedError("SMD solvent correction cancelled.")
                solvent = replacement.strip()
            corrected.append(names[solvent.casefold()])
        return list(dict.fromkeys(corrected))
    invalid = []
    for solvent in solvents:
        if solvent.casefold() not in names:
            matches = get_close_matches(solvent.casefold(), names, n=3)
            hint = f" Try {', '.join(names[key] for key in matches)}." if matches else ""
            invalid.append(f"• {solvent!r}.{hint}")
    if invalid:
        raise ValueError(
            "OCC does not recognize these SMD solvent names:\n" + "\n".join(invalid)
            + "\n\nEnter the database name, such as toluene, iodobenzene, or perfluorobenzene."
        )
    return list(dict.fromkeys(names[solvent.casefold()] for solvent in solvents))
TOOLS_ROOT = APP_DIR.parent
if str(TOOLS_ROOT) not in sys.path:
    sys.path.insert(0, str(TOOLS_ROOT))
from app_identity import configure_tk_window_identity, install_dev_reload_shortcut, set_windows_app_id
from shared.multiwfn_locator import builder_settings_paths
from shared.tk_helpers import configure_builder_ui_style, load_header_icon, open_external_url

CRYSTAL_HABIT_ICON_PATH = TOOLS_ROOT / "images" / "tr_crystal_habit_icon.png"
GITHUB_URL = "https://github.com/torubaev/crystengkit-orca-v1.0"
DOCUMENTATION_URL = GITHUB_URL + "/blob/main/tools/crystal_habit/README.md"
AI_ASSISTANT_URL = "https://chatgpt.com/g/g-6a6063dcc6b88191b88ac7a6c3b9476d-crystengkit-orca-assistant"
LINKEDIN_URL = "https://www.linkedin.com/in/torubaev/"
CONTACT_EMAIL = "torubaev(at)gmail.com"
COPYRIGHT_NOTE = "(c) Yury Torubaev, 2026"
CRYSTALCLEAR_REFERENCE = (
    "CrystalClear: Spackman, Walisinghe, Anderson & Gale, Chem. Sci. 2023, 14, 7192–7207."
)
CRYSTALCLEAR_DOI_URL = "https://doi.org/10.1039/D2SC06761G"
CRYSTALGROWER_REFERENCE = "CrystalGrower/CrystoGen: Hill et al., Chem. Sci. 2021, 12, 1126–1146."
CRYSTALGROWER_DOI_URL = "https://doi.org/10.1039/D0SC05017B"
ABOUT_PURPOSE = (
    "Predicts solvent-dependent crystal habit from a CIF structure. It uses "
    "CrystalClear for interaction and facet energetics, CrystoGen/CrystalGrower for "
    "kinetic Monte Carlo growth simulations, and CGAspects for morphology inspection."
)
CITATION_REFERENCE = (
    "Torubaev, Y. CrystEngKit-ORCA: practical GUI tools for ORCA and "
    "Multiwfn calculations in supramolecular chemistry and crystal engineering, "
    "version 1.0; GitHub, 2026. https://github.com/torubaev/crystengkit-orca-v1.0"
)
CITATION_TEXT = f"Cite as: {CITATION_REFERENCE}"
DEFAULT_CRYSTALCLEAR = Path.home() / "Documents" / "OCC-CrystalClear" / "Run-CrystalClear.ps1"


def default_crystalclear_launcher() -> Path:
    managed = APP_DIR / "occ-crystalclear-package" / "Run-CrystalClear.ps1"
    for launcher in (DEFAULT_CRYSTALCLEAR, managed):
        executable = crystalclear_occ_executable(launcher)
        database = executable.parent.parent / "share" / "occ" / "solvent" / "smd.json"
        if launcher.is_file() and executable.is_file() and database.is_file():
            return launcher
    return DEFAULT_CRYSTALCLEAR
DEFAULT_CRYSTOGEN = APP_DIR / "tools" / "crystogen" / "crystogen.exe"
DEFAULT_CGASPECTS = Path(r"C:\Program Files\CrystoGen\CGAspects\CGAspects.exe")
ORCA_TOOLS = TOOLS_ROOT

SOLVENTS = (
    ("Iodobenzene (C6H5I)", "iodobenzene"),
    ("Perfluorobenzene (C6F6)", "perfluorobenzene"),
    ("Water", "water"),
    ("Methanol (MeOH)", "methanol"),
    ("Ethanol (EtOH)", "ethanol"),
    ("1-Propanol", "1-propanol"),
    ("2-Propanol (IPA)", "2-propanol"),
    ("1-Butanol", "1-butanol"),
    ("2-Butanol", "2-butanol"),
    ("Isobutanol", "2-methyl-1-propanol"),
    ("tert-Butanol", "2-methyl-2-propanol"),
    ("Ethylene glycol", "1,2-ethanediol"),
    ("2,2,2-Trifluoroethanol", "2,2,2-trifluoroethanol"),
    ("Acetonitrile (MeCN)", "acetonitrile"),
    ("Acetone", "acetone"),
    ("N,N-Dimethylformamide (DMF)", "N,N-dimethylformamide"),
    ("N,N-Dimethylacetamide (DMAc)", "N,N-dimethylacetamide"),
    ("Dimethyl sulfoxide (DMSO)", "dimethylsulfoxide"),
    ("Tetrahydrofuran (THF)", "tetrahydrofuran"),
    ("1,4-Dioxane", "1,4-dioxane"),
    ("Diethyl ether", "diethylether"),
    ("Diisopropyl ether", "diisopropyl ether"),
    ("Dichloromethane (DCM)", "dichloromethane"),
    ("Chloroform", "chloroform"),
    ("1,2-Dichloroethane", "1,2-dichloroethane"),
    ("Chlorobenzene", "chlorobenzene"),
    ("Carbon tetrachloride", "carbon tetrachloride"),
    ("Benzene", "benzene"),
    ("Toluene", "toluene"),
    ("Ethylbenzene", "ethylbenzene"),
    ("Xylene mixture", "xylene (mixture)"),
    ("o-Xylene", "o-xylene"),
    ("m-Xylene", "m-xylene"),
    ("p-Xylene", "p-xylene"),
    ("Pyridine", "pyridine"),
    ("Nitromethane", "nitromethane"),
    ("Nitrobenzene", "nitrobenzene"),
    ("Acetic acid", "acetic acid"),
    ("Formamide", "formamide"),
    ("Triethylamine", "triethylamine"),
    ("Cyclohexane", "cyclohexane"),
    ("Methylcyclohexane", "methylcyclohexane"),
    ("n-Pentane", "n-pentane"),
    ("n-Hexane", "n-hexane"),
    ("n-Heptane", "n-heptane"),
    ("n-Octane", "n-octane"),
)


class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def process_stats(pid: int) -> tuple[float | None, float | None]:
    """Return accumulated CPU seconds and working-set MB without external packages."""
    if os.name != "nt" or not pid:
        return None, None
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    PROCESS_VM_READ = 0x0010
    handle = ctypes.windll.kernel32.OpenProcess(
        PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_VM_READ, False, pid
    )
    if not handle:
        return None, None
    try:
        creation = wintypes.FILETIME()
        exit_time = wintypes.FILETIME()
        kernel = wintypes.FILETIME()
        user = wintypes.FILETIME()
        cpu = None
        if ctypes.windll.kernel32.GetProcessTimes(
            handle,
            ctypes.byref(creation),
            ctypes.byref(exit_time),
            ctypes.byref(kernel),
            ctypes.byref(user),
        ):
            def ticks(value: wintypes.FILETIME) -> int:
                return (value.dwHighDateTime << 32) | value.dwLowDateTime
            cpu = (ticks(kernel) + ticks(user)) / 10_000_000.0
        counters = PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(counters)
        ram = None
        if ctypes.windll.psapi.GetProcessMemoryInfo(
            handle, ctypes.byref(counters), counters.cb
        ):
            ram = counters.WorkingSetSize / (1024 * 1024)
        return cpu, ram
    finally:
        ctypes.windll.kernel32.CloseHandle(handle)


def safe_name(value: str) -> str:
    value = re.sub(r"[^A-Za-z0-9._-]+", "_", value.strip()).strip("_")
    return value or "solvent"


def normalize_initial_cif(value: str | os.PathLike[str] | None) -> str:
    """Return an existing CIF as an absolute path, or an empty value."""
    if not value:
        return ""
    try:
        path = Path(value).expanduser().resolve()
    except (OSError, TypeError, ValueError):
        return ""
    if path.is_file() and path.suffix.lower() == ".cif":
        return str(path)
    return ""


def default_results_folder(cif_path: str | os.PathLike[str] | None) -> Path | None:
    """Suggest a dedicated results subfolder beside an external source CIF."""
    normalized = normalize_initial_cif(cif_path)
    if not normalized:
        return None
    output = Path(normalized).parent / "CrystalHabit_results"
    try:
        output.resolve().relative_to(TOOLS_ROOT.parent.resolve())
    except ValueError:
        return output
    return None


def validate_results_folder(value: str | os.PathLike[str]) -> Path:
    """Return a results folder only when it is outside the application tree."""
    if not str(value).strip():
        raise ValueError("Select a results folder outside the CrystEngKit application directory.")
    output = Path(value).expanduser().resolve()
    try:
        output.relative_to(TOOLS_ROOT.parent.resolve())
    except ValueError:
        return output
    raise ValueError(
        "Crystal Habit calculations cannot be written inside the CrystEngKit application or "
        "development directory. Select a separate computational folder."
    )


class CrystalHabitApp(ttk.Frame):
    def __init__(
        self,
        parent: tk.Misc | None = None,
        *,
        embedded: bool = False,
        initial_cif: str | os.PathLike[str] | None = None,
        cgaspects_var: tk.StringVar | None = None,
        save_program_settings=None,
    ) -> None:
        self.embedded = bool(embedded)
        self._owns_host_window = parent is None
        if parent is None:
            set_windows_app_id("CrystalHabit")
            parent = tk.Tk()
        self.host_window = parent.winfo_toplevel()
        super().__init__(parent, style="Panel.TFrame")
        if self._owns_host_window:
            configure_tk_window_identity(self.host_window, "CrystalHabit")
            self.window_icon = load_header_icon(CRYSTAL_HABIT_ICON_PATH, max_size=256)
            if self.window_icon is not None:
                self.host_window.iconphoto(True, self.window_icon)
            self.host_window.title(APP_TITLE)
            self.host_window.geometry("1180x780")
            self.host_window.minsize(980, 680)
            self.host_window.protocol("WM_DELETE_WINDOW", self.on_close)
            self.pack(fill="both", expand=True)

        self.events: queue.Queue[tuple[str, object]] = queue.Queue()
        self.worker: threading.Thread | None = None
        self.process: subprocess.Popen[str] | None = None
        self.stop_event = threading.Event()
        self.started_at: float | None = None
        self.current_run_root: Path | None = None
        self.current_config: dict[str, object] | None = None
        self.final_xyz: Path | None = None

        initial_cif_path = normalize_initial_cif(initial_cif)
        self.cif_var = tk.StringVar(value=initial_cif_path)
        suggested_output = default_results_folder(initial_cif_path)
        self.output_var = tk.StringVar(value=str(suggested_output) if suggested_output else "")
        self.crystalclear_var = tk.StringVar(value=str(default_crystalclear_launcher()))
        self.crystogen_var = tk.StringVar(value=str(DEFAULT_CRYSTOGEN))
        self.cgaspects_var = (
            cgaspects_var if cgaspects_var is not None
            else tk.StringVar(value=self._load_cgaspects_setting())
        )
        self._save_program_settings = save_program_settings
        self.model_var = tk.StringVar(value="ce-1p")
        self.solvation_var = tk.StringVar(value="smd")
        self.radius_var = tk.StringVar(value="4.1")
        self.dmin_var = tk.StringVar(value="3.0")
        self.threads_var = tk.StringVar(value="4")
        self.temperature_var = tk.StringVar(value="25.00")
        self.iterations_var = tk.StringVar(value="1000000")
        self.memory_var = tk.StringVar(value="10000")
        self.solvent_entry_var = tk.StringVar()
        self.stage_var = tk.StringVar(value="Ready")
        self.solvent_status_var = tk.StringVar(value="—")
        self.elapsed_var = tk.StringVar(value="00:00:00")
        self.cpu_var = tk.StringVar(value="—")
        self.ram_var = tk.StringVar(value="—")
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_text_var = tk.StringVar(value="0%")

        self._configure_styles()
        self._build()
        if self._owns_host_window:
            install_dev_reload_shortcut(
                self.host_window,
                Path(__file__),
                can_restart=lambda: not (self.worker and self.worker.is_alive()),
            )
        self.after(150, self._drain_events)
        self.after(1000, self._update_metrics)

    def _configure_styles(self) -> None:
        configure_builder_ui_style(self.host_window)
        style = ttk.Style(self.host_window)
        style.map("Primary.TButton", background=[("active", "#3b94df"), ("pressed", "#1f68a8")], foreground=[("active", "#ffffff")])
        style.configure(
            "CrystalHabitRun.TButton", background="#1e3a5f", foreground="#f8fafc",
            padding=(12, 8), font=("Segoe UI", 9, "bold"),
        )
        style.map(
            "CrystalHabitRun.TButton",
            background=[("disabled", "#1e3a5f"), ("active", "#2a4b75")],
            foreground=[("disabled", "#d7e1ee"), ("active", "#f8fafc")],
        )
        style.configure("Danger.TButton", background="#b91c1c", foreground="#ffffff", padding=(12, 8), font=("Segoe UI", 9, "bold"))
        style.map(
            "Danger.TButton",
            background=[("disabled", "#d7dee8"), ("active", "#dc2626")],
            foreground=[("disabled", "#7b8798"), ("active", "#ffffff")],
        )
        style.configure("Blue.Horizontal.TProgressbar", troughcolor="#dbe6f2", background="#2f80c8")

    def _build(self) -> None:
        self.columnconfigure(0, weight=1)
        body_row = 0 if self.embedded else 1
        self.rowconfigure(body_row, weight=1)

        if not self.embedded:
            header = ttk.Frame(self, style="Header.TFrame", padding=(18, 12))
            header.grid(row=0, column=0, sticky="ew")
            self.header_icon = load_header_icon(CRYSTAL_HABIT_ICON_PATH, max_size=88)
            if self.header_icon is not None:
                tk.Label(header, image=self.header_icon, bg="#1e3a5f", bd=0, highlightthickness=0).grid(
                    row=0, column=0, rowspan=2, sticky="w", padx=(0, 10)
                )
            ttk.Label(header, text=APP_TITLE, style="HeaderTitle.TLabel").grid(row=0, column=1, sticky="w")
            ttk.Label(header, text="CrystalClear → CrystalGrower → CGAspects", style="HeaderSub.TLabel").grid(
                row=1, column=1, sticky="w", pady=(3, 0)
            )
            header.columnconfigure(2, weight=1)
            header_actions = ttk.Frame(header, style="Header.TFrame")
            header_actions.grid(row=0, column=3, rowspan=2, sticky="e")
            about_link = ttk.Label(header_actions, text="About", style="HeaderLink.TLabel", cursor="hand2")
            about_link.pack(side="right", padx=(12, 0))
            about_link.bind("<Button-1>", lambda _event: self.open_about_window())
            ttk.Label(header_actions, text="OCC / CrystoGen", style="HeaderAction.TLabel").pack(side="right")

        body = ttk.Frame(self, padding=12)
        body.grid(row=body_row, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1, uniform="cols")
        body.columnconfigure(1, weight=1, uniform="cols")
        body.rowconfigure(0, weight=1)

        left = ttk.Frame(body)
        right = ttk.Frame(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        right.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        left.columnconfigure(0, weight=1, uniform="setup")
        left.columnconfigure(1, weight=1, uniform="setup")
        left.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=1)

        setup = ttk.LabelFrame(left, text="Calculation setup")
        setup.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        setup.columnconfigure(1, weight=1)
        self._path_row(setup, 0, "CIF file", self.cif_var, self._browse_cif)
        ttk.Button(setup, text="Preview", command=self.launch_structure_viewer).grid(row=0, column=3, padx=4, pady=5)
        self._path_row(setup, 1, "Results folder", self.output_var, self._browse_output)
        ttk.Button(setup, text="Open project…", command=self.open_project).grid(row=1, column=3, padx=4, pady=5)
        ttk.Button(setup, text="Recalculate in new run", command=lambda: self.start(force_new=True)).grid(
            row=2, column=1, sticky="w", padx=4, pady=5
        )

        solvent_box = ttk.LabelFrame(left, text="Solvents")
        solvent_box.grid(row=1, column=0, sticky="nsew", padx=(0, 4))
        ttk.Label(solvent_box, text="Choose or type a solvent:").grid(
            row=0, column=0, columnspan=2, sticky="w", padx=5, pady=(2, 3)
        )
        self.solvent_combo = ttk.Combobox(
            solvent_box,
            textvariable=self.solvent_entry_var,
            values=[key for _, key in SOLVENTS],
            state="normal",
            width=12,
        )
        self.solvent_combo.grid(row=1, column=0, sticky="ew", padx=5, pady=(2, 3))
        self.solvent_combo.bind("<Return>", lambda _event: self.add_solvent())
        ttk.Button(solvent_box, text="Add", command=self.add_solvent).grid(row=1, column=1, padx=5, pady=(2, 3))

        added_solvents = ttk.LabelFrame(solvent_box, text="Added solvents")
        added_solvents.grid(row=2, column=0, columnspan=2, sticky="nsew", padx=5, pady=(2, 5))
        added_solvents.columnconfigure(0, weight=1)
        added_solvents.rowconfigure(0, weight=1)
        self.solvent_list = tk.Listbox(
            added_solvents,
            height=8,
            width=12,
            exportselection=False,
            bg="#ffffff",
            fg="#263348",
            selectbackground="#2563eb",
            selectforeground="#ffffff",
            font=("Segoe UI", 9),
            relief="solid",
            borderwidth=1,
        )
        self.solvent_list.grid(row=0, column=0, sticky="nsew")
        solvent_scroll = ttk.Scrollbar(added_solvents, orient="vertical", command=self.solvent_list.yview)
        solvent_scroll.grid(row=0, column=1, sticky="ns")
        self.solvent_list.configure(yscrollcommand=solvent_scroll.set)
        solvent_actions = ttk.Frame(solvent_box, style="Panel.TFrame")
        solvent_actions.grid(row=3, column=0, columnspan=2, sticky="ew", padx=5, pady=(0, 5))
        ttk.Button(solvent_actions, text="Remove", command=self.remove_solvent).pack(side="left")
        ttk.Button(solvent_actions, text="Clear", command=lambda: self.solvent_list.delete(0, "end")).pack(side="left", padx=(4, 0))
        solvent_box.columnconfigure(0, weight=1)
        solvent_box.rowconfigure(2, weight=1)

        parameters = ttk.LabelFrame(left, text="Parameters")
        parameters.grid(row=1, column=1, sticky="new", padx=(4, 0))
        fields = [
            ("Interaction model", self.model_var, ("ce-1p", "ce-2p", "ce-b3lyp", "ce-hf", "gfn2")),
            ("Solvation model", self.solvation_var, ("smd", "cosmo-rs", "none")),
            ("Interaction radius (Å)", self.radius_var, None),
            ("Surface d-min (Å)", self.dmin_var, None),
            ("OCC threads", self.threads_var, None),
            ("Temperature (°C)", self.temperature_var, None),
            ("CrystoGen iterations", self.iterations_var, None),
            ("Maximum memory (MB)", self.memory_var, None),
        ]
        for index, (label, var, values) in enumerate(fields):
            row, column = divmod(index, 2)
            ttk.Label(parameters, text=label, wraplength=100).grid(row=2 * row, column=column, sticky="sw", padx=4, pady=(3, 0))
            if values:
                widget = ttk.Combobox(parameters, textvariable=var, values=values, state="readonly", width=10)
            else:
                widget = ttk.Entry(parameters, textvariable=var, width=9)
            widget.grid(row=2 * row + 1, column=column, sticky="w", padx=4, pady=(0, 4))
        parameters.columnconfigure(0, weight=1)
        parameters.columnconfigure(1, weight=1)
        ttk.Button(parameters, text="Program paths…", command=self._program_paths).grid(
            row=len(fields), column=0, columnspan=2, sticky="w", padx=4, pady=(4, 1)
        )

        monitor = ttk.LabelFrame(right, text="Computation monitor")
        monitor.grid(row=0, column=0, sticky="nsew")
        monitor.columnconfigure(0, weight=1)
        monitor.rowconfigure(3, weight=1)

        status = ttk.Frame(monitor, style="Panel.TFrame")
        status.grid(row=0, column=0, sticky="ew")
        for col, (title, variable) in enumerate((
            ("Stage", self.stage_var), ("Solvent", self.solvent_status_var),
            ("Elapsed", self.elapsed_var), ("CPU time", self.cpu_var), ("RAM", self.ram_var)
        )):
            box = ttk.Frame(status, style="Panel.TFrame", padding=(6, 2))
            box.grid(row=0, column=col, sticky="ew")
            status.columnconfigure(col, weight=1)
            ttk.Label(box, text=title, foreground="#53627a").pack(anchor="w")
            ttk.Label(box, textvariable=variable, font=("Segoe UI", 10, "bold")).pack(anchor="w")

        progress_row = ttk.Frame(monitor, style="Panel.TFrame")
        progress_row.grid(row=1, column=0, sticky="ew", pady=(7, 4))
        progress_row.columnconfigure(0, weight=1)
        ttk.Progressbar(progress_row, variable=self.progress_var, maximum=100, style="Blue.Horizontal.TProgressbar").grid(row=0, column=0, sticky="ew")
        ttk.Label(progress_row, textvariable=self.progress_text_var).grid(row=0, column=1, padx=(8, 0))

        buttons = ttk.Frame(monitor, style="Panel.TFrame")
        buttons.grid(row=2, column=0, sticky="ew", pady=(3, 6))
        self.run_button = ttk.Button(buttons, text="Run calculation", style="CrystalHabitRun.TButton", command=self.start)
        self.stop_button = ttk.Button(buttons, text="Stop", style="Danger.TButton", command=self.stop, state="disabled")
        results_button = ttk.Button(buttons, text="Results folder", command=self.open_results)
        self.report_button = ttk.Button(buttons, text="Summary report", command=self.open_summary_report, state="disabled")
        self.aspects_button = ttk.Button(buttons, text="Open in CGAspects", command=self.open_cgaspects, state="disabled")
        clear_button = ttk.Button(buttons, text="Clear log", command=lambda: self.log.delete("1.0", "end"))
        for index, button in enumerate((
            self.run_button, self.stop_button, clear_button,
            results_button, self.report_button, self.aspects_button,
        )):
            row, column = divmod(index, 3)
            buttons.columnconfigure(column, weight=1)
            button.grid(row=row, column=column, sticky="ew", padx=2, pady=2)

        log_frame = ttk.Frame(monitor)
        log_frame.grid(row=3, column=0, sticky="nsew")
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        self.log = tk.Text(
            log_frame, wrap="none", width=1, height=10, bg="#ffffff", fg="#172033",
            insertbackground="#172033", relief="solid", borderwidth=1, font=("Consolas", 9),
        )
        self.log.grid(row=0, column=0, sticky="nsew")
        log_vertical = ttk.Scrollbar(log_frame, orient="vertical", command=self.log.yview)
        log_horizontal = ttk.Scrollbar(log_frame, orient="horizontal", command=self.log.xview)
        log_vertical.grid(row=0, column=1, sticky="ns")
        log_horizontal.grid(row=1, column=0, sticky="ew")
        self.log.configure(yscrollcommand=log_vertical.set, xscrollcommand=log_horizontal.set)
        self.log.tag_configure("error", foreground="#b91c1c")
        self.log.tag_configure("success", foreground="#047857")

    def _path_row(self, parent, row: int, label: str, variable: tk.StringVar, command) -> None:
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=4, pady=5)
        ttk.Entry(parent, textvariable=variable).grid(row=row, column=1, sticky="ew", padx=4, pady=5)
        ttk.Button(parent, text="Browse…", command=command).grid(row=row, column=2, padx=4, pady=5)

    def _browse_cif(self) -> None:
        value = filedialog.askopenfilename(title="Select crystal structure", filetypes=[("CIF files", "*.cif"), ("All files", "*.*")])
        if value:
            self.cif_var.set(value)
            suggested_output = default_results_folder(value)
            self.output_var.set(str(suggested_output) if suggested_output else "")

    def _browse_output(self) -> None:
        value = filedialog.askdirectory(title="Select results folder")
        if value:
            self.output_var.set(value)

    def set_cif_path(self, value: str | os.PathLike[str] | None) -> None:
        """Synchronize the Builder's source CIF while preserving an active run."""
        if self.current_run_root or (self.worker and self.worker.is_alive()):
            return
        normalized = normalize_initial_cif(value)
        self.cif_var.set(normalized)
        suggested_output = default_results_folder(normalized)
        self.output_var.set(str(suggested_output) if suggested_output else "")

    def launch_structure_viewer(self) -> None:
        """Open the same PyVista molecular preview used by ORCA Input Builder."""
        cif = Path(self.cif_var.get().strip())
        if not cif.is_file():
            messagebox.showerror(APP_TITLE, "Select a valid CIF file first.", parent=self)
            return
        try:
            orca_input_dir = ORCA_TOOLS / "Orca_input"
            if not orca_input_dir.is_dir():
                raise FileNotFoundError(f"ORCA Input Builder source was not found: {orca_input_dir}")
            for location in (str(ORCA_TOOLS), str(orca_input_dir)):
                if location not in sys.path:
                    sys.path.insert(0, location)
            import orca_input as viewer

            pv_module = viewer.require_pyvista()
            if viewer.np is None:
                raise ValueError("NumPy is required for the structure preview.")
            structure = viewer.StructureParser.parse(str(cif))
            bonds = viewer.infer_bonds(structure, scale=1.20)
            points = viewer.np.array([[x, y, z] for _, x, y, z in structure.atoms], dtype=float)
            extent = float(viewer.np.linalg.norm(points.max(axis=0) - points.min(axis=0))) if len(points) else 1.0
            screen_height = max(1, int(self.winfo_screenheight() * 0.80))
            plotter = pv_module.Plotter(window_size=(screen_height, screen_height), lighting="none")
            viewer.configure_pyvista_defaults(
                pv_module,
                plotter,
                background="#555555",
                background_top="black",
                extent=extent,
            )
            for i, j in bonds:
                sym_i = structure.atoms[i][0]
                sym_j = structure.atoms[j][0]
                viewer.add_split_colored_bond(
                    pv_module,
                    plotter,
                    points[i],
                    points[j],
                    viewer.molecule_bond_end_color(sym_i),
                    viewer.molecule_bond_end_color(sym_j),
                )
            for index, (symbol, *_rest) in enumerate(structure.atoms):
                viewer.add_ball_and_stick_atom(pv_module, plotter, symbol, points[index])
            labels = [f"{index + 1}:{symbol}" for index, (symbol, *_rest) in enumerate(structure.atoms)]
            plotter.add_point_labels(points, labels, font_size=10, show_points=False, always_visible=False)
            plotter.add_text("Molecule view", position="upper_left", font_size=10)
            title = "Crystal Habit Builder - structure preview"
            viewer.bring_window_title_to_front(title)
            viewer.bring_pyvista_window_to_front(plotter)
            plotter.show(title=title)
        except Exception as exc:
            self.log.insert("end", f"\nPyVista viewer error: {exc}\n", "error")
            self.log.see("end")
            messagebox.showerror("PyVista viewer", str(exc), parent=self)

    def open_about_window(self) -> None:
        win = tk.Toplevel(self)
        win.title("About")
        win.transient(self.host_window)
        win.columnconfigure(0, weight=1)

        def copy_citation(_event=None) -> None:
            try:
                win.clipboard_clear()
                win.clipboard_append(CITATION_REFERENCE)
                citation_label.configure(text="Cite as: copied to clipboard", foreground="#047857")

                def restore_citation() -> None:
                    if citation_label.winfo_exists():
                        citation_label.configure(text=CITATION_TEXT, foreground="#1d4ed8")

                win.after(1400, restore_citation)
            except Exception as exc:
                messagebox.showerror("Copy citation", str(exc), parent=win)

        box = ttk.Frame(win, padding=14)
        box.grid(row=0, column=0, sticky="nsew")
        box.columnconfigure(1, weight=1)

        icon = load_header_icon(CRYSTAL_HABIT_ICON_PATH, max_size=144)
        if icon is not None:
            win.about_icon = icon
            ttk.Label(box, image=icon).grid(row=0, column=0, rowspan=10, sticky="n", padx=(0, 18))

        ttk.Label(box, text=APP_TITLE, font=("Segoe UI", 12, "bold")).grid(row=0, column=1, sticky="w")
        ttk.Label(box, text=ABOUT_PURPOSE, justify="left", wraplength=420).grid(
            row=1, column=1, sticky="w", pady=(8, 0)
        )
        ttk.Separator(box, orient="horizontal").grid(row=2, column=1, sticky="ew", pady=(12, 8))
        ttk.Label(box, text="GitHub", font=("Segoe UI", 9, "bold")).grid(row=3, column=1, sticky="w")
        github_link = ttk.Label(box, text=GITHUB_URL, foreground="#1d4ed8", cursor="hand2")
        github_link.grid(row=4, column=1, sticky="w", pady=(2, 0))
        github_link.bind("<Button-1>", lambda _event: open_external_url(GITHUB_URL, parent=win))
        ttk.Label(box, text="Documentation", font=("Segoe UI", 9, "bold")).grid(
            row=5, column=1, sticky="w", pady=(8, 0)
        )
        docs_link = ttk.Label(box, text="README: Crystal Habit Builder", foreground="#1d4ed8", cursor="hand2")
        docs_link.grid(row=6, column=1, sticky="w", pady=(2, 0))
        docs_link.bind("<Button-1>", lambda _event: open_external_url(DOCUMENTATION_URL, parent=win))
        ai_link = ttk.Label(box, text="AI assistant", foreground="#1d4ed8", cursor="hand2")
        ai_link.grid(row=7, column=1, sticky="w", pady=(2, 0))
        ai_link.bind("<Button-1>", lambda _event: open_external_url(AI_ASSISTANT_URL, parent=win))
        ttk.Label(box, text="Method references", font=("Segoe UI", 9, "bold")).grid(
            row=8, column=1, sticky="w", pady=(10, 0)
        )
        references = ttk.Frame(box)
        references.grid(row=9, column=1, sticky="ew", pady=(2, 0))
        crystalclear_link = ttk.Label(
            references,
            text=CRYSTALCLEAR_REFERENCE,
            foreground="#1d4ed8",
            cursor="hand2",
            justify="left",
            wraplength=440,
        )
        crystalclear_link.grid(row=0, column=0, sticky="w")
        crystalclear_link.bind(
            "<Button-1>", lambda _event: open_external_url(CRYSTALCLEAR_DOI_URL, parent=win)
        )
        crystalgrower_link = ttk.Label(
            references,
            text=CRYSTALGROWER_REFERENCE,
            foreground="#1d4ed8",
            cursor="hand2",
            justify="left",
            wraplength=440,
        )
        crystalgrower_link.grid(row=1, column=0, sticky="w", pady=(4, 0))
        crystalgrower_link.bind(
            "<Button-1>", lambda _event: open_external_url(CRYSTALGROWER_DOI_URL, parent=win)
        )
        citation_label = ttk.Label(
            box,
            text=CITATION_TEXT,
            foreground="#1d4ed8",
            cursor="hand2",
            justify="left",
            wraplength=430,
        )
        citation_label.grid(row=10, column=1, sticky="w", pady=(10, 0))
        citation_label.bind("<Button-1>", copy_citation)
        ttk.Separator(box, orient="horizontal").grid(row=11, column=1, sticky="ew", pady=(12, 8))
        ttk.Label(box, text=COPYRIGHT_NOTE, foreground="#4b5563").grid(row=12, column=1, sticky="w")
        contact = ttk.Frame(box)
        contact.grid(row=13, column=1, sticky="w", pady=(7, 0))
        ttk.Label(contact, text=f"Email: {CONTACT_EMAIL}").grid(row=0, column=0, sticky="w")
        linkedin_icon = tk.Label(
            contact,
            text="in",
            bg="#0a66c2",
            fg="white",
            cursor="hand2",
            font=("Arial", 9, "bold"),
            padx=4,
            pady=1,
        )
        linkedin_icon.grid(row=0, column=1, padx=(10, 0))
        linkedin_icon.bind("<Button-1>", lambda _event: open_external_url(LINKEDIN_URL, parent=win))
        ttk.Button(box, text="Close", command=win.destroy).grid(
            row=14, column=0, columnspan=2, sticky="e", pady=(14, 0)
        )
        win.geometry("680x540")
        win.minsize(620, 500)
        win.grab_set()

    def _program_paths(self) -> None:
        window = tk.Toplevel(self)
        window.title("Program paths")
        window.configure(bg="#f4f6f9")
        window.transient(self.host_window)
        window.grab_set()
        frame = ttk.Frame(window, padding=14)
        frame.pack(fill="both", expand=True)
        entries = [
            ("CrystalClear PowerShell script", self.crystalclear_var, [("PowerShell scripts", "*.ps1")]),
            ("CrystoGen executable", self.crystogen_var, [("Executable", "*.exe")]),
            ("CGAspects executable", self.cgaspects_var, [("Executable", "*.exe")]),
        ]
        for row, (label, var, filetypes) in enumerate(entries):
            program_label = ttk.Label(frame, text=label)
            program_label.grid(row=row, column=0, sticky="w", pady=5)
            if var in (self.crystogen_var, self.cgaspects_var):
                program_label.configure(foreground="#1d4ed8", cursor="hand2", takefocus=True)
                for event in ("<Button-1>", "<Return>", "<space>"):
                    program_label.bind(event, lambda _event: open_external_url("https://crystogen.org/download", parent=window))
            ttk.Entry(frame, textvariable=var, width=70).grid(row=row, column=1, sticky="ew", padx=6, pady=5)
            ttk.Button(frame, text="Browse…", command=lambda v=var, ft=filetypes: self._browse_program(v, ft)).grid(row=row, column=2, pady=5)
        occ_path = tk.StringVar(master=window)
        occ_status = tk.StringVar(master=window)

        def show_occ_path(*_args) -> None:
            script = self.crystalclear_var.get().strip()
            executable = crystalclear_occ_executable(Path(script)) if script else None
            occ_path.set(str(executable) if executable else "")
            if executable is None:
                occ_status.set("Choose the CrystalClear PowerShell script to locate OCC.")
            elif executable.is_file():
                occ_status.set("Found beside the CrystalClear launcher in the OCC installation folder.")
            else:
                occ_status.set("OCC not found. See the Crystal Habit README for installation instructions.")

        show_occ_path()
        trace_id = self.crystalclear_var.trace_add("write", show_occ_path)

        def release_occ_trace(event) -> None:
            if event.widget is window:
                self.crystalclear_var.trace_remove("write", trace_id)

        window.bind("<Destroy>", release_occ_trace, add="+")
        occ_label = ttk.Label(frame, text="OCC executable", foreground="#1d4ed8", cursor="hand2", takefocus=True)
        occ_label.grid(row=len(entries), column=0, sticky="w", pady=5)
        for event in ("<Button-1>", "<Return>", "<space>"):
            occ_label.bind(event, lambda _event: open_external_url(
                "https://github.com/peterspackman/occ/releases/tag/v0.9.7", parent=window,
            ))
        ttk.Entry(frame, textvariable=occ_path, state="readonly", width=70).grid(
            row=len(entries), column=1, sticky="ew", padx=6, pady=5,
        )
        ttk.Label(frame, textvariable=occ_status, wraplength=440).grid(
            row=len(entries) + 1, column=1, columnspan=2, sticky="w", padx=6,
        )
        frame.columnconfigure(1, weight=1)
        def close() -> None:
            if self._save_program_settings is not None:
                try:
                    self._save_program_settings()
                except OSError as exc:
                    messagebox.showerror(APP_TITLE, f"Program settings could not be saved:\n{exc}", parent=window)
                    return
            window.destroy()

        window.protocol("WM_DELETE_WINDOW", close)
        ttk.Button(frame, text="Close", style="Primary.TButton", command=close).grid(row=len(entries) + 2, column=0, columnspan=3, pady=(12, 0))

    @staticmethod
    def _load_cgaspects_setting() -> str:
        for path in builder_settings_paths():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if isinstance(data, dict):
                return str(data.get("cgaspects_executable") or "")
        return ""

    def _cgaspects_executable(self) -> Path:
        value = self.cgaspects_var.get().strip().strip('"')
        return Path(os.path.expandvars(value)).expanduser() if value else DEFAULT_CGASPECTS

    @staticmethod
    def _browse_program(variable: tk.StringVar, filetypes) -> None:
        value = filedialog.askopenfilename(filetypes=filetypes)
        if value:
            variable.set(value)

    def add_solvent(self) -> None:
        value = self.solvent_entry_var.get().strip()
        if not value:
            return
        existing = [self.solvent_list.get(i) for i in range(self.solvent_list.size())]
        if value not in existing:
            self.solvent_list.insert("end", value)
        self.solvent_entry_var.set("")
        self.solvent_combo.focus_set()

    def remove_solvent(self) -> None:
        selected = list(self.solvent_list.curselection())
        for index in reversed(selected):
            self.solvent_list.delete(index)

    def selected_solvents(self) -> list[str]:
        values = [self.solvent_list.get(i).strip() for i in range(self.solvent_list.size())]
        pending = self.solvent_entry_var.get().strip()
        if pending and pending not in values:
            values.append(pending)
        if self.solvation_var.get() == "smd":
            aliases = {
                "c6h5i": "iodobenzene",
                "iodobenzene": "iodobenzene",
                "c6f6": "perfluorobenzene",
                "hexafluorobenzene": "perfluorobenzene",
                "perfluorobenzene": "perfluorobenzene",
            }
            values = list(dict.fromkeys(
                aliases.get(value.casefold(), value)
                for value in values
            ))
        return values

    def _prompt_smd_solvent(self, solvent: str, matches: list[str]) -> str | None:
        suggestions = ", ".join(matches) if matches else "no close matches"
        self.log.insert("end", f"SMD solvent {solvent!r} is unknown. Suggested names: {suggestions}.\n", "error")
        self.log.see("end")
        return simpledialog.askstring(
            "Correct SMD solvent",
            f"OCC does not recognize {solvent!r}.\nClosest library matches: {suggestions}.\n\n"
            "Confirm or enter an OCC solvent name. Cancel to stop before launch.",
            initialvalue=matches[0] if matches else solvent,
            parent=self,
        )

    def validate(self, *, prompt_smd: bool = False) -> dict[str, object]:
        cif = Path(self.cif_var.get().strip())
        if not cif.is_file() or cif.suffix.lower() != ".cif":
            raise ValueError("Select a valid CIF file.")
        solvents = self.selected_solvents()
        if not solvents:
            raise ValueError("Select at least one solvent.")
        paths = {
            "crystalclear": Path(self.crystalclear_var.get()),
            "crystogen": Path(self.crystogen_var.get()),
            "cgaspects": self._cgaspects_executable(),
        }
        for name in ("crystalclear", "crystogen"):
            if not paths[name].is_file():
                raise ValueError(f"Program not found: {paths[name]}")
        occ_exe = crystalclear_occ_executable(paths["crystalclear"])
        if not occ_exe.is_file():
            raise ValueError(f"OCC executable was not found: {occ_exe}")
        solvation = self.solvation_var.get()
        if solvation == "smd":
            solvents = validate_smd_solvents(
                occ_exe, solvents, prompt=self._prompt_smd_solvent if prompt_smd else None,
            )
        radius = float(self.radius_var.get())
        dmin = float(self.dmin_var.get())
        threads = int(self.threads_var.get())
        temperature = float(self.temperature_var.get())
        iterations = int(self.iterations_var.get())
        memory = int(self.memory_var.get())
        if min(radius, dmin, threads, iterations, memory) <= 0:
            raise ValueError("Numerical settings must be positive.")
        return {
            "cif": cif, "solvents": solvents, "paths": paths,
            "output": validate_results_folder(self.output_var.get()), "model": self.model_var.get(),
            "solvation": solvation, "radius": radius, "dmin": dmin,
            "threads": threads, "temperature": temperature, "iterations": iterations,
            "memory": memory,
        }

    @staticmethod
    def _read_project(root: Path) -> dict:
        settings_file = root / "gui-settings.json"
        data = json.loads(settings_file.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("solvents"), list) or not data.get("cif"):
            raise ValueError("This folder does not contain valid Crystal Habit project settings.")
        if not all(isinstance(item, str) and item.strip() for item in data["solvents"]):
            raise ValueError("The saved project has an invalid solvent list.")
        saved_cif = root / "inputs" / Path(data["cif"]).name
        data["cif"] = saved_cif if saved_cif.is_file() else Path(data["cif"])
        data["output"] = root.parent
        return data

    @staticmethod
    def _saved_morphology(root: Path, config: dict, solvent: str) -> Path | None:
        safe = safe_name(solvent)
        folder = root / "CrystalGrower" / safe
        prefix = f".{Path(config['cif']).stem}_{safe}"
        xyz = folder / f"{prefix}_CGAspects.XYZ"
        parameters = folder / f"{prefix}_simulation_parameters.txt"
        try:
            if not xyz.is_file() or xyz.stat().st_size == 0:
                return None
            text = parameters.read_text(encoding="utf-8", errors="replace")
            iterations = int(config["iterations"])
            if re.search(rf"Total iterations completed[^\r\n]*\b{iterations}\b", text):
                return xyz
        except (OSError, KeyError, TypeError, ValueError):
            pass
        return None

    def open_project(self) -> None:
        if self.worker and self.worker.is_alive():
            return
        initial = self.current_run_root or Path(self.output_var.get())
        selected = filedialog.askopenfilename(
            parent=self, title="Open Crystal Habit project settings",
            initialdir=initial, filetypes=[("Crystal Habit settings", "gui-settings.json")],
        )
        if not selected:
            return
        root = Path(selected).parent
        try:
            data = self._read_project(root)
        except (OSError, ValueError, TypeError) as exc:
            messagebox.showerror(APP_TITLE, str(exc), parent=self)
            return
        self.current_run_root = root
        self.current_config = data
        self.cif_var.set(str(data["cif"]))
        self.output_var.set(str(data["output"]))
        for key in ("model", "solvation", "radius", "dmin", "threads", "temperature", "iterations", "memory"):
            if key in data:
                getattr(self, f"{key}_var").set(data[key])
        self.solvent_list.delete(0, "end")
        for solvent in data["solvents"]:
            self.solvent_list.insert("end", solvent)
        self.solvent_entry_var.set("")
        completed = {
            solvent: xyz for solvent in data["solvents"]
            if (xyz := self._saved_morphology(root, data, solvent)) is not None
        }
        self.final_xyz = next(iter(completed.values()), None)
        self.stage_var.set("Project loaded")
        self.solvent_status_var.set("—")
        self.progress_var.set(100 * len(completed) / max(len(data["solvents"]), 1))
        self.progress_text_var.set(f"{len(completed)}/{len(data['solvents'])} completed")
        self.report_button.configure(state="normal")
        self.aspects_button.configure(state="normal" if self.final_xyz else "disabled")
        self.log.delete("1.0", "end")
        self.log.insert("end", f"Project loaded: {root}\nValidated results: {', '.join(completed) or 'none'}\n")
        self.log.insert("end", "Select a solvent to view its morphology. Add solvents and run to continue.\n")

    @staticmethod
    def _project_matches(root: Path, saved: dict, config: dict) -> bool:
        keys = ("model", "solvation", "radius", "dmin", "temperature", "iterations", "memory")
        if any(saved.get(key) != config[key] for key in keys):
            return False
        if saved.get("output") != config["output"] or saved["cif"].name != config["cif"].name:
            return False
        try:
            digest = hashlib.sha256(config["cif"].read_bytes()).hexdigest()
            if saved.get("cif_sha256"):
                return digest == saved["cif_sha256"]
            # Legacy runs have no CIF checksum. Only reuse the same unchanged source path.
            return (saved["cif"].resolve() == config["cif"].resolve()
                    and config["cif"].stat().st_mtime <= (root / "gui-settings.json").stat().st_mtime)
        except OSError:
            return False

    def _matching_project(self, config: dict) -> tuple[Path, dict] | None:
        preferred = self.current_run_root
        if preferred:
            roots = [preferred]
        else:
            prefix = f"{config['cif'].stem}_habit_"
            output = config["output"]
            roots = sorted(
                (p for p in output.iterdir() if p.is_dir() and p.name.startswith(prefix)),
                reverse=True,
            ) if output.is_dir() else []
        for root in roots:
            try:
                saved = self._read_project(root)
                if self._project_matches(root, saved, config):
                    return root, saved
            except (OSError, ValueError, TypeError):
                continue
        return None

    def start(self, *, force_new: bool = False) -> None:
        if self.worker and self.worker.is_alive():
            return
        try:
            config = self.validate(prompt_smd=True)
        except InterruptedError:
            return
        except Exception as exc:
            messagebox.showerror(APP_TITLE, str(exc), parent=self)
            return
        if config["solvation"] == "smd":
            self.solvent_list.delete(0, "end")
            for solvent in config["solvents"]:
                self.solvent_list.insert("end", solvent)
            self.solvent_entry_var.set("")
        completed = {}
        try:
            match = None if force_new else self._matching_project(config)
            run_root = None
            if match:
                candidate, saved = match
                choice = messagebox.askyesnocancel(
                    APP_TITLE,
                    f"Matching project found:\n{candidate}\n\n"
                    "Yes: continue and skip completed solvents.\n"
                    "No: recalculate in a new run.\nCancel: return to the setup.",
                    parent=self,
                )
                if choice is None:
                    return
                if choice:
                    run_root = candidate
                    previous = saved["solvents"]
                    completed = {
                        solvent: xyz for solvent in previous
                        if (xyz := self._saved_morphology(run_root, saved, solvent)) is not None
                    }
                    config["solvents"] = list(dict.fromkeys([*config["solvents"], *completed]))
                    if all(solvent in completed for solvent in config["solvents"]):
                        self.current_run_root = run_root
                        self.current_config = saved
                        self.final_xyz = next(iter(completed.values()))
                        self.report_button.configure(state="normal")
                        self.aspects_button.configure(state="normal")
                        self.stage_var.set("Completed")
                        messagebox.showinfo(APP_TITLE, "All requested solvents are already complete.", parent=self)
                        return
            elif self.current_run_root and not force_new:
                if not messagebox.askokcancel(
                    APP_TITLE, "Settings changed. Start a new run and keep the previous results?", parent=self
                ):
                    return

            if run_root is None:
                stamp = time.strftime("%Y%m%d-%H%M%S")
                run_root = config["output"] / f"{config['cif'].stem}_habit_{stamp}"
                suffix = 2
                while run_root.exists():
                    run_root = config["output"] / f"{config['cif'].stem}_habit_{stamp}_{suffix}"
                    suffix += 1
                run_root.mkdir(parents=True, exist_ok=False)
            snapshot = run_root / "inputs" / config["cif"].name
            snapshot.parent.mkdir(exist_ok=True)
            if not snapshot.is_file():
                shutil.copy2(config["cif"], snapshot)
            config["cif_sha256"] = hashlib.sha256(snapshot.read_bytes()).hexdigest()
            config["cif"] = snapshot
            settings = {k: str(v) if isinstance(v, Path) else v for k, v in config.items() if k != "paths"}
            settings["paths"] = {k: str(v) for k, v in config["paths"].items()}
            pending_settings = run_root / "gui-settings.json.pending"
            pending_settings.write_text(json.dumps(settings, indent=2), encoding="utf-8")
            pending_settings.replace(run_root / "gui-settings.json")
        except OSError as exc:
            messagebox.showerror(APP_TITLE, f"Could not save the project:\n{exc}", parent=self)
            return
        self.current_run_root = run_root
        self.current_config = config
        self.final_xyz = next(iter(completed.values()), None)
        self.stop_event.clear()
        self.started_at = time.time()
        self.progress_var.set(0)
        self.progress_text_var.set("0%")
        self.log.delete("1.0", "end")
        if config["solvation"] == "smd":
            self.log.insert("end", "Verified OCC SMD solvents: " + ", ".join(config["solvents"]) + "\n")
        self.run_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.aspects_button.configure(state="disabled")
        self.report_button.configure(state="normal")
        self._write_summary_report(config, run_root, "Running", list(completed))
        self.worker = threading.Thread(target=self._run_all, args=(config, run_root, completed), daemon=True)
        self.worker.start()

    def stop(self) -> None:
        self.stop_event.set()
        proc = self.process
        if proc and proc.poll() is None:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        self._emit("log", "Stop requested.\n")

    def _run_all(self, config: dict[str, object], run_root: Path, completed: dict[str, Path]) -> None:
        completed_solvents = list(completed)
        try:
            total = len(config["solvents"])
            for index, solvent in enumerate(config["solvents"]):
                if self.stop_event.is_set():
                    raise InterruptedError("Calculation stopped by user.")
                if solvent in completed:
                    self._emit("log", f"Reusing completed result for {solvent}: {completed[solvent]}\n")
                    continue
                self._emit("solvent", solvent)
                self._emit("stage", "CrystalClear")
                crystal_dir = self._run_crystalclear(config, run_root, solvent, index, total)
                if self.stop_event.is_set():
                    raise InterruptedError("Calculation stopped by user.")
                self._emit("stage", "Crystal Grower")
                xyz = self._run_crystogen(config, run_root, solvent, crystal_dir, index, total)
                self.final_xyz = xyz
                completed_solvents.append(str(solvent))
            self._emit("progress", (100.0, "100%"))
            self._write_summary_report(config, run_root, "Completed", completed_solvents)
            self._emit("done", f"All calculations completed: {run_root}")
        except InterruptedError as exc:
            self._write_summary_report(config, run_root, "Stopped", completed_solvents, str(exc))
            self._emit("stopped", str(exc))
        except Exception as exc:
            self._write_summary_report(config, run_root, "Failed", completed_solvents, str(exc))
            self._emit("error", str(exc))
        finally:
            self.process = None

    def _run_crystalclear(self, config, run_root: Path, solvent: str, index: int, total: int) -> Path:
        output = run_root / "CrystalClear" / safe_name(solvent)
        output.mkdir(parents=True, exist_ok=True)
        occ_exe = crystalclear_occ_executable(config["paths"]["crystalclear"])
        if not occ_exe.is_file():
            raise RuntimeError(f"OCC executable was not found: {occ_exe}")
        command = [
            "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(config["paths"]["crystalclear"]),
            "-CifPath", str(config["cif"]), "-Solvents", solvent,
            "-Model", str(config["model"]), "-SolvationModel", str(config["solvation"]),
            "-Radius", str(config["radius"]), "-SurfaceDMin", str(config["dmin"]),
            "-Threads", str(config["threads"]), "-OutputDirectory", str(output),
            "-OccExe", str(occ_exe),
        ]
        log_path = output / "gui-crystalclear.log"
        self._emit("log", f"\n=== CrystalClear: {solvent} ===\n{' '.join(command)}\n")
        completed_root: Path | None = None
        with log_path.open("w", encoding="utf-8", errors="replace") as log:
            for line in self._stream(command):
                log.write(line)
                self._emit("log", line)
                match = re.search(r"(\d+)/(\d+)\s+(\d+)%", line)
                if match:
                    completed, count = int(match.group(1)), int(match.group(2))
                    if count > 0:
                        self._emit("progress", (100 * min(completed, count) / count, f"CrystalClear dimer {completed}/{count}"))
                match = re.search(r"Completed solvent comparison:\s*(.+)$", line.strip())
                if match:
                    completed_root = Path(match.group(1).strip())
        if self.process and self.process.returncode != 0:
            raise RuntimeError(f"CrystalClear failed for {solvent}; see {log_path}")
        if completed_root is None or not completed_root.is_dir():
            prefix = f"{config['cif'].stem}_{config['model']}_"
            candidates = sorted(
                (p for p in output.iterdir() if p.is_dir() and p.name.startswith(prefix)),
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )
            completed_root = candidates[0] if candidates else None
        if completed_root is None:
            raise RuntimeError(f"Could not locate CrystalClear results for {solvent}.")
        solvent_dir = completed_root / safe_name(solvent)
        if not (solvent_dir / "input_cg.txt").is_file():
            raise RuntimeError(f"CrystalClear did not generate input_cg.txt for {solvent}.")
        return solvent_dir

    def _run_crystogen(self, config, run_root: Path, solvent: str, crystal_dir: Path, index: int, total: int) -> Path:
        safe = safe_name(solvent)
        result_dir = run_root / "CrystalGrower" / safe
        result_dir.mkdir(parents=True, exist_ok=True)
        stage = Path(tempfile.mkdtemp(prefix=f"CrystalHabit_{safe}_"))
        try:
            shutil.copy2(crystal_dir / "input_cg.txt", stage / "structure.txt")
            net_candidates = list(crystal_dir.glob(f"*_{safe}_net.txt")) or list(crystal_dir.glob("*_net.txt"))
            if not net_candidates:
                raise RuntimeError(f"No Crystal Grower net file found for {solvent}.")
            shutil.copy2(net_candidates[0], stage / "net.txt")
            key = config["paths"]["crystogen"].parent / "CrystoGen.key"
            if not key.is_file():
                key = Path(r"C:\Program Files\CrystoGen\CrystoGen.key")
            if not key.is_file():
                raise RuntimeError("CrystoGen.key was not found.")
            shutil.copy2(key, stage / "CrystoGen.key")
            root = f"{config['cif'].stem}_{safe}"
            iterations = int(config["iterations"])
            main = "\n".join([
                ".", root, "no", "none", "yes", "structure.txt", "normal", "no", "none", "1", "1.0", "net", "yes",
                str(config["memory"]), f"{float(config['temperature']):.2f}", str(iterations), "3", "no", "100.00",
                "1", "1", str(iterations), "1000", "1", str(iterations), "no", "none", ""
            ])
            equilibration = min(100000, max(1, iterations // 10))
            add = f"no\nno\n{equilibration}\n{equilibration}\nno\n"
            (stage / "input.txt").write_text(main, encoding="ascii")
            (stage / "addinput.txt").write_text(add, encoding="ascii")
            for name in ("input.txt", "structure.txt", "net.txt"):
                shutil.copy2(stage / name, result_dir / name)
            self._emit("log", f"\n=== Crystal Grower: {solvent} ===\n")
            with (stage / "addinput.txt").open("r", encoding="ascii") as stdin, (stage / "stdout.log").open("w", encoding="utf-8") as logfile:
                command = [str(config["paths"]["crystogen"])]
                for line in self._stream(command, cwd=stage, stdin=stdin):
                    logfile.write(line)
                    self._emit("log", line)
                    match = re.search(r"Iterations\s+(\d+)", line)
                    if match:
                        current = min(int(match.group(1)), iterations)
                        self._emit("progress", (100 * current / iterations, f"CrystoGen {current:,}/{iterations:,}"))
            if self.process and self.process.returncode != 0:
                raise RuntimeError(f"Crystal Grower failed for {solvent}.")
            # Copy the completed working files before validation so diagnostics
            # survive even when a CrystalGrower output check fails.
            for item in stage.iterdir():
                if item.is_file() and item.name != "CrystoGen.key":
                    shutil.copy2(item, result_dir / item.name)

            # Make the morphology available to the UI as soon as CrystalGrower
            # has produced it, even if the completion metadata check below fails.
            xyz_files = list(result_dir.glob("*_CGAspects.XYZ"))
            if not xyz_files:
                raise RuntimeError(f"No CGAspects XYZ result was generated for {solvent}.")
            self.final_xyz = xyz_files[0]

            # Do not use glob here: CIF stems may contain glob metacharacters
            # such as the square brackets in "BC[8]CTPFP".
            parameter_file = stage / f".{root}_simulation_parameters.txt"
            parameter_text = parameter_file.read_text(encoding="utf-8", errors="replace") if parameter_file.is_file() else ""
            completion_pattern = rf"Total iterations completed[^\r\n]*\b{iterations}\b"
            if not re.search(completion_pattern, parameter_text):
                raise RuntimeError(f"Crystal Grower completion could not be validated for {solvent}.")
            return self.final_xyz
        finally:
            shutil.rmtree(stage, ignore_errors=True)

    def _stream(self, command: list[str], cwd: Path | None = None, stdin=None):
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        self.process = subprocess.Popen(
            command, cwd=str(cwd) if cwd else None, stdin=stdin,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", bufsize=1,
            creationflags=flags,
        )
        assert self.process.stdout is not None
        for line in iter(self.process.stdout.readline, ""):
            yield line
            if self.stop_event.is_set():
                break
        self.process.wait()

    def _emit(self, kind: str, value: object) -> None:
        self.events.put((kind, value))

    def _drain_events(self) -> None:
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "log":
                    self.log.insert("end", str(value))
                    self.log.see("end")
                elif kind == "stage":
                    self.stage_var.set(str(value))
                    self.progress_var.set(0)
                    self.progress_text_var.set("Waiting for progress")
                elif kind == "solvent":
                    self.solvent_status_var.set(str(value))
                elif kind == "progress":
                    progress, text = value
                    self.progress_var.set(progress)
                    self.progress_text_var.set(str(text))
                elif kind == "done":
                    self._finish_controls()
                    self.stage_var.set("Completed")
                    self.log.insert("end", f"\n{value}\n", "success")
                    self.aspects_button.configure(state="normal" if self.final_xyz else "disabled")
                    messagebox.showinfo(APP_TITLE, str(value), parent=self)
                elif kind == "stopped":
                    self._finish_controls()
                    self.stage_var.set("Stopped")
                    self.log.insert("end", f"\n{value}\n", "error")
                    self.aspects_button.configure(state="normal" if self.final_xyz else "disabled")
                elif kind == "error":
                    self._finish_controls()
                    self.stage_var.set("Failed")
                    self.log.insert("end", f"\nERROR: {value}\n", "error")
                    self.aspects_button.configure(state="normal" if self.final_xyz else "disabled")
                    messagebox.showerror(APP_TITLE, str(value), parent=self)
        except queue.Empty:
            pass
        self.after(150, self._drain_events)

    def _finish_controls(self) -> None:
        self.run_button.configure(state="normal")
        self.stop_button.configure(state="disabled")
        self.process = None

    def _update_metrics(self) -> None:
        if self.started_at and self.worker and self.worker.is_alive():
            elapsed = int(time.time() - self.started_at)
            self.elapsed_var.set(f"{elapsed // 3600:02d}:{(elapsed % 3600) // 60:02d}:{elapsed % 60:02d}")
            proc = self.process
            if proc and proc.poll() is None:
                cpu, ram = process_stats(proc.pid)
                self.cpu_var.set(f"{cpu:.1f} s" if cpu is not None else "—")
                self.ram_var.set(f"{ram:.0f} MB" if ram is not None else "—")
        self.after(1000, self._update_metrics)

    def open_results(self) -> None:
        folder = self.current_run_root or Path(self.output_var.get())
        if folder.exists():
            os.startfile(folder)
        else:
            messagebox.showwarning(APP_TITLE, "The results folder does not exist yet.", parent=self)

    def _write_summary_report(
        self,
        config: dict[str, object],
        run_root: Path,
        status: str,
        completed_solvents: list[str] | None = None,
        note: str = "",
    ) -> Path:
        completed = completed_solvents or []
        solvents = [str(item) for item in config["solvents"]]
        esc = lambda value: html.escape(str(value))
        solvent_text = ", ".join(esc(item) for item in solvents)
        completed_text = ", ".join(esc(item) for item in completed) if completed else "None"
        solvation = str(config["solvation"])
        smd_reference = "" if solvation.lower() != "smd" else """
          <li>Marenich, A. V.; Cramer, C. J.; Truhlar, D. G. <i>J. Phys. Chem. B</i> <b>2009</b>, 113, 6378–6396. <a href="https://doi.org/10.1021/jp810292n">https://doi.org/10.1021/jp810292n</a> (SMD).</li>"""
        note_html = f"<p><b>Status note:</b> {esc(note)}</p>" if note else ""
        report = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Crystal Habit Summary</title>
<style>
body {{ font-family: "Segoe UI", Arial, sans-serif; max-width: 900px; margin: 36px auto; color: #172033; line-height: 1.45; }}
h1 {{ color: #1e3a5f; margin-bottom: 0; }} h2 {{ color: #294f78; margin-top: 1.4em; }}
.status {{ display: inline-block; margin: 8px 0 16px; padding: 5px 10px; border-radius: 4px; background: #e8f1fb; font-weight: 700; }}
table {{ border-collapse: collapse; width: 100%; }} th, td {{ border-bottom: 1px solid #d8dee8; padding: 7px 9px; text-align: left; vertical-align: top; }}
th {{ width: 30%; background: #f4f6f9; }} code {{ color: #263348; }} .small {{ color: #53627a; font-size: 0.92em; }}
</style></head><body>
<h1>Crystal Habit Calculation Summary</h1>
<div class="status">{esc(status)}</div>
<p class="small">Generated {esc(time.strftime('%Y-%m-%d %H:%M:%S'))}</p>
{note_html}
<h2>Methods</h2>
<p>CrystalClear, executed through OCC 0.9.7, was used to calculate solvent-dependent crystal interaction and facet energetics. The resulting molecular structure and interaction net were supplied to CrystoGen/CrystalGrower for a kinetic Monte Carlo simulation of crystal growth and habit.</p>
<h2>Calculation</h2>
<table>
<tr><th>Crystal structure</th><td><code>{esc(config['cif'])}</code></td></tr>
<tr><th>Solvents</th><td>{solvent_text}</td></tr>
<tr><th>Completed solvents</th><td>{completed_text}</td></tr>
<tr><th>CrystalClear model</th><td>{esc(config['model'])}</td></tr>
<tr><th>Solvation treatment</th><td>{esc(solvation)}</td></tr>
<tr><th>Interaction radius</th><td>{esc(config['radius'])} Å</td></tr>
<tr><th>Surface cutoff, d<sub>min</sub></th><td>{esc(config['dmin'])} Å</td></tr>
<tr><th>CrystalClear threads</th><td>{esc(config['threads'])}</td></tr>
<tr><th>Growth temperature</th><td>{esc(config['temperature'])} °C</td></tr>
<tr><th>Monte Carlo iterations</th><td>{int(config['iterations']):,}</td></tr>
<tr><th>CrystoGen memory setting</th><td>{int(config['memory']):,}</td></tr>
<tr><th>Results directory</th><td><code>{esc(run_root)}</code></td></tr>
</table>
<h2>Software</h2>
<ul><li>Crystal Habit Builder (CrystEngKit-ORCA calculation interface)</li><li>OCC 0.9.7 / CrystalClear</li><li>CrystoGen / CrystalGrower kinetic Monte Carlo engine</li><li>CGAspects for morphology inspection</li></ul>
<h2>References</h2>
<ol>
<li>Spackman, P. R.; Walisinghe, A. J.; Anderson, M. W.; Gale, J. D. <i>Chem. Sci.</i> <b>2023</b>, 14, 7192–7207. <a href="https://doi.org/10.1039/D2SC06761G">https://doi.org/10.1039/D2SC06761G</a> (CrystalClear).</li>
<li>Hill, A. R. <i>et al.</i> <i>Chem. Sci.</i> <b>2021</b>, 12, 1126–1146. <a href="https://doi.org/10.1039/D0SC05017B">https://doi.org/10.1039/D0SC05017B</a> (CrystalGrower).</li>
{smd_reference}
</ol>
</body></html>"""
        report_path = run_root / "crystal-habit-summary.html"
        report_path.write_text(report, encoding="utf-8")
        return report_path

    def open_summary_report(self) -> None:
        if not self.current_run_root:
            messagebox.showwarning(APP_TITLE, "No calculation report is available yet.", parent=self)
            return
        report_path = self.current_run_root / "crystal-habit-summary.html"
        if not report_path.is_file() and self.current_config is not None:
            self._write_summary_report(self.current_config, self.current_run_root, self.stage_var.get())
        if report_path.is_file():
            os.startfile(report_path)
        else:
            messagebox.showerror(APP_TITLE, "The summary report could not be created.", parent=self)

    def open_cgaspects(self) -> None:
        exe = self._cgaspects_executable()
        if not exe.is_file():
            messagebox.showerror(APP_TITLE, "CGAspects executable was not found.", parent=self)
            return
        selected = self.solvent_list.curselection()
        xyz = self.final_xyz
        if selected and self.current_run_root and self.current_config:
            solvent = self.solvent_list.get(selected[0])
            xyz = self._saved_morphology(self.current_run_root, self.current_config, solvent)
        if not xyz or not xyz.is_file():
            messagebox.showwarning(APP_TITLE, "No completed CGAspects XYZ file is available for this selection.", parent=self)
            return
        xyz = xyz.resolve()
        try:
            subprocess.Popen([str(exe.resolve())], cwd=str(xyz.parent))
        except OSError as exc:
            messagebox.showerror(APP_TITLE, f"CGAspects could not be opened:\n{exc}", parent=self)
            return

        self.clipboard_clear()
        self.clipboard_append(str(xyz))
        self.log.insert(
            "end", f"\nStarted CGAspects. Use its Open dialog and paste the copied XYZ path:\n{xyz}\n"
        )
        self.log.see("end")

    def prepare_for_parent_close(self) -> bool:
        if self.worker and self.worker.is_alive():
            if not messagebox.askyesno(APP_TITLE, "A calculation is running. Stop it and close?", parent=self):
                return False
            self.stop()
        return True

    def on_close(self) -> None:
        if not self.prepare_for_parent_close():
            return
        if self._owns_host_window:
            self.host_window.destroy()
        else:
            self.destroy()


def main(argv: list[str] | None = None) -> None:
    arguments = list(sys.argv[1:] if argv is None else argv)
    initial_cif = arguments[0] if arguments else None
    CrystalHabitApp(initial_cif=initial_cif).mainloop()


if __name__ == "__main__":
    main()
