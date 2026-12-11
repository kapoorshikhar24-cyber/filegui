"""
File Path Mapper GUI
====================
Install:   pip install customtkinter
Run:       python file_mapper_gui_ctk.py

After the GUI closes, every variable name you typed becomes
a real Python variable you can use directly — no dict, no indexing.

    open_file_mapper()

    print(Variable_Name)        # C:\\path\\to\\file.txt
    print(VariableName2)        # C:\\path\\to\\other.txt

    with open(Variable_Name) as f:
        content = f.read()
"""

import customtkinter as ctk
from tkinter import filedialog
import os, sys

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

BG         = "#F5C842"
CARD_BG    = "#FFFDE7"
DROP_BG    = "#B2EEF4"
DROP_HOVER = "#8AE5EE"
HEADER_BG  = "#F5C842"
ROW_EVEN   = "#FFFDE7"
ROW_ODD    = "#FFF3C4"
ACCENT     = "#FF3B3B"
ACCENT_HOV = "#CC1F1F"
GREEN      = "#22BB55"
BTN_TEAL   = "#00BCD4"
BTN_TEAL_H = "#0097A7"
DOT_BLUE   = "#4FC3F7"
DOT_GREEN  = "#44DD66"
TEXT       = "#1A1A2E"
MUTED      = "#999977"
BORDER     = "#E0C840"
PURPLE_BDR = "#9B2D8A"

# Tracks previously injected variable names so stale values are cleaned up
_prev_injected: set = set()


def open_file_mapper(title: str = "File Path Mapper"):
    """
    Open the GUI.
    On Close → injects every  VariableName = path  directly into the
    caller's global scope.  Use the variable names as-is after this call.
    """
    global _prev_injected

    # Grab caller's global namespace
    caller_globals = sys._getframe(1).f_globals

    rows: list = []

    # ── Window ───────────────────────────────────────────────────────────
    root = ctk.CTk()
    root.title(title)
    root.configure(fg_color=BG)
    root.resizable(True, True)
    W, H = 700, 520
    root.update_idletasks()
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    root.geometry(f"{W}x{H}+{(sw-W)//2}+{(sh-H)//2}")
    root.minsize(560, 420)

    # ── Card ─────────────────────────────────────────────────────────────
    card = ctk.CTkFrame(root, fg_color=BG,
                        border_color=PURPLE_BDR, border_width=3,
                        corner_radius=16)
    card.pack(padx=16, pady=16, fill="both", expand=True)

    inner = ctk.CTkFrame(card, fg_color=BG, corner_radius=0)
    inner.pack(padx=14, pady=14, fill="both", expand=True)

    # ── Drop Zone ────────────────────────────────────────────────────────
    drop_frame = ctk.CTkFrame(inner, fg_color=DROP_BG,
                              border_color="#44CCCC", border_width=2,
                              corner_radius=12, height=130)
    drop_frame.pack(fill="x", pady=(0, 10))
    drop_frame.pack_propagate(False)

    ctk.CTkLabel(drop_frame, text="↑",
                 font=ctk.CTkFont(size=22, weight="bold"),
                 text_color="#1A8A8A",
                 fg_color="transparent").place(relx=0.5, rely=0.26, anchor="center")

    drop_lbl = ctk.CTkLabel(drop_frame,
                            text="Drag and Drop  /  Click to Browse",
                            font=ctk.CTkFont(size=14, weight="bold"),
                            text_color="#1A6A6A", fg_color="transparent",
                            cursor="hand2")
    drop_lbl.place(relx=0.5, rely=0.54, anchor="center")

    drop_hint = ctk.CTkLabel(drop_frame,
                             text="Click anywhere here to pick a file",
                             font=ctk.CTkFont(size=10),
                             text_color="#44AAAA", fg_color="transparent")
    drop_hint.place(relx=0.5, rely=0.76, anchor="center")

    # ── List panel ───────────────────────────────────────────────────────
    list_card = ctk.CTkFrame(inner, fg_color=CARD_BG,
                             border_color=BORDER, border_width=1,
                             corner_radius=10)
    list_card.pack(fill="both", expand=True)

    # Header
    hdr = ctk.CTkFrame(list_card, fg_color=HEADER_BG,
                       corner_radius=0, height=38)
    hdr.pack(fill="x")
    hdr.pack_propagate(False)

    for txt, pad in [("Variable Name", 12), ("File Path", 80), ("Action", 60)]:
        ctk.CTkLabel(hdr, text=txt,
                     font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=TEXT, fg_color="transparent",
                     anchor="w").pack(side="left", padx=(pad, 0))

    add_folder_btn = ctk.CTkButton(hdr, text="Add Folder",
                                   width=92, height=26,
                                   fg_color=BTN_TEAL, hover_color=BTN_TEAL_H,
                                   font=ctk.CTkFont(size=11, weight="bold"),
                                   text_color="white", corner_radius=13)
    add_folder_btn.pack(side="right", padx=(4, 10))

    add_file_btn = ctk.CTkButton(hdr, text="Add File",
                                 width=80, height=26,
                                 fg_color=BTN_TEAL, hover_color=BTN_TEAL_H,
                                 font=ctk.CTkFont(size=11, weight="bold"),
                                 text_color="white", corner_radius=13)
    add_file_btn.pack(side="right", padx=(4, 4))

    scroll = ctk.CTkScrollableFrame(list_card, fg_color=CARD_BG, corner_radius=0)
    scroll.pack(fill="both", expand=True)

    # ── Row helpers ──────────────────────────────────────────────────────
    def _row_bg(i):
        return ROW_EVEN if i % 2 == 0 else ROW_ODD

    def _refresh_colors():
        for i, r in enumerate(rows):
            bg = _row_bg(i)
            r["frame"].configure(fg_color=bg)
            r["var_entry"].configure(fg_color=bg)
            r["path_lbl"].configure(fg_color=bg)

    def _apply_path(path, pv, lbl, dl, rd):
        """Save clean path and update display."""
        clean = path.replace("/", "\\")   # ensure backslashes on Windows
        rd["path"] = clean
        pv.set(clean)                     # show clean path in GUI row
        lbl.configure(text_color=TEXT)
        dl.configure(text_color=DOT_BLUE)
        root.clipboard_clear()
        root.clipboard_append(clean)

    def _add_row(var_name="", path="", is_folder=False):
        idx = len(rows)
        bg  = _row_bg(idx)

        row_frame = ctk.CTkFrame(scroll, fg_color=bg,
                                 corner_radius=0, height=40)
        row_frame.pack(fill="x", padx=0, pady=1)
        row_frame.pack_propagate(False)

        # Editable variable name
        default_name = var_name or f"Variable_Name{idx+1 if idx > 0 else ''}"
        var_entry = ctk.CTkEntry(
            row_frame,
            font=ctk.CTkFont(family="Courier New", size=11, weight="bold"),
            fg_color=bg, text_color=TEXT,
            border_width=0, corner_radius=4,
            width=150, height=28)
        var_entry.insert(0, default_name)
        var_entry.pack(side="left", padx=(10, 4), pady=6)

        # Path display
        path_var = ctk.StringVar(value=path if path else "No file selected")
        path_lbl = ctk.CTkLabel(
            row_frame, textvariable=path_var,
            font=ctk.CTkFont(family="Courier New", size=10),
            text_color=MUTED if not path else TEXT,
            fg_color=bg, anchor="w", width=178)
        path_lbl.pack(side="left", padx=(0, 4))

        # ✕ Remove
        x_btn = ctk.CTkButton(
            row_frame, text="✕", width=26, height=26,
            fg_color="transparent", text_color="#666",
            hover_color="#FFD0D0",
            font=ctk.CTkFont(size=11, weight="bold"),
            corner_radius=13)
        x_btn.pack(side="right", padx=(2, 8))

        # + Add row
        plus_btn = ctk.CTkButton(
            row_frame, text="+", width=26, height=26,
            fg_color=BG, text_color=TEXT, hover_color="#FFD700",
            font=ctk.CTkFont(size=14, weight="bold"),
            border_color=BORDER, border_width=1, corner_radius=13)
        plus_btn.pack(side="right", padx=(2, 4))

        # Status dot
        dot_lbl = ctk.CTkLabel(
            row_frame, text="●", font=ctk.CTkFont(size=13),
            text_color=DOT_BLUE, fg_color="transparent", width=18)
        dot_lbl.pack(side="right", padx=(2, 4))

        # Clean file
        clean_btn = ctk.CTkButton(
            row_frame, text="Clean file", width=82, height=28,
            fg_color=ACCENT, hover_color=ACCENT_HOV,
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="white", corner_radius=14)
        clean_btn.pack(side="right", padx=(4, 6))

        row_data = {
            "frame":     row_frame,
            "var_entry": var_entry,
            "path_var":  path_var,
            "path_lbl":  path_lbl,
            "dot_lbl":   dot_lbl,
            "path":      path,        # ← clean path string, updated on pick
        }
        rows.append(row_data)

        def _pick_file(rd=row_data, pv=path_var, lbl=path_lbl, dl=dot_lbl):
            p = filedialog.askopenfilename(title="Select a file")
            if p:
                _apply_path(p, pv, lbl, dl, rd)

        def _pick_folder(rd=row_data, pv=path_var, lbl=path_lbl, dl=dot_lbl):
            p = filedialog.askdirectory(title="Select a folder")
            if p:
                _apply_path(p, pv, lbl, dl, rd)

        def _clean(btn=clean_btn, dl=dot_lbl):
            btn.configure(text="Done ✓", fg_color=GREEN,
                          hover_color=GREEN, state="disabled")
            dl.configure(text_color=DOT_GREEN)

        def _remove(rf=row_frame, rd=row_data):
            if rd in rows:
                rows.remove(rd)
            rf.destroy()
            _refresh_colors()

        pick_fn = _pick_folder if is_folder else _pick_file
        clean_btn.configure(command=_clean)
        plus_btn.configure(command=lambda: _add_row())
        x_btn.configure(command=_remove)
        path_lbl.bind("<Button-1>", lambda e: pick_fn())
        row_frame.bind("<Button-1>", lambda e: pick_fn())
        _refresh_colors()

    # ── Header buttons ────────────────────────────────────────────────────
    def _add_file_row():
        p = filedialog.askopenfilename(title="Select a file")
        if p:
            name = os.path.splitext(os.path.basename(p))[0]
            name = "".join(c if c.isalnum() else "_" for c in name)[:22]
            _add_row(var_name=name, path=p.replace("/", "\\"))

    def _add_folder_row():
        p = filedialog.askdirectory(title="Select a folder")
        if p:
            name = os.path.basename(p.rstrip("/\\")) or "Folder"
            name = "".join(c if c.isalnum() else "_" for c in name)[:22]
            _add_row(var_name=name, path=p.replace("/", "\\"), is_folder=True)

    add_file_btn.configure(command=_add_file_row)
    add_folder_btn.configure(command=_add_folder_row)

    # ── Drop zone ────────────────────────────────────────────────────────
    def _drop_enter(e): drop_frame.configure(fg_color=DROP_HOVER)
    def _drop_leave(e): drop_frame.configure(fg_color=DROP_BG)
    for w in (drop_frame, drop_lbl, drop_hint):
        w.bind("<Button-1>", lambda e: _add_file_row())
        w.bind("<Enter>",    _drop_enter)
        w.bind("<Leave>",    _drop_leave)

    # ── Close ─────────────────────────────────────────────────────────────
    def _close():
        global _prev_injected

        # 1. Remove any variables injected in a previous run
        for old_var in _prev_injected:
            caller_globals.pop(old_var, None)
        _prev_injected = set()

        # 2. Collect current rows
        mapping = {}
        for r in rows:
            var  = r["var_entry"].get().strip()
            path = r["path"].strip()
            if var and path and path != "No file selected":
                mapping[var] = path

        # 3. Inject fresh variables directly into caller's global scope
        #    After this:  Variable_Name  and  VariableName2  are real variables
        for var, path in mapping.items():
            caller_globals[var] = path
            _prev_injected.add(var)

        # 4. Print summary
        sep = "─" * 58
        print(f"\n{sep}")
        print("  Variables ready — use them directly in your script:")
        print(sep)
        if mapping:
            for var, path in mapping.items():
                print(f"  {var}  =  {path!r}")
        else:
            print("  (no files selected)")
        print(f"{sep}\n")

        root.destroy()

    ctk.CTkButton(inner, text="Close",
                  width=160, height=42,
                  fg_color=ACCENT, hover_color=ACCENT_HOV,
                  font=ctk.CTkFont(size=13, weight="bold"),
                  text_color="white", corner_radius=21,
                  command=_close).pack(pady=(12, 0))

    # ── Pre-load two empty rows ───────────────────────────────────────────
    _add_row("Variable_Name")
    _add_row("VariableName2")

    root.mainloop()


# ── Entry point ───────────────────────────────────────────────────────────
if __name__ == "__main__":

    open_file_mapper()

    # After the GUI closes, use the variable names YOU typed — directly:
    print(Variable_Name)   # prints the path you selected for Variable_Name
    # print(VariableName2)   # prints the path you selected for VariableName2

    # Open the file directly:
    with open(Variable_Name, "r", encoding="utf-8") as f:
        content = f.read()
        print(content)
