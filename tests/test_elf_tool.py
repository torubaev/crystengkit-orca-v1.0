from pathlib import Path
import sys

import numpy as np
import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

from elf.elf_gui import plane_from_atom_indices, validate_elf_cube


def write_cube(path, values, atoms=None):
    atoms = atoms or [(6, 0.0, 0.0, 0.0), (1, 1.0, 0.0, 0.0), (1, 0.0, 1.0, 0.0)]
    lines = ["ELF test", "generated", f"{len(atoms)} 0 0 0",
             "2 0.5 0 0", "2 0 0.5 0", "2 0 0 0.5"]
    lines += [f"{z} 0 {x} {y} {zz}" for z, x, y, zz in atoms]
    lines.append(" ".join(str(v) for v in values))
    path.write_text("\n".join(lines), encoding="ascii")


def test_valid_elf_cube_and_plane(tmp_path):
    path = tmp_path / "sample_elf.cub"
    write_cube(path, np.linspace(0, 1, 8))
    cube = validate_elf_cube(path)
    origin, normal, coords = plane_from_atom_indices(cube, [1, 2, 3])
    assert cube.dimensions == (2, 2, 2)
    assert np.isfinite(origin).all() and np.isfinite(normal).all()
    assert coords.shape == (3, 3)


def test_rejects_non_elf_values(tmp_path):
    path = tmp_path / "bad.cub"
    write_cube(path, [0, 0, 0, 0, 0, 0, 0, 1.5])
    with pytest.raises(ValueError, match="inconsistent with ELF"):
        validate_elf_cube(path)


def test_rejects_duplicate_and_collinear_atoms(tmp_path):
    path = tmp_path / "line.cub"
    atoms = [(6, 0, 0, 0), (53, 1, 0, 0), (8, 2, 0, 0)]
    write_cube(path, [0.5] * 8, atoms)
    cube = validate_elf_cube(path)
    with pytest.raises(ValueError, match="distinct"):
        plane_from_atom_indices(cube, [1, 1, 3])
    with pytest.raises(ValueError, match="nearly collinear"):
        plane_from_atom_indices(cube, [1, 2, 3])
