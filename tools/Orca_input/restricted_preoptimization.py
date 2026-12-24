"""Harmonically restrained Native xTB pre-optimization for the ORCA Builder."""

import re
import signal
import subprocess
import sys
from pathlib import Path


CONVERGED = "RESTRICTED GEOMETRY CONVERGED"
BOHR_IN_ANGSTROM = 0.529177210903
SPRING = 0.10  # Hartree / bohr**2
GRADIENT_TOLERANCE = 1e-4  # Hartree / bohr


def minimize(orca: str, input_path: Path) -> None:
    import numpy as np
    from scipy.optimize import minimize as optimize

    charge, multiplicity, method = None, None, None
    atoms = []
    for line in input_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("!"):
            method = line.split()[1]
        elif match := re.match(r"\s*\*\s+xyz\s+(-?\d+)\s+(\d+)\s*$", line):
            charge, multiplicity = match.groups()
        elif line.strip() == "*":
            break
        elif charge is not None and line.strip():
            element, *coordinates = line.split()
            atoms.append((element, [float(value) for value in coordinates]))
    native_methods = {"native-xtb1", "native-xtb2", "native-spxtb1", "native-spxtb2"}
    if not atoms or method is None or method.casefold() not in native_methods:
        raise ValueError("Expected a Native xTB input with an inline XYZ geometry.")
    reference = np.asarray([coordinates for _, coordinates in atoms]) / BOHR_IN_ANGSTROM
    if reference.shape != (len(atoms), 3) or not np.isfinite(reference).all():
        raise ValueError("Invalid starting coordinates.")

    work = input_path.parent / (input_path.stem + "_gradient")
    work.mkdir()
    task = work / "gradient.inp"
    log = task.with_suffix(".out")
    result = task.with_suffix(".engrad")
    evaluations = 0

    def xyz(positions):
        return "".join(
            f"{element} {x:.12f} {y:.12f} {z:.12f}\n"
            for (element, _), (x, y, z) in zip(atoms, positions * BOHR_IN_ANGSTROM)
        )

    def objective(flat):
        nonlocal evaluations
        evaluations += 1
        positions = flat.reshape(reference.shape)
        task.write_text(
            f"! {method} EnGrad\n\n* xyz {charge} {multiplicity}\n{xyz(positions)}*\n",
            encoding="utf-8",
        )
        prior = result.stat().st_mtime_ns if result.is_file() else None
        with log.open("w", encoding="utf-8") as stream:
            child = subprocess.Popen([orca, task.name], cwd=work, stdout=stream, stderr=subprocess.STDOUT)
            try:
                code = child.wait()
            finally:
                if child.poll() is None:
                    child.kill()
                    child.wait()
        if (code or not result.is_file() or result.stat().st_mtime_ns == prior
                or "ORCA TERMINATED NORMALLY" not in log.read_text(encoding="utf-8", errors="replace")):
            raise RuntimeError(f"Native xTB energy or gradient calculation failed. See {log}")
        fields = [line.strip() for line in result.read_text().splitlines()
                  if line.strip() and not line.lstrip().startswith("#")]
        if int(fields[0]) != len(atoms) or len(fields) < 2 + flat.size:
            raise ValueError(f"Incomplete or mismatched Native xTB gradient in {result}")
        energy = float(fields[1])
        gradient = np.asarray([float(value) for value in fields[2:2 + flat.size]])
        delta = flat - reference.ravel()
        total = energy + 0.5 * SPRING * (delta @ delta)
        derivative = gradient + SPRING * delta
        if not np.isfinite(total) or not np.isfinite(derivative).all():
            raise ValueError("Native xTB returned a non-finite energy or gradient.")
        print(f"Evaluation {evaluations}: restrained energy {total:.10f} Eh, "
              f"max gradient {np.max(np.abs(derivative)):.3g} Eh/bohr", flush=True)
        return total, derivative

    fit = optimize(objective, reference.ravel(), jac=True, method="L-BFGS-B",
                   options={"gtol": GRADIENT_TOLERANCE, "ftol": 1e-13, "maxiter": 150})
    if not fit.success or np.max(np.abs(fit.jac)) > GRADIENT_TOLERANCE:
        raise RuntimeError(f"Restricted geometry did not converge: {fit.message}")
    positions = fit.x.reshape(reference.shape)
    displacement = np.linalg.norm(positions - reference, axis=1) * BOHR_IN_ANGSTROM
    input_path.with_suffix(".xyz").write_text(
        f"{len(atoms)}\nRestricted geometry\n{xyz(positions)}", encoding="utf-8"
    )
    print(f"Maximum displacement: {max(displacement):.4f} Å", flush=True)
    print(CONVERGED, flush=True)


def stop(_signum, _frame):
    raise KeyboardInterrupt


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, stop)
    try:
        minimize(sys.argv[1], Path(sys.argv[2]))
    except (Exception, KeyboardInterrupt) as error:
        print(f"Restricted geometry stopped: {error}", file=sys.stderr, flush=True)
        sys.exit(1)
