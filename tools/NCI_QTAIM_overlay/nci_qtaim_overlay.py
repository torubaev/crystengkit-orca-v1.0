#!/usr/bin/env python3
"""
NCI + QTAIM overlay viewer.

This standalone helper assumes the heavy calculations are already finished:

- NCI cube files already exist, normally RDG and sign(lambda2)rho cubes from NCI Plotter / Multiwfn.
- QTAIM critical-point output already exists, normally a Multiwfn CP text/log/PDB file.
- QTAIM bond-path output may exist, preferably Multiwfn paths.pdb.

The script combines these layers in one PyVista scene:

- molecule
- NCI RDG isosurface colored by sign(lambda2)rho
- QTAIM BCPs
- QTAIM bond paths
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import fnmatch
import sys
import tkinter as tk
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Optional

import numpy as np

try:
    import pyvista as pv
except Exception as exc:
    raise RuntimeError("PyVista is required. Install with: pip install pyvista vtk") from exc


TOOLS_ROOT = Path(__file__).resolve().parents[1]
APP_ROOT = TOOLS_ROOT.parent
if str(TOOLS_ROOT) not in sys.path:
    sys.path.insert(0, str(TOOLS_ROOT))
from app_identity import install_dev_reload_shortcut
from shared.tk_helpers import install_edit_context_menu, keep_entry_end_visible
from shared.pyvista_window import bind_pyvista_controls, bring_pyvista_window_to_front, save_pyvista_screenshot
NCI_MODULE_PATH = TOOLS_ROOT / "NCI_plot" / "nci_plotter.py"
QTAIM_GRAPHICS_SETTINGS_PATH = Path.home() / ".qtaim_graphics_settings.json"
QTAIM_MODULE_CANDIDATES = [
    TOOLS_ROOT / "qtaim-cp" / "qtaim.py",
    TOOLS_ROOT / "qtaim-cp" / "qtaim_cp.py",
    APP_ROOT / "tools" / "qtaim-cp" / "qtaim.py",
]


def load_qtaim_graphics_settings() -> dict:
    try:
        data = json.loads(QTAIM_GRAPHICS_SETTINGS_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def bool_setting(settings: dict, key: str, default: bool) -> bool:
    value = settings.get(key, default)
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return bool(value)


def float_setting(settings: dict, key: str, default: float) -> float:
    try:
        return float(settings.get(key, default))
    except Exception:
        return default


def str_setting(settings: dict, key: str, default: str) -> str:
    value = str(settings.get(key, default))
    return value if value else default


def color_to_rgb01(color: str) -> tuple[float, float, float]:
    """Convert a PyVista/Tk color without making rendering depend on matplotlib."""
    try:
        return tuple(float(value) for value in pv.Color(color).float_rgb)
    except Exception:
        pass
    value = str(color).strip().lstrip("#")
    if len(value) == 6:
        try:
            return tuple(int(value[index:index + 2], 16) / 255.0 for index in (0, 2, 4))
        except ValueError:
            pass
    named = {"yellow": (1.0, 1.0, 0.0), "white": (1.0, 1.0, 1.0), "black": (0.0, 0.0, 0.0)}
    return named.get(str(color).strip().lower(), (1.0, 1.0, 0.0))
MAX_SEARCH_DEPTH = 3
MAX_SEARCH_FILES = 2500
SKIP_DIR_NAMES = {
    ".git",
    "__pycache__",
    ".venv",
    "venv",
    "env",
    "node_modules",
    ".mypy_cache",
    ".pytest_cache",
}

ELEMENT_SYMBOLS = {
    1: "H",
    2: "He",
    3: "Li",
    4: "Be",
    5: "B",
    6: "C",
    7: "N",
    8: "O",
    9: "F",
    10: "Ne",
    11: "Na",
    12: "Mg",
    13: "Al",
    14: "Si",
    15: "P",
    16: "S",
    17: "Cl",
    18: "Ar",
    19: "K",
    20: "Ca",
    21: "Sc",
    22: "Ti",
    23: "V",
    24: "Cr",
    25: "Mn",
    26: "Fe",
    27: "Co",
    28: "Ni",
    29: "Cu",
    30: "Zn",
    31: "Ga",
    32: "Ge",
    33: "As",
    34: "Se",
    35: "Br",
    36: "Kr",
    37: "Rb",
    38: "Sr",
    39: "Y",
    40: "Zr",
    41: "Nb",
    42: "Mo",
    43: "Tc",
    44: "Ru",
    45: "Rh",
    46: "Pd",
    47: "Ag",
    48: "Cd",
    49: "In",
    50: "Sn",
    51: "Sb",
    52: "Te",
    53: "I",
    54: "Xe",
    55: "Cs",
    56: "Ba",
    57: "La",
    58: "Ce",
    59: "Pr",
    60: "Nd",
    61: "Pm",
    62: "Sm",
    63: "Eu",
    64: "Gd",
    65: "Tb",
    66: "Dy",
    67: "Ho",
    68: "Er",
    69: "Tm",
    70: "Yb",
    71: "Lu",
    72: "Hf",
    73: "Ta",
    74: "W",
    75: "Re",
    76: "Os",
    77: "Ir",
    78: "Pt",
    79: "Au",
    80: "Hg",
    81: "Tl",
    82: "Pb",
    83: "Bi",
    84: "Po",
    85: "At",
    86: "Rn",
    87: "Fr",
    88: "Ra",
    89: "Ac",
    90: "Th",
    91: "Pa",
    92: "U",
    93: "Np",
    94: "Pu",
    95: "Am",
    96: "Cm",
}

BUILDER_COVALENT_RADII = {
    "H": 0.31, "He": 0.28, "Li": 1.28, "Be": 0.96, "B": 0.84, "C": 0.76,
    "N": 0.71, "O": 0.66, "F": 0.57, "Ne": 0.58, "Na": 1.66, "Mg": 1.41,
    "Al": 1.21, "Si": 1.11, "P": 1.07, "S": 1.05, "Cl": 1.02, "Ar": 1.06,
    "K": 2.03, "Ca": 1.76, "Sc": 1.70, "Ti": 1.60, "V": 1.53, "Cr": 1.39,
    "Mn": 1.39, "Fe": 1.32, "Co": 1.26, "Ni": 1.24, "Cu": 1.32, "Zn": 1.22,
    "Ga": 1.22, "Ge": 1.20, "As": 1.19, "Se": 1.20, "Br": 1.20, "Kr": 1.16,
    "Rb": 2.20, "Sr": 1.95, "Y": 1.90, "Zr": 1.75, "Nb": 1.64, "Mo": 1.54,
    "Tc": 1.47, "Ru": 1.46, "Rh": 1.42, "Pd": 1.39, "Ag": 1.45, "Cd": 1.44,
    "In": 1.42, "Sn": 1.39, "Sb": 1.39, "Te": 1.38, "I": 1.39, "Xe": 1.40,
    "Cs": 2.44, "Ba": 2.15, "La": 2.07, "Ce": 2.04, "Pr": 2.03, "Nd": 2.01,
    "Pm": 1.99, "Sm": 1.98, "Eu": 1.98, "Gd": 1.96, "Tb": 1.94, "Dy": 1.92,
    "Ho": 1.92, "Er": 1.89, "Tm": 1.90, "Yb": 1.87, "Lu": 1.87, "Hf": 1.75,
    "Ta": 1.70, "W": 1.62, "Re": 1.51, "Os": 1.44, "Ir": 1.41, "Pt": 1.36,
    "Au": 1.36, "Hg": 1.32, "Tl": 1.45, "Pb": 1.46, "Bi": 1.48, "Po": 1.40,
    "At": 1.50, "Rn": 1.50, "Fr": 2.60, "Ra": 2.21, "Ac": 2.15, "Th": 2.06,
    "Pa": 2.00, "U": 1.96, "Np": 1.90, "Pu": 1.87, "Am": 1.80, "Cm": 1.69,
}

BUILDER_COVALENT_RADIUS_VARIANTS = {
    "C_sp3": 0.76,
    "C_sp2": 0.73,
    "C_sp": 0.69,
    "Mn_low_spin": 1.39,
    "Mn_high_spin": 1.61,
    "Fe_low_spin": 1.32,
    "Fe_high_spin": 1.52,
    "Co_low_spin": 1.26,
    "Co_high_spin": 1.50,
}

BUILDER_ATOM_COLORS = {
    "H": "#E8E8E8", "C": "#5F5F5F", "N": "#2B48D8", "O": "#CC0000",
    "F": "#82CC49", "P": "#E67300", "S": "#E6E62B", "Cl": "#1CD91C",
    "Br": "#982626", "I": "#850085", "B": "#EAA6A6", "Si": "#DDB88F",
    "Pd": "#005F78", "Pt": "#BFC0CE", "Ru": "#218282", "Rh": "#097382",
    "Ir": "#154D7B", "Fe": "#CC5D2F", "Co": "#DC8493", "Ni": "#49BF49",
    "Cu": "#B8752F", "Zn": "#7376A2", "Ag": "#B0B0B0", "Au": "#EABB20",
    "Hg": "#A9A9BF", "Li": "#BA75EA", "Na": "#9D55DE", "K": "#833BC2",
    "Mg": "#7ED900", "Ca": "#38E800", "Al": "#AF9999", "Sn": "#5E7575",
    "Pb": "#575961", "Se": "#EA9400", "Te": "#C27000", "Cd": "#EAC781",
    "Ga": "#B28484", "Ge": "#5E8383", "As": "#AD76D0", "Ti": "#AFB2B7",
    "V": "#99999E", "Cr": "#7F8CB7", "Mn": "#8F70B7",
}

CP_COLORS = {
    "(3,-3)": "red",       # nuclear CP
    "(3,-1)": "orange",    # bond CP
    "(3,+1)": "cyan",      # ring CP
    "(3,1)": "cyan",
    "(3,+3)": "magenta",   # cage CP
    "(3,3)": "magenta",
    "unknown": "white",
}
HQ_ATOM_RESOLUTION = 96
HQ_BOND_RESOLUTION = 72
HQ_BACKGROUND_TOP = {
    "white": "#ffffff",
    "black": "#000000",
}

CP_LABELS = {
    "(3,-3)": "NCP",
    "(3,-1)": "BCP",
    "(3,+1)": "RCP",
    "(3,1)": "RCP",
    "(3,+3)": "CCP",
    "(3,3)": "CCP",
    "unknown": "CP",
}


@dataclass
class OverlayInputs:
    rdg_cube: Optional[Path] = None
    signrho_cube: Optional[Path] = None
    wavefunction_file: Optional[Path] = None
    qtaim_cp_file: Optional[Path] = None
    qtaim_path_file: Optional[Path] = None


@dataclass
class FolderInspection:
    inputs: OverlayInputs
    missing: list[str]
    instructions: list[str]


def import_module_from_path(module_name: str, path: Path):
    if not path.is_file():
        raise FileNotFoundError(str(path))
    spec = importlib.util.spec_from_file_location(module_name, str(path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not import module from: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def load_nci_module():
    return import_module_from_path("crystengkit_nci_plotter", NCI_MODULE_PATH)


def load_qtaim_module():
    for path in QTAIM_MODULE_CANDIDATES:
        if path.is_file():
            return import_module_from_path("crystengkit_qtaim_cp", path)
    raise FileNotFoundError(
        "Could not find a QTAIM parser script. Expected one of:\n"
        + "\n".join(str(p) for p in QTAIM_MODULE_CANDIDATES)
    )


def iter_candidate_files(folder: Path, max_depth: int = MAX_SEARCH_DEPTH, max_files: int = MAX_SEARCH_FILES):
    seen = set()
    checked = 0
    queue: list[tuple[Path, int]] = [(folder, 0)]

    while queue:
        current, depth = queue.pop(0)
        try:
            children = list(current.iterdir())
        except Exception:
            continue

        for child in children:
            try:
                if child.is_dir():
                    if depth < max_depth and child.name not in SKIP_DIR_NAMES:
                        queue.append((child, depth + 1))
                    continue
                if not child.is_file():
                    continue
            except Exception:
                continue

            key = str(child.absolute()).lower()
            if key in seen:
                continue
            seen.add(key)
            checked += 1
            if checked > max_files:
                return
            yield child


def iter_output_files(folder: Path, patterns: list[str]):
    lowered_patterns = [p.lower() for p in patterns]
    for path in iter_candidate_files(folder):
        name = path.name.lower()
        if any(fnmatch.fnmatch(name, pattern.lower()) for pattern in lowered_patterns):
            yield path


def detect_nci_cubes(folder: Path) -> tuple[Optional[Path], Optional[Path]]:
    cube_files = list(iter_output_files(folder, ["*.cube", "*.cub"]))
    if not cube_files:
        return None, None

    by_name = {path.name.lower(): path for path in cube_files}
    if "func1.cub" in by_name and "func2.cub" in by_name:
        # Multiwfn NCI convention used in the NCI Plotter: func1 = sign(lambda2)rho, func2 = RDG
        return by_name["func2.cub"], by_name["func1.cub"]

    rdg_candidates = []
    signrho_candidates = []
    for path in cube_files:
        name = path.name.lower()
        if "rdg" in name or "reduced" in name or "grad" in name:
            rdg_candidates.append(path)
        if "sign" in name or "lambda" in name or "lambda2" in name or "rho" in name:
            signrho_candidates.append(path)

    rdg = rdg_candidates[0] if rdg_candidates else None
    signrho = signrho_candidates[0] if signrho_candidates else None
    if rdg and signrho and rdg.resolve() == signrho.resolve():
        signrho = None
    return rdg, signrho


def qtaim_cp_candidate_priority(path: Path, stem: str) -> tuple[int, str]:
    """Prefer property-rich CP data over coordinate-only PDB exports."""
    name = path.name.lower()
    stem_lower = stem.lower()
    if name in {"cpprop.txt", f"{stem_lower}_cpprop.txt"} or "cpprop" in name:
        rank = 0
    elif name == f"{stem_lower}.multiwfn_qtaim.log" or "qtaim" in name:
        rank = 1
    elif path.suffix.lower() in {".txt", ".log", ".out"}:
        rank = 2
    else:
        rank = 3
    return rank, str(path).lower()


def list_qtaim_cp_candidates(folder: Path, stem: str) -> list[Path]:
    patterns = ["*qtaim*.log", "*CP*.txt", "*cp*.txt", "*CP*.pdb", "*cp*.pdb", "*critical*.txt", "*critical*.log"]
    candidates: dict[str, Path] = {}
    for candidate in iter_output_files(folder, patterns):
        if candidate.is_file():
            candidates[str(candidate.resolve()).lower()] = candidate
    return sorted(candidates.values(), key=lambda path: qtaim_cp_candidate_priority(path, stem))


def find_qtaim_cp_file(folder: Path, stem: str) -> Optional[Path]:
    candidates = list_qtaim_cp_candidates(folder, stem)
    return candidates[0] if candidates else None


def find_qtaim_overlay_files(folder: Path, stem: str) -> tuple[Optional[Path], Optional[Path]]:
    """Prefer the two files exported together from QTAIM's visible selection."""
    cp = folder / f"{stem}_qtaim_overlay_cps.tsv"
    paths = folder / f"{stem}_qtaim_overlay_paths.pdb"
    if cp.is_file() and paths.is_file():
        return cp, paths
    return find_qtaim_cp_file(folder, stem), find_qtaim_path_file(folder, stem)


def enrich_cps_with_companion_energies(cps, cp_path: Path, qtaim_module):
    """Fill coordinate-only CP records from a property-rich companion file."""
    if any(getattr(cp, "potential_energy_density", None) is not None for cp in cps):
        return cps, None

    companions = list_qtaim_cp_candidates(cp_path.parent, cp_path.stem)
    for companion in companions:
        try:
            if companion.resolve() == cp_path.resolve():
                continue
            energy_cps = qtaim_module.parse_critical_points_file(companion)
        except Exception:
            continue
        energy_bcps = [
            cp for cp in energy_cps
            if normalize_cp_type(qtaim_module, cp.cp_type) == "(3,-1)"
            and getattr(cp, "potential_energy_density", None) is not None
        ]
        if not energy_bcps:
            continue

        by_index = {cp.index: cp for cp in energy_bcps}
        target_bcps = [cp for cp in cps if normalize_cp_type(qtaim_module, cp.cp_type) == "(3,-1)"]
        matched = 0
        for ordinal, cp in enumerate(target_bcps):
            source = by_index.get(cp.index)
            if source is None and ordinal < len(energy_bcps):
                source = energy_bcps[ordinal]
            if source is None:
                continue
            cp.kinetic_energy_density = source.kinetic_energy_density
            cp.potential_energy_density = source.potential_energy_density
            cp.energy_density = source.energy_density
            matched += 1
        if matched:
            return cps, companion
    return cps, None


def find_qtaim_path_file(folder: Path, stem: str) -> Optional[Path]:
    preferred_names = {
        "paths.pdb",
        "paths.txt",
        "path.pdb",
        "path.txt",
        "bondpaths.pdb",
        "bondpaths.txt",
        f"{stem.lower()}_paths.pdb",
        f"{stem.lower()}_paths.txt",
        f"{stem.lower()}.paths.pdb",
        f"{stem.lower()}.paths.txt",
    }
    for candidate in iter_output_files(folder, ["*.pdb", "*.txt", "*.log", "*.out"]):
        if candidate.name.lower() in preferred_names:
            return candidate

    patterns = ["*path*.pdb", "*Path*.pdb", "*path*.txt", "*Path*.txt", "*bondpath*.pdb", "*BondPath*.pdb", "*bondpath*.txt", "*BondPath*.txt"]
    for pattern in patterns:
        for candidate in sorted(iter_output_files(folder, [pattern])):
            if candidate.is_file() and not candidate.name.lower().endswith("_qtaim_overlay_paths.pdb"):
                return candidate
    return None


def inspect_wavefunction_folder(wavefunction_file: Path) -> FolderInspection:
    wavefunction_file = wavefunction_file.resolve()
    folder = wavefunction_file.parent
    rdg_cube, signrho_cube = detect_nci_cubes(folder)
    qtaim_cp_file, qtaim_path_file = find_qtaim_overlay_files(folder, wavefunction_file.stem)

    inputs = OverlayInputs(
        rdg_cube=rdg_cube,
        signrho_cube=signrho_cube,
        wavefunction_file=wavefunction_file,
        qtaim_cp_file=qtaim_cp_file,
        qtaim_path_file=qtaim_path_file,
    )

    missing: list[str] = []
    instructions: list[str] = []

    if rdg_cube is None or signrho_cube is None:
        missing.append("NCI cube files: RDG cube and sign(lambda2)rho cube")
        instructions.append(
            "Run NCI Plotter for this .wfn/.wfx file and generate the NCI data. "
            "The selected .wfn/.wfx folder, or one of its subfolders, should contain the RDG cube and sign(lambda2)rho cube, commonly func2.cub and func1.cub."
        )

    return FolderInspection(inputs=inputs, missing=missing, instructions=instructions)


def format_inspection_message(wavefunction_file: Path, inspection: FolderInspection) -> str:
    lines = [
        "The overlay cannot be opened yet because some ready NCI/QTAIM output files are missing.",
        "",
        f"Selected wavefunction file:",
        f"{wavefunction_file}",
        "",
        "Missing:",
    ]
    lines.extend(f"- {item}" for item in inspection.missing)
    lines.extend(["", "What to run first:"])
    lines.extend(f"- {item}" for item in inspection.instructions)
    lines.extend(
        [
            "",
            "After these files are generated in the same folder, run this overlay viewer again and select the same .wfn/.wfx file.",
        ]
    )
    return "\n".join(lines)


def make_nci_grid(rdg_cube, signrho_cube):
    if rdg_cube.shape != signrho_cube.shape:
        raise ValueError(f"Cube shape mismatch: RDG {rdg_cube.shape}, sign(lambda2)rho {signrho_cube.shape}")

    spacing = np.array([np.linalg.norm(axis) for axis in rdg_cube.axes], dtype=float)
    if np.any(spacing <= 0):
        raise ValueError("Invalid cube spacing.")

    grid = pv.ImageData()
    grid.dimensions = np.array(rdg_cube.shape) + 1
    grid.origin = tuple(float(x) for x in rdg_cube.origin)
    grid.spacing = tuple(float(x) for x in spacing)
    grid.cell_data["RDG"] = rdg_cube.values.ravel(order="F")
    grid.cell_data["sign(lambda2)rho"] = signrho_cube.values.ravel(order="F")
    return grid.cell_data_to_point_data()


def validated_nci_cube_roles(rdg_cube, signrho_cube, isovalue: float):
    """Correct an accidentally swapped RDG/sign(lambda2)rho cube pair."""
    rdg_values = np.asarray(rdg_cube.values, dtype=float)
    signrho_values = np.asarray(signrho_cube.values, dtype=float)
    rdg_range = (float(np.nanmin(rdg_values)), float(np.nanmax(rdg_values)))
    signrho_range = (float(np.nanmin(signrho_values)), float(np.nanmax(signrho_values)))

    rdg_contains_level = rdg_range[0] <= float(isovalue) <= rdg_range[1]
    signrho_contains_level = signrho_range[0] <= float(isovalue) <= signrho_range[1]
    if not rdg_contains_level and signrho_contains_level:
        print(
            "Corrected swapped NCI cube roles: the supplied sign(lambda2)rho "
            f"cube contains RDG isovalue {isovalue}."
        )
        return signrho_cube, rdg_cube
    return rdg_cube, signrho_cube


def screen_fraction_window_size(width: int, fallback_height: int, fraction: float = 0.80):
    try:
        root = getattr(tk, "_default_root", None)
        if root is not None and root.winfo_exists():
            return width, max(1, int(root.winfo_screenheight() * fraction))
        probe = tk.Tk()
        probe.withdraw()
        height = max(1, int(probe.winfo_screenheight() * fraction))
        probe.destroy()
        return width, height
    except Exception:
        return width, fallback_height


def cylinder_between(p1, p2, radius: float, color: str, opacity: float = 1.0):
    p1 = np.asarray(p1, dtype=float)
    p2 = np.asarray(p2, dtype=float)
    direction = p2 - p1
    length = float(np.linalg.norm(direction))
    if length <= 1e-8:
        return None
    return pv.Cylinder(
        center=tuple((p1 + p2) / 2.0),
        direction=tuple(direction / length),
        radius=radius,
        height=length,
        resolution=HQ_BOND_RESOLUTION,
        capping=True,
    )


def add_mesh_material(plotter, mesh, color: str, opacity: float = 1.0):
    plotter.add_mesh(
        mesh,
        color=color,
        opacity=opacity,
        smooth_shading=True,
        ambient=0.10,
        diffuse=0.82,
        specular=0.55,
        specular_power=45,
    )


def configure_hq_scene_lights(plotter, extent: float) -> None:
    try:
        plotter.remove_all_lights()
    except Exception:
        pass
    try:
        extent = max(float(extent), 1.0)
    except Exception:
        extent = 1.0
    light_specs = [
        ("headlight", None, 0.16),
        ("scene light", (2.6 * extent, -3.4 * extent, 4.2 * extent), 0.95),
        ("scene light", (-3.0 * extent, 2.4 * extent, 3.6 * extent), 0.10),
    ]
    for light_type, position, intensity in light_specs:
        try:
            if light_type in {"headlight", "camera light"}:
                light = pv.Light(light_type=light_type)
            else:
                light = pv.Light(position=position, focal_point=(0.0, 0.0, 0.0), color="white", light_type="scene light")
            light.intensity = intensity
            plotter.add_light(light)
        except Exception:
            pass


def add_molecule(plotter, nci_module, atom_numbers, atom_coords, show_bonds=True, atom_scale=1.0, bond_radius=0.075):
    canonical_layer = getattr(nci_module, "add_nci_molecule_layer", None)
    if callable(canonical_layer):
        canonical_layer(
            plotter,
            atom_numbers,
            atom_coords,
            show_bonds=show_bonds,
            atom_scale=max(0.2, float(atom_scale) / 0.38),
            bond_radius=bond_radius,
        )
        return
    atom_colors = getattr(nci_module, "ATOM_COLORS", {})
    covalent_radii = getattr(nci_module, "COVALENT_RADII", {})

    def atom_color(z: int) -> str:
        return atom_colors.get(int(z), "#E95FA5")

    def bond_end_color(z: int) -> str:
        symbol = ELEMENT_SYMBOLS.get(int(z), "")
        return "#8E8E8E" if symbol in {"C", "H"} else atom_color(z)

    def covalent_radius(z: int) -> float:
        return float(covalent_radii.get(int(z), 0.77))

    def add_nci_molecule_mesh(mesh, color: str) -> None:
        add_safe = getattr(nci_module, "add_mesh_safe", None)
        material = getattr(nci_module, "molecule_material_parameters", None)
        if callable(add_safe) and callable(material):
            add_safe(plotter, mesh, color=color, opacity=1.0, **material())
        else:
            add_mesh_material(plotter, mesh, color=color, opacity=1.0)

    if show_bonds:
        for i in range(len(atom_numbers)):
            for j in range(i + 1, len(atom_numbers)):
                dist = float(np.linalg.norm(atom_coords[i] - atom_coords[j]))
                cutoff = 1.20 * (covalent_radius(atom_numbers[i]) + covalent_radius(atom_numbers[j]))
                if not (0.35 < dist < cutoff):
                    continue
                p1 = np.asarray(atom_coords[i], dtype=float)
                p2 = np.asarray(atom_coords[j], dtype=float)
                mid = (p1 + p2) / 2.0
                for a, b, color in ((p1, mid, bond_end_color(atom_numbers[i])), (mid, p2, bond_end_color(atom_numbers[j]))):
                    cyl = cylinder_between(a, b, radius=bond_radius, color=color)
                    if cyl is not None:
                        add_nci_molecule_mesh(cyl, color)

    for z, coord in zip(atom_numbers, atom_coords):
        scale = max(0.2, float(atom_scale) / 0.38)
        radius = float(np.clip(covalent_radius(int(z)) * 0.42 * scale, 0.16, 0.55))
        sphere = pv.Sphere(
            radius=radius,
            center=tuple(float(x) for x in coord),
            theta_resolution=HQ_ATOM_RESOLUTION,
            phi_resolution=HQ_ATOM_RESOLUTION,
        )
        add_nci_molecule_mesh(sphere, atom_color(int(z)))


def normalize_cp_type(qtaim_module, cp_type: str) -> str:
    normalizer = getattr(qtaim_module, "normalize_cp_type", None)
    if callable(normalizer):
        return normalizer(cp_type)
    text = str(cp_type).replace(" ", "")
    if "3,-1" in text or "BCP" in text.upper():
        return "(3,-1)"
    if "3,+1" in text or "3,1" in text or "RCP" in text.upper():
        return "(3,+1)"
    if "3,+3" in text or "3,3" in text or "CCP" in text.upper():
        return "(3,+3)"
    if "3,-3" in text or "NCP" in text.upper():
        return "(3,-3)"
    return "unknown"


def contrast_text_color(background: str) -> str:
    bg = str(background or "").strip().lower()
    named = {
        "white": "black",
        "lightgray": "black",
        "lightgrey": "black",
        "gray": "white",
        "grey": "white",
        "black": "white",
    }
    if bg in named:
        return named[bg]
    if bg.startswith("#") and len(bg) in {4, 7}:
        try:
            if len(bg) == 4:
                r = int(bg[1] * 2, 16)
                g = int(bg[2] * 2, 16)
                b = int(bg[3] * 2, 16)
            else:
                r = int(bg[1:3], 16)
                g = int(bg[3:5], 16)
                b = int(bg[5:7], 16)
            luminance = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0
            return "black" if luminance > 0.55 else "white"
        except Exception:
            pass
    return "black"


def set_scalar_bar_text_color(plotter, text_color: str, title: Optional[str] = None) -> None:
    try:
        rgb = pv.Color(text_color).float_rgb
        scalar_bars = getattr(plotter, "scalar_bars", {})
        scalar_bar = scalar_bars.get(title) if title else None
        if scalar_bar is None:
            bars = list(scalar_bars.values())
            scalar_bar = bars[0] if bars else None
        if scalar_bar is None:
            return
        for prop in (scalar_bar.GetTitleTextProperty(), scalar_bar.GetLabelTextProperty()):
            prop.SetColor(*rgb)
            prop.BoldOn()
    except Exception:
        pass


def add_qtaim_bcps(
    plotter,
    qtaim_module,
    cps,
    cp_radius: float = 0.16,
    show_labels: bool = True,
    background: str = "white",
    show_ncp: bool = False,
    show_bcp: bool = True,
    show_rcp: bool = False,
    show_ccp: bool = False,
    show_unknown: bool = False,
    cp_colors: Optional[dict[str, str]] = None,
    show_bcp_energy: bool = False,
    cp_energy_unit: str = "kJ/mol",
    prepare_bcp_energy_toggle: bool = False,
    display_state: Optional[dict] = None,
):
    """
    Add QTAIM critical points to the plotter, filtering by type based on visibility flags.
    
    Args:
        plotter: PyVista plotter instance
        qtaim_module: QTAIM module for CP type normalization
        cps: List of CriticalPoint objects
        cp_radius: Radius of CP spheres
        show_labels: Whether to show CP labels
        show_ncp: Show nuclear critical points (3,-3)
        show_bcp: Show bond critical points (3,-1)
        show_rcp: Show ring critical points (3,+1)
        show_ccp: Show cage critical points (3,+3)
        show_unknown: Show unclassified critical points
    
    Returns:
        Count of critical points added
    """
    # Build set of visible CP types
    visible_types = set()
    if show_ncp:
        visible_types.add("(3,-3)")
    if show_bcp:
        visible_types.add("(3,-1)")
    if show_rcp:
        visible_types.add("(3,+1)")
    if show_ccp:
        visible_types.add("(3,+3)")
    if show_unknown:
        visible_types.add("unknown")
    
    if not visible_types:
        # No CP types enabled
        return 0
    
    label_points = []
    label_text = []
    energy_points = []
    energy_text = []
    energy_labels_visible = False
    count = 0
    for cp in cps:
        normalized_type = normalize_cp_type(qtaim_module, cp.cp_type)
        if normalized_type not in visible_types:
            continue
        
        center = (float(cp.x), float(cp.y), float(cp.z))
        sphere = pv.Sphere(radius=cp_radius, center=center, theta_resolution=48, phi_resolution=48)
        
        # Color based on CP type
        color = (cp_colors or CP_COLORS).get(normalized_type, CP_COLORS.get(normalized_type, "white"))
        
        plotter.add_mesh(
            sphere,
            color=color,
            smooth_shading=True,
            ambient=0.75,
            diffuse=0.85,
            specular=0.45,
        )
        count += 1
        if show_labels:
            cp_label = CP_LABELS.get(normalized_type, "CP")
            label_points.append(center)
            label_text.append(f"{cp_label}{cp.index}")
        if (show_bcp_energy or prepare_bcp_energy_toggle) and normalized_type == "(3,-1)":
            energy_label = qtaim_module.format_cp_energy_label(cp, cp_energy_unit)
            if energy_label:
                energy_points.append(center)
                energy_text.append(energy_label)
                energy_labels_visible = True

    label_color = contrast_text_color(background)
    label_shape_color = "black" if label_color == "white" else "white"
    cp_label_actor = None
    if show_labels and label_points:
        cp_label_actor = plotter.add_point_labels(
            label_points,
            label_text,
            font_size=13,
            text_color=label_color,
            shape_color=label_shape_color,
            shape_opacity=0.55,
            always_visible=True,
            name="qtaim_cp_labels",
        )
        force_all_labels = getattr(qtaim_module, "force_place_all_point_labels", None)
        if callable(force_all_labels):
            force_all_labels(cp_label_actor)
    energy_actor = None
    energy_header_actor = None
    unavailable_actor = None
    if energy_labels_visible:
        energy_kwargs = dict(
            font_size=13,
            text_color=label_color,
            shape_color=label_shape_color,
            shape_opacity=0.55,
            always_visible=True,
            name="bcp_energy_labels",
        )
        add_independent = getattr(qtaim_module, "add_independent_point_labels", None)
        if callable(add_independent):
            energy_actor = add_independent(plotter, energy_points, energy_text, **energy_kwargs)
        else:
            energy_actor = plotter.add_point_labels(energy_points, energy_text, **energy_kwargs)
        energy_header_actor = plotter.add_text(
                qtaim_module.BCP_ENERGY_HEADER,
                position="upper_left",
                font_size=10,
                color=label_color,
                name="bcp_energy_header",
            )
    elif show_bcp_energy or prepare_bcp_energy_toggle:
        unavailable_actor = plotter.add_text(
            "BCP energies unavailable: no V(r) values were found in the QTAIM CP data.",
            position="lower_left",
            font_size=10,
            color=contrast_text_color(background),
            name="bcp_energy_unavailable",
        )
    for actor, visible in (
        (cp_label_actor, show_labels and not show_bcp_energy),
        (energy_actor, show_bcp_energy),
        (energy_header_actor, show_bcp_energy),
        (unavailable_actor, show_bcp_energy),
    ):
        if actor is not None:
            try:
                actor.SetVisibility(bool(visible))
            except Exception:
                pass
    if display_state is not None:
        display_state["bcp_energy_available"] = bool(energy_labels_visible)
    return count


def add_bond_paths(
    plotter,
    bond_paths,
    radius: float = 0.055,
    color: str = "yellow",
    width: float = 6.0,
):
    count = 0
    for bp in bond_paths:
        pts = np.asarray(bp.points, dtype=float)
        if pts.ndim != 2 or pts.shape[0] < 2 or pts.shape[1] != 3:
            continue
        line_width = max(1.0, float(width))
        actor = plotter.add_lines(pts, color=color, width=line_width, connected=True)
        try:
            prop = actor.GetProperty()
            prop.SetLighting(False)
            prop.SetRenderLinesAsTubes(False)
            prop.SetLineWidth(line_width)
            prop.SetColor(*color_to_rgb01(color))
        except Exception:
            pass
        count += 1
    return count


def atom_symbol_from_number(atomic_number):
    try:
        return ELEMENT_SYMBOLS.get(int(atomic_number), "")
    except Exception:
        return ""


def normalized_symbol(symbol):
    symbol = str(symbol or "").strip()
    if not symbol:
        return ""
    return symbol[0].upper() + symbol[1:].lower()


def median_pair_distance_scale(source_coords, target_coords):
    ratios = []
    for i in range(len(source_coords)):
        for j in range(i + 1, len(source_coords)):
            sd = float(np.linalg.norm(source_coords[i] - source_coords[j]))
            td = float(np.linalg.norm(target_coords[i] - target_coords[j]))
            if sd > 1e-6 and td > 1e-6:
                ratios.append(td / sd)
    return float(np.median(ratios)) if ratios else 1.0


def greedy_symbol_matches(source_coords, target_coords, source_symbols, target_symbols):
    if Counter(source_symbols) != Counter(target_symbols):
        return None

    scale = median_pair_distance_scale(source_coords, target_coords)
    source_center = np.mean(source_coords, axis=0)
    target_center = np.mean(target_coords, axis=0)
    source_guess = (source_coords - source_center) * scale + target_center

    source_indices = []
    target_indices = []
    for symbol in sorted(set(target_symbols)):
        available = [i for i, item in enumerate(source_symbols) if item == symbol]
        for target_index in [i for i, item in enumerate(target_symbols) if item == symbol]:
            best = min(available, key=lambda i: float(np.linalg.norm(source_guess[i] - target_coords[target_index])))
            available.remove(best)
            source_indices.append(best)
            target_indices.append(target_index)

    return source_coords[source_indices], target_coords[target_indices]


def make_kabsch_transform(source_coords, target_coords):
    source_center = np.mean(source_coords, axis=0)
    target_center = np.mean(target_coords, axis=0)
    source_zero = source_coords - source_center
    target_zero = target_coords - target_center
    denominator = float(np.sum(source_zero * source_zero))
    if denominator < 1e-12:
        return None, math.inf, 1.0

    covariance = source_zero.T @ target_zero
    u_matrix, singular_values, vh_matrix = np.linalg.svd(covariance)
    rotation = vh_matrix.T @ u_matrix.T
    if np.linalg.det(rotation) < 0:
        vh_matrix[-1, :] *= -1
        rotation = vh_matrix.T @ u_matrix.T

    scale = float(np.sum(singular_values) / denominator)
    aligned = (source_coords - source_center) @ rotation * scale + target_center
    rmsd = float(np.sqrt(np.mean(np.sum((aligned - target_coords) ** 2, axis=1))))

    def transform_point(xyz):
        point = np.asarray(xyz, dtype=float)
        transformed = (point - source_center) @ rotation * scale + target_center
        return tuple(float(v) for v in transformed)

    return transform_point, rmsd, scale


def compute_qtaim_to_nci_transform(qtaim_atoms, nci_atom_coords, nci_atom_numbers=None):
    if not qtaim_atoms or len(qtaim_atoms) != len(nci_atom_coords):
        return None

    q_coords = np.array([(a.x, a.y, a.z) for a in qtaim_atoms], dtype=float)
    n_coords = np.array(nci_atom_coords, dtype=float)
    if q_coords.shape != n_coords.shape or q_coords.ndim != 2 or q_coords.shape[1] != 3:
        return None

    q_symbols = [normalized_symbol(getattr(atom, "symbol", "")) for atom in qtaim_atoms]
    n_symbols = [atom_symbol_from_number(number) for number in (nci_atom_numbers or [])]

    source_coords = q_coords
    target_coords = n_coords
    if len(n_symbols) == len(q_symbols) and all(q_symbols) and all(n_symbols):
        if q_symbols != n_symbols:
            matched = greedy_symbol_matches(q_coords, n_coords, q_symbols, n_symbols)
            if matched is not None:
                source_coords, target_coords = matched

    transform_point, rmsd, scale = make_kabsch_transform(source_coords, target_coords)
    if transform_point is None:
        return None

    molecule_extent = float(np.linalg.norm(np.max(n_coords, axis=0) - np.min(n_coords, axis=0)))
    acceptable_rmsd = max(0.25, min(1.0, 0.08 * max(molecule_extent, 1.0)))
    if rmsd > acceptable_rmsd:
        print(
            "QTAIM/NCI atom alignment was not reliable "
            f"(RMSD {rmsd:.3f} A, scale {scale:.4f}); using original QTAIM coordinates."
        )
        return None

    print(f"QTAIM/NCI atom alignment RMSD: {rmsd:.3f} A; scale: {scale:.4f}")
    return transform_point


def transform_cps(cps, transform_point):
    if transform_point is None:
        return cps
    transformed = []
    for cp in cps:
        x, y, z = transform_point((cp.x, cp.y, cp.z))
        cp_type = type(cp)
        try:
            transformed.append(
                cp_type(
                    cp.index,
                    cp.cp_type,
                    x,
                    y,
                    z,
                    getattr(cp, "rho", None),
                    getattr(cp, "laplacian", None),
                    getattr(cp, "ellipticity", None),
                    getattr(cp, "kinetic_energy_density", None),
                    getattr(cp, "potential_energy_density", None),
                    getattr(cp, "energy_density", None),
                )
            )
        except TypeError:
            cp.x, cp.y, cp.z = x, y, z
            transformed.append(cp)
    return transformed


def transform_bond_paths(bond_paths, transform_point):
    if transform_point is None:
        return bond_paths
    transformed = []
    for bp in bond_paths:
        points = [transform_point(point) for point in bp.points]
        bp_type = type(bp)
        try:
            transformed.append(bp_type(bp.index, points, bp.bcp_index, bp.atom1_index, bp.atom2_index, bp.source))
        except TypeError:
            bp.points = points
            transformed.append(bp)
    return transformed


def molecule_bounds(atom_coords, margin=None):
    coords = np.asarray(atom_coords, dtype=float)
    if coords.ndim != 2 or coords.shape[0] == 0 or coords.shape[1] != 3:
        return None
    lower = np.min(coords, axis=0)
    upper = np.max(coords, axis=0)
    extent = float(np.linalg.norm(upper - lower))
    pad = float(margin if margin is not None else max(1.5, 0.20 * max(extent, 1.0)))
    return lower - pad, upper + pad


def point_in_bounds(point, bounds):
    if bounds is None:
        return True
    lower, upper = bounds
    xyz = np.asarray(point, dtype=float)
    return bool(np.all(xyz >= lower) and np.all(xyz <= upper))


def filter_cps_to_molecule(cps, atom_coords):
    bounds = molecule_bounds(atom_coords)
    return [cp for cp in cps if point_in_bounds((cp.x, cp.y, cp.z), bounds)]


def filter_paths_to_molecule(bond_paths, atom_coords):
    bounds = molecule_bounds(atom_coords)
    if bounds is None:
        return bond_paths
    filtered = []
    for path in bond_paths:
        if not path.points:
            continue
        local_points = sum(1 for point in path.points if point_in_bounds(point, bounds))
        local_fraction = local_points / max(len(path.points), 1)
        if local_fraction >= 0.60:
            filtered.append(path)
    return filtered


def choose_coordinate_set(raw_items, transformed_items, atom_coords, filter_func, label):
    raw_near = filter_func(raw_items, atom_coords)
    transformed_near = filter_func(transformed_items, atom_coords)

    raw_score = len(raw_near)
    transformed_score = len(transformed_near)
    if raw_score >= transformed_score:
        if transformed_score and raw_score != transformed_score:
            print(f"Using raw QTAIM {label} coordinates; transformed set had fewer molecule-local items.")
        return raw_near, False

    print(f"Using aligned QTAIM {label} coordinates.")
    return transformed_near, True


QTAIM_SCOPES = ("All", "Intramolecular", "Intermolecular", "Unclassified")


def filter_qtaim_scope(qtaim, cps, paths, atom_numbers, atom_coords, scope):
    atoms = [
        qtaim.Atom(atom_symbol_from_number(number), *coord)
        for number, coord in zip(atom_numbers, atom_coords)
    ]
    fragment_ids = qtaim.molecular_fragment_ids(atoms)
    bcps = [cp for cp in cps if normalize_cp_type(qtaim, cp.cp_type) == "(3,-1)"]
    bcp_coords = np.asarray([(cp.x, cp.y, cp.z) for cp in bcps])

    def ends_at_bcp(path):
        if not path.points or not bcps or not atoms:
            return False
        if path.atom1_index is not None and path.atom2_index is not None:
            return False
        for point in (path.points[0], path.points[-1]):
            bcp_distance = np.linalg.norm(bcp_coords - point, axis=1).min()
            atom_distance = np.linalg.norm(atom_coords - point, axis=1).min()
            if bcp_distance <= 0.08 and bcp_distance < atom_distance:
                return True
        return False

    complete_paths, branches = [], []
    for path in paths:
        (branches if ends_at_bcp(path) else complete_paths).append(path)
    paths = complete_paths + qtaim.stitch_bond_path_fragments_at_bcps(branches, bcps)
    wanted = "unknown" if scope == "Unclassified" else scope.lower()
    cp_scopes = {}
    selected_paths = []
    for path in paths:
        path_scope = "unknown" if ends_at_bcp(path) else qtaim.bond_path_scope(path, atoms, fragment_ids)
        cp = qtaim._bond_path_associated_cp(path, bcps, tolerance=0.08)
        if cp is not None and path_scope != "unknown":
            cp_scopes.setdefault(cp.index, set()).add(path_scope)
        if path_scope == wanted:
            selected_paths.append(path)

    selected_cps = []
    for cp in cps:
        if normalize_cp_type(qtaim, cp.cp_type) != "(3,-1)":
            selected_cps.append(cp)
            continue
        scopes = cp_scopes.get(cp.index, set())
        cp_scope = next(iter(scopes)) if len(scopes) == 1 else "unknown"
        if cp_scope == wanted:
            selected_cps.append(cp)
    return selected_cps, selected_paths


def choose_qtaim_scope(parent):
    dialog = tk.Toplevel(parent)
    dialog.title("NCI + QTAIM display")
    dialog.resizable(False, False)
    frame = ttk.Frame(dialog, padding=12)
    frame.pack()
    ttk.Label(frame, text="BCPs and paths").pack(anchor="w")
    value = tk.StringVar(master=dialog, value="All")
    selector = ttk.Combobox(frame, textvariable=value, values=QTAIM_SCOPES, state="readonly")
    selector.pack(fill="x", pady=(4, 8))
    selection = None

    def accept():
        nonlocal selection
        selection = value.get()
        dialog.destroy()

    ttk.Button(frame, text="Open overlay", command=accept).pack(anchor="e")
    dialog.bind("<Return>", lambda _event: accept())
    dialog.bind("<Escape>", lambda _event: dialog.destroy())
    dialog.wait_visibility()
    dialog.grab_set()
    selector.focus_set()
    parent.wait_window(dialog)
    return selection


def build_overlay(
    inputs: OverlayInputs,
    rdg_isovalue: float = 0.50,
    nci_opacity: float = 0.55,
    clim_min: float = -0.05,
    clim_max: float = 0.05,
    colormap: str = "rainbow",
    show_molecule: bool = True,
    show_nci: bool = True,
    show_cps: bool = True,
    show_paths: bool = True,
    show_labels: bool = True,
    background: str = "white",
    window_size: Optional[tuple[int, int]] = None,
    # QTAIM graphics settings
    show_ncp: bool = False,
    show_bcp: bool = True,
    show_rcp: bool = False,
    show_ccp: bool = False,
    show_unknown: bool = False,
    cp_scale: float = 0.14,
    atom_scale: float = 0.38,
    bond_radius: float = 0.075,
    show_covalent_bonds: bool = True,
    show_bond_paths: bool = True,
    qtaim_scope: str = "All",
    cp_colors: Optional[dict[str, str]] = None,
    bond_path_color: str = "yellow",
    bond_path_width: float = 6.0,
    show_bcp_energy: bool = False,
    cp_energy_unit: str = "kJ/mol",
    save_path: Optional[Path] = None,
    show_window: bool = True,
    parent_window: Optional[tk.Misc] = None,
    camera_position: Optional[tuple] = None,
) -> None:
    nci_module = load_nci_module()
    qtaim_module = load_qtaim_module()

    if inputs.rdg_cube is None or inputs.signrho_cube is None:
        raise ValueError("Both RDG and sign(lambda2)rho cube files are required.")

    rdg_cube = nci_module.CubeParser.parse(Path(inputs.rdg_cube))
    signrho_cube = nci_module.CubeParser.parse(Path(inputs.signrho_cube))
    rdg_cube, signrho_cube = validated_nci_cube_roles(rdg_cube, signrho_cube, rdg_isovalue)

    plotter = pv.Plotter(window_size=window_size or screen_fraction_window_size(1400, 950))
    try:
        atom_bounds = np.asarray(rdg_cube.atom_coords, dtype=float)
        extent = float(np.linalg.norm(np.ptp(atom_bounds, axis=0))) if atom_bounds.size else 1.0
    except Exception:
        extent = 1.0
    nci_module.configure_pyvista_defaults(
        pv, plotter, background=background, extent=extent
    )
    text_color = contrast_text_color(background)

    nci_surface_count = 0
    if show_nci:
        grid = make_nci_grid(rdg_cube, signrho_cube)
        surface = grid.contour(isosurfaces=[float(rdg_isovalue)], scalars="RDG")
        sampled = surface.sample(grid)
        if sampled.n_points == 0:
            rdg_values = np.asarray(rdg_cube.values, dtype=float)
            rdg_min = float(np.nanmin(rdg_values))
            rdg_max = float(np.nanmax(rdg_values))
            raise RuntimeError(
                f"No NCI surface found at RDG isovalue {rdg_isovalue}. "
                f"RDG file: {inputs.rdg_cube}; data range: {rdg_min:g} to {rdg_max:g}. "
                f"sign(lambda2)rho file: {inputs.signrho_cube}."
            )
        plotter.add_mesh(
            sampled,
            scalars="sign(lambda2)rho",
            cmap=colormap,
            clim=[float(clim_min), float(clim_max)],
            opacity=float(nci_opacity),
            smooth_shading=False,
            show_scalar_bar=True,
            scalar_bar_args={
                "title": getattr(nci_module, "NCI_SCALAR_BAR_TITLE", "sign(lambda2)rho"),
                "vertical": True,
                "position_x": 0.86,
                "position_y": 0.15,
                "height": 0.70,
                "width": 0.08,
                "color": text_color,
                "title_font_size": 16,
                "label_font_size": 12,
            },
        )
        set_scalar_bar_text_color(
            plotter,
            text_color,
            getattr(nci_module, "NCI_SCALAR_BAR_TITLE", "sign(lambda2)rho"),
        )
        nci_surface_count = 1

    if show_molecule:
        add_molecule(plotter, nci_module, rdg_cube.atom_numbers, rdg_cube.atom_coords, show_bonds=show_covalent_bonds, atom_scale=atom_scale, bond_radius=bond_radius)

    cp_count = 0
    path_count = 0
    qtaim_display_state = {"bcp_energy_available": False}
    cps = []
    qtaim_transform = None
    use_qtaim_transform = False
    if inputs.wavefunction_file and Path(inputs.wavefunction_file).is_file():
        try:
            qtaim_atoms = qtaim_module.read_atoms(Path(inputs.wavefunction_file))
            qtaim_transform = compute_qtaim_to_nci_transform(
                qtaim_atoms,
                rdg_cube.atom_coords,
                rdg_cube.atom_numbers,
            )
        except Exception:
            qtaim_transform = None

    if inputs.qtaim_cp_file and Path(inputs.qtaim_cp_file).is_file():
        cp_path = Path(inputs.qtaim_cp_file)
        raw_cps = qtaim_module.parse_critical_points_file(cp_path)
        if (show_bcp_energy or (show_window and parent_window is not None)) and not cp_path.name.endswith("_qtaim_overlay_cps.tsv"):
            raw_cps, energy_companion = enrich_cps_with_companion_energies(raw_cps, cp_path, qtaim_module)
            if energy_companion is not None:
                print(f"Loaded BCP energy properties from companion file: {energy_companion}")
        transformed_cps = raw_cps
        if qtaim_transform is not None:
            transformed_cps = transform_cps(raw_cps, qtaim_transform)
        cps, use_qtaim_transform = choose_coordinate_set(
            raw_cps,
            transformed_cps,
            rdg_cube.atom_coords,
            filter_cps_to_molecule,
            "critical-point",
        )
    paths = []
    if ((show_paths and show_bond_paths) or qtaim_scope != "All") and inputs.qtaim_path_file and Path(inputs.qtaim_path_file).is_file():
        path_file = Path(inputs.qtaim_path_file)
        if path_file.name.lower().endswith("_qtaim_overlay_paths.pdb"):
            # The selected set was exported in the same coordinates as the CP table.
            paths = qtaim_module.parse_bond_paths_from_pdb_text(
                path_file.read_text(encoding="utf-8"), source=str(path_file)
            )
            if use_qtaim_transform:
                paths = transform_bond_paths(paths, qtaim_transform)
            paths = filter_paths_to_molecule(paths, rdg_cube.atom_coords)
        else:
            atoms_for_unit = None
            try:
                if inputs.wavefunction_file and Path(inputs.wavefunction_file).is_file():
                    atoms_for_unit = qtaim_module.read_atoms(Path(inputs.wavefunction_file))
            except Exception:
                pass
            raw_paths = qtaim_module.parse_bond_paths_file(
                path_file, atoms=atoms_for_unit, cps=cps if qtaim_scope == "All" else None
            )
            transformed_paths = raw_paths
            if qtaim_transform is not None:
                transformed_paths = transform_bond_paths(raw_paths, qtaim_transform)
            paths, _ = choose_coordinate_set(
                raw_paths, transformed_paths, rdg_cube.atom_coords,
                filter_paths_to_molecule, "bond-path",
            )
    if qtaim_scope != "All":
        cps, paths = filter_qtaim_scope(
            qtaim_module, cps, paths, rdg_cube.atom_numbers, rdg_cube.atom_coords, qtaim_scope
        )
    if show_cps and cps:
        cp_count = add_qtaim_bcps(
            plotter,
            qtaim_module,
            cps,
            cp_radius=cp_scale,
            show_labels=show_labels,
            background=background,
            show_ncp=show_ncp,
            show_bcp=show_bcp,
            show_rcp=show_rcp,
            show_ccp=show_ccp,
            show_unknown=show_unknown,
            cp_colors=cp_colors,
            show_bcp_energy=show_bcp_energy,
            cp_energy_unit=cp_energy_unit,
            prepare_bcp_energy_toggle=show_window and parent_window is not None,
            display_state=qtaim_display_state,
        )
    if show_paths and show_bond_paths and paths:
        path_count = add_bond_paths(
            plotter,
            paths,
            radius=max(0.040, bond_radius * 0.95),
            color=bond_path_color,
            width=bond_path_width,
        )

    plotter.add_text(
        f"Layers: molecule {'on' if show_molecule else 'off'} | NCI {nci_surface_count} | BCPs {cp_count} | paths {path_count}",
        position="lower_left",
        font_size=10,
        color=text_color,
    )
    if camera_position is not None:
        try:
            plotter.camera_position = camera_position
        except Exception:
            plotter.reset_camera()
    else:
        plotter.reset_camera()

    def save_current_view(path: Optional[Path] = None) -> None:
        target = path
        if target is None:
            selected = filedialog.asksaveasfilename(
                title="Save NCI + QTAIM overlay image",
                defaultextension=".png",
                filetypes=[("PNG image", "*.png"), ("JPEG image", "*.jpg *.jpeg"), ("TIFF image", "*.tif *.tiff"), ("All files", "*.*")],
                parent=parent_window if parent_window is not None else None,
            )
            if not selected:
                return
            target = Path(selected)
        try:
            save_pyvista_screenshot(
                plotter,
                str(target),
                background,
                window_size=window_size,
                scale=1,
            )
            print(f"Saved NCI + QTAIM overlay image: {target}")
        except Exception as exc:
            messagebox.showerror("Save image failed", str(exc))

    if save_path is not None:
        save_current_view(Path(save_path))
        if not show_window:
            try:
                plotter.close()
            except Exception:
                pass
            return

    try:
        plotter.add_key_event("s", lambda: save_current_view())
        plotter.add_key_event("S", lambda: save_current_view())
    except Exception:
        pass

    if show_window:
        bring_pyvista_window_to_front(plotter)
        if parent_window is not None:
            plotter.show(title="NCI + QTAIM overlay", interactive_update=True, auto_close=False)
            open_quick_control_window(
                parent_window,
                plotter,
                save_current_view,
                show_bcp_energy=show_bcp_energy,
                show_cp_labels=show_labels,
                bcp_energy_available=bool(qtaim_display_state.get("bcp_energy_available")),
            )
            bring_pyvista_window_to_front(plotter, delay_s=0.05)
        else:
            plotter.show(title="NCI + QTAIM overlay")


def open_quick_control_window(
    parent: tk.Misc,
    plotter,
    save_callback,
    *,
    show_bcp_energy: bool = False,
    show_cp_labels: bool = False,
    bcp_energy_available: bool = False,
) -> None:
    try:
        existing = getattr(parent, "_nci_qtaim_quick_controls", None)
        if existing is not None and existing.winfo_exists():
            existing.lift()
            return
    except Exception:
        pass

    win = tk.Toplevel(parent)
    parent._nci_qtaim_quick_controls = win
    win.title("QTAIM + NCI controls")
    bind_pyvista_controls(win, lambda: plotter)
    win.geometry("390x190")
    win.resizable(False, False)

    box = ttk.Frame(win, padding=12)
    box.pack(fill="both", expand=True)
    ttk.Label(box, text="QTAIM + NCI overlay", font=("Segoe UI", 10, "bold")).grid(row=0, column=0, columnspan=4, sticky="w")
    ttk.Label(box, text="Live PyVista view controls", foreground="#53627a").grid(row=1, column=0, columnspan=4, sticky="w", pady=(2, 10))

    energy_visible = tk.BooleanVar(value=bool(show_bcp_energy))

    def named_actor(name: str):
        try:
            return plotter.renderer.actors.get(name)
        except Exception:
            return None

    def set_visibility(name: str, visible: bool) -> None:
        actor = named_actor(name)
        if actor is not None:
            try:
                actor.SetVisibility(bool(visible))
            except Exception:
                pass

    def toggle_bcp_energies() -> None:
        visible = bool(energy_visible.get())
        set_visibility("bcp_energy_labels", visible)
        set_visibility("bcp_energy_header", visible)
        set_visibility("bcp_energy_unavailable", visible)
        set_visibility("qtaim_cp_labels", bool(show_cp_labels) and not visible)
        try:
            plotter.render()
            bring_pyvista_window_to_front(plotter, delay_s=0.05)
        except Exception:
            pass

    energy_check = ttk.Checkbutton(
        box,
        text="Show BCP energies",
        variable=energy_visible,
        command=toggle_bcp_energies,
    )
    energy_check.grid(row=2, column=0, columnspan=2, sticky="w", pady=(0, 10))
    if not bcp_energy_available:
        energy_check.state(["disabled"])
        ttk.Label(box, text="No V(r) in overlay CP source", foreground="#9a3412").grid(row=2, column=2, columnspan=2, sticky="e", pady=(0, 10))

    def reset_view() -> None:
        try:
            plotter.reset_camera()
            plotter.render()
            bring_pyvista_window_to_front(plotter, delay_s=0.05)
        except Exception as exc:
            messagebox.showerror("Reset view failed", str(exc), parent=win)

    def close_view() -> None:
        try:
            plotter.close()
        except Exception:
            pass
        try:
            win.destroy()
        except Exception:
            pass
        if bool(getattr(parent, "_nci_qtaim_auto_root", False)):
            try:
                parent.destroy()
            except Exception:
                pass

    ttk.Button(box, text="Save image", command=lambda: save_callback()).grid(row=3, column=0, sticky="ew", padx=(0, 6))
    ttk.Button(box, text="Reset view", command=reset_view).grid(row=3, column=1, sticky="ew", padx=(0, 6))
    def lift_controls() -> None:
        try:
            if not win.winfo_exists():
                return
            win.attributes("-topmost", True)
            win.lift()
        except Exception:
            return
        try:
            win.after(1000, lift_controls)
        except Exception:
            pass

    ttk.Button(box, text="Bring front", command=lambda: bring_pyvista_window_to_front(plotter, delay_s=0.05)).grid(row=3, column=2, sticky="ew", padx=(0, 6))
    ttk.Button(box, text="Close", command=close_view).grid(row=3, column=3, sticky="ew")
    for col in range(4):
        box.columnconfigure(col, weight=1)
    ttk.Label(box, text="Shortcut: press S in the PyVista window to save current view.", foreground="#53627a").grid(row=4, column=0, columnspan=4, sticky="w", pady=(12, 0))
    win.protocol("WM_DELETE_WINDOW", close_view)
    try:
        win.lift()
        win.attributes("-topmost", True)
        win.after(1000, lift_controls)
    except Exception:
        pass


class OverlayApp(tk.Tk):
    def __init__(self, initial_folder: Optional[Path] = None):
        super().__init__()
        install_edit_context_menu(self)
        self.title("NCI + QTAIM Overlay Viewer")
        self.geometry(f"980x{max(1, int(self.winfo_screenheight() * 0.80))}")
        qtaim_graphics = load_qtaim_graphics_settings()

        self.rdg_cube = tk.StringVar()
        self.signrho_cube = tk.StringVar()
        self.wavefunction_file = tk.StringVar()
        self.qtaim_cp_file = tk.StringVar()
        self.qtaim_path_file = tk.StringVar()

        self.rdg_isovalue = tk.DoubleVar(value=0.50)
        self.nci_opacity = tk.DoubleVar(value=0.55)
        self.color_min = tk.StringVar(value="-0.05")
        self.color_max = tk.StringVar(value="0.05")
        self.colormap = tk.StringVar(value="rainbow")
        self.background = tk.StringVar(value=str_setting(qtaim_graphics, "background", "white"))

        self.show_molecule = tk.BooleanVar(value=bool_setting(qtaim_graphics, "show_molecule", True))
        self.show_nci = tk.BooleanVar(value=True)
        self.show_cps = tk.BooleanVar(value=True)
        self.show_bond_paths = tk.BooleanVar(value=bool_setting(qtaim_graphics, "show_bond_paths", True))
        self.qtaim_scope = tk.StringVar(value="All")
        self.show_labels = tk.BooleanVar(value=bool_setting(qtaim_graphics, "show_labels", True))
        self.show_bcp_energy = tk.BooleanVar(value=bool_setting(qtaim_graphics, "show_cp_energy", False))
        self.cp_energy_unit = tk.StringVar(value=str_setting(qtaim_graphics, "cp_energy_unit", "kJ/mol"))
        
        # QTAIM-specific CP type visibility
        self.show_ncp = tk.BooleanVar(value=bool_setting(qtaim_graphics, "show_ncp", False))
        self.show_bcp = tk.BooleanVar(value=bool_setting(qtaim_graphics, "show_bcp", True))
        self.show_rcp = tk.BooleanVar(value=bool_setting(qtaim_graphics, "show_rcp", False))
        self.show_ccp = tk.BooleanVar(value=bool_setting(qtaim_graphics, "show_ccp", False))
        self.show_unknown = tk.BooleanVar(value=bool_setting(qtaim_graphics, "show_unknown", False))
        self.show_covalent_bonds = tk.BooleanVar(value=bool_setting(qtaim_graphics, "show_covalent_bonds", True))
        
        # QTAIM-specific size parameters
        self.cp_scale = tk.DoubleVar(value=float_setting(qtaim_graphics, "cp_scale", 0.14))
        self.atom_scale = tk.DoubleVar(value=float_setting(qtaim_graphics, "atom_scale", 0.38))
        self.bond_radius = tk.DoubleVar(value=float_setting(qtaim_graphics, "bond_radius", 0.075))
        self.cp_colors = dict(qtaim_graphics.get("cp_colors") or CP_COLORS)
        self.bond_path_color = str_setting(qtaim_graphics, "bond_path_color", "yellow")
        self.bond_path_width = float_setting(qtaim_graphics, "bond_path_width", 6.0)
        
        self.image_width = tk.IntVar(value=3000)
        self.image_height = tk.IntVar(value=2250)

        self._build()
        if initial_folder:
            self.auto_detect(initial_folder)

    def _build(self):
        host = ttk.Frame(self)
        host.pack(fill="both", expand=True)
        host.rowconfigure(0, weight=1)
        host.columnconfigure(0, weight=1)
        canvas = tk.Canvas(host, highlightthickness=0, borderwidth=0)
        scrollbar = ttk.Scrollbar(host, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        root = ttk.Frame(canvas, padding=12)
        root_window = canvas.create_window((0, 0), window=root, anchor="nw")
        root.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(root_window, width=e.width))
        root.columnconfigure(1, weight=1)

        row = 0
        ttk.Label(root, text="RDG cube:").grid(row=row, column=0, sticky="w", pady=4)
        rdg_entry = ttk.Entry(root, textvariable=self.rdg_cube)
        keep_entry_end_visible(rdg_entry, self.rdg_cube)
        rdg_entry.grid(row=row, column=1, sticky="ew", padx=6)
        ttk.Button(root, text="Browse", command=lambda: self.browse_file(self.rdg_cube, "Select RDG cube")).grid(row=row, column=2)

        row += 1
        ttk.Label(root, text="sign(lambda2)rho cube:").grid(row=row, column=0, sticky="w", pady=4)
        signrho_entry = ttk.Entry(root, textvariable=self.signrho_cube)
        keep_entry_end_visible(signrho_entry, self.signrho_cube)
        signrho_entry.grid(row=row, column=1, sticky="ew", padx=6)
        ttk.Button(root, text="Browse", command=lambda: self.browse_file(self.signrho_cube, "Select sign(lambda2)rho cube")).grid(row=row, column=2)

        row += 1
        ttk.Label(root, text="WFN/WFX file:").grid(row=row, column=0, sticky="w", pady=4)
        wavefunction_entry = ttk.Entry(root, textvariable=self.wavefunction_file)
        keep_entry_end_visible(wavefunction_entry, self.wavefunction_file)
        wavefunction_entry.grid(row=row, column=1, sticky="ew", padx=6)
        ttk.Button(root, text="Browse", command=lambda: self.browse_file(self.wavefunction_file, "Select WFN/WFX file")).grid(row=row, column=2)

        row += 1
        ttk.Label(root, text="QTAIM CP file:").grid(row=row, column=0, sticky="w", pady=4)
        cp_entry = ttk.Entry(root, textvariable=self.qtaim_cp_file)
        keep_entry_end_visible(cp_entry, self.qtaim_cp_file)
        cp_entry.grid(row=row, column=1, sticky="ew", padx=6)
        ttk.Button(root, text="Browse", command=lambda: self.browse_file(self.qtaim_cp_file, "Select QTAIM CP file")).grid(row=row, column=2)

        row += 1
        ttk.Label(root, text="QTAIM paths file:").grid(row=row, column=0, sticky="w", pady=4)
        path_entry = ttk.Entry(root, textvariable=self.qtaim_path_file)
        keep_entry_end_visible(path_entry, self.qtaim_path_file)
        path_entry.grid(row=row, column=1, sticky="ew", padx=6)
        ttk.Button(root, text="Browse", command=lambda: self.browse_file(self.qtaim_path_file, "Select QTAIM paths file")).grid(row=row, column=2)

        row += 1
        auto_frame = ttk.Frame(root)
        auto_frame.grid(row=row, column=0, columnspan=3, sticky="ew", pady=(8, 4))
        ttk.Button(auto_frame, text="Auto-detect from folder", command=self.choose_auto_folder).pack(side="left")

        row += 1
        settings = ttk.LabelFrame(root, text="Display", padding=10)
        settings.grid(row=row, column=0, columnspan=3, sticky="ew", pady=(8, 4))
        for i in range(9):
            settings.columnconfigure(i, weight=1)

        # Main visibility toggles
        ttk.Checkbutton(settings, text="Molecule", variable=self.show_molecule).grid(row=0, column=0, sticky="w")
        ttk.Checkbutton(settings, text="NCI surface", variable=self.show_nci).grid(row=0, column=1, sticky="w")
        ttk.Checkbutton(settings, text="CPs", variable=self.show_cps).grid(row=0, column=2, sticky="w")
        ttk.Checkbutton(settings, text="QTAIM paths", variable=self.show_bond_paths).grid(row=0, column=3, sticky="w")
        ttk.Checkbutton(settings, text="Labels", variable=self.show_labels).grid(row=0, column=4, sticky="w")
        ttk.Checkbutton(settings, text="BCP energies", variable=self.show_bcp_energy).grid(row=0, column=5, sticky="w")

        # CP type selection (only enabled if show_cps is enabled)
        ttk.Label(settings, text="CP types:", font=("Segoe UI", 9, "bold")).grid(row=1, column=0, sticky="w", pady=(8, 0))
        ttk.Checkbutton(settings, text="NCP (3,-3)", variable=self.show_ncp).grid(row=1, column=1, sticky="w", pady=(8, 0))
        ttk.Checkbutton(settings, text="BCP (3,-1)", variable=self.show_bcp).grid(row=1, column=2, sticky="w", pady=(8, 0))
        ttk.Checkbutton(settings, text="RCP (3,+1)", variable=self.show_rcp).grid(row=1, column=3, sticky="w", pady=(8, 0))
        ttk.Checkbutton(settings, text="CCP (3,+3)", variable=self.show_ccp).grid(row=1, column=4, sticky="w", pady=(8, 0))
        ttk.Checkbutton(settings, text="Unknown", variable=self.show_unknown).grid(row=1, column=5, sticky="w", pady=(8, 0))
        ttk.Checkbutton(settings, text="Cov. bonds", variable=self.show_covalent_bonds).grid(row=1, column=6, sticky="w", pady=(8, 0))

        # NCI-specific parameters
        ttk.Label(settings, text="RDG isovalue").grid(row=2, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(settings, textvariable=self.rdg_isovalue, width=10).grid(row=2, column=1, sticky="w", pady=(8, 0))
        ttk.Label(settings, text="NCI opacity").grid(row=2, column=2, sticky="w", pady=(8, 0))
        ttk.Entry(settings, textvariable=self.nci_opacity, width=10).grid(row=2, column=3, sticky="w", pady=(8, 0))

        # Color scale parameters
        ttk.Label(settings, text="Color min").grid(row=3, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(settings, textvariable=self.color_min, width=10).grid(row=3, column=1, sticky="w", pady=(8, 0))
        ttk.Label(settings, text="Color max").grid(row=3, column=2, sticky="w", pady=(8, 0))
        ttk.Entry(settings, textvariable=self.color_max, width=10).grid(row=3, column=3, sticky="w", pady=(8, 0))
        ttk.Label(settings, text="Colormap").grid(row=3, column=4, sticky="w", pady=(8, 0))
        ttk.Combobox(settings, textvariable=self.colormap, values=["bwr", "seismic", "coolwarm", "rainbow", "jet", "viridis"], width=12, state="readonly").grid(row=3, column=5, sticky="w", pady=(8, 0))

        # QTAIM-specific size parameters
        ttk.Label(settings, text="CP size").grid(row=4, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(settings, textvariable=self.cp_scale, width=10).grid(row=4, column=1, sticky="w", pady=(8, 0))
        ttk.Label(settings, text="Atom size").grid(row=4, column=2, sticky="w", pady=(8, 0))
        ttk.Entry(settings, textvariable=self.atom_scale, width=10).grid(row=4, column=3, sticky="w", pady=(8, 0))
        ttk.Label(settings, text="Bond radius").grid(row=4, column=4, sticky="w", pady=(8, 0))
        ttk.Entry(settings, textvariable=self.bond_radius, width=10).grid(row=4, column=5, sticky="w", pady=(8, 0))

        # Image export parameters
        ttk.Label(settings, text="Background").grid(row=5, column=0, sticky="w", pady=(8, 0))
        ttk.Combobox(settings, textvariable=self.background, values=["white", "black"], width=12, state="readonly").grid(row=5, column=1, sticky="w", pady=(8, 0))
        ttk.Label(settings, text="Image width").grid(row=5, column=2, sticky="w", pady=(8, 0))
        ttk.Entry(settings, textvariable=self.image_width, width=10).grid(row=5, column=3, sticky="w", pady=(8, 0))
        ttk.Label(settings, text="Height").grid(row=5, column=4, sticky="w", pady=(8, 0))
        ttk.Entry(settings, textvariable=self.image_height, width=10).grid(row=5, column=5, sticky="w", pady=(8, 0))
        ttk.Label(settings, text="BCPs and paths").grid(row=6, column=0, sticky="w", pady=(8, 0))
        ttk.Combobox(settings, textvariable=self.qtaim_scope, values=QTAIM_SCOPES, state="readonly").grid(
            row=6, column=1, columnspan=3, sticky="w", pady=(8, 0)
        )

        row += 1
        buttons = ttk.Frame(root)
        buttons.grid(row=row, column=0, columnspan=3, sticky="e", pady=(12, 0))
        ttk.Button(buttons, text="Open overlay", command=self.open_overlay).pack(side="right")
        ttk.Button(buttons, text="Save image", command=self.save_overlay_image).pack(side="right", padx=(0, 6))

    def browse_file(self, var: tk.StringVar, title: str):
        path = filedialog.askopenfilename(
            title=title,
            filetypes=[
                ("Supported files", "*.cub *.cube *.txt *.log *.out *.pdb"),
                ("All files", "*.*"),
            ],
        )
        if path:
            var.set(path)

    def choose_auto_folder(self):
        folder = filedialog.askdirectory(title="Select folder with ready NCI/QTAIM outputs")
        if folder:
            self.auto_detect(Path(folder))

    def auto_detect(self, folder: Path):
        rdg, signrho = detect_nci_cubes(folder)
        if rdg:
            self.rdg_cube.set(str(rdg))
        if signrho:
            self.signrho_cube.set(str(signrho))

        for candidate in sorted(iter_output_files(folder, ["*.wfx", "*.wfn"])):
            if candidate.is_file():
                self.wavefunction_file.set(str(candidate))
                break

        cp_file = find_qtaim_cp_file(folder, Path(self.wavefunction_file.get()).stem if self.wavefunction_file.get() else "")
        if cp_file:
            self.qtaim_cp_file.set(str(cp_file))

        path_file = find_qtaim_path_file(folder, Path(self.wavefunction_file.get()).stem if self.wavefunction_file.get() else "")
        if path_file:
            self.qtaim_path_file.set(str(path_file))

    def open_overlay(self):
        try:
            kwargs = self.overlay_build_kwargs()
            kwargs["parent_window"] = self
            build_overlay(**kwargs)
        except Exception as exc:
            messagebox.showerror("Overlay failed", str(exc))

    def overlay_build_kwargs(self) -> dict:
        # QTAIM is the source of truth for shared QTAIM styling. Re-read its
        # live JSON for every render so an already-open overlay does not keep
        # stale colors or line widths after they are changed in QTAIM.
        qtaim_graphics = load_qtaim_graphics_settings()
        self.cp_colors = dict(qtaim_graphics.get("cp_colors") or self.cp_colors)
        self.bond_path_color = str_setting(qtaim_graphics, "bond_path_color", self.bond_path_color)
        self.bond_path_width = float_setting(qtaim_graphics, "bond_path_width", self.bond_path_width)
        self.cp_scale.set(float_setting(qtaim_graphics, "cp_scale", float(self.cp_scale.get())))
        self.atom_scale.set(float_setting(qtaim_graphics, "atom_scale", float(self.atom_scale.get())))
        self.bond_radius.set(float_setting(qtaim_graphics, "bond_radius", float(self.bond_radius.get())))
        self.background.set(str_setting(qtaim_graphics, "background", self.background.get()))
        self.cp_energy_unit.set(str_setting(qtaim_graphics, "cp_energy_unit", self.cp_energy_unit.get()))
        inputs = OverlayInputs(
            rdg_cube=Path(self.rdg_cube.get().strip()) if self.rdg_cube.get().strip() else None,
            signrho_cube=Path(self.signrho_cube.get().strip()) if self.signrho_cube.get().strip() else None,
            wavefunction_file=Path(self.wavefunction_file.get().strip()) if self.wavefunction_file.get().strip() else None,
            qtaim_cp_file=Path(self.qtaim_cp_file.get().strip()) if self.qtaim_cp_file.get().strip() else None,
            qtaim_path_file=Path(self.qtaim_path_file.get().strip()) if self.qtaim_path_file.get().strip() else None,
        )
        return {
            "inputs": inputs,
            "rdg_isovalue": float(self.rdg_isovalue.get()),
            "nci_opacity": float(self.nci_opacity.get()),
            "clim_min": float(self.color_min.get()),
            "clim_max": float(self.color_max.get()),
            "colormap": self.colormap.get(),
            "show_molecule": bool(self.show_molecule.get()),
            "show_nci": bool(self.show_nci.get()),
            "show_cps": bool(self.show_cps.get()),
            "show_bond_paths": bool(self.show_bond_paths.get()),
            "qtaim_scope": self.qtaim_scope.get(),
            "show_labels": bool(self.show_labels.get()),
            "background": self.background.get(),
            "window_size": (int(self.image_width.get()), int(self.image_height.get())),
            "show_ncp": bool(self.show_ncp.get()),
            "show_bcp": bool(self.show_bcp.get()),
            "show_rcp": bool(self.show_rcp.get()),
            "show_ccp": bool(self.show_ccp.get()),
            "show_unknown": bool(self.show_unknown.get()),
            "cp_scale": float(self.cp_scale.get()),
            "atom_scale": float(self.atom_scale.get()),
            "bond_radius": float(self.bond_radius.get()),
            "show_covalent_bonds": bool(self.show_covalent_bonds.get()),
            "show_bcp_energy": bool(self.show_bcp_energy.get()),
            "cp_energy_unit": self.cp_energy_unit.get(),
            "cp_colors": self.cp_colors,
            "bond_path_color": self.bond_path_color,
            "bond_path_width": self.bond_path_width,
        }

    def save_overlay_image(self):
        try:
            selected = filedialog.asksaveasfilename(
                title="Save NCI + QTAIM overlay image",
                defaultextension=".png",
                filetypes=[("PNG image", "*.png"), ("JPEG image", "*.jpg *.jpeg"), ("TIFF image", "*.tif *.tiff"), ("All files", "*.*")],
                parent=self,
            )
            if not selected:
                return
            kwargs = self.overlay_build_kwargs()
            kwargs.update({"save_path": Path(selected), "show_window": False})
            build_overlay(**kwargs)
            messagebox.showinfo("Save image", f"Saved image:\n{selected}", parent=self)
        except Exception as exc:
            messagebox.showerror("Save image failed", str(exc), parent=self)


def parse_args():
    qtaim_graphics = load_qtaim_graphics_settings()
    parser = argparse.ArgumentParser(description="Overlay molecule, NCI surface, QTAIM BCPs, and QTAIM bond paths.")
    parser.add_argument("wavefunction", nargs="?", help="WFN/WFX file. Its folder will be inspected for all required NCI/QTAIM outputs.")
    parser.add_argument("--folder", help="Folder containing ready NCI and QTAIM output files.")
    parser.add_argument("--rdg", help="RDG cube file.")
    parser.add_argument("--signrho", help="sign(lambda2)rho cube file.")
    parser.add_argument("--wfn", help="WFN/WFX file used to align QTAIM coordinates with the NCI molecule.")
    parser.add_argument("--cp", help="QTAIM critical-point text/log/PDB file.")
    parser.add_argument("--paths", help="QTAIM bond-path file, preferably paths.pdb.")
    parser.add_argument("--advanced", action="store_true", help="Open the manual file-selection window.")
    parser.add_argument("--no-gui", action="store_true", help="Open the overlay directly from command-line paths.")
    parser.add_argument("--rdg-isovalue", type=float, default=0.50)
    parser.add_argument("--opacity", type=float, default=0.55)
    parser.add_argument("--color-min", type=float, default=-0.05)
    parser.add_argument("--color-max", type=float, default=0.05)
    parser.add_argument("--colormap", default="rainbow")
    parser.add_argument("--background", default=str_setting(qtaim_graphics, "background", "white"))
    parser.add_argument("--show-molecule", choices=["0", "1"], default="1" if bool_setting(qtaim_graphics, "show_molecule", True) else "0")
    parser.add_argument("--show-nci", choices=["0", "1"], default="1")
    parser.add_argument("--show-cps", "--show-bcps", dest="show_cps", choices=["0", "1"], default="1")
    parser.add_argument("--qtaim-scope", choices=QTAIM_SCOPES)
    parser.add_argument("--show-bond-paths", "--show-paths", dest="show_bond_paths", choices=["0", "1"], default="1" if bool_setting(qtaim_graphics, "show_bond_paths", True) else "0")
    parser.add_argument("--show-labels", choices=["0", "1"], default="1" if bool_setting(qtaim_graphics, "show_labels", True) else "0")
    parser.add_argument("--show-bcp-energy", choices=["0", "1"], default="1" if bool_setting(qtaim_graphics, "show_cp_energy", False) else "0")
    parser.add_argument("--cp-energy-unit", choices=["kJ/mol", "kcal/mol"], default=str_setting(qtaim_graphics, "cp_energy_unit", "kJ/mol"))
    parser.add_argument("--show-ncp", choices=["0", "1"], default="1" if bool_setting(qtaim_graphics, "show_ncp", False) else "0")
    parser.add_argument("--show-bcp", choices=["0", "1"], default="1" if bool_setting(qtaim_graphics, "show_bcp", True) else "0")
    parser.add_argument("--show-rcp", choices=["0", "1"], default="1" if bool_setting(qtaim_graphics, "show_rcp", False) else "0")
    parser.add_argument("--show-ccp", choices=["0", "1"], default="1" if bool_setting(qtaim_graphics, "show_ccp", False) else "0")
    parser.add_argument("--show-unknown", choices=["0", "1"], default="1" if bool_setting(qtaim_graphics, "show_unknown", False) else "0")
    parser.add_argument("--show-covalent-bonds", choices=["0", "1"], default="1" if bool_setting(qtaim_graphics, "show_covalent_bonds", True) else "0")
    parser.add_argument("--atom-scale", type=float, default=float_setting(qtaim_graphics, "atom_scale", 0.38))
    parser.add_argument("--cp-scale", type=float, default=float_setting(qtaim_graphics, "cp_scale", 0.14))
    parser.add_argument("--bond-radius", type=float, default=float_setting(qtaim_graphics, "bond_radius", 0.075))
    parser.add_argument("--image-width", type=int)
    parser.add_argument("--image-height", type=int)
    parser.add_argument(
        "--camera-position", type=float, nargs=9,
        metavar=("PX", "PY", "PZ", "FX", "FY", "FZ", "UX", "UY", "UZ"),
        help="Camera position, focal point, and view-up vector inherited from QTAIM.",
    )
    return parser.parse_args()


def cli_window_size(args) -> Optional[tuple[int, int]]:
    if args.image_width and args.image_height and args.image_width > 0 and args.image_height > 0:
        return (int(args.image_width), int(args.image_height))
    return None


def cli_camera_position(args) -> Optional[tuple]:
    values = getattr(args, "camera_position", None)
    if not values or len(values) != 9:
        return None
    return (tuple(values[0:3]), tuple(values[3:6]), tuple(values[6:9]))


def choose_wavefunction_file() -> Optional[Path]:
    root = tk.Tk()
    root.withdraw()
    path = filedialog.askopenfilename(
        title="Select WFN/WFX file for NCI + QTAIM overlay",
        filetypes=[("Wavefunction files", "*.wfn *.wfx"), ("All files", "*.*")],
    )
    root.destroy()
    return Path(path) if path else None


def run_from_wavefunction(wavefunction_file: Path, args) -> bool:
    if wavefunction_file.suffix.lower() not in {".wfn", ".wfx"}:
        raise ValueError("Select a .wfn or .wfx wavefunction file.")
    if not wavefunction_file.is_file():
        raise FileNotFoundError(str(wavefunction_file))

    inspection = inspect_wavefunction_folder(wavefunction_file)
    if args.rdg:
        inspection.inputs.rdg_cube = Path(args.rdg)
    if args.signrho:
        inspection.inputs.signrho_cube = Path(args.signrho)
    if args.cp:
        inspection.inputs.qtaim_cp_file = Path(args.cp)
    if args.paths:
        inspection.inputs.qtaim_path_file = Path(args.paths)
    if any([args.rdg, args.signrho, args.cp, args.paths]):
        inspection = FolderInspection(
            inputs=inspection.inputs,
            missing=[],
            instructions=[],
        )
        if inspection.inputs.rdg_cube is None or inspection.inputs.signrho_cube is None:
            inspection.missing.append("NCI cube files: RDG cube and sign(lambda2)rho cube")
            inspection.instructions.append(
                "Run NCI Plotter for this .wfn/.wfx file and generate the NCI data."
            )
    if inspection.missing:
        message = format_inspection_message(wavefunction_file, inspection)
        if args.no_gui:
            print(message)
        else:
            root = tk.Tk()
            root.withdraw()
            messagebox.showwarning("Missing overlay files", message)
            root.destroy()
        return False

    qtaim_graphics = load_qtaim_graphics_settings()
    build_kwargs = {
        "inputs": inspection.inputs,
        "rdg_isovalue": args.rdg_isovalue,
        "nci_opacity": args.opacity,
        "clim_min": args.color_min,
        "clim_max": args.color_max,
        "colormap": args.colormap,
        "show_molecule": args.show_molecule == "1",
        "show_nci": args.show_nci == "1",
        "show_cps": args.show_cps == "1",
        "show_paths": args.show_bond_paths == "1",
        "qtaim_scope": args.qtaim_scope or "All",
        "show_labels": args.show_labels == "1",
        "background": args.background,
        "window_size": cli_window_size(args),
        "show_ncp": args.show_ncp == "1",
        "show_bcp": args.show_bcp == "1",
        "show_rcp": args.show_rcp == "1",
        "show_ccp": args.show_ccp == "1",
        "show_unknown": args.show_unknown == "1",
        "cp_scale": float(args.cp_scale),
        "atom_scale": float(args.atom_scale),
        "bond_radius": float(args.bond_radius),
        "show_covalent_bonds": args.show_covalent_bonds == "1",
        "show_bond_paths": args.show_bond_paths == "1",
        "show_bcp_energy": args.show_bcp_energy == "1",
        "cp_energy_unit": args.cp_energy_unit,
        "cp_colors": dict(qtaim_graphics.get("cp_colors") or CP_COLORS),
        "bond_path_color": str_setting(qtaim_graphics, "bond_path_color", "yellow"),
        "bond_path_width": float_setting(qtaim_graphics, "bond_path_width", 6.0),
        "camera_position": cli_camera_position(args),
    }
    if args.no_gui:
        build_overlay(**build_kwargs)
        return True

    root = tk.Tk()
    root.withdraw()
    root._nci_qtaim_auto_root = True
    install_dev_reload_shortcut(root, Path(__file__))
    try:
        if args.qtaim_scope is None:
            scope = choose_qtaim_scope(root)
            if scope is None:
                return False
            build_kwargs["qtaim_scope"] = scope
        build_kwargs["parent_window"] = root
        build_overlay(**build_kwargs)
        root.mainloop()
    finally:
        try:
            root.destroy()
        except Exception:
            pass
    return True


def main():
    args = parse_args()
    folder = Path(args.folder) if args.folder else None

    wavefunction_arg = args.wavefunction or args.wfn
    if wavefunction_arg:
        run_from_wavefunction(Path(wavefunction_arg), args)
        return

    if not args.no_gui and not args.advanced and not any([args.rdg, args.signrho, args.cp, args.paths, args.folder]):
        wavefunction_file = choose_wavefunction_file()
        if wavefunction_file is None:
            return
        run_from_wavefunction(wavefunction_file, args)
        return

    if args.no_gui:
        qtaim_graphics = load_qtaim_graphics_settings()
        inputs = OverlayInputs(
            rdg_cube=Path(args.rdg) if args.rdg else None,
            signrho_cube=Path(args.signrho) if args.signrho else None,
            wavefunction_file=Path(args.wfn) if args.wfn else None,
            qtaim_cp_file=Path(args.cp) if args.cp else None,
            qtaim_path_file=Path(args.paths) if args.paths else None,
        )
        if folder and (inputs.rdg_cube is None or inputs.signrho_cube is None):
            rdg, signrho = detect_nci_cubes(folder)
            inputs.rdg_cube = inputs.rdg_cube or rdg
            inputs.signrho_cube = inputs.signrho_cube or signrho
            if inputs.wavefunction_file is None:
                for candidate in sorted(iter_output_files(folder, ["*.wfx", "*.wfn"])):
                    inputs.wavefunction_file = candidate
                    break
        build_overlay(
            inputs,
            rdg_isovalue=args.rdg_isovalue,
            nci_opacity=args.opacity,
            clim_min=args.color_min,
            clim_max=args.color_max,
            colormap=args.colormap,
            show_molecule=args.show_molecule == "1",
            show_nci=args.show_nci == "1",
            show_cps=args.show_cps == "1",
            show_paths=args.show_bond_paths == "1",
            qtaim_scope=args.qtaim_scope or "All",
            show_labels=args.show_labels == "1",
            background=args.background,
            window_size=cli_window_size(args),
            show_ncp=args.show_ncp == "1",
            show_bcp=args.show_bcp == "1",
            show_rcp=args.show_rcp == "1",
            show_ccp=args.show_ccp == "1",
            show_unknown=args.show_unknown == "1",
            cp_scale=float(args.cp_scale),
            atom_scale=float(args.atom_scale),
            bond_radius=float(args.bond_radius),
            show_covalent_bonds=args.show_covalent_bonds == "1",
            show_bond_paths=args.show_bond_paths == "1",
            show_bcp_energy=args.show_bcp_energy == "1",
            cp_energy_unit=args.cp_energy_unit,
            cp_colors=dict(qtaim_graphics.get("cp_colors") or CP_COLORS),
            bond_path_color=str_setting(qtaim_graphics, "bond_path_color", "yellow"),
            bond_path_width=float_setting(qtaim_graphics, "bond_path_width", 6.0),
            camera_position=cli_camera_position(args),
        )
        return

    app = OverlayApp(initial_folder=folder)
    install_dev_reload_shortcut(app, Path(__file__))
    app.mainloop()


if __name__ == "__main__":
    main()
