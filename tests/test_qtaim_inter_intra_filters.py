from pathlib import Path
import importlib.util
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
MODULE_PATH = TOOLS / "qtaim-cp" / "qtaim.py"
sys.path.insert(0, str(TOOLS))
spec = importlib.util.spec_from_file_location("qtaim_scope_filters", MODULE_PATH)
qtaim = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = qtaim
spec.loader.exec_module(qtaim)


def _two_fragments():
    return [
        qtaim.Atom("H", 0.00, 0.0, 0.0),
        qtaim.Atom("H", 0.74, 0.0, 0.0),
        qtaim.Atom("H", 5.00, 0.0, 0.0),
        qtaim.Atom("H", 5.74, 0.0, 0.0),
    ]


def test_bcp_scope_separates_inter_and_intramolecular_connections():
    atoms = _two_fragments()
    fragment_ids = qtaim.molecular_fragment_ids(atoms, [(0, 1), (2, 3)])
    intramolecular = qtaim.CriticalPoint(1, "(3,-1)", 0.37, 0.0, 0.0)
    intermolecular = qtaim.CriticalPoint(2, "(3,-1)", 2.87, 0.0, 0.0)

    assert qtaim.bcp_scope(intramolecular, atoms, fragment_ids) == "intramolecular"
    assert qtaim.bcp_scope(intermolecular, atoms, fragment_ids) == "intermolecular"


def test_bond_path_scope_uses_path_endpoints():
    atoms = _two_fragments()
    fragment_ids = qtaim.molecular_fragment_ids(atoms, [(0, 1), (2, 3)])
    intra_path = qtaim.BondPath(1, [(0.0, 0.0, 0.0), (0.74, 0.0, 0.0)])
    inter_path = qtaim.BondPath(2, [(0.74, 0.0, 0.0), (5.0, 0.0, 0.0)])

    assert qtaim.bond_path_scope(intra_path, atoms, fragment_ids) == "intramolecular"
    assert qtaim.bond_path_scope(inter_path, atoms, fragment_ids) == "intermolecular"
    assert qtaim.qtaim_scope_visible("intermolecular", False, True) is False
    assert qtaim.qtaim_scope_visible("intramolecular", False, True) is True


def test_associated_path_scope_overrides_misleading_nearest_atom_bcp_scope():
    atoms = _two_fragments()
    fragment_ids = qtaim.molecular_fragment_ids(atoms, [(0, 1), (2, 3)])
    cp = qtaim.CriticalPoint(9, "(3,-1)", 0.60, 0.0, 0.0)
    path = qtaim.BondPath(
        1,
        [(0.74, 0.0, 0.0), (0.60, 0.0, 0.0), (5.00, 0.0, 0.0)],
        bcp_index=9,
    )

    assert qtaim.bcp_scope(cp, atoms, fragment_ids) == "intramolecular"
    assert qtaim.bcp_scope_map_from_paths([path], [cp], atoms, fragment_ids)[9] == "intermolecular"


def test_both_scope_checkboxes_default_to_enabled():
    source = MODULE_PATH.read_text(encoding="utf-8")
    assert "self.show_intermolecular_bcp_paths = tk.BooleanVar(value=True)" in source
    assert "self.show_intramolecular_bcp_paths = tk.BooleanVar(value=True)" in source


def test_energy_label_mapper_is_forced_to_place_overlapping_labels():
    class Mapper:
        def __init__(self):
            self.place_all = False

        def PlaceAllLabelsOn(self):
            self.place_all = True

    class Actor:
        def __init__(self):
            self.mapper = Mapper()

    actor = Actor()

    assert qtaim.force_place_all_point_labels(actor) is True
    assert actor.mapper.place_all is True


def test_energy_labels_use_independent_actors_to_prevent_batch_culling():
    class Mapper:
        def PlaceAllLabelsOn(self):
            pass

    class Actor:
        mapper = Mapper()

        def __init__(self):
            self.visible = True

        def SetVisibility(self, visible):
            self.visible = bool(visible)

    class Plotter:
        def __init__(self):
            self.calls = []

        def add_point_labels(self, points, labels, **kwargs):
            self.calls.append((points, labels, kwargs))
            return Actor()

    plotter = Plotter()
    group = qtaim.add_independent_point_labels(
        plotter,
        [(0, 0, 0), (0.01, 0, 0)],
        ["-10 kJ/mol", "-11 kJ/mol"],
        always_visible=True,
        name="bcp_energy_labels",
    )

    assert len(plotter.calls) == 2
    assert all(len(points) == len(labels) == 1 for points, labels, _kwargs in plotter.calls)
    assert [kwargs["name"] for _points, _labels, kwargs in plotter.calls] == [
        "bcp_energy_labels_1",
        "bcp_energy_labels_2",
    ]
    group.SetVisibility(False)
    assert all(actor.visible is False for actor in group.actors)


def test_cp_type_checkboxes_explicitly_refresh_and_controls_scroll():
    source = MODULE_PATH.read_text(encoding="utf-8")
    assert "command=self.on_cp_type_filter_changed" in source
    assert 'visible_types.add(normalize_cp_type("(3,+1)"))' in source
    assert 'visible_types.add(normalize_cp_type("(3,+3)"))' in source
    assert 'control_canvas.bind_all("<MouseWheel>", _scroll_controls, add="+")' in source
    assert 'win.after(350' in source


def test_manual_bcp_table_parses_edits_and_preserves_other_properties():
    original = qtaim.CriticalPoint(
        7, "(3,-1)", 1.0, 2.0, 3.0,
        rho=0.02, laplacian=0.04, ellipticity=0.1,
        potential_energy_density=-0.03,
    )

    class FakeText:
        def get(self, *_args):
            return "7\tintermolecular\t-39.382\t0.025\t0.045\t1.5\t2.5\t3.5\n"

    app = object.__new__(qtaim.QTAIMGui)
    app.bcp_manager_text = FakeText()
    app._bcp_manager_original_cps = [original]
    parsed = app._parse_bcp_manager_table()

    assert len(parsed) == 1
    assert (parsed[0].x, parsed[0].y, parsed[0].z) == (1.5, 2.5, 3.5)
    assert parsed[0].rho == 0.025
    assert parsed[0].laplacian == 0.045
    assert parsed[0].ellipticity == 0.1
    assert parsed[0].potential_energy_density == -0.03


def test_manual_bcp_manager_button_and_range_actions_are_wired():
    source = MODULE_PATH.read_text(encoding="utf-8")
    for expected in (
        "Manual BCP management...",
        "Delete selected lines",
        "Apply edited list",
        "Restore all",
        "Remove range",
    ):
        assert expected in source
    assert "place_visualization_windows(win, self.plotter, layout)" in source
    assert source.count("self.apply_edited_bcp_table()") >= 2
    assert 'win.transient(self.winfo_toplevel())' not in source
    assert 'win.attributes("-topmost", True)' in source


def test_manual_bcp_table_shows_same_interaction_energy_unit_as_viewer():
    class Var:
        def __init__(self, value): self.value = value
        def get(self): return self.value

    app = object.__new__(qtaim.QTAIMGui)
    app.atoms = _two_fragments()
    app.cps = [
        qtaim.CriticalPoint(
            2, "(3,-1)", 2.87, 0.0, 0.0,
            rho=0.01, laplacian=0.02, potential_energy_density=-0.03,
        ),
    ]
    app.show_covalent_bcp = Var(False)
    app.show_non_covalent_bcp = Var(True)
    app.show_intermolecular_bcp_paths = Var(True)
    app.show_intramolecular_bcp_paths = Var(True)
    app.cp_energy_unit = Var("kJ/mol")

    lines = app._bcp_manager_lines()

    assert "Interaction energy (kJ/mol, E≈0.5V)" in lines[0]
    assert "-39.382" in lines[1]
    assert lines[1].split("\t")[:3] == ["2", "intermolecular", "-39.382"]


def test_manager_lists_only_bcps_visible_under_current_filters():
    class Var:
        def __init__(self, value): self.value = value
        def get(self): return self.value

    app = object.__new__(qtaim.QTAIMGui)
    app.atoms = _two_fragments()
    app.cps = [
        qtaim.CriticalPoint(1, "(3,-1)", 0.37, 0.0, 0.0, rho=0.20),
        qtaim.CriticalPoint(2, "(3,-1)", 2.87, 0.0, 0.0, rho=0.01),
    ]
    app.show_covalent_bcp = Var(False)
    app.show_non_covalent_bcp = Var(True)
    app.show_intermolecular_bcp_paths = Var(True)
    app.show_intramolecular_bcp_paths = Var(True)

    assert [cp.index for cp in app._visible_bcps_for_management()] == [2]

    app.show_intermolecular_bcp_paths = Var(False)
    assert app._visible_bcps_for_management() == []


def test_overlay_snapshot_uses_only_currently_visible_bcps_and_paths():
    class Var:
        def __init__(self, value): self.value = value
        def get(self): return self.value

    app = object.__new__(qtaim.QTAIMGui)
    app.atoms = _two_fragments()
    app.cps = [
        qtaim.CriticalPoint(1, "(3,-1)", 0.37, 0.0, 0.0, rho=0.20),
        qtaim.CriticalPoint(2, "(3,-1)", 2.87, 0.0, 0.0, rho=0.01),
    ]
    app.bond_paths = [
        qtaim.BondPath(1, [(0.0, 0.0, 0.0), (0.37, 0.0, 0.0), (0.74, 0.0, 0.0)]),
        qtaim.BondPath(2, [(0.74, 0.0, 0.0), (2.87, 0.0, 0.0), (5.0, 0.0, 0.0)]),
    ]
    app.show_covalent_bcp = Var(False)
    app.show_non_covalent_bcp = Var(True)
    app.show_intermolecular_bcp_paths = Var(True)
    app.show_intramolecular_bcp_paths = Var(True)
    app.show_ncp = Var(False)
    app.show_rcp = Var(False)
    app.show_ccp = Var(False)
    app.show_unknown = Var(False)
    app.show_bond_paths = Var(True)
    app.path_display_range = Var("")

    visible_cps = app._visible_cps_for_overlay()
    visible_paths = app._visible_paths_for_overlay(visible_cps)

    assert [cp.index for cp in visible_cps] == [2]
    assert [path.index for path in visible_paths] == [2]


def test_selected_bond_path_pdb_round_trip():
    paths = [qtaim.BondPath(3, [(0.0, 0.0, 0.0), (1.0, 2.0, 3.0)])]
    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / "selected_paths.pdb"
        qtaim.save_bond_paths_pdb(paths, target)
        parsed = qtaim.parse_bond_paths_file(target)
    assert len(parsed) == 1
    assert len(parsed[0].points) == 2
