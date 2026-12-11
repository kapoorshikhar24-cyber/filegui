"""
File Path Mapper GUI  ·  v3.0.0
================================
Install:   pip install customtkinter
Run:       python file_mapper_gui_v3.py

After Apply & Close, every valid variable name you mapped is returned in a
dict AND injected as a real Python variable in the caller's global scope:

    paths = open_file_mapper()
    print(Variable_Name)          # C:\\path\\to\\file.txt
    with open(Variable_Name): ... # works directly
"""

from __future__ import annotations

import keyword
import os
import shutil
import sys
from tkinter import filedialog, messagebox
from typing import Any

import customtkinter as ctk

__version__ = "3.0.0"
__all__ = [
    "__version__",
    "FileMapperApp",
    "open_file_mapper",
    "clean_path",
    "short_path",
    "is_valid_varname",
    "sanitize_varname",
]

# ── Theme Palettes ────────────────────────────────────────────────────────
LIGHT_THEME: dict[str, str] = {
    "bg":            "#F5C842",
    "card":          "#FFFFFF",
    "drop":          "#D6F5F5",
    "drop_hover":    "#AAEAEA",
    "drop_border":   "#66CCCC",
    "drop_icon":     "#1A8A8A",
    "drop_title":    "#1A6A6A",
    "drop_sub":      "#44AAAA",
    "header":        "#FFE566",
    "statusbar":     "#F0F0F0",
    "row_even":      "#FAFAFA",
    "row_odd":       "#FFF8E7",
    "row_hover":     "#FFF0C0",
    "text":          "#1A1A2E",
    "text_muted":    "#7A7A8C",
    "border":        "#E8D44D",
    "btn_muted_bg":  "#E0E0E0",
    "btn_muted_hov": "#CCCCCC",
    "x_bg":          "#FFE8E8",
    "x_hov":         "#FFCCCC",
    "accent":        "#FF4757",
    "accent_hov":    "#CC2233",
    "green":         "#2ED573",
    "green_hov":     "#1DB954",
    "teal":          "#1E90FF",
    "teal_hov":      "#0070DD",
    "amber":         "#FFA502",
    "amber_hov":     "#E09000",
    "purple":        "#9B2D8A",
    "purple_btn":    "#7A5BA0",
    "purple_hov":    "#9B6FBF",
    "dot_blue":      "#54A0FF",
    "dot_green":     "#2ED573",
    "dot_grey":      "#CCCCCC",
}

DARK_THEME: dict[str, str] = {
    "bg":            "#181826",
    "card":          "#242438",
    "drop":          "#1D333A",
    "drop_hover":    "#25444E",
    "drop_border":   "#3A8899",
    "drop_icon":     "#5FD3D3",
    "drop_title":    "#9BEAEA",
    "drop_sub":      "#6DB8B8",
    "header":        "#2E2E48",
    "statusbar":     "#1E1E30",
    "row_even":      "#242438",
    "row_odd":       "#2B2B42",
    "row_hover":     "#383856",
    "text":          "#EAEAF4",
    "text_muted":    "#9A9AB2",
    "border":        "#3E3E5E",
    "btn_muted_bg":  "#3A3A54",
    "btn_muted_hov": "#4A4A6A",
    "x_bg":          "#4A252C",
    "x_hov":         "#6B303A",
    "accent":        "#FF4757",
    "accent_hov":    "#CC2233",
    "green":         "#2ED573",
    "green_hov":     "#1DB954",
    "teal":          "#1E90FF",
    "teal_hov":      "#0070DD",
    "amber":         "#FFA502",
    "amber_hov":     "#E09000",
    "purple":        "#5B2058",
    "purple_btn":    "#7A4988",
    "purple_hov":    "#965CA6",
    "dot_blue":      "#54A0FF",
    "dot_green":     "#2ED573",
    "dot_grey":      "#55556E",
}

_prev_injected: set[str] = set()
_dark_mode: bool = False


# ── Pure Helpers ──────────────────────────────────────────────────────────
def clean_path(path: str) -> str:
    """Normalize a filesystem path for the current OS."""
    return os.path.normpath(path) if path else ""


def short_path(path: str, max_len: int = 48) -> str:
    """Truncate long paths nicely: C:\\...\\folder\\file.txt."""
    if len(path) <= max_len:
        return path
    sep = os.sep
    parts = path.replace("\\", "/").split("/")
    if len(parts) > 3:
        return f"{parts[0]}{sep}...{sep}{parts[-2]}{sep}{parts[-1]}"
    return "..." + path[-(max_len - 3):]


def is_valid_varname(name: str) -> bool:
    """Return True if *name* is a valid non-keyword Python identifier."""
    return bool(name) and name.isidentifier() and not keyword.iskeyword(name)


def sanitize_varname(raw: str, fallback: str = "file_path", max_len: int = 24) -> str:
    """Convert an arbitrary file/folder stem into a valid Python identifier."""
    cleaned = "".join(c if c.isalnum() else "_" for c in raw).strip("_")
    while "__" in cleaned:
        cleaned = cleaned.replace("__", "_")
    cleaned = cleaned[:max_len]
    if not cleaned:
        cleaned = fallback
    if cleaned[0].isdigit():
        cleaned = f"f_{cleaned}"[:max_len]
    if keyword.iskeyword(cleaned):
        cleaned = f"{cleaned}_path"[:max_len]
    return cleaned


# ── Application Class ─────────────────────────────────────────────────────
class FileMapperApp:
    """CustomTkinter GUI for mapping files/folders to Python variable names."""

    def __init__(
        self,
        title: str = "File Path Mapper",
        caller_globals: dict[str, Any] | None = None,
        preload_defaults: bool = True,
    ) -> None:
        global _dark_mode
        self.title = title
        self.caller_globals = caller_globals if caller_globals is not None else {}
        self.rows: list[dict[str, Any]] = []
        self.mapping: dict[str, str] = {}
        self._flash_after_id: str | None = None

        ctk.set_appearance_mode("dark" if _dark_mode else "light")
        ctk.set_default_color_theme("blue")

        self.root = ctk.CTk()
        self.root.title(f"  {self.title}  v{__version__}")
        self.root.resizable(True, True)

        width, height = 820, 600
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"{width}x{height}+{(sw - width) // 2}+{(sh - height) // 2}")
        self.root.minsize(660, 480)

        self._build_ui()
        self._apply_theme()

        self.root.protocol("WM_DELETE_WINDOW", self.apply_and_close)
        self.root.bind("<Escape>", lambda _e: self.apply_and_close())

        if preload_defaults:
            self.add_row("Variable_Name")
            self.add_row("VariableName2")

    @property
    def theme(self) -> dict[str, str]:
        return DARK_THEME if _dark_mode else LIGHT_THEME

    # ── UI Construction ───────────────────────────────────────────────────
    def _build_ui(self) -> None:
        t = self.theme

        self.outer = ctk.CTkFrame(self.root, fg_color=t["bg"], corner_radius=0)
        self.outer.pack(fill="both", expand=True)

        self._build_topbar()

        self.content = ctk.CTkFrame(self.outer, fg_color=t["bg"], corner_radius=0)
        self.content.pack(fill="both", expand=True, padx=16, pady=12)

        self._build_dropzone()
        self._build_list_card()
        self._build_bottom_bar()

    def _build_topbar(self) -> None:
        t = self.theme
        self.topbar = ctk.CTkFrame(self.outer, fg_color=t["purple"], corner_radius=0, height=46)
        self.topbar.pack(fill="x")
        self.topbar.pack_propagate(False)

        self.topbar_title = ctk.CTkLabel(
            self.topbar,
            text=f"  📁  {self.title}  v{__version__}",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="white",
            fg_color="transparent",
        )
        self.topbar_title.pack(side="left", padx=14)

        self.theme_btn = ctk.CTkButton(
            self.topbar,
            text="☀  Light" if _dark_mode else "🌙  Dark",
            width=92,
            height=28,
            fg_color=t["purple_btn"],
            hover_color=t["purple_hov"],
            text_color="white",
            font=ctk.CTkFont(size=11),
            corner_radius=14,
            command=self.toggle_theme,
        )
        self.theme_btn.pack(side="right", padx=14, pady=9)

        self.topbar_tip = ctk.CTkLabel(
            self.topbar,
            text="Tip: type any variable name → it becomes a Python variable after Close",
            font=ctk.CTkFont(size=10),
            text_color="#E4CCE8",
            fg_color="transparent",
        )
        self.topbar_tip.pack(side="right", padx=(0, 8))

    def _build_dropzone(self) -> None:
        t = self.theme
        self.drop_frame = ctk.CTkFrame(
            self.content,
            fg_color=t["drop"],
            border_color=t["drop_border"],
            border_width=2,
            corner_radius=14,
            height=112,
        )
        self.drop_frame.pack(fill="x", pady=(0, 12))
        self.drop_frame.pack_propagate(False)

        self.drop_inner = ctk.CTkFrame(self.drop_frame, fg_color="transparent", corner_radius=0)
        self.drop_inner.place(relx=0.5, rely=0.5, anchor="center")

        self.drop_icon = ctk.CTkLabel(
            self.drop_inner,
            text="⬆",
            font=ctk.CTkFont(size=26, weight="bold"),
            text_color=t["drop_icon"],
            fg_color="transparent",
        )
        self.drop_icon.pack()

        self.drop_title = ctk.CTkLabel(
            self.drop_inner,
            text="Click to Browse Files  (supports multi-select)",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=t["drop_title"],
            fg_color="transparent",
            cursor="hand2",
        )
        self.drop_title.pack(pady=(2, 0))

        self.drop_sub = ctk.CTkLabel(
            self.drop_inner,
            text="Files & folders  ·  Path copied to clipboard on select",
            font=ctk.CTkFont(size=10),
            text_color=t["drop_sub"],
            fg_color="transparent",
        )
        self.drop_sub.pack()

        for widget in (self.drop_frame, self.drop_inner, self.drop_icon, self.drop_title, self.drop_sub):
            widget.bind("<Button-1>", lambda _e: self.add_files_dialog())
            widget.bind("<Enter>", lambda _e: self.drop_frame.configure(fg_color=self.theme["drop_hover"]))
            widget.bind("<Leave>", lambda _e: self.drop_frame.configure(fg_color=self.theme["drop"]))

    def _build_list_card(self) -> None:
        t = self.theme
        self.list_card = ctk.CTkFrame(
            self.content,
            fg_color=t["card"],
            border_color=t["border"],
            border_width=1,
            corner_radius=12,
        )
        self.list_card.pack(fill="both", expand=True)

        # Header
        self.hdr = ctk.CTkFrame(self.list_card, fg_color=t["header"], corner_radius=0, height=42)
        self.hdr.pack(fill="x")
        self.hdr.pack_propagate(False)

        col_frame = ctk.CTkFrame(self.hdr, fg_color="transparent", corner_radius=0)
        col_frame.pack(side="left", fill="y", padx=(12, 0))

        self.col_labels: list[ctk.CTkLabel] = []
        for txt, w in [("#", 26), ("Variable Name", 160), ("File Path", 220), ("Status", 60)]:
            lbl = ctk.CTkLabel(
                col_frame,
                text=txt,
                width=w,
                font=ctk.CTkFont(size=10, weight="bold"),
                text_color=t["text_muted"],
                fg_color="transparent",
                anchor="w",
            )
            lbl.pack(side="left", padx=(0, 4))
            self.col_labels.append(lbl)

        btn_frame = ctk.CTkFrame(self.hdr, fg_color="transparent", corner_radius=0)
        btn_frame.pack(side="right", padx=10, pady=7)

        self.add_row_btn = ctk.CTkButton(
            btn_frame,
            text="+ Row",
            width=66,
            height=26,
            fg_color=t["purple_btn"],
            hover_color=t["purple_hov"],
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="white",
            corner_radius=13,
            command=lambda: self.add_row(),
        )
        self.add_row_btn.pack(side="right", padx=(4, 0))

        self.add_folder_btn = ctk.CTkButton(
            btn_frame,
            text="📂  Folder",
            width=88,
            height=26,
            fg_color=t["amber"],
            hover_color=t["amber_hov"],
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="white",
            corner_radius=13,
            command=self.add_folder_dialog,
        )
        self.add_folder_btn.pack(side="right", padx=(4, 0))

        self.add_file_btn = ctk.CTkButton(
            btn_frame,
            text="📄  File(s)",
            width=88,
            height=26,
            fg_color=t["teal"],
            hover_color=t["teal_hov"],
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="white",
            corner_radius=13,
            command=self.add_files_dialog,
        )
        self.add_file_btn.pack(side="right", padx=(4, 0))

        self.hdr_divider = ctk.CTkFrame(self.list_card, fg_color=t["border"], height=1, corner_radius=0)
        self.hdr_divider.pack(fill="x")

        self.scroll = ctk.CTkScrollableFrame(
            self.list_card,
            fg_color=t["card"],
            corner_radius=0,
            scrollbar_button_color=t["border"],
            scrollbar_button_hover_color=t["amber"],
        )
        self.scroll.pack(fill="both", expand=True)

        self.empty_lbl = ctk.CTkLabel(
            self.scroll,
            text="No files added yet.\nUse the drop zone or buttons above ↑",
            font=ctk.CTkFont(size=12),
            text_color=t["text_muted"],
            fg_color="transparent",
            justify="center",
        )
        self.empty_lbl.pack(pady=30)

        self._build_statusbar()

    def _build_statusbar(self) -> None:
        t = self.theme
        self.statusbar = ctk.CTkFrame(self.list_card, fg_color=t["statusbar"], corner_radius=0, height=26)
        self.statusbar.pack(fill="x", side="bottom")
        self.statusbar.pack_propagate(False)

        self.status_lbl = ctk.CTkLabel(
            self.statusbar,
            text="  0 files mapped",
            font=ctk.CTkFont(size=10),
            text_color=t["text_muted"],
            fg_color="transparent",
            anchor="w",
        )
        self.status_lbl.pack(side="left", padx=8)

        self.status_right = ctk.CTkLabel(
            self.statusbar,
            text="",
            font=ctk.CTkFont(size=10),
            text_color=t["green"],
            fg_color="transparent",
            anchor="e",
        )
        self.status_right.pack(side="right", padx=8)

    def _build_bottom_bar(self) -> None:
        t = self.theme
        bottom = ctk.CTkFrame(self.content, fg_color="transparent", corner_radius=0, height=52)
        bottom.pack(fill="x", pady=(10, 0))

        self.clear_btn = ctk.CTkButton(
            bottom,
            text="🗑  Clear All",
            width=110,
            height=40,
            fg_color=t["btn_muted_bg"],
            hover_color=t["btn_muted_hov"],
            text_color=t["text"],
            font=ctk.CTkFont(size=12),
            corner_radius=20,
            command=self.clear_all,
        )
        self.clear_btn.pack(side="left")

        self.hint_lbl = ctk.CTkLabel(
            bottom,
            text="Variables are injected into your script's global scope on Close",
            font=ctk.CTkFont(size=10),
            text_color=t["text_muted"],
            fg_color="transparent",
        )
        self.hint_lbl.pack(side="left", padx=16)

        self.close_btn = ctk.CTkButton(
            bottom,
            text="  ✔  Apply & Close  ",
            width=170,
            height=40,
            fg_color=t["accent"],
            hover_color=t["accent_hov"],
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="white",
            corner_radius=20,
            command=self.apply_and_close,
        )
        self.close_btn.pack(side="right")

    # ── Status & Theme Helpers ────────────────────────────────────────────
    def flash_status(self, msg: str, color: str | None = None, duration_ms: int = 2500) -> None:
        if self._flash_after_id is not None:
            self.root.after_cancel(self._flash_after_id)
        self.status_right.configure(text=msg, text_color=color or self.theme["green"])
        self._flash_after_id = self.root.after(
            duration_ms, lambda: self.status_right.configure(text="")
        )

    def _update_count(self) -> None:
        n = sum(1 for r in self.rows if r["path"].strip())
        self.status_lbl.configure(text=f"  {n} file{'s' if n != 1 else ''} mapped")
        if self.rows:
            self.empty_lbl.pack_forget()
        else:
            self.empty_lbl.pack(pady=30)

    def _row_bg(self, idx: int) -> str:
        t = self.theme
        return t["row_even"] if idx % 2 == 0 else t["row_odd"]

    def _apply_theme(self) -> None:
        t = self.theme
        self.root.configure(fg_color=t["bg"])
        self.outer.configure(fg_color=t["bg"])
        self.content.configure(fg_color=t["bg"])
        self.topbar.configure(fg_color=t["purple"])
        self.theme_btn.configure(
            text="☀  Light" if _dark_mode else "🌙  Dark",
            fg_color=t["purple_btn"],
            hover_color=t["purple_hov"],
        )

        self.drop_frame.configure(fg_color=t["drop"], border_color=t["drop_border"])
        self.drop_icon.configure(text_color=t["drop_icon"])
        self.drop_title.configure(text_color=t["drop_title"])
        self.drop_sub.configure(text_color=t["drop_sub"])

        self.list_card.configure(fg_color=t["card"], border_color=t["border"])
        self.hdr.configure(fg_color=t["header"])
        self.hdr_divider.configure(fg_color=t["border"])
        for lbl in self.col_labels:
            lbl.configure(text_color=t["text_muted"])

        self.add_row_btn.configure(fg_color=t["purple_btn"], hover_color=t["purple_hov"])
        self.scroll.configure(
            fg_color=t["card"],
            scrollbar_button_color=t["border"],
            scrollbar_button_hover_color=t["amber"],
        )
        self.empty_lbl.configure(text_color=t["text_muted"])
        self.statusbar.configure(fg_color=t["statusbar"])
        self.status_lbl.configure(text_color=t["text_muted"])

        self.clear_btn.configure(
            fg_color=t["btn_muted_bg"],
            hover_color=t["btn_muted_hov"],
            text_color=t["text"],
        )
        self.hint_lbl.configure(text_color=t["text_muted"])
        self.refresh_rows()

    def toggle_theme(self) -> None:
        global _dark_mode
        _dark_mode = not _dark_mode
        ctk.set_appearance_mode("dark" if _dark_mode else "light")
        self._apply_theme()

    # ── Row Operations ────────────────────────────────────────────────────
    def refresh_rows(self) -> None:
        t = self.theme
        for i, r in enumerate(self.rows):
            bg = self._row_bg(i)
            r["frame"].configure(fg_color=bg)
            r["num_lbl"].configure(text=f"{i + 1:02d}", text_color=t["text_muted"])
            r["var_entry"].configure(fg_color=bg, text_color=t["text"])
            r["path_lbl"].configure(text_color=t["text"] if r["path"] else t["text_muted"])
            r["x_btn"].configure(fg_color=t["x_bg"], hover_color=t["x_hov"])
            if not r["path"]:
                r["dot_lbl"].configure(text_color=t["dot_grey"])
        self.validate_all_rows()
        self._update_count()

    def validate_all_rows(self) -> None:
        t = self.theme
        seen: dict[str, int] = {}
        names = [r["var_entry"].get().strip() for r in self.rows]
        for name in names:
            if name:
                seen[name] = seen.get(name, 0) + 1

        for r, name in zip(self.rows, names):
            ve = r["var_entry"]
            wl = r["warn_lbl"]
            if not name:
                wl.configure(text="", text_color=t["text_muted"])
                ve.configure(border_color=t["border"])
            elif not is_valid_varname(name):
                wl.configure(text="⚠ bad", text_color=t["accent"])
                ve.configure(border_color=t["accent"])
            elif seen.get(name, 0) > 1:
                wl.configure(text="⚠ dup", text_color=t["amber"])
                ve.configure(border_color=t["amber"])
            else:
                wl.configure(text="✓", text_color=t["green"])
                ve.configure(border_color=t["green"])

    def apply_path(self, rd: dict[str, Any], path: str) -> None:
        t = self.theme
        clean = clean_path(path)
        rd["path"] = clean
        rd["path_var"].set(short_path(clean))
        rd["path_lbl"].configure(text_color=t["text"])
        rd["dot_lbl"].configure(text="●", text_color=t["dot_blue"])
        rd["clean_btn"].configure(
            text="✔ Clean",
            fg_color=t["accent"],
            hover_color=t["accent_hov"],
            state="normal",
        )
        self.validate_all_rows()
        self.root.clipboard_clear()
        self.root.clipboard_append(clean)
        self.flash_status("✓  Copied path to clipboard")
        self._update_count()

    def add_row(self, var_name: str = "", path: str = "", is_folder: bool = False) -> None:
        t = self.theme
        if self.empty_lbl.winfo_ismapped():
            self.empty_lbl.pack_forget()

        idx = len(self.rows)
        bg = self._row_bg(idx)

        row_frame = ctk.CTkFrame(self.scroll, fg_color=bg, corner_radius=6, height=44)
        row_frame.pack(fill="x", padx=4, pady=2)
        row_frame.pack_propagate(False)

        num_lbl = ctk.CTkLabel(
            row_frame,
            text=f"{idx + 1:02d}",
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color=t["text_muted"],
            fg_color="transparent",
            width=26,
        )
        num_lbl.pack(side="left", padx=(8, 4))

        default_name = var_name or f"Variable_Name{idx + 1 if idx > 0 else ''}"
        var_entry = ctk.CTkEntry(
            row_frame,
            font=ctk.CTkFont(family="Courier New", size=11, weight="bold"),
            fg_color=bg,
            text_color=t["text"],
            border_width=1,
            border_color=t["border"],
            corner_radius=6,
            width=155,
            height=30,
        )
        var_entry.insert(0, default_name)
        var_entry.pack(side="left", padx=(0, 4), pady=7)

        warn_lbl = ctk.CTkLabel(
            row_frame,
            text="",
            font=ctk.CTkFont(size=9, weight="bold"),
            text_color=t["accent"],
            fg_color="transparent",
            width=42,
            anchor="w",
        )
        warn_lbl.pack(side="left", padx=(0, 2))

        clean = clean_path(path) if path else ""
        path_var = ctk.StringVar(value=short_path(clean) if clean else "— click to select —")
        path_lbl = ctk.CTkLabel(
            row_frame,
            textvariable=path_var,
            font=ctk.CTkFont(family="Courier New", size=10),
            text_color=t["text"] if clean else t["text_muted"],
            fg_color="transparent",
            anchor="w",
            cursor="hand2",
        )
        path_lbl.pack(side="left", padx=(0, 8), fill="x", expand=True)

        dot_lbl = ctk.CTkLabel(
            row_frame,
            text="●" if clean else "○",
            font=ctk.CTkFont(size=14),
            text_color=t["dot_blue"] if clean else t["dot_grey"],
            fg_color="transparent",
            width=20,
        )
        dot_lbl.pack(side="right", padx=(2, 6))

        x_btn = ctk.CTkButton(
            row_frame,
            text="✕",
            width=28,
            height=28,
            fg_color=t["x_bg"],
            text_color=t["accent"],
            hover_color=t["x_hov"],
            font=ctk.CTkFont(size=11, weight="bold"),
            corner_radius=8,
        )
        x_btn.pack(side="right", padx=(2, 4))

        clean_btn = ctk.CTkButton(
            row_frame,
            text="✔ Clean",
            width=72,
            height=28,
            fg_color=t["accent"],
            hover_color=t["accent_hov"],
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color="white",
            corner_radius=8,
        )
        clean_btn.pack(side="right", padx=(2, 4))

        browse_btn = ctk.CTkButton(
            row_frame,
            text="📂" if is_folder else "📄",
            width=30,
            height=28,
            fg_color=t["amber"] if is_folder else t["teal"],
            hover_color=t["amber_hov"] if is_folder else t["teal_hov"],
            font=ctk.CTkFont(size=12),
            text_color="white",
            corner_radius=8,
        )
        browse_btn.pack(side="right", padx=(2, 4))

        row_data: dict[str, Any] = {
            "frame":      row_frame,
            "num_lbl":    num_lbl,
            "var_entry":  var_entry,
            "warn_lbl":   warn_lbl,
            "path_var":   path_var,
            "path_lbl":   path_lbl,
            "dot_lbl":    dot_lbl,
            "clean_btn":  clean_btn,
            "x_btn":      x_btn,
            "browse_btn": browse_btn,
            "path":       clean,
            "is_folder":  is_folder,
        }
        self.rows.append(row_data)

        var_entry.bind("<KeyRelease>", lambda _e: self.validate_all_rows())
        clean_btn.configure(command=lambda rd=row_data: self.clean_row(rd))
        x_btn.configure(command=lambda rd=row_data: self.remove_row(rd))
        browse_btn.configure(command=lambda rd=row_data: self._pick_for_row(rd))
        path_lbl.bind("<Button-1>", lambda _e, rd=row_data: self._pick_for_row(rd))
        path_lbl.bind("<Enter>", lambda _e, rd=row_data: self._show_full_path_hint(rd))

        row_frame.bind("<Enter>", lambda _e, rf=row_frame: rf.configure(fg_color=self.theme["row_hover"]))
        row_frame.bind("<Leave>", lambda _e, rd=row_data: self._restore_row_bg(rd))

        self.refresh_rows()

    def _restore_row_bg(self, rd: dict[str, Any]) -> None:
        idx = self.rows.index(rd) if rd in self.rows else 0
        rd["frame"].configure(fg_color=self._row_bg(idx))

    def _show_full_path_hint(self, rd: dict[str, Any]) -> None:
        if rd["path"]:
            self.flash_status(rd["path"], color=self.theme["text_muted"], duration_ms=3000)

    def _pick_for_row(self, rd: dict[str, Any]) -> None:
        if rd["is_folder"]:
            p = filedialog.askdirectory(title="Select a folder")
        else:
            p = filedialog.askopenfilename(title="Select a file")
        if p:
            self.apply_path(rd, p)

    def clean_row(self, rd: dict[str, Any]) -> None:
        t = self.theme
        path = rd["path"].strip()
        if not path:
            self.flash_status("⚠  No file selected — pick one first", color=t["accent"])
            return

        if not os.path.exists(path):
            self.flash_status("⚠  Path does not exist", color=t["accent"])
            messagebox.showerror("Not Found", f"Path does not exist:\n{path}")
            return

        name = os.path.basename(path)
        is_dir = os.path.isdir(path)
        kind = "folder" if is_dir else "file"

        confirmed = messagebox.askyesno(
            "Confirm Clean",
            f"Delete ALL contents of this {kind}?\n\n{path}\n\n"
            + (
                "This will remove all files inside the folder."
                if is_dir
                else "This will wipe the file content (the file itself stays)."
            ),
            icon="warning",
        )
        if not confirmed:
            return

        try:
            if is_dir:
                for item in os.listdir(path):
                    item_path = os.path.join(path, item)
                    if os.path.isfile(item_path) or os.path.islink(item_path):
                        os.remove(item_path)
                    elif os.path.isdir(item_path):
                        shutil.rmtree(item_path)
                msg = "✓  Folder cleaned — all contents deleted"
            else:
                with open(path, "wb"):
                    pass
                msg = "✓  File wiped — contents deleted"

            rd["clean_btn"].configure(
                text="✔ Done",
                fg_color=t["green"],
                hover_color=t["green_hov"],
                state="disabled",
            )
            rd["dot_lbl"].configure(text="●", text_color=t["dot_green"])
            self.flash_status(msg)
            print(f"\n  🗑  Cleaned: {path}")

        except PermissionError:
            self.flash_status(f"⚠  Permission denied: {name}", color=t["accent"])
            messagebox.showerror(
                "Permission Error",
                f"Cannot clean:\n{path}\n\nFile may be open or protected.",
            )
        except Exception as exc:
            self.flash_status(f"⚠  Error: {exc}", color=t["accent"])
            messagebox.showerror("Error", f"Failed to clean:\n{path}\n\n{exc}")

    def remove_row(self, rd: dict[str, Any]) -> None:
        if rd in self.rows:
            self.rows.remove(rd)
        rd["frame"].destroy()
        self.refresh_rows()

    def clear_all(self) -> None:
        for r in list(self.rows):
            r["frame"].destroy()
        self.rows.clear()
        self.refresh_rows()
        self.flash_status("All rows cleared", color=self.theme["text_muted"])

    # ── Header / Drop-Zone Actions ────────────────────────────────────────
    def add_files_dialog(self) -> None:
        paths = filedialog.askopenfilenames(title="Select file(s)")
        if not paths:
            return
        for p in paths:
            stem = os.path.splitext(os.path.basename(p))[0]
            self.add_row(var_name=sanitize_varname(stem), path=p, is_folder=False)
        last_clean = clean_path(paths[-1])
        self.root.clipboard_clear()
        self.root.clipboard_append(last_clean)
        count = len(paths)
        self.flash_status(f"✓  Added {count} file{'s' if count != 1 else ''}")

    def add_folder_dialog(self) -> None:
        p = filedialog.askdirectory(title="Select a folder")
        if not p:
            return
        stem = os.path.basename(p.rstrip("/\\")) or "Folder"
        self.add_row(var_name=sanitize_varname(stem, fallback="folder_path"), path=p, is_folder=True)
        self.root.clipboard_clear()
        self.root.clipboard_append(clean_path(p))
        self.flash_status("✓  Folder added")

    # ── Apply & Close ─────────────────────────────────────────────────────
    def apply_and_close(self) -> None:
        global _prev_injected

        for old in _prev_injected:
            self.caller_globals.pop(old, None)
        _prev_injected = set()

        mapping: dict[str, str] = {}
        invalid: list[str] = []

        for r in self.rows:
            var = r["var_entry"].get().strip()
            path = r["path"].strip()
            if not var or not path:
                continue
            if not is_valid_varname(var):
                invalid.append(var)
                continue
            mapping[var] = path

        for var, path in mapping.items():
            self.caller_globals[var] = path
            _prev_injected.add(var)

        self.mapping = mapping

        sep = "─" * 62
        print(f"\n{sep}")
        print(f"  📁  {self.title} v{__version__} — Variables injected")
        print(sep)
        if mapping:
            for var, path in mapping.items():
                print(f"  {var:<28} =  {path!r}")
        else:
            print("  (nothing mapped)")
        if invalid:
            print(f"\n  ⚠  Skipped invalid names: {', '.join(invalid)}")
        print(f"{sep}\n")

        self.root.destroy()

    def run(self) -> dict[str, str]:
        self.root.mainloop()
        return self.mapping


# ── Public Functional API ─────────────────────────────────────────────────
def open_file_mapper(title: str = "File Path Mapper") -> dict[str, str]:
    """
    Open the File Path Mapper GUI.

    On Close, each valid mapped variable name is injected into the caller's
    global scope AND returned as a ``{var_name: path}`` dictionary.
    """
    caller_globals = sys._getframe(1).f_globals
    app = FileMapperApp(title=title, caller_globals=caller_globals)
    return app.run()


# ── Entry point ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    mapped_paths = open_file_mapper()

    # Use returned dict or injected global variables directly:
    for var_name, file_path in mapped_paths.items():
        print(f"{var_name} -> {file_path}")
