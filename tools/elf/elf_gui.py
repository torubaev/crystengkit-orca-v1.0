"""Generate, inspect, slice, and export Electron Localization Function cubes."""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

TOOLS_ROOT = Path(__file__).resolve().parents[1]
if str(TOOLS_ROOT) not in sys.path:
    sys.path.insert(0, str(TOOLS_ROOT))

from shared.multiwfn_locator import find_multiwfn
from shared.pyvista_window import (
    bind_pyvista_controls,
    bring_pyvista_window_to_front,
    copy_pyvista_screenshot_to_clipboard,
    save_pyvista_screenshot,
)
from shared.tk_helpers import load_header_icon
from TD_DFT.td_dft_cube_viewer import _add_molecule, _grid, read_cube

GRID_QUALITY = {"Low": 1, "Medium": 2, "High": 3}
BOHR_TO_ANGSTROM = 0.529177210903
ELF_ICON_PATH = TOOLS_ROOT / "images" / "elf_icon.png"
ABOUT_PURPOSE = (
    "Generate validated Electron Localization Function cubes with Multiwfn and inspect "
    "3D isosurfaces or arbitrary three-atom 2D slices in a dedicated PyVista viewer."
)


def validate_elf_cube(path: Path):
    import numpy as np
    cube = read_cube(str(path))
    values = np.asarray(cube.values, dtype=float)
    if values.size != int(np.prod(cube.dimensions)) or not np.isfinite(values).all():
        raise ValueError("ELF cube is incomplete or contains non-finite values.")
    low, high = float(values.min()), float(values.max())
    if low < -1.0e-5 or high > 1.00001:
        raise ValueError(f"Cube values are inconsistent with ELF (range {low:.6g} to {high:.6g}).")
    return cube


def plane_from_atom_indices(cube, indices):
    """Return plane origin/normal for three distinct, noncollinear 1-based atoms."""
    import numpy as np
    values = [int(value) for value in indices]
    if len(values) != 3 or len(set(values)) != 3:
        raise ValueError("Select three distinct atoms.")
    if min(values) < 1 or max(values) > len(cube.atoms):
        raise ValueError(f"Atom indices must be between 1 and {len(cube.atoms)}.")
    coords = np.asarray([[cube.atoms[i - 1][j] for j in (1, 2, 3)] for i in values])
    normal = np.cross(coords[1] - coords[0], coords[2] - coords[0])
    norm = float(np.linalg.norm(normal))
    scale = max(float(np.linalg.norm(coords[1] - coords[0])),
                float(np.linalg.norm(coords[2] - coords[0])), 1.0)
    if norm < 1.0e-3 * scale * scale:
        raise ValueError("The selected atoms are duplicate or nearly collinear. Select an off-axis third atom.")
    return coords.mean(axis=0), normal / norm, coords


class ToolPanel(ttk.Frame):
    def __init__(self, parent, initial_wavefunction=None, initial_multiwfn=None, embedded=True,
                 generate_wavefunction_callback=None):
        super().__init__(parent, padding=12, style="Panel.TFrame")
        self.embedded = embedded
        self.generate_wavefunction_callback = generate_wavefunction_callback
        self.source = tk.StringVar(value=str(initial_wavefunction or ""))
        self.cube_path = tk.StringVar()
        self.multiwfn = tk.StringVar(value=find_multiwfn(str(initial_multiwfn or "")) or "")
        self.quality = tk.StringVar(value="Medium")
        self.isovalue = tk.DoubleVar(value=0.85)
        self.opacity = tk.DoubleVar(value=0.65)
        self.atom_indices = tk.StringVar(value="")
        self.show_slice_axes = tk.BooleanVar(value=False)
        self.show_atom_labels = tk.BooleanVar(value=True)
        self.show_slice_molecule = tk.BooleanVar(value=True)
        self.scalar_bar_text_color = tk.StringVar(value="White")
        self.status = tk.StringVar(value="Ready")
        self.recent_wavefunctions = []
        self._builder_source = str(initial_wavefunction or "")
        self._manual_source = False
        self._process = None
        self._cube = None
        self._grid = None
        self._plotter = None
        self._mode = "3d"
        self._selected_atoms = []
        self._last_log = ""
        self._viewer_controls = None
        self.header_icon = None
        self.columnconfigure(0, weight=1)
        self.rowconfigure(4 if self.embedded else 5, weight=1)
        self._build_ui()

    def _build_ui(self):
        content_row = 0
        if not self.embedded:
            header = tk.Frame(self, bg="#1e3a5f", padx=14, pady=9)
            header.grid(row=0, column=0, sticky="ew", pady=(0, 8))
            header.columnconfigure(2, weight=1)
            self.header_icon = load_header_icon(ELF_ICON_PATH, max_size=72)
            if self.header_icon is not None:
                tk.Label(header, image=self.header_icon, bg="#1e3a5f", bd=0,
                         highlightthickness=0).grid(row=0, column=0, rowspan=2, padx=(0, 10))
            tk.Label(header, text="Electron Localization Function", bg="#1e3a5f", fg="#ffffff",
                     font=("Segoe UI", 13, "bold")).grid(row=0, column=1, sticky="w")
            tk.Label(header, text="ELF cubes · 3D isosurfaces · 2D plane slices", bg="#1e3a5f",
                     fg="#dbeafe", font=("Segoe UI", 9)).grid(row=1, column=1, sticky="w", pady=(2, 0))
            about = tk.Label(header, text="About", bg="#1e3a5f", fg="#ffffff", cursor="hand2",
                             font=("Segoe UI", 10, "bold"))
            about.grid(row=0, column=3, rowspan=2, sticky="e", padx=(12, 0))
            about.bind("<Button-1>", lambda _event: self.open_about_window())
            content_row = 1

        source = ttk.LabelFrame(self, text="ELF source", padding=8)
        source.grid(row=content_row, column=0, sticky="ew")
        source.columnconfigure(1, weight=1)
        ttk.Label(source, text="Wavefunction").grid(row=0, column=0, sticky="w")
        source_entry = ttk.Combobox(source, textvariable=self.source, values=(), state="normal")
        self.source_combo = source_entry
        source_entry.grid(row=0, column=1, sticky="ew", padx=6)
        source_entry.bind("<FocusOut>", lambda _event: self._mark_manual_source())
        source_entry.bind("<<ComboboxSelected>>", self._select_recent_wavefunction)
        ttk.Button(source, text="Open wavefunction", command=self.open_wavefunction).grid(row=0, column=2)
        ttk.Button(source, text="Generate WFN/WFX", command=self.generate_wfn_wfx).grid(row=0, column=3, padx=(6, 0))
        ttk.Label(source, text="ELF cube").grid(row=1, column=0, sticky="w", pady=(6, 0))
        ttk.Entry(source, textvariable=self.cube_path).grid(row=1, column=1, sticky="ew", padx=6, pady=(6, 0))
        ttk.Button(source, text="Open ELF cube", command=self.open_cube).grid(row=1, column=2, pady=(6, 0))

        calc = ttk.LabelFrame(self, text="Calculation", padding=8)
        calc.grid(row=content_row + 1, column=0, sticky="ew", pady=(8, 0))
        calc.columnconfigure(1, weight=1)
        ttk.Label(calc, text="Multiwfn").grid(row=0, column=0, sticky="w")
        ttk.Entry(calc, textvariable=self.multiwfn).grid(row=0, column=1, sticky="ew", padx=6)
        ttk.Button(calc, text="Browse", command=self.browse_multiwfn).grid(row=0, column=2)
        ttk.Label(calc, text="Grid quality").grid(row=1, column=0, sticky="w", pady=(6, 0))
        ttk.Combobox(calc, textvariable=self.quality, values=list(GRID_QUALITY), state="readonly", width=12).grid(row=1, column=1, sticky="w", padx=6, pady=(6, 0))
        self.generate_button = ttk.Button(calc, text="Generate ELF", style="Primary.TButton", command=self.generate_elf)
        self.generate_button.grid(row=1, column=2, pady=(6, 0))
        self.cancel_button = ttk.Button(calc, text="Cancel", command=self.cancel, state="disabled")
        self.cancel_button.grid(row=1, column=3, padx=(6, 0), pady=(6, 0))

        view = ttk.LabelFrame(self, text="Visualization", padding=8)
        view.grid(row=content_row + 2, column=0, sticky="ew", pady=(8, 0))
        ttk.Label(view, text="ELF isovalue").grid(row=0, column=0)
        ttk.Spinbox(view, from_=0.01, to=1.0, increment=0.01, textvariable=self.isovalue, width=8, command=self.refresh_view).grid(row=0, column=1, padx=5)
        ttk.Label(view, text="Opacity").grid(row=0, column=2)
        ttk.Spinbox(view, from_=0.05, to=1.0, increment=0.05, textvariable=self.opacity, width=8, command=self.refresh_view).grid(row=0, column=3, padx=5)
        ttk.Button(view, text="3D isosurface", command=self.show_3d).grid(row=0, column=4, padx=4)
        ttk.Label(view, text="Plane atoms (1-based)").grid(row=1, column=0, pady=(6, 0))
        ttk.Entry(view, textvariable=self.atom_indices, width=18).grid(row=1, column=1, columnspan=2, sticky="w", pady=(6, 0))
        ttk.Button(view, text="2D plane slice", command=self.show_slice).grid(row=1, column=3, padx=4, pady=(6, 0))
        ttk.Button(view, text="Save PNG", command=self.save_png).grid(row=1, column=4, padx=4, pady=(6, 0))
        ttk.Button(view, text="Copy image", command=self.copy_image).grid(row=1, column=5, padx=4, pady=(6, 0))
        ttk.Button(view, text="Save/copy cube", command=self.save_cube_copy).grid(row=1, column=6, padx=4, pady=(6, 0))
        ttk.Checkbutton(view, text="Show slice axis box", variable=self.show_slice_axes,
                        command=self.refresh_view).grid(row=2, column=0, columnspan=2, sticky="w", pady=(6, 0))
        ttk.Checkbutton(view, text="Show atom labels", variable=self.show_atom_labels,
                        command=self.refresh_view).grid(row=2, column=2, columnspan=2, sticky="w", pady=(6, 0))
        ttk.Label(view, text="Scale text color").grid(row=2, column=4, sticky="e", pady=(6, 0))
        scale_color = ttk.Combobox(view, textvariable=self.scalar_bar_text_color, values=("White", "Black"),
                                   state="readonly", width=8)
        scale_color.grid(row=2, column=5, sticky="w", pady=(6, 0))
        scale_color.bind("<<ComboboxSelected>>", lambda _event: self.refresh_view())
        ttk.Checkbutton(view, text="Show molecule on 2D slice", variable=self.show_slice_molecule,
                        command=self.refresh_view).grid(row=3, column=0, columnspan=3, sticky="w", pady=(4, 0))

        ttk.Label(self, textvariable=self.status).grid(row=content_row + 3, column=0, sticky="ew", pady=(8, 4))
        self.log = tk.Text(self, height=12, wrap="word")
        self.log.grid(row=content_row + 4, column=0, sticky="nsew")
        self._remember_wavefunction(self.source.get())

    def open_about_window(self):
        win = tk.Toplevel(self)
        win.title("About ELF")
        win.transient(self.winfo_toplevel())
        box = ttk.Frame(win, padding=16)
        box.pack(fill="both", expand=True)
        box.columnconfigure(1, weight=1)
        icon = load_header_icon(ELF_ICON_PATH, max_size=144)
        if icon is not None:
            win.about_icon = icon
            ttk.Label(box, image=icon).grid(row=0, column=0, rowspan=4, sticky="n", padx=(0, 16))
        ttk.Label(box, text="Electron Localization Function", font=("Segoe UI", 13, "bold")).grid(
            row=0, column=1, sticky="w"
        )
        ttk.Label(box, text=ABOUT_PURPOSE, justify="left", wraplength=430).grid(
            row=1, column=1, sticky="w", pady=(8, 0)
        )
        ttk.Label(box, text="ELF is dimensionless and normally ranges from 0 to 1.",
                  justify="left", wraplength=430).grid(row=2, column=1, sticky="w", pady=(8, 0))
        ttk.Button(box, text="Close", command=win.destroy).grid(row=3, column=1, sticky="e", pady=(14, 0))

    def _append(self, text):
        self.log.insert("end", str(text).rstrip() + "\n")
        self.log.see("end")

    def _mark_manual_source(self):
        value = self.source.get().strip()
        self._manual_source = bool(value and value != self._builder_source)
        self._remember_wavefunction(value)

    def _remember_wavefunction(self, path):
        value = str(path or "").strip()
        candidate = Path(value).expanduser()
        if candidate.suffix.lower() not in {".wfx", ".wfn"} or not candidate.is_file():
            return
        normalized = os.path.normcase(os.path.abspath(os.path.expanduser(value)))
        existing = [item for item in self.recent_wavefunctions
                    if os.path.normcase(os.path.abspath(os.path.expanduser(item))) != normalized]
        self.recent_wavefunctions = [value, *existing][:7]
        combo = getattr(self, "source_combo", None)
        if combo is not None:
            combo.configure(values=self.recent_wavefunctions)

    def _select_recent_wavefunction(self, _event=None):
        value = self.source.get().strip()
        self._manual_source = bool(value)
        self._remember_wavefunction(value)
        self._adopt_matching_cube(value)

    def set_builder_source(self, path: str) -> None:
        path = str(path or "")
        if not self._manual_source and (not self.source.get() or self.source.get() == self._builder_source):
            self.source.set(path)
            self._remember_wavefunction(path)
            self._adopt_matching_cube(path)
        self._builder_source = path

    def _adopt_matching_cube(self, source):
        if not source:
            return
        candidate = Path(source).with_name(Path(source).stem + "_elf.cub")
        if candidate.is_file():
            self.load_cube(candidate)

    def open_wavefunction(self):
        path = filedialog.askopenfilename(parent=self, title="Open wavefunction", filetypes=[("Wavefunctions", "*.wfx *.wfn"), ("All files", "*.*")])
        if path:
            self._manual_source = True
            self.source.set(path)
            self._remember_wavefunction(path)
            self._adopt_matching_cube(path)

    def open_cube(self):
        path = filedialog.askopenfilename(parent=self, title="Open ELF cube", filetypes=[("Gaussian cube", "*.cub *.cube"), ("All files", "*.*")])
        if path:
            self.load_cube(Path(path))

    def browse_multiwfn(self):
        path = filedialog.askopenfilename(parent=self, title="Select Multiwfn executable", filetypes=[("Executable", "*.exe"), ("All files", "*.*")])
        if path:
            self.multiwfn.set(path)

    def generate_wfn_wfx(self):
        if not callable(self.generate_wavefunction_callback):
            messagebox.showinfo("Generate WFN/WFX", "Open ELF from the Builder to generate WFN/WFX from a completed GBW job.", parent=self)
            return
        result = self.generate_wavefunction_callback()
        if result:
            self.set_builder_source(str(result))

    def _ensure_cube(self):
        path = Path(self.cube_path.get().strip()) if self.cube_path.get().strip() else None
        if path and path.is_file():
            if self._cube is None or self._cube.path != path:
                self.load_cube(path)
            return True
        if messagebox.askyesno("ELF cube is not ready", "ELF cube is not ready. Generate it now?", parent=self):
            self.generate_elf()
        return False

    def generate_elf(self):
        if self._process is not None:
            return
        wavefunction = Path(self.source.get().strip())
        if wavefunction.suffix.lower() not in {".wfn", ".wfx"} or not wavefunction.is_file():
            messagebox.showerror("Generate ELF", "Select an existing .wfx or .wfn wavefunction.", parent=self); return
        executable = Path(self.multiwfn.get().strip())
        if not executable.is_file():
            detected = find_multiwfn(self.multiwfn.get().strip())
            if not detected:
                messagebox.showerror("Generate ELF", "Multiwfn was not found. Select its executable.", parent=self); return
            executable = Path(detected); self.multiwfn.set(str(executable))
        quality = GRID_QUALITY[self.quality.get()]
        output = wavefunction.with_name(wavefunction.stem + "_elf.cub")
        run_dir = wavefunction.parent / f"{wavefunction.stem}_ELF" / time.strftime("run_%Y%m%d_%H%M%S")
        run_dir.mkdir(parents=True, exist_ok=False)
        commands = f"\n5\n9\n{quality}\n2\n0\nq\n"
        (run_dir / "multiwfn_elf_input.txt").write_text(commands, encoding="ascii")
        self.generate_button.configure(state="disabled"); self.cancel_button.configure(state="normal")
        self.status.set(f"Calculating ELF ({self.quality.get()} grid)…")
        self._append(f"Wavefunction: {wavefunction}\nWorking directory: {run_dir}\nOutput: {output}")

        def worker():
            error = None
            try:
                startup = subprocess.STARTUPINFO() if os.name == "nt" else None
                if startup: startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                self._process = subprocess.Popen([str(executable), str(wavefunction)], cwd=run_dir,
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                    startupinfo=startup, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
                stdout, stderr = self._process.communicate(commands)
                (run_dir / "multiwfn_stdout.log").write_text(stdout, encoding="utf-8", errors="replace")
                (run_dir / "multiwfn_stderr.log").write_text(stderr, encoding="utf-8", errors="replace")
                self._last_log = stdout + "\n" + stderr
                if self._process.returncode != 0:
                    raise RuntimeError(f"Multiwfn exited with code {self._process.returncode}. See {run_dir}")
                generated = next((p for p in (run_dir / "output.cub", run_dir / "ELF.cub", run_dir / "elf.cub") if p.is_file()), None)
                if generated is None:
                    cubes = sorted(run_dir.glob("*.cub"), key=lambda p: p.stat().st_mtime, reverse=True)
                    generated = cubes[0] if cubes else None
                if generated is None:
                    raise RuntimeError(f"Multiwfn did not create a cube. See logs in {run_dir}")
                validate_elf_cube(generated)
                shutil.copy2(generated, output)
                validate_elf_cube(output)
            except Exception as exc:
                error = exc
            finally:
                self._process = None
                self.after(0, lambda: self._generation_finished(output, error))
        threading.Thread(target=worker, daemon=True).start()

    def _generation_finished(self, output, error):
        self.generate_button.configure(state="normal"); self.cancel_button.configure(state="disabled")
        if error:
            self.status.set("ELF generation failed or was cancelled")
            self._append(f"ERROR: {error}")
            messagebox.showerror("ELF generation failed", str(error), parent=self); return
        self.load_cube(output); self.status.set(f"ELF cube ready: {output}"); self._append("Validated ELF cube successfully.")
        self.show_3d()

    def cancel(self):
        proc = self._process
        if proc is not None and proc.poll() is None:
            self.status.set("Cancelling ELF generation…")
            proc.terminate()

    def load_cube(self, path: Path):
        self._cube = validate_elf_cube(path)
        self._grid = _grid(self._cube)
        self.cube_path.set(str(path))
        self.status.set(f"Loaded ELF cube: {path} | range {self._cube.values.min():.5f}–{self._cube.values.max():.5f}")

    def _new_plotter(self):
        import pyvista as pv
        if self._plotter is None or bool(getattr(self._plotter, "_closed", False)):
            self._plotter = pv.Plotter(title="CrystEngKit ELF Viewer")
        else:
            self._plotter.clear()
        self._plotter.set_background("white")
        return self._plotter

    def _show_viewer_controls(self):
        if self._viewer_controls is not None and self._viewer_controls.winfo_exists():
            self._viewer_controls.deiconify(); self._viewer_controls.lift(); return
        win = tk.Toplevel(self); self._viewer_controls = win
        win.title("ELF Viewer Controls"); win.attributes("-topmost", True)
        bind_pyvista_controls(win, lambda: self._plotter)
        frame = ttk.Frame(win, padding=10); frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="ELF isovalue").grid(row=0, column=0, sticky="w")
        ttk.Spinbox(frame, from_=0.01, to=1.0, increment=0.01, textvariable=self.isovalue,
                    width=8, command=self.refresh_view).grid(row=0, column=1)
        ttk.Label(frame, text="Opacity").grid(row=1, column=0, sticky="w", pady=5)
        ttk.Spinbox(frame, from_=0.05, to=1.0, increment=0.05, textvariable=self.opacity,
                    width=8, command=self.refresh_view).grid(row=1, column=1, pady=5)
        ttk.Label(frame, text="Plane atoms").grid(row=2, column=0, sticky="w")
        ttk.Entry(frame, textvariable=self.atom_indices, width=16).grid(row=2, column=1)
        ttk.Button(frame, text="3D surface", command=self.show_3d).grid(row=3, column=0, pady=(8,0))
        ttk.Button(frame, text="2D slice", command=self.show_slice).grid(row=3, column=1, pady=(8,0))
        ttk.Button(frame, text="Save PNG", command=self.save_png).grid(row=4, column=0, sticky="ew", pady=(5,0))
        ttk.Button(frame, text="Copy image", command=self.copy_image).grid(row=4, column=1, sticky="ew", pady=(5,0))
        ttk.Checkbutton(frame, text="Show slice axis box", variable=self.show_slice_axes,
                        command=self.refresh_view).grid(row=5, column=0, columnspan=2, sticky="w", pady=(7,0))
        ttk.Checkbutton(frame, text="Show atom labels", variable=self.show_atom_labels,
                        command=self.refresh_view).grid(row=6, column=0, columnspan=2, sticky="w")
        ttk.Checkbutton(frame, text="Show molecule on 2D slice", variable=self.show_slice_molecule,
                        command=self.refresh_view).grid(row=7, column=0, columnspan=2, sticky="w")
        ttk.Label(frame, text="Scale text color").grid(row=8, column=0, sticky="w", pady=(5,0))
        scale_color = ttk.Combobox(frame, textvariable=self.scalar_bar_text_color,
                                   values=("White", "Black"), state="readonly", width=8)
        scale_color.grid(row=8, column=1, sticky="w", pady=(5,0))
        scale_color.bind("<<ComboboxSelected>>", lambda _event: self.refresh_view())

    def show_3d(self):
        if not self._ensure_cube(): return
        value = float(self.isovalue.get()); opacity = float(self.opacity.get())
        if not 0.0 <= value <= 1.0 or not 0.0 < opacity <= 1.0:
            messagebox.showerror("ELF view", "Isovalue must be 0–1 and opacity must be greater than 0 and at most 1.", parent=self); return
        plotter = self._new_plotter(); self._mode = "3d"
        surface = self._grid.contour([value], scalars="values")
        plotter.add_mesh(surface, color="#2563eb", opacity=opacity, name="elf_surface")
        _add_molecule(plotter, self._cube, True, self.show_atom_labels.get())
        plotter.add_text(f"ELF = {value:.2f}", position="upper_left", color="black", font_size=16)
        self._enable_atom_picking(plotter)
        plotter.show(interactive_update=True, auto_close=False)
        self._show_viewer_controls()
        bring_pyvista_window_to_front(plotter)

    def _indices(self):
        try:
            values = [int(x) for x in self.atom_indices.get().replace(",", " ").split()]
        except ValueError as exc:
            raise ValueError("Enter three integer atom indices.") from exc
        if len(values) != 3 or len(set(values)) != 3:
            raise ValueError("Select three distinct atoms.")
        if min(values) < 1 or max(values) > len(self._cube.atoms):
            raise ValueError(f"Atom indices must be between 1 and {len(self._cube.atoms)}.")
        return values

    def show_slice(self):
        if not self._ensure_cube(): return
        try: indices = self._indices()
        except ValueError as exc: messagebox.showerror("ELF plane", str(exc), parent=self); return
        try: origin, normal, coords = plane_from_atom_indices(self._cube, indices)
        except ValueError as exc: messagebox.showerror("ELF plane", str(exc), parent=self); return
        plotter = self._new_plotter(); self._mode = "slice"
        sliced = self._grid.slice(normal=normal, origin=origin)
        slice_opacity = float(self.opacity.get())
        plotter.add_mesh(sliced, scalars="values", cmap="viridis", clim=(0.0,1.0), opacity=slice_opacity,
                         scalar_bar_args={"title":"ELF (0–1)", "color":self.scalar_bar_text_color.get().lower()})
        if self.show_slice_molecule.get():
            _add_molecule(plotter, self._cube, True, self.show_atom_labels.get())
            plotter.add_points(coords, color="#ff00ff", point_size=18, render_points_as_spheres=True)
        plotter.add_text("ELF plane slice · axes in Å", position="upper_left", color="black", font_size=14)
        if self.show_slice_axes.get():
            plotter.show_grid(xtitle="X (Å)", ytitle="Y (Å)", ztitle="Z (Å)")
        plotter.view_vector(tuple(-normal))
        plotter.show(interactive_update=True, auto_close=False); self._show_viewer_controls(); bring_pyvista_window_to_front(plotter)

    def _enable_atom_picking(self, plotter):
        import numpy as np
        coords = np.asarray([[a[1],a[2],a[3]] for a in self._cube.atoms])
        def picked(point):
            if point is None: return
            index = int(np.argmin(np.linalg.norm(coords-np.asarray(point), axis=1))) + 1
            selected = [x for x in self._selected_atoms if x != index] + [index]
            self._selected_atoms = selected[-3:]
            self.atom_indices.set(" ".join(map(str, self._selected_atoms)))
        try: plotter.enable_point_picking(callback=picked, show_message="Pick three atoms for an ELF plane", left_clicking=True, use_picker=True)
        except Exception: pass

    def refresh_view(self):
        if self._plotter is not None and not bool(getattr(self._plotter, "_closed", False)):
            self.show_3d() if self._mode == "3d" else self.show_slice()

    def save_png(self):
        if self._plotter is None or bool(getattr(self._plotter, "_closed", False)):
            messagebox.showerror("Save PNG", "Open a 3D surface or 2D slice first.", parent=self); return
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".png", filetypes=[("PNG image", "*.png")])
        if path: save_pyvista_screenshot(self._plotter, path, "white")

    def copy_image(self):
        if self._plotter is None or bool(getattr(self._plotter, "_closed", False)):
            messagebox.showerror("Copy image", "Open a 3D surface or 2D slice first.", parent=self); return
        try:
            copy_pyvista_screenshot_to_clipboard(self._plotter)
            self.status.set("Current ELF view copied to the clipboard")
        except Exception as exc:
            messagebox.showerror("Copy image", str(exc), parent=self)

    def save_cube_copy(self):
        src = Path(self.cube_path.get().strip())
        if not src.is_file(): messagebox.showerror("Save cube", "No ELF cube is loaded.", parent=self); return
        dst = filedialog.asksaveasfilename(parent=self, initialfile=src.name, defaultextension=".cub", filetypes=[("Gaussian cube", "*.cub")])
        if dst: shutil.copy2(src, dst)

    def get_state(self):
        return {"source":self.source.get(), "cube":self.cube_path.get(), "quality":self.quality.get(),
                "isovalue":self.isovalue.get(), "opacity":self.opacity.get(), "atoms":self.atom_indices.get(),
                "show_slice_axes":self.show_slice_axes.get(), "show_atom_labels":self.show_atom_labels.get(),
                "show_slice_molecule":self.show_slice_molecule.get(),
                "scalar_bar_text_color":self.scalar_bar_text_color.get(),
                "recent_wavefunctions":list(self.recent_wavefunctions),
                "manual_source":self._manual_source}

    def set_state(self, state):
        for key, variable in (("source",self.source),("cube",self.cube_path),("quality",self.quality),("atoms",self.atom_indices)):
            if key in state: variable.set(state[key])
        for key, variable in (("isovalue",self.isovalue),("opacity",self.opacity)):
            if key in state:
                try: variable.set(float(state[key]))
                except (TypeError,ValueError): pass
        for key, variable in (("show_slice_axes", self.show_slice_axes), ("show_atom_labels", self.show_atom_labels),
                              ("show_slice_molecule", self.show_slice_molecule)):
            if key in state: variable.set(bool(state[key]))
        if state.get("scalar_bar_text_color") in {"White", "Black"}:
            self.scalar_bar_text_color.set(state["scalar_bar_text_color"])
        self.recent_wavefunctions = []
        for path in reversed(list(state.get("recent_wavefunctions", []))[-7:]):
            self._remember_wavefunction(path)
        self._remember_wavefunction(self.source.get())
        self._manual_source = bool(state.get("manual_source", False))
        cube = Path(self.cube_path.get())
        if cube.is_file():
            try: self.load_cube(cube)
            except ValueError: pass

    def prepare_for_parent_close(self):
        self.cancel()
        if self._plotter is not None:
            try: self._plotter.close()
            except Exception: pass
        if self._viewer_controls is not None:
            try: self._viewer_controls.destroy()
            except Exception: pass


def main(argv=None):
    parser = argparse.ArgumentParser(description="CrystEngKit ELF viewer")
    parser.add_argument("source", nargs="?", help="WFX/WFN wavefunction or ELF cube")
    args = parser.parse_args(argv)
    root = tk.Tk(); root.title("CrystEngKit ELF")
    source = Path(args.source).resolve() if args.source else None
    panel = ToolPanel(root, initial_wavefunction=str(source) if source and source.suffix.lower() in {".wfx",".wfn"} else None, embedded=False)
    panel.pack(fill="both", expand=True)
    if source and source.suffix.lower() in {".cub",".cube"}: panel.load_cube(source)
    root.protocol("WM_DELETE_WINDOW", lambda: (panel.prepare_for_parent_close(), root.destroy()))
    root.mainloop()


if __name__ == "__main__":
    main()
