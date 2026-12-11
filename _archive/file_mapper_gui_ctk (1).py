"""
File Path Mapper GUI  ·  Improved Edition
==========================================
Install:   pip install customtkinter
Run:       python file_mapper_gui_ctk.py

After Close, every variable name you typed is a real Python variable:

    open_file_mapper()
    print(Variable_Name)          # C:\\path\\to\\file.txt
    with open(Variable_Name): ... # works directly
"""

import customtkinter as ctk
from tkinter import filedialog
import os, sys, time, shutil
from tkinter import messagebox

# ── Theme ─────────────────────────────────────────────────────────────────
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

# ── Palette  (light mode) ─────────────────────────────────────────────────
C = {
    "bg":           "#F5C842",
    "bg_dark":      "#1E1E2E",      # dark mode bg
    "card":         "#FFFFFF",
    "card_dark":    "#2A2A3E",
    "drop":         "#D6F5F5",
    "drop_hover":   "#AAEAEA",
    "drop_active":  "#80DDDD",
    "header":       "#FFE566",
    "header_dark":  "#2F2F48",
    "row_even":     "#FAFAFA",
    "row_odd":      "#FFF8E7",
    "accent":       "#FF4757",
    "accent_hov":   "#CC2233",
    "green":        "#2ED573",
    "green_hov":    "#1DB954",
    "teal":         "#1E90FF",
    "teal_hov":     "#0070DD",
    "amber":        "#FFA502",
    "amber_hov":    "#E09000",
    "purple":       "#9B2D8A",
    "text":         "#1A1A2E",
    "text_muted":   "#888899",
    "border":       "#E8D44D",
    "dot_blue":     "#54A0FF",
    "dot_green":    "#2ED573",
    "dot_grey":     "#CCCCCC",
    "shadow":       "#DDDDDD",
}

_prev_injected: set = set()
_dark_mode = False


def open_file_mapper(title: str = "File Path Mapper"):
    """
    Open the GUI. On Close → each typed variable name becomes a real
    Python variable in the caller's global scope.

    Usage:
        open_file_mapper()
        print(Variable_Name)   # the path you picked
    """
    global _prev_injected, _dark_mode

    caller_globals = sys._getframe(1).f_globals
    rows: list = []

    # ── Helpers ───────────────────────────────────────────────────────────
    def _clean_path(p: str) -> str:
        return os.path.normpath(p)

    def _short_path(p: str, max_len: int = 48) -> str:
        """Truncate long paths nicely:  C:\\...\\folder\\file.txt"""
        if len(p) <= max_len:
            return p
        parts = p.replace("\\", "/").split("/")
        if len(parts) > 3:
            return f"{parts[0]}\\...\\{parts[-2]}\\{parts[-1]}"
        return "..." + p[-(max_len - 3):]

    def _valid_varname(s: str) -> bool:
        import keyword
        return s.isidentifier() and not keyword.iskeyword(s)

    def _theme_color(light_key: str, dark_key: str = None) -> str:
        if _dark_mode:
            return C.get(dark_key or light_key + "_dark", C[light_key])
        return C[light_key]

    # ── Window ───────────────────────────────────────────────────────────
    root = ctk.CTk()
    root.title(f"  {title}")
    root.configure(fg_color=C["bg"])
    root.resizable(True, True)

    W, H = 780, 580
    root.update_idletasks()
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    root.geometry(f"{W}x{H}+{(sw-W)//2}+{(sh-H)//2}")
    root.minsize(620, 460)

    # ── Outer wrapper ─────────────────────────────────────────────────────
    outer = ctk.CTkFrame(root, fg_color=C["bg"], corner_radius=0)
    outer.pack(fill="both", expand=True, padx=0, pady=0)

    # ── Top bar: title + dark mode toggle ─────────────────────────────────
    topbar = ctk.CTkFrame(outer, fg_color=C["purple"], corner_radius=0, height=46)
    topbar.pack(fill="x")
    topbar.pack_propagate(False)

    ctk.CTkLabel(topbar, text="  📁  File Path Mapper",
                 font=ctk.CTkFont(size=14, weight="bold"),
                 text_color="white",
                 fg_color="transparent").pack(side="left", padx=14)

    theme_btn = ctk.CTkButton(topbar, text="☀  Light",
                              width=90, height=28,
                              fg_color="#7A5BA0",
                              hover_color="#9B6FBF",
                              text_color="white",
                              font=ctk.CTkFont(size=11),
                              corner_radius=14)
    theme_btn.pack(side="right", padx=14, pady=9)

    ctk.CTkLabel(topbar, text="Tip: type any variable name → it becomes a Python variable after Close",
                 font=ctk.CTkFont(size=10),
                 text_color="#D4B8E0",
                 fg_color="transparent").pack(side="right", padx=(0, 8))

    # ── Main content ──────────────────────────────────────────────────────
    content = ctk.CTkFrame(outer, fg_color=C["bg"], corner_radius=0)
    content.pack(fill="both", expand=True, padx=16, pady=12)

    # ── Drop Zone ─────────────────────────────────────────────────────────
    drop_frame = ctk.CTkFrame(content, fg_color=C["drop"],
                              border_color="#66CCCC", border_width=2,
                              corner_radius=14, height=120)
    drop_frame.pack(fill="x", pady=(0, 12))
    drop_frame.pack_propagate(False)

    # Inner drop content centered
    drop_inner = ctk.CTkFrame(drop_frame, fg_color="transparent", corner_radius=0)
    drop_inner.place(relx=0.5, rely=0.5, anchor="center")

    ctk.CTkLabel(drop_inner, text="⬆",
                 font=ctk.CTkFont(size=28, weight="bold"),
                 text_color="#1A8A8A",
                 fg_color="transparent").pack()

    drop_title = ctk.CTkLabel(drop_inner,
                              text="Drop files here  or  Click to Browse",
                              font=ctk.CTkFont(size=13, weight="bold"),
                              text_color="#1A6A6A",
                              fg_color="transparent",
                              cursor="hand2")
    drop_title.pack(pady=(2, 0))

    drop_sub = ctk.CTkLabel(drop_inner,
                            text="Supports files and folders  ·  Path copied to clipboard on select",
                            font=ctk.CTkFont(size=9),
                            text_color="#44AAAA",
                            fg_color="transparent")
    drop_sub.pack()

    # ── List card ─────────────────────────────────────────────────────────
    list_card = ctk.CTkFrame(content, fg_color=C["card"],
                             border_color=C["border"], border_width=1,
                             corner_radius=12)
    list_card.pack(fill="both", expand=True)

    # ── Header row ────────────────────────────────────────────────────────
    hdr = ctk.CTkFrame(list_card, fg_color=C["header"],
                       corner_radius=0, height=40)
    hdr.pack(fill="x")
    hdr.pack_propagate(False)

    # Column labels
    col_frame = ctk.CTkFrame(hdr, fg_color="transparent", corner_radius=0)
    col_frame.pack(side="left", fill="y", padx=(12, 0))

    for txt, w in [("#", 24), ("Variable Name", 155), ("File Path", 230), ("Status", 70)]:
        ctk.CTkLabel(col_frame, text=txt, width=w,
                     font=ctk.CTkFont(size=10, weight="bold"),
                     text_color=C["text_muted"],
                     fg_color="transparent",
                     anchor="w").pack(side="left", padx=(0, 4))

    # Buttons on right
    btn_frame = ctk.CTkFrame(hdr, fg_color="transparent", corner_radius=0)
    btn_frame.pack(side="right", padx=10, pady=7)

    add_folder_btn = ctk.CTkButton(btn_frame, text="📂  Folder",
                                   width=90, height=26,
                                   fg_color=C["amber"], hover_color=C["amber_hov"],
                                   font=ctk.CTkFont(size=11, weight="bold"),
                                   text_color="white", corner_radius=13)
    add_folder_btn.pack(side="right", padx=(4, 0))

    add_file_btn = ctk.CTkButton(btn_frame, text="📄  File",
                                 width=80, height=26,
                                 fg_color=C["teal"], hover_color=C["teal_hov"],
                                 font=ctk.CTkFont(size=11, weight="bold"),
                                 text_color="white", corner_radius=13)
    add_file_btn.pack(side="right", padx=(4, 0))

    # Divider
    ctk.CTkFrame(list_card, fg_color=C["border"],
                 height=1, corner_radius=0).pack(fill="x")

    # Scrollable rows
    scroll = ctk.CTkScrollableFrame(list_card, fg_color=C["card"],
                                    corner_radius=0,
                                    scrollbar_button_color=C["border"],
                                    scrollbar_button_hover_color=C["amber"])
    scroll.pack(fill="both", expand=True)

    # Empty-state label (shown when no rows)
    empty_lbl = ctk.CTkLabel(scroll,
                             text="No files added yet.\nUse the drop zone or buttons above ↑",
                             font=ctk.CTkFont(size=12),
                             text_color=C["text_muted"],
                             fg_color="transparent",
                             justify="center")
    empty_lbl.pack(pady=30)

    # ── Status bar ────────────────────────────────────────────────────────
    statusbar = ctk.CTkFrame(list_card, fg_color="#F0F0F0",
                             corner_radius=0, height=26)
    statusbar.pack(fill="x", side="bottom")
    statusbar.pack_propagate(False)

    status_lbl = ctk.CTkLabel(statusbar,
                              text="  0 files mapped",
                              font=ctk.CTkFont(size=10),
                              text_color=C["text_muted"],
                              fg_color="transparent",
                              anchor="w")
    status_lbl.pack(side="left", padx=8)

    status_right = ctk.CTkLabel(statusbar,
                                text="",
                                font=ctk.CTkFont(size=10),
                                text_color=C["green"],
                                fg_color="transparent",
                                anchor="e")
    status_right.pack(side="right", padx=8)

    def _flash_status(msg: str, color: str = None):
        status_right.configure(text=msg, text_color=color or C["green"])
        root.after(2500, lambda: status_right.configure(text=""))

    def _update_count():
        n = sum(1 for r in rows if r["path"].strip())
        status_lbl.configure(text=f"  {n} file{'s' if n != 1 else ''} mapped")
        empty_lbl.pack_forget() if rows else empty_lbl.pack(pady=30)

    # ── Row helpers ──────────────────────────────────────────────────────
    def _row_bg(i):
        return C["row_even"] if i % 2 == 0 else C["row_odd"]

    def _refresh_colors():
        for i, r in enumerate(rows):
            bg = _row_bg(i)
            r["frame"].configure(fg_color=bg)
            r["var_entry"].configure(fg_color=bg, border_color=bg)
            r["num_lbl"].configure(fg_color=bg)
        _update_count()

    def _apply_path(p: str, rd: dict):
        clean = _clean_path(p)
        rd["path"] = clean
        rd["path_var"].set(_short_path(clean))
        rd["path_lbl"].configure(text_color=C["text"], fg_color=rd["frame"].cget("fg_color"))
        rd["dot_lbl"].configure(text="●", text_color=C["dot_blue"])
        rd["full_path"] = clean
        # Validate variable name
        vname = rd["var_entry"].get().strip()
        if not _valid_varname(vname):
            rd["warn_lbl"].configure(text="⚠ invalid name")
        else:
            rd["warn_lbl"].configure(text="")
        root.clipboard_clear()
        root.clipboard_append(clean)
        _flash_status(f"✓  Copied path to clipboard")
        _update_count()

    def _add_row(var_name="", path="", is_folder=False):
        if empty_lbl.winfo_ismapped():
            empty_lbl.pack_forget()

        idx = len(rows)
        bg  = _row_bg(idx)

        # Row container
        row_frame = ctk.CTkFrame(scroll, fg_color=bg,
                                 corner_radius=6, height=44)
        row_frame.pack(fill="x", padx=4, pady=2)
        row_frame.pack_propagate(False)
        row_frame.grid_columnconfigure(2, weight=1)

        # Row number
        num_lbl = ctk.CTkLabel(row_frame, text=f"{idx+1:02d}",
                               font=ctk.CTkFont(size=10, weight="bold"),
                               text_color=C["text_muted"],
                               fg_color=bg, width=24)
        num_lbl.pack(side="left", padx=(8, 4))

        # Variable name entry — with live validation highlight
        default_name = var_name or f"Variable_Name{idx+1 if idx > 0 else ''}"
        var_entry = ctk.CTkEntry(
            row_frame,
            font=ctk.CTkFont(family="Courier New", size=11, weight="bold"),
            fg_color=bg, text_color=C["text"],
            border_width=1, border_color=C["border"],
            corner_radius=6, width=155, height=30)
        var_entry.insert(0, default_name)
        var_entry.pack(side="left", padx=(0, 6), pady=7)

        # Warning label for invalid variable names
        warn_lbl = ctk.CTkLabel(row_frame, text="",
                                font=ctk.CTkFont(size=9),
                                text_color=C["accent"],
                                fg_color="transparent", width=10)
        warn_lbl.pack(side="left", padx=(0, 2))

        # Path display (truncated)
        path_var = ctk.StringVar(value=_short_path(path) if path else "— click to select a file —")
        path_lbl = ctk.CTkLabel(
            row_frame, textvariable=path_var,
            font=ctk.CTkFont(family="Courier New", size=10),
            text_color=C["text_muted"] if not path else C["text"],
            fg_color=bg, anchor="w", cursor="hand2")
        path_lbl.pack(side="left", padx=(0, 8), fill="x", expand=True)

        # ── Right controls ────────────────────────────────────────────────

        # Status dot
        dot_lbl = ctk.CTkLabel(
            row_frame, text="○",
            font=ctk.CTkFont(size=14),
            text_color=C["dot_grey"],
            fg_color="transparent", width=20)
        dot_lbl.pack(side="right", padx=(2, 6))

        # ✕ Remove
        x_btn = ctk.CTkButton(
            row_frame, text="✕", width=28, height=28,
            fg_color="#FFE8E8", text_color=C["accent"],
            hover_color="#FFCCCC",
            font=ctk.CTkFont(size=11, weight="bold"),
            corner_radius=8)
        x_btn.pack(side="right", padx=(2, 4))

        # Clean ✓
        clean_btn = ctk.CTkButton(
            row_frame, text="✔ Clean", width=72, height=28,
            fg_color=C["accent"], hover_color=C["accent_hov"],
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color="white", corner_radius=8)
        clean_btn.pack(side="right", padx=(2, 4))

        # Browse button (small, inline)
        browse_btn = ctk.CTkButton(
            row_frame, text="📂" if is_folder else "📄",
            width=30, height=28,
            fg_color=C["amber"] if is_folder else C["teal"],
            hover_color=C["amber_hov"] if is_folder else C["teal_hov"],
            font=ctk.CTkFont(size=12),
            text_color="white", corner_radius=8)
        browse_btn.pack(side="right", padx=(2, 4))

        row_data = {
            "frame":     row_frame,
            "num_lbl":   num_lbl,
            "var_entry": var_entry,
            "warn_lbl":  warn_lbl,
            "path_var":  path_var,
            "path_lbl":  path_lbl,
            "dot_lbl":   dot_lbl,
            "clean_btn": clean_btn,
            "path":      _clean_path(path) if path else "",
            "full_path": _clean_path(path) if path else "",
            "is_folder": is_folder,
        }
        rows.append(row_data)

        # Set initial dot
        if path:
            dot_lbl.configure(text="●", text_color=C["dot_blue"])

        # ── Callbacks ────────────────────────────────────────────────────
        def _pick(rd=row_data):
            if rd["is_folder"]:
                p = filedialog.askdirectory(title="Select a folder")
            else:
                p = filedialog.askopenfilename(title="Select a file")
            if p:
                _apply_path(p, rd)

        def _validate_name(event, ve=var_entry, wl=warn_lbl):
            name = ve.get().strip()
            if not name:
                wl.configure(text="")
            elif not _valid_varname(name):
                wl.configure(text="⚠ invalid")
                ve.configure(border_color=C["accent"])
            else:
                wl.configure(text="✓", text_color=C["green"])
                ve.configure(border_color=C["green"])

        def _clean_action(btn=clean_btn, dl=dot_lbl, rd=row_data):
            path = rd["path"].strip()

            # Must have a path selected first
            if not path:
                _flash_status("⚠  No file selected — pick one first", color=C["accent"])
                return

            # Confirm before deleting contents
            name = os.path.basename(path)
            is_dir = os.path.isdir(path)
            kind   = "folder" if is_dir else "file"

            confirmed = messagebox.askyesno(
                "Confirm Clean",
                f"Delete ALL contents of this {kind}?\n\n{path}\n\n"
                + ("This will remove all files inside the folder." if is_dir
                   else "This will wipe the file content (the file itself stays)."),
                icon="warning"
            )
            if not confirmed:
                return

            try:
                if is_dir:
                    # Delete everything inside the folder, keep the folder
                    for item in os.listdir(path):
                        item_path = os.path.join(path, item)
                        if os.path.isfile(item_path) or os.path.islink(item_path):
                            os.remove(item_path)
                        elif os.path.isdir(item_path):
                            shutil.rmtree(item_path)
                    msg = f"✓  Folder cleaned — all contents deleted"
                else:
                    # Wipe file contents (keep the file, just empty it)
                    with open(path, "w") as f:
                        f.write("")
                    msg = f"✓  File wiped — contents deleted"

                # Update UI to show cleaned state
                btn.configure(text="✔ Done", fg_color=C["green"],
                              hover_color=C["green_hov"], state="disabled")
                dl.configure(text="●", text_color=C["dot_green"])
                _flash_status(msg)
                print(f"\n  🗑  Cleaned: {path}")

            except PermissionError:
                _flash_status(f"⚠  Permission denied: {name}", color=C["accent"])
                messagebox.showerror("Permission Error",
                    f"Cannot clean:\n{path}\n\nFile may be open or protected.")
            except Exception as e:
                _flash_status(f"⚠  Error: {e}", color=C["accent"])
                messagebox.showerror("Error", f"Failed to clean:\n{path}\n\n{e}")

        def _remove(rf=row_frame, rd=row_data):
            if rd in rows:
                rows.remove(rd)
            rf.destroy()
            _refresh_colors()
            # Renumber remaining rows
            for i, r in enumerate(rows):
                r["num_lbl"].configure(text=f"{i+1:02d}")

        var_entry.bind("<KeyRelease>", _validate_name)
        clean_btn.configure(command=_clean_action)
        x_btn.configure(command=_remove)
        browse_btn.configure(command=_pick)
        path_lbl.bind("<Button-1>", lambda e: _pick())

        # Hover highlight on full row
        def _row_enter(e, rf=row_frame, bg_=bg):
            rf.configure(fg_color="#FFF0C0" if not _dark_mode else "#3A3A52")
        def _row_leave(e, rf=row_frame, bg_=bg):
            i = rows.index(row_data) if row_data in rows else 0
            rf.configure(fg_color=_row_bg(i))

        row_frame.bind("<Enter>", _row_enter)
        row_frame.bind("<Leave>", _row_leave)

        _refresh_colors()

    # ── Header buttons ────────────────────────────────────────────────────
    def _add_file_row():
        p = filedialog.askopenfilename(title="Select a file")
        if p:
            name = os.path.splitext(os.path.basename(p))[0]
            name = "".join(c if c.isalnum() else "_" for c in name)[:24]
            _add_row(var_name=name, path=p, is_folder=False)
            root.clipboard_clear()
            root.clipboard_append(_clean_path(p))
            _flash_status("✓  File added")

    def _add_folder_row():
        p = filedialog.askdirectory(title="Select a folder")
        if p:
            name = os.path.basename(p.rstrip("/\\")) or "Folder"
            name = "".join(c if c.isalnum() else "_" for c in name)[:24]
            _add_row(var_name=name, path=p, is_folder=True)
            root.clipboard_clear()
            root.clipboard_append(_clean_path(p))
            _flash_status("✓  Folder added")

    add_file_btn.configure(command=_add_file_row)
    add_folder_btn.configure(command=_add_folder_row)

    # ── Drop zone interactions ────────────────────────────────────────────
    def _drop_enter(e): drop_frame.configure(fg_color=C["drop_hover"])
    def _drop_leave(e): drop_frame.configure(fg_color=C["drop"])
    def _drop_click(e): _add_file_row()

    for w in (drop_frame, drop_inner, drop_title, drop_sub):
        w.bind("<Button-1>", _drop_click)
        w.bind("<Enter>",    _drop_enter)
        w.bind("<Leave>",    _drop_leave)

    # ── Dark mode toggle ──────────────────────────────────────────────────
    def _toggle_theme():
        global _dark_mode
        _dark_mode = not _dark_mode
        mode = "dark" if _dark_mode else "light"
        ctk.set_appearance_mode(mode)
        theme_btn.configure(text="🌙  Dark" if not _dark_mode else "☀  Light")

    theme_btn.configure(command=_toggle_theme)

    # ── Bottom bar: Close + clear all ─────────────────────────────────────
    bottom = ctk.CTkFrame(content, fg_color="transparent", corner_radius=0, height=52)
    bottom.pack(fill="x", pady=(10, 0))

    clear_btn = ctk.CTkButton(bottom, text="🗑  Clear All",
                              width=110, height=40,
                              fg_color="#E0E0E0", hover_color="#CCCCCC",
                              text_color=C["text"],
                              font=ctk.CTkFont(size=12),
                              corner_radius=20)
    clear_btn.pack(side="left")

    hint_lbl = ctk.CTkLabel(bottom,
                            text="Variables are injected into your script's global scope on Close",
                            font=ctk.CTkFont(size=10),
                            text_color=C["text_muted"],
                            fg_color="transparent")
    hint_lbl.pack(side="left", padx=16)

    close_btn = ctk.CTkButton(bottom, text="  ✔  Apply & Close  ",
                              width=170, height=40,
                              fg_color=C["accent"], hover_color=C["accent_hov"],
                              font=ctk.CTkFont(size=13, weight="bold"),
                              text_color="white", corner_radius=20)
    close_btn.pack(side="right")

    def _clear_all():
        for r in list(rows):
            r["frame"].destroy()
        rows.clear()
        empty_lbl.pack(pady=30)
        _update_count()
        _flash_status("All rows cleared", color=C["text_muted"])

    clear_btn.configure(command=_clear_all)

    # ── Apply & Close ─────────────────────────────────────────────────────
    def _close():
        global _prev_injected

        # Remove stale variables from previous run
        for old in _prev_injected:
            caller_globals.pop(old, None)
        _prev_injected = set()

        # Collect valid rows
        mapping = {}
        invalid = []
        for r in rows:
            var  = r["var_entry"].get().strip()
            path = r["path"].strip()
            if not var or not path:
                continue
            if not _valid_varname(var):
                invalid.append(var)
                continue
            mapping[var] = path

        # Inject into caller globals
        for var, path in mapping.items():
            caller_globals[var] = path
            _prev_injected.add(var)

        # Print summary
        sep = "─" * 62
        print(f"\n{sep}")
        print("  📁  File Path Mapper — Variables injected")
        print(sep)
        if mapping:
            for var, path in mapping.items():
                print(f"  {var:<28} =  {path!r}")
        else:
            print("  (nothing mapped)")
        if invalid:
            print(f"\n  ⚠  Skipped invalid names: {', '.join(invalid)}")
        print(f"{sep}\n")

        root.destroy()

    close_btn.configure(command=_close)

    # ── Keyboard shortcut: Escape = close ─────────────────────────────────
    root.bind("<Escape>", lambda e: _close())

    # ── Pre-load two empty rows ───────────────────────────────────────────
    _add_row("Variable_Name")
    _add_row("VariableName2")

    root.mainloop()


# ── Entry point ───────────────────────────────────────────────────────────
if __name__ == "__main__":

    open_file_mapper()

    # After the GUI closes — use variable names directly, no dict needed:
    print(Variable_Name)   # the path you selected
    print(VariableName2)   # the path you selected

    # Use directly:
    # with open(Variable_Name, "r", encoding="utf-8") as f:
    #     content = f.read()
