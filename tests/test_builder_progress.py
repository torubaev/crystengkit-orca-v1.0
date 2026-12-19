from pathlib import Path
import ast


BUILDER = Path(__file__).resolve().parents[1] / "tools" / "Orca_input" / "orca_input.py"


def test_running_orca_uses_activity_indicator_not_fake_percentage():
    source = BUILDER.read_text(encoding="utf-8")
    assert 'self._set_monitor_activity("ORCA is running; overall completion cannot be estimated")' in source
    assert "self._pulse_monitor_activity()" in source
    assert "self._set_monitor_progress(self._progress_for_orca_stage(stage))" not in source


def test_esp_postprocessing_does_not_block_tk_in_subprocess_run():
    tree = ast.parse(BUILDER.read_text(encoding="utf-8"))
    method = next(
        node for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "run_esp_cube_generation"
    )
    source = ast.unparse(method)
    assert "subprocess.Popen" in source
    assert "self.update()" in source
    assert "subprocess.run" not in source


def test_close_request_can_be_withdrawn_during_postprocessing():
    source = BUILDER.read_text(encoding="utf-8")
    assert '"Post-processing is running"' in source
    assert '"Choose No to withdraw the close request and keep the workflow running."' in source
