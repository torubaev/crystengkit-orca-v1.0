# New CrystEngKit tool template

Use this template when creating a CrystEngKit tool. For embedded panels, use [Crystal Habit](crystal_habit/crystal_habit_gui.py) as the UI reference and [USPEX](uspex/uspex_gui.py) as the example for an external executable. The [workspace architecture](../docs/WORKSPACE_ARCHITECTURE.md) explains how Builder pages are mounted and switched.

## Tool panel

Create `tools/<tool_key>/<tool_key>_gui.py`. Use the following starter for a tool that takes geometry from the Builder. Replace the class name and label with the tool's names, then add its inputs and actions.

```python
import tkinter as tk
from tkinter import ttk

from shared.tk_helpers import keep_entry_end_visible


class ToolPanel(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=12, style="Panel.TFrame")
        self.source = tk.StringVar()
        self._builder_source = ""
        self.columnconfigure(0, weight=1)

        setup = ttk.LabelFrame(self, text="Calculation", padding=8)
        setup.grid(row=0, column=0, sticky="ew")
        setup.columnconfigure(1, weight=1)
        ttk.Label(setup, text="Input file").grid(row=0, column=0, sticky="w")
        entry = ttk.Entry(setup, textvariable=self.source)
        entry.grid(row=0, column=1, sticky="ew", padx=(8, 0))
        keep_entry_end_visible(entry, self.source)

    def set_builder_source(self, path: str) -> None:
        """Refresh an inherited input while preserving a manually selected file."""
        if not self.source.get() or self.source.get() == self._builder_source:
            self.source.set(path)
        self._builder_source = path
```

- Inherit the Builder theme and use its ttk controls and field layout. Match the Input Builder's **Run ORCA** palette for primary run actions, including navy `#1e3a5f`, hover `#2a4b75`, and foreground `#f8fafc`.
- Default to the Builder's current geometry when the format makes sense. Validate the format before launching. A periodic crystal and an isolated molecule are different inputs even if both can be displayed by the Builder.
- Keep calculation work off the Tk event loop. Validate before launch, stream progress into the page, disable duplicate starts, and restore controls on success, failure, or cancellation. Reuse the existing process and log pattern from USPEX or Crystal Habit when it fits the backend.
- Add `prepare_for_parent_close()` when a tool owns a live job or unsaved state. Use `get_state()` and `set_state()` for per-geometry UI state when the tool needs persistence.

## Builder registration

In [orca_input.py](Orca_input/orca_input.py), register the toolbar action, page key, display title, and workspace highlight together. Include specialist tools in the Advanced visibility list.

```python
def launch_new_tool(self):
    try:
        key = "new_tool"
        page = self._embedded_tool_page(key)
        panel = self.embedded_tool_controllers.get(key)
        if panel is None or not panel.winfo_exists():
            module = self._load_embedded_tool_module(key, str(DEFAULT_NEW_TOOL_SCRIPT))
            panel = module.ToolPanel(page)
            panel.pack(fill="both", expand=True)
            self.embedded_tool_controllers[key] = panel
            self._restore_workspace_state()
        panel.set_builder_source(self.structure_source_path or self.path_var.get().strip())
        self._show_embedded_workspace(key, "New Tool")
    except (OSError, ValueError, ImportError) as exc:
        messagebox.showerror("New Tool", str(exc), parent=self)
```

Normal navigation uses the Builder's existing Tk window. File pickers and confirmations can use modal dialogs. Tools with a native PyVista viewer follow the existing visualization pattern.

## Executables and verification

- If the tool needs a separately installed executable, add its path to Launcher Settings and settings persistence. Preserve a valid saved path, then search PATH and known installation locations. Use the same discovery on startup and with **Auto-search**. Keep the manual Browse option.
- Add the entry point to the installer's expected project files. Keep calculation outputs in the selected run folder and follow [AGENTS.md](../AGENTS.md) for scratch files. On this Windows workspace, Codex-generated scratch belongs under `C:\UT\CodexScratch`, outside OneDrive.
- Open the tool through the Builder and switch back to Input and back again. Check inherited input, manual overrides, Advanced visibility, and executable discovery. For tools that run jobs, complete a small real calculation and verify its output. Exercise cancellation or a launch failure to verify recovery.
