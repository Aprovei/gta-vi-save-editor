"""Save Editor — UI pause-menu Leonida / GTA VI + i18n."""
from __future__ import annotations

import os
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

import customtkinter as ctk
from PIL import Image, ImageTk

import i18n
import icons
import model

# Pause-menu Leonida — sidebar escura + neon da cidade ao fundo
BG = "#050508"
SURFACE = "#0C0C10"
SURFACE_2 = "#141418"
ELEVATED = "#1A1A22"
ELEVATED_2 = "#22222C"
HOVER = "#2A2A34"
LINE = "#3A3A48"
LINE_SOFT = "#2C2C38"
TEXT = "#F5F5F7"
TEXT_DIM = "#B8B8C2"
TEXT_FAINT = "#7A7A88"
ACCENT = "#FF3D8A"
ACCENT_HOVER = "#E02872"
AQUA = "#3DE7FF"
AQUA_DIM = "#1BB8CC"
WARM = "#FF8A4C"
GOLD = "#F5C76A"
OK = "#5CFFB5"
DANGER = "#FF5C7A"
SELECT_BAR = "#5A5A66"
SELECT_BAR_EDGE = "#8A8A96"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

DISPLAY = "Bahnschrift"
BODY = "Segoe UI"
BODY_B = "Segoe UI Semibold"


def resource_path(*parts: str) -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, *parts)


_LOGO_PIL = None


def _logo_pil():
    global _LOGO_PIL
    if _LOGO_PIL is not None:
        return _LOGO_PIL
    path = resource_path("saveeditor.png")
    if not os.path.isfile(path):
        return None
    from PIL import Image
    _LOGO_PIL = Image.open(path).convert("RGBA")
    return _LOGO_PIL


def logo_image(width: int, height: int | None = None) -> ctk.CTkImage | None:
    pil = _logo_pil()
    if pil is None:
        return None
    if height is None:
        height = max(1, int(width * pil.height / pil.width))
    return ctk.CTkImage(light_image=pil, dark_image=pil, size=(width, height))


def f_display(size=18, weight="bold"):
    return ctk.CTkFont(family=DISPLAY, size=size, weight=weight)


def f_body(size=13, bold=False):
    return ctk.CTkFont(family=BODY_B if bold else BODY, size=size)


class Btn(ctk.CTkButton):
    VARIANTS = {
        "primary": dict(fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color="#FFFFFF", border_width=0),
        "secondary": dict(fg_color=AQUA, hover_color=AQUA_DIM, text_color=BG, border_width=0),
        "ghost": dict(
            fg_color=ELEVATED, hover_color=HOVER, text_color=TEXT,
            border_width=1, border_color=LINE,
        ),
        "soft": dict(fg_color="transparent", hover_color=HOVER, text_color=TEXT_DIM, border_width=0),
        "warm": dict(fg_color=WARM, hover_color="#E57438", text_color=BG, border_width=0),
    }

    def __init__(self, master, variant="ghost", size="md", **kwargs):
        style = dict(self.VARIANTS.get(variant, self.VARIANTS["ghost"]))
        heights = {"sm": 32, "md": 40, "lg": 48}
        fonts = {"sm": f_body(12, True), "md": f_body(13, True), "lg": f_body(14, True)}
        kwargs.setdefault("height", heights[size])
        kwargs.setdefault("corner_radius", 12 if size != "sm" else 10)
        kwargs.setdefault("font", fonts[size])
        super().__init__(master, **style, **kwargs)


class NavItem(ctk.CTkFrame):
    """Item do menu estilo pause GTA VI — ícone SVG + barra clara no selecionado."""

    def __init__(self, master, key, label, icon_name, command, keep=None):
        super().__init__(master, fg_color="transparent", height=48, corner_radius=0)
        self.key = key
        self._command = command
        self._active = False
        self._icon_name = icon_name
        self._keep = keep if keep is not None else []
        self.pack_propagate(False)

        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill="both", expand=True)
        inner.grid_columnconfigure(1, weight=1)

        self._img_dim = icons.ctk_icon(icon_name, size=20, color=TEXT_DIM)
        self._img_on = icons.ctk_icon(icon_name, size=20, color=TEXT)
        self._keep.extend([self._img_dim, self._img_on])

        self.icon_lbl = ctk.CTkLabel(inner, text="", image=self._img_dim, width=28)
        self.icon_lbl.grid(row=0, column=0, padx=(18, 8), sticky="w")

        self.label = ctk.CTkLabel(
            inner, text=label, text_color=TEXT_DIM,
            font=f_body(15), anchor="w",
        )
        self.label.grid(row=0, column=1, sticky="ew", padx=(0, 16))

        for w in (self, inner, self.icon_lbl, self.label):
            w.bind("<Button-1>", self._click)
            w.bind("<Enter>", self._enter)
            w.bind("<Leave>", self._leave)

    def _click(self, _e=None):
        self._command()

    def _enter(self, _e=None):
        if not self._active:
            self.configure(fg_color=HOVER)

    def _leave(self, _e=None):
        if not self._active:
            self.configure(fg_color="transparent")

    def set_label(self, text: str):
        self.label.configure(text=text)

    def set_active(self, active: bool):
        self._active = active
        if active:
            self.configure(fg_color=SELECT_BAR)
            self.icon_lbl.configure(image=self._img_on)
            self.label.configure(text_color=TEXT, font=f_body(15, True))
        else:
            self.configure(fg_color="transparent")
            self.icon_lbl.configure(image=self._img_dim)
            self.label.configure(text_color=TEXT_DIM, font=f_body(15))


class Field(ctk.CTkFrame):
    """Campo empilhado: label acima, input abaixo — mais premium que label|input."""

    def __init__(self, master, label, var, width=None, accent=False, placeholder=""):
        super().__init__(master, fg_color="transparent")
        ctk.CTkLabel(
            self, text=label.upper(), text_color=TEXT_FAINT,
            font=f_body(10, True), anchor="w",
        ).pack(fill="x", pady=(0, 6))
        self.entry = ctk.CTkEntry(
            self, textvariable=var, height=40, corner_radius=12,
            border_width=1, border_color=ACCENT if accent else LINE_SOFT,
            fg_color=BG, text_color=GOLD if accent else TEXT,
            font=f_body(13, bold=accent), placeholder_text=placeholder,
        )
        if width:
            self.entry.configure(width=width)
            self.entry.pack(anchor="w")
        else:
            self.entry.pack(fill="x")


class Metric(ctk.CTkFrame):
    def __init__(self, master, eyebrow, value_var, foot=""):
        super().__init__(
            master, fg_color=ELEVATED, corner_radius=18,
            border_width=1, border_color=LINE_SOFT, height=118, width=200,
        )
        self.grid_propagate(False)
        self.pack_propagate(False)
        inner = ctk.CTkFrame(self, fg_color="transparent", height=118)
        inner.pack(fill="both", expand=True)
        inner.pack_propagate(False)
        ctk.CTkLabel(
            inner, text=eyebrow.upper(), text_color=ACCENT,
            font=f_body(10, True), anchor="w", height=18,
        ).pack(fill="x", padx=18, pady=(16, 0))
        ctk.CTkLabel(
            inner, textvariable=value_var, text_color=TEXT,
            font=f_display(20), anchor="w", height=34,
        ).pack(fill="x", padx=18, pady=(6, 0))
        ctk.CTkLabel(
            inner, text=foot or " ", text_color=TEXT_FAINT,
            font=f_body(11), anchor="w", height=18,
        ).pack(fill="x", padx=18, pady=(6, 14))


class Section(ctk.CTkFrame):
    def __init__(self, master, title, subtitle=""):
        super().__init__(
            master, fg_color=ELEVATED, corner_radius=18,
            border_width=1, border_color=LINE_SOFT,
        )
        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", padx=18, pady=(16, 8))
        ctk.CTkLabel(
            head, text=title, text_color=TEXT,
            font=f_display(15), anchor="w",
        ).pack(fill="x")
        if subtitle:
            ctk.CTkLabel(
                head, text=subtitle, text_color=TEXT_DIM,
                font=f_body(12), anchor="w", wraplength=740, justify="left",
            ).pack(fill="x", pady=(4, 0))
        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True, padx=18, pady=(4, 18))


class ChipBar(ctk.CTkFrame):
    def __init__(self, master, items):
        super().__init__(master, fg_color="transparent")
        for text, cmd in items:
            Btn(self, variant="ghost", size="sm", text=text, width=108, command=cmd).pack(
                side="left", padx=(0, 8), pady=2,
            )


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        cfg = model.load_config()
        i18n.set_lang(cfg.get("lang") or "pt-BR")
        self.title(i18n.t("app.title"))
        self.geometry("1420x900")
        self.minsize(960, 640)
        self.configure(fg_color=BG)
        self._set_window_icon()
        self.bind("<Configure>", self._on_resize)

        self.save = None
        self.saves = []
        self.names = model.load_names()
        self._stat_rows = {}
        self._item_rows = {}
        self._attr_rows = {}
        self._backup_rows = {}
        self._wallet_vars = []
        self._bank_nodes = {}
        self._nav = {}
        self._pages = {}
        self._busy = False
        self._autoload = True
        self._workspace = None
        self._setup = None
        self._page_title = None
        self._page_sub = None
        self._logo_refs = []
        self._current_page = "inicio"
        self._lang_btns = {}
        self._i18n_widgets = {}
        self._saves_panel = None
        self._sidebar = None
        self._resize_job = None

        self.card_money = tk.StringVar(value="—")
        self.card_health = tk.StringVar(value="—")
        self.card_clock = tk.StringVar(value="—")
        self.card_slot = tk.StringVar(value="—")

        self._build()
        self.after(80, self._bootstrap)

    def _set_window_icon(self):
        pil = _logo_pil()
        if pil is None:
            return
        ico = resource_path("saveeditor.ico")
        if os.path.isfile(ico):
            try:
                self.iconbitmap(ico)
                return
            except Exception:
                pass
        try:
            from PIL import ImageTk
            thumb = pil.copy()
            thumb.thumbnail((64, 64))
            photo = ImageTk.PhotoImage(thumb)
            self._logo_refs.append(photo)
            self.iconphoto(True, photo)
        except Exception:
            pass

    def _brand_logo(self, parent, width: int, height: int | None = None):
        img = logo_image(width, height)
        if img is None:
            ctk.CTkLabel(
                parent, text="SAVE EDITOR", text_color=TEXT,
                font=f_display(18), anchor="w",
            ).pack(fill="x")
            return None
        self._logo_refs.append(img)
        label = ctk.CTkLabel(parent, text="", image=img)
        label.pack(anchor="w")
        return label

    # ================================================================= shell
    def _build(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._workspace = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        self._workspace.grid(row=0, column=0, sticky="nsew")
        self._workspace.grid_columnconfigure(1, weight=1)
        self._workspace.grid_rowconfigure(0, weight=1)

        self._build_sidebar(self._workspace)
        self._build_main(self._workspace)
        self._show_page("inicio")
        self._build_setup()

    def _build_sidebar(self, parent):
        # Sidebar responsiva: scroll no meio + rodapé fixo (Gravar sempre visível)
        side = ctk.CTkFrame(parent, width=280, corner_radius=0, fg_color="#0A0A0E")
        side.grid(row=0, column=0, sticky="nsw")
        side.grid_propagate(False)
        side.grid_rowconfigure(0, weight=1)
        self._sidebar = side

        scroll = ctk.CTkScrollableFrame(
            side, fg_color="transparent",
            scrollbar_button_color=LINE, scrollbar_button_hover_color=ACCENT_HOVER,
        )
        scroll.grid(row=0, column=0, sticky="nsew")

        brand = ctk.CTkFrame(scroll, fg_color="transparent")
        brand.pack(fill="x", padx=16, pady=(12, 4))
        self._brand_logo(brand, width=180, height=135)

        nav = ctk.CTkFrame(scroll, fg_color="transparent")
        nav.pack(fill="x", pady=(4, 0))
        self._nav.clear()
        for key, label_key, icon_name in i18n.nav_items():
            item = NavItem(
                nav, key, i18n.t(label_key), icon_name,
                command=lambda k=key: self._show_page(k),
                keep=self._logo_refs,
            )
            item.pack(fill="x", pady=1)
            self._nav[key] = item

        lang_wrap = ctk.CTkFrame(scroll, fg_color="transparent")
        lang_wrap.pack(fill="x", padx=12, pady=(16, 8))
        self._lang_label = ctk.CTkLabel(
            lang_wrap, text=i18n.t("nav.language").upper(), text_color=TEXT_FAINT,
            font=f_body(10, True), anchor="w",
        )
        self._lang_label.pack(fill="x", pady=(0, 8))
        row = ctk.CTkFrame(lang_wrap, fg_color="transparent")
        row.pack(fill="x")
        self._lang_row = row
        self._lang_btns = {}
        self._lang_flag_imgs = {}
        for i, code in enumerate(i18n.LANGS):
            row.grid_columnconfigure(i, weight=1, uniform="langflags")
            flag = icons.flag_ctk(code, size=24)
            self._logo_refs.append(flag)
            self._lang_flag_imgs[code] = flag
            btn = ctk.CTkButton(
                row, text="", image=flag, width=40, height=30, corner_radius=6,
                command=lambda c=code: self.set_language(c),
                fg_color=SELECT_BAR if code == i18n.get_lang() else ELEVATED,
                hover_color=HOVER, border_width=0,
            )
            # grid uniforme: na sidebar estreita a ES não some pra fora
            btn.grid(row=0, column=i, sticky="ew", padx=3, pady=0)
            self._lang_btns[code] = btn

        foot = ctk.CTkFrame(side, fg_color=SURFACE_2, corner_radius=0)
        foot.grid(row=1, column=0, sticky="ew")
        inner = ctk.CTkFrame(foot, fg_color="transparent")
        inner.pack(fill="x", padx=14, pady=14)
        self.also = tk.BooleanVar(value=False)
        self._mirror_chk = ctk.CTkCheckBox(
            inner, text=i18n.t("action.mirror"), variable=self.also,
            text_color=TEXT_DIM, fg_color=ACCENT, hover_color=ACCENT_HOVER,
            border_color=LINE, checkmark_color="#FFFFFF",
            font=f_body(12),
        )
        self._mirror_chk.pack(anchor="w", pady=(0, 10))
        self._save_btn = Btn(
            inner, variant="primary", size="lg",
            text=i18n.t("action.save"), command=self.save_file,
        )
        self._save_btn.pack(fill="x")

    def _build_setup(self):
        self._setup = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        self._setup.grid(row=0, column=0, sticky="nsew")

        card = ctk.CTkFrame(
            self._setup, fg_color=SURFACE, corner_radius=28,
            border_width=1, border_color=LINE, width=560,
        )
        card.place(relx=0.5, rely=0.5, anchor="center")
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(padx=44, pady=44)

        self._brand_logo(inner, width=300, height=225)
        self._setup_title = ctk.CTkLabel(
            inner, text=i18n.t("setup.title"), text_color=TEXT,
            font=f_display(28), justify="left",
        )
        self._setup_title.pack(anchor="w", pady=(14, 10))
        self._setup_body = ctk.CTkLabel(
            inner, text=i18n.t("setup.body"),
            text_color=TEXT_DIM, justify="left", font=f_body(14),
        )
        self._setup_body.pack(anchor="w", pady=(0, 24))
        self._setup_pick = Btn(
            inner, variant="primary", size="lg",
            text=i18n.t("setup.pick"), command=self.browse,
        )
        self._setup_pick.pack(fill="x", pady=(0, 10))
        self._setup_scan = Btn(
            inner, variant="ghost", size="md",
            text=i18n.t("setup.scan"), command=self._retry_discover,
        )
        self._setup_scan.pack(fill="x")
        self._setup_status = ctk.CTkLabel(inner, text="", text_color=TEXT_FAINT, font=f_body(12), anchor="w")
        self._setup_status.pack(fill="x", pady=(18, 0))
        self._show_setup(False)

    def _show_setup(self, visible: bool):
        if visible:
            self._setup.tkraise()
            self._setup.grid()
        else:
            self._setup.grid_remove()
            if self._workspace is not None:
                self._workspace.tkraise()

    def _set_main_background(self):
        path = resource_path("bg_leonida.png")
        if not os.path.isfile(path):
            return
        try:
            pil = Image.open(path).convert("RGB")
            # escurece um pouco pra UI legível
            from PIL import ImageEnhance
            pil = ImageEnhance.Brightness(pil).enhance(0.55)
            img = ctk.CTkImage(light_image=pil, dark_image=pil, size=(1100, 900))
            self._logo_refs.append(img)
            self._bg_label.configure(image=img)
        except Exception:
            pass

    def _build_main(self, parent):
        main = ctk.CTkFrame(parent, fg_color=BG, corner_radius=0)
        main.grid(row=0, column=1, sticky="nsew")
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(1, weight=1)
        self._main = main

        # Fundo neon blur (pause menu) atrás de tudo
        self._bg_label = ctk.CTkLabel(main, text="", fg_color=BG)
        self._bg_label.place(x=0, y=0, relwidth=1, relheight=1)
        self._set_main_background()
        self._bg_label.lower()

        self._build_topbar(main)

        content = ctk.CTkFrame(main, fg_color="transparent")
        content.grid(row=1, column=0, sticky="nsew", padx=20, pady=(8, 8))
        content.grid_columnconfigure(1, weight=1)
        content.grid_rowconfigure(0, weight=1)

        self._build_saves(content)

        right = ctk.CTkFrame(content, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)

        page_head = ctk.CTkFrame(right, fg_color="transparent")
        page_head.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        self._page_title = ctk.CTkLabel(
            page_head, text=i18n.t("page.home.title"), text_color=TEXT, font=f_display(28), anchor="w",
        )
        self._page_title.pack(fill="x")
        self._page_sub = ctk.CTkLabel(
            page_head, text=i18n.t("page.home.sub"), text_color=TEXT_DIM, font=f_body(13), anchor="w",
        )
        self._page_sub.pack(fill="x", pady=(2, 0))
        self.header = ctk.CTkLabel(
            page_head, text=i18n.t("saves.none_open"), text_color=TEXT_FAINT, font=f_body(12), anchor="w",
        )
        self.header.pack(fill="x", pady=(8, 0))

        pages = ctk.CTkFrame(
            right, fg_color="#121218", corner_radius=18,
            border_width=1, border_color=LINE_SOFT,
        )
        pages.grid(row=1, column=0, sticky="nsew")
        pages.grid_columnconfigure(0, weight=1)
        pages.grid_rowconfigure(0, weight=1)

        self._pages["inicio"] = self._page_inicio(pages)
        self._pages["personagem"] = self._page_personagem(pages)
        self._pages["rel"] = self._page_rel(pages)
        self._pages["money"] = self._page_money(pages)
        self._pages["items"] = self._page_items(pages)
        self._pages["attr"] = self._page_attr(pages)
        self._pages["stats"] = self._page_stats(pages)
        self._pages["backups"] = self._page_backups(pages)

        status = ctk.CTkFrame(main, fg_color="#0E0E14", height=36, corner_radius=0)
        status.grid(row=2, column=0, sticky="ew")
        status.grid_propagate(False)
        self.status = tk.StringVar(value="OK")
        ctk.CTkLabel(
            status, textvariable=self.status, text_color=TEXT_DIM,
            font=f_body(12), anchor="w",
        ).pack(side="left", padx=20)
        self.status_dot = ctk.CTkLabel(status, text="●", text_color=OK, font=f_body(11))
        self.status_dot.pack(side="right", padx=16)

    def _build_topbar(self, main):
        top = ctk.CTkFrame(main, fg_color="#0E0E14", height=64, corner_radius=0)
        top.grid(row=0, column=0, sticky="ew")
        top.grid_propagate(False)

        row = ctk.CTkFrame(top, fg_color="transparent")
        row.pack(fill="both", expand=True, padx=16, pady=12)
        row.grid_columnconfigure(1, weight=1)

        self._profile_lbl = ctk.CTkLabel(
            row, text=i18n.t("profile.label"), text_color=TEXT_FAINT, font=f_body(10, True),
        )
        self._profile_lbl.grid(row=0, column=0, padx=(0, 10))
        self.profile = tk.StringVar()
        self._profile_entry = ctk.CTkEntry(
            row, textvariable=self.profile, height=38, corner_radius=12,
            border_width=1, border_color=LINE_SOFT, fg_color=BG, text_color=TEXT,
            placeholder_text=i18n.t("profile.placeholder"), font=f_body(13),
        )
        self._profile_entry.grid(row=0, column=1, sticky="ew")
        self._btn_browse = Btn(
            row, variant="ghost", size="md", text=i18n.t("action.browse"),
            width=110, command=self.browse,
        )
        self._btn_browse.grid(row=0, column=2, padx=(10, 0))

    def _build_saves(self, content):
        left = ctk.CTkFrame(
            content, width=300, fg_color="#121218", corner_radius=18,
            border_width=1, border_color=LINE_SOFT,
        )
        left.grid(row=0, column=0, sticky="nsw", padx=(0, 16))
        left.grid_propagate(False)
        left.grid_rowconfigure(1, weight=1)
        self._saves_panel = left

        head = ctk.CTkFrame(left, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 8))
        self._saves_title = ctk.CTkLabel(
            head, text=i18n.t("saves.title"), text_color=TEXT, font=f_display(16),
        )
        self._saves_title.pack(side="left")
        self._saves_recent = ctk.CTkLabel(
            head, text=i18n.t("saves.recent"), text_color=TEXT_FAINT, font=f_body(11),
        )
        self._saves_recent.pack(side="right")

        self.slot_list = tk.Listbox(
            left, exportselection=False, bg=ELEVATED, fg=TEXT,
            selectbackground=SELECT_BAR, selectforeground="#FFFFFF",
            activestyle="none", highlightthickness=0, bd=0, relief="flat",
            font=(BODY, 10),
        )
        self.slot_list.grid(row=1, column=0, sticky="nsew", padx=12)
        self.slot_list.bind("<<ListboxSelect>>", self._on_slot_click)
        self.slot_list.bind("<Double-Button-1>", lambda _e: self.open_selected())
        self._slot_open_after = None

        actions = ctk.CTkFrame(left, fg_color="transparent")
        actions.grid(row=2, column=0, sticky="ew", padx=12, pady=12)
        self._btn_open = Btn(
            actions, variant="primary", size="md",
            text=i18n.t("saves.open"), command=self.open_selected,
        )
        self._btn_open.pack(fill="x", pady=(0, 6))
        self._btn_dup = Btn(
            actions, variant="secondary", size="md",
            text=i18n.t("saves.duplicate"), command=self.duplicate_selected,
        )
        self._btn_dup.pack(fill="x", pady=(0, 6))
        row2 = ctk.CTkFrame(actions, fg_color="transparent")
        row2.pack(fill="x")
        self._btn_export = Btn(
            row2, variant="ghost", size="sm", text=i18n.t("saves.export"),
            width=120, command=self.export_selected,
        )
        self._btn_export.pack(side="left", expand=True, fill="x", padx=(0, 4))
        self._btn_folder = Btn(
            row2, variant="ghost", size="sm", text=i18n.t("saves.folder"),
            width=120, command=self.open_selected_folder,
        )
        self._btn_folder.pack(side="left", expand=True, fill="x", padx=(4, 0))

    def _show_page(self, key: str):
        self._current_page = key
        title, sub = i18n.page_meta(key)
        if self._page_title:
            self._page_title.configure(text=title)
        if self._page_sub:
            self._page_sub.configure(text=sub)
        for k, frame in self._pages.items():
            if k == key:
                frame.grid(row=0, column=0, sticky="nsew")
            else:
                frame.grid_forget()
        for k, item in self._nav.items():
            item.set_active(k == key)

    def set_language(self, lang: str):
        i18n.set_lang(lang)
        cfg = model.load_config()
        cfg["lang"] = lang
        model.save_config(cfg)
        self.title(i18n.t("app.title"))
        self._apply_language()

    def _apply_language(self):
        # nav
        for key, label_key, _icon in i18n.nav_items():
            if key in self._nav:
                self._nav[key].set_label(i18n.t(label_key))
        for code, btn in self._lang_btns.items():
            btn.configure(fg_color=SELECT_BAR if code == i18n.get_lang() else ELEVATED)
        if hasattr(self, "_lang_label"):
            self._lang_label.configure(text=i18n.t("nav.language").upper())
        if hasattr(self, "_mirror_chk"):
            self._mirror_chk.configure(text=i18n.t("action.mirror"))
        if hasattr(self, "_save_btn"):
            self._save_btn.configure(text=i18n.t("action.save"))
        # topbar / saves
        for attr, key in (
            ("_profile_lbl", "profile.label"),
            ("_btn_browse", "action.browse"),
            ("_saves_title", "saves.title"),
            ("_saves_recent", "saves.recent"),
            ("_btn_open", "saves.open"),
            ("_btn_dup", "saves.duplicate"),
            ("_btn_export", "saves.export"),
            ("_btn_folder", "saves.folder"),
            ("_setup_title", "setup.title"),
            ("_setup_body", "setup.body"),
            ("_setup_pick", "setup.pick"),
            ("_setup_scan", "setup.scan"),
        ):
            w = getattr(self, attr, None)
            if w is not None:
                try:
                    w.configure(text=i18n.t(key))
                except Exception:
                    pass
        if hasattr(self, "_profile_entry"):
            self._profile_entry.configure(placeholder_text=i18n.t("profile.placeholder"))
        if hasattr(self, "_home_overview"):
            self._home_overview.configure(text=i18n.t("home.overview"))
        if hasattr(self, "_home_ready"):
            self._home_ready.configure(text=i18n.t("home.ready"))
        if hasattr(self, "_home_hint"):
            self._home_hint.configure(text=i18n.t("home.hint"))
        for code, btn in self._lang_btns.items():
            btn.configure(fg_color=SELECT_BAR if code == i18n.get_lang() else ELEVATED)
        self._show_page(self._current_page)
        if not self.save and hasattr(self, "header"):
            self.header.configure(text=i18n.t("saves.none_open"))

    def _scroll(self, parent):
        page = ctk.CTkFrame(parent, fg_color="transparent")
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(0, weight=1)
        scroll = ctk.CTkScrollableFrame(
            page, fg_color="transparent",
            scrollbar_button_color=LINE, scrollbar_button_hover_color=ACCENT_HOVER,
        )
        scroll.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        scroll.grid_columnconfigure(0, weight=1)
        return page, scroll

    def _grid_fields(self, parent, fields, cols=2):
        grid = ctk.CTkFrame(parent, fg_color="transparent")
        grid.pack(fill="x")
        for c in range(cols):
            grid.grid_columnconfigure(c, weight=1, uniform="f")
        for i, (label, var, kw) in enumerate(fields):
            cell = ctk.CTkFrame(grid, fg_color="transparent")
            cell.grid(row=i // cols, column=i % cols, sticky="ew", padx=(0 if i % cols == 0 else 8, 8 if i % cols == 0 else 0), pady=6)
            Field(cell, label, var, **kw).pack(fill="x")

    # ================================================================= pages
    def _page_inicio(self, parent):
        page, scroll = self._scroll(parent)

        hero = ctk.CTkFrame(
            scroll, fg_color=ELEVATED_2, corner_radius=20,
            border_width=1, border_color=LINE,
        )
        hero.pack(fill="x", padx=8, pady=8)
        self._home_overview = ctk.CTkLabel(
            hero, text=i18n.t("home.overview"), text_color=ACCENT,
            font=f_body(10, True), anchor="w",
        )
        self._home_overview.pack(fill="x", padx=22, pady=(20, 0))
        self._home_ready = ctk.CTkLabel(
            hero, text=i18n.t("home.ready"), text_color=TEXT,
            font=f_display(24), anchor="w",
        )
        self._home_ready.pack(fill="x", padx=22, pady=(6, 4))
        self._home_hint = ctk.CTkLabel(
            hero, text=i18n.t("home.hint"),
            text_color=TEXT_DIM, font=f_body(13), anchor="w", wraplength=780, justify="left",
        )
        self._home_hint.pack(fill="x", padx=22, pady=(0, 20))

        metrics = ctk.CTkFrame(scroll, fg_color="transparent")
        metrics.pack(fill="x", padx=8, pady=4)
        metrics.grid_rowconfigure(0, minsize=118, weight=0)
        for i in range(4):
            metrics.grid_columnconfigure(i, weight=1, uniform="m")
        Metric(metrics, i18n.t("metric.money"), self.card_money, i18n.t("metric.wallet")).grid(
            row=0, column=0, sticky="ew", padx=5, pady=0, ipady=0,
        )
        Metric(metrics, i18n.t("metric.health"), self.card_health, "HP").grid(
            row=0, column=1, sticky="ew", padx=5, pady=0, ipady=0,
        )
        Metric(metrics, i18n.t("metric.clock"), self.card_clock, "in-game").grid(
            row=0, column=2, sticky="ew", padx=5, pady=0, ipady=0,
        )
        Metric(metrics, i18n.t("metric.slot"), self.card_slot, "SARC").grid(
            row=0, column=3, sticky="ew", padx=5, pady=0, ipady=0,
        )

        sec = Section(scroll, "Ações rápidas", "Aplicam no save aberto. Depois clique em Gravar save.")
        sec.pack(fill="x", padx=8, pady=10)
        ChipBar(sec.body, [
            ("Vida cheia", self.quick_full_health),
            ("$ 50.000", lambda: self.quick_money(50_000)),
            ("$ 250.000", lambda: self.quick_money(250_000)),
            ("$ 1.000.000", lambda: self.quick_money(1_000_000)),
        ]).pack(fill="x")
        ChipBar(sec.body, [
            ("Meio-dia", lambda: self.quick_clock(12, 0)),
            ("Anoitecer", lambda: self.quick_clock(19, 30)),
            ("Madrugada", lambda: self.quick_clock(2, 0)),
            ("Limpar cheat", self.quick_clear_cheat),
        ]).pack(fill="x", pady=(8, 0))

        tips = Section(scroll, "Fluxo recomendado")
        tips.pack(fill="x", padx=8, pady=(0, 10))
        ctk.CTkLabel(
            tips.body,
            text="1. Confira o overview  ·  2. Ajuste personagem / dinheiro / inventário  ·  3. Gravar save\n"
                 "O save mais recente abre sozinho. Em Backups você pode voltar qualquer 0.bak-* automático.\n"
                 "Feche o LARP antes de restaurar ou gravar.",
            text_color=TEXT_DIM, justify="left", font=f_body(12), anchor="w",
        ).pack(fill="x")
        return page

    def _page_personagem(self, parent):
        page, scroll = self._scroll(parent)
        self.vars = {}

        ident = Section(scroll, "Identidade")
        ident.pack(fill="x", padx=8, pady=8)
        self.vars["titulo"] = tk.StringVar()
        Field(ident.body, "Nome do save", self.vars["titulo"]).pack(fill="x")

        clock = Section(scroll, "Relógio do jogo", "Data e hora dentro da história.")
        clock.pack(fill="x", padx=8, pady=8)
        for key in ("hora", "minuto", "segundo", "dia", "mes", "ano"):
            self.vars[key] = tk.StringVar()
        self._grid_fields(clock.body, [
            ("Hora", self.vars["hora"], {}),
            ("Minuto", self.vars["minuto"], {}),
            ("Segundo", self.vars["segundo"], {}),
            ("Dia", self.vars["dia"], {}),
            ("Mês (0 = jan)", self.vars["mes"], {}),
            ("Ano", self.vars["ano"], {}),
        ], cols=3)
        ChipBar(clock.body, [
            ("Meio-dia", lambda: self.quick_clock(12, 0)),
            ("18:00", lambda: self.quick_clock(18, 0)),
            ("22:00", lambda: self.quick_clock(22, 0)),
            ("03:00", lambda: self.quick_clock(3, 0)),
        ]).pack(fill="x", pady=(10, 0))

        life = Section(scroll, "Vida")
        life.pack(fill="x", padx=8, pady=8)
        self.vars["vida"] = tk.StringVar()
        self.vars["vidamax"] = tk.StringVar()
        self._grid_fields(life.body, [
            ("Vida atual", self.vars["vida"], {}),
            ("Vida máxima", self.vars["vidamax"], {}),
        ])
        ChipBar(life.body, [
            ("Encher", self.quick_full_health),
            ("100 / 100", lambda: self._set_health_pair(100, 100)),
            ("200 / 200", lambda: self._set_health_pair(200, 200)),
        ]).pack(fill="x", pady=(10, 0))

        pos = Section(scroll, "Posição no mapa")
        pos.pack(fill="x", padx=8, pady=8)
        for key in ("x", "y", "z"):
            self.vars[key] = tk.StringVar()
        self._grid_fields(pos.body, [
            ("X", self.vars["x"], {}),
            ("Y", self.vars["y"], {}),
            ("Z", self.vars["z"], {}),
        ], cols=3)

        flags = Section(scroll, "Flags")
        flags.pack(fill="x", padx=8, pady=8)
        self.vars["cheat"] = tk.StringVar()
        Field(flags.body, "Dinheiro marcado como cheat", self.vars["cheat"], width=140).pack(anchor="w")
        ChipBar(flags.body, [
            ("Limpar (0)", self.quick_clear_cheat),
            ("Marcar (1)", lambda: self.vars["cheat"].set("1")),
        ]).pack(fill="x", pady=(10, 0))
        return page

    def _page_rel(self, parent):
        page, scroll = self._scroll(parent)
        self.rel_vars = {}
        main = Section(scroll, "Jason & Lucia", "Valores do bloco de relacionamento.")
        main.pack(fill="x", padx=8, pady=8)
        keys = (
            "relacionamento", "relacionamento Jason", "relacionamento Lucia",
            "nível", "teto do script", "piso do script",
        )
        for label in keys:
            self.rel_vars[label] = tk.StringVar()
        self._grid_fields(main.body, [(label.capitalize(), self.rel_vars[label], {}) for label in keys])
        ChipBar(main.body, [
            ("Nível 100", lambda: self._set_rel_num("nível", 100)),
            ("Jason 100", lambda: self._set_rel_num("relacionamento Jason", 100)),
            ("Lucia 100", lambda: self._set_rel_num("relacionamento Lucia", 100)),
            ("Tudo 100", self.quick_rel_max),
        ]).pack(fill="x", pady=(10, 0))

        locks = Section(scroll, "Travas", "Use 1/0, true/false ou sim/não.")
        locks.pack(fill="x", padx=8, pady=8)
        for label in ("desativado", "travado"):
            self.rel_vars[label] = tk.StringVar()
        self._grid_fields(locks.body, [
            ("Desativado", self.rel_vars["desativado"], {}),
            ("Travado", self.rel_vars["travado"], {}),
        ])
        ChipBar(locks.body, [
            ("Destravar", lambda: (self.rel_vars["desativado"].set("0"), self.rel_vars["travado"].set("0"))),
            ("Travar", lambda: (self.rel_vars["desativado"].set("1"), self.rel_vars["travado"].set("1"))),
        ]).pack(fill="x", pady=(10, 0))
        return page

    def _page_money(self, parent):
        page, scroll = self._scroll(parent)
        tip = Section(scroll, "Carteira", "currency_cash — o slot muda conforme o valor.")
        tip.pack(fill="x", padx=8, pady=8)
        ChipBar(tip.body, [
            ("$ 10k", lambda: self.quick_money(10_000)),
            ("$ 50k", lambda: self.quick_money(50_000)),
            ("$ 250k", lambda: self.quick_money(250_000)),
            ("$ 1M", lambda: self.quick_money(1_000_000)),
        ]).pack(fill="x")
        self.money_box = ctk.CTkFrame(scroll, fg_color="transparent")
        self.money_box.pack(fill="x", padx=4, pady=4)

        bank = Section(scroll, "Banco BuckMe", "Extrato — não é a carteira.")
        bank.pack(fill="both", expand=True, padx=8, pady=8)
        self.bank_tree = self._tree(bank.body, ("onde", "saldo"), ("Lançamento", "Saldo"), (520, 140), 8)
        self.bank_tree.bind("<<TreeviewSelect>>", self._on_bank_select)
        edit = ctk.CTkFrame(bank.body, fg_color="transparent")
        edit.pack(fill="x", pady=(12, 0))
        self.bank_value = tk.StringVar()
        ctk.CTkEntry(
            edit, textvariable=self.bank_value, width=150, height=40, corner_radius=12,
            border_color=LINE_SOFT, fg_color=BG, text_color=GOLD, font=f_body(13, True),
        ).pack(side="left")
        Btn(edit, variant="secondary", text="Alterar saldo", width=140, command=self.apply_bank).pack(side="left", padx=10)
        return page

    def _page_items(self, parent):
        page = ctk.CTkFrame(parent, fg_color="transparent")
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(1, weight=3)
        page.grid_rowconfigure(3, weight=2)

        bar = ctk.CTkFrame(page, fg_color="transparent")
        bar.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 8))
        self.item_query = tk.StringVar()
        ctk.CTkEntry(
            bar, textvariable=self.item_query, height=40, corner_radius=12,
            border_color=LINE_SOFT, fg_color=BG, text_color=TEXT,
            placeholder_text="Filtrar inventário…", font=f_body(13),
        ).pack(side="left", fill="x", expand=True)
        Btn(bar, variant="ghost", text="Filtrar", width=96, command=self.fill_items).pack(side="left", padx=8)
        Btn(bar, variant="soft", text="Munição", width=96, command=lambda: self._preset_filter("ammo")).pack(side="left")
        Btn(bar, variant="soft", text="Armas", width=90, command=lambda: self._preset_filter("weapon")).pack(side="left", padx=6)

        host = ctk.CTkFrame(page, fg_color="transparent")
        host.grid(row=1, column=0, sticky="nsew", padx=16)
        self.item_tree = self._tree(
            host, ("inv", "item", "slot", "qtd"),
            ("Inventário", "Item", "Slot", "Qtd"), (160, 320, 240, 100),
        )
        self.item_tree.bind("<<TreeviewSelect>>", self._on_item_select)

        edit = ctk.CTkFrame(page, fg_color="transparent")
        edit.grid(row=2, column=0, sticky="ew", padx=16, pady=10)
        self.item_value = tk.StringVar()
        ctk.CTkEntry(
            edit, textvariable=self.item_value, width=120, height=40, corner_radius=12,
            border_color=LINE_SOFT, fg_color=BG, text_color=TEXT,
        ).pack(side="left")
        Btn(edit, variant="secondary", text="Aplicar qtd", width=120, command=self.apply_item).pack(side="left", padx=8)
        Btn(edit, variant="ghost", size="sm", text="x999", width=72, command=lambda: self.item_value.set("999")).pack(side="left")
        Btn(edit, variant="ghost", size="sm", text="x9999", width=80, command=lambda: self.item_value.set("9999")).pack(side="left", padx=6)

        add = ctk.CTkFrame(page, fg_color=ELEVATED, corner_radius=16, border_width=1, border_color=LINE_SOFT)
        add.grid(row=3, column=0, sticky="nsew", padx=16, pady=(0, 12))
        add.grid_columnconfigure(0, weight=1)
        add.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(
            add, text="ADICIONAR ITEM  ·  catálogo GTA VI (gta6database.com + hashes do save)",
            text_color=ACCENT, font=f_body(11, True), anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 4))

        search = ctk.CTkFrame(add, fg_color="transparent")
        search.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 8))
        search.grid_columnconfigure(0, weight=1)
        self.catalog_query = tk.StringVar()
        ctk.CTkEntry(
            search, textvariable=self.catalog_query, height=36, corner_radius=10,
            border_color=LINE_SOFT, fg_color=BG, text_color=TEXT,
            placeholder_text="Buscar arma, munição, consumível…", font=f_body(12),
        ).grid(row=0, column=0, sticky="ew")
        Btn(search, variant="ghost", size="sm", text="Buscar", width=90, command=self.fill_catalog).grid(
            row=0, column=1, padx=(8, 0),
        )

        cat_host = ctk.CTkFrame(add, fg_color="transparent")
        cat_host.grid(row=2, column=0, sticky="nsew", padx=12)
        self.catalog_tree = self._tree(
            cat_host, ("tipo", "nome", "id"),
            ("Tipo", "Nome (database)", "ID"), (110, 460, 130),
        )
        self._catalog_rows = {}
        self._catalog_all = model.item_catalog()

        add_foot = ctk.CTkFrame(add, fg_color="transparent")
        add_foot.grid(row=3, column=0, sticky="ew", padx=12, pady=12)
        self.catalog_qty = tk.StringVar(value="1")
        ctk.CTkLabel(add_foot, text="Qtd", text_color=TEXT_DIM).pack(side="left")
        ctk.CTkEntry(
            add_foot, textvariable=self.catalog_qty, width=80, height=36, corner_radius=10,
            border_color=LINE_SOFT, fg_color=BG, text_color=TEXT,
        ).pack(side="left", padx=8)
        Btn(add_foot, variant="primary", text="Adicionar ao inventário", width=200, command=self.add_catalog_item).pack(side="left")
        self.catalog_hint = ctk.CTkLabel(add_foot, text="", text_color=TEXT_FAINT, font=f_body(11))
        self.catalog_hint.pack(side="left", padx=12)
        self.after(200, self.fill_catalog)
        return page

    def _page_attr(self, parent):
        page = ctk.CTkFrame(parent, fg_color="transparent")
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(
            page, text="Ordem idêntica à do arquivo de save.",
            text_color=TEXT_DIM, font=f_body(12), anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 8))

        host = ctk.CTkFrame(page, fg_color="transparent")
        host.grid(row=1, column=0, sticky="nsew", padx=16)
        self.attr_tree = self._tree(
            host, ("quem", "indice", "valor"),
            ("Personagem", "Índice", "Valor"), (180, 100, 140),
        )
        self.attr_tree.bind("<<TreeviewSelect>>", self._on_attr_select)

        edit = ctk.CTkFrame(page, fg_color="transparent")
        edit.grid(row=2, column=0, sticky="ew", padx=16, pady=14)
        self.attr_value = tk.StringVar()
        ctk.CTkEntry(
            edit, textvariable=self.attr_value, width=120, height=40, corner_radius=12,
            border_color=LINE_SOFT, fg_color=BG, text_color=TEXT,
        ).pack(side="left")
        Btn(edit, variant="secondary", text="Alterar", width=110, command=self.apply_attr).pack(side="left", padx=8)
        Btn(edit, variant="ghost", size="sm", text="100", width=64, command=lambda: self.attr_value.set("100")).pack(side="left")
        Btn(edit, variant="ghost", size="sm", text="999", width=64, command=lambda: self.attr_value.set("999")).pack(side="left", padx=6)
        return page

    def _page_stats(self, parent):
        page = ctk.CTkFrame(parent, fg_color="transparent")
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(1, weight=1)

        bar = ctk.CTkFrame(page, fg_color="transparent")
        bar.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 10))
        self.stat_query = tk.StringVar(value="money")
        ctk.CTkEntry(
            bar, textvariable=self.stat_query, width=220, height=40, corner_radius=12,
            border_color=LINE_SOFT, fg_color=BG, text_color=TEXT,
            placeholder_text="Buscar estatística…", font=f_body(13),
        ).pack(side="left")
        Btn(bar, variant="ghost", text="Buscar", width=96, command=self.fill_stats).pack(side="left", padx=8)
        for label, q in (("money", "money"), ("wanted", "wanted"), ("xp", "xp"), ("kill", "kill")):
            Btn(bar, variant="soft", size="sm", text=label, width=78, command=lambda qq=q: self._preset_stat(qq)).pack(
                side="left", padx=3,
            )

        host = ctk.CTkFrame(page, fg_color="transparent")
        host.grid(row=1, column=0, sticky="nsew", padx=16)
        self.stat_tree = self._tree(
            host, ("tipo", "stat", "qual", "dono", "valor"),
            ("Tipo", "Estatística", "Detalhe", "Dono", "Valor"),
            (90, 200, 170, 140, 100),
        )
        self.stat_tree.bind("<<TreeviewSelect>>", self._on_stat_select)

        edit = ctk.CTkFrame(page, fg_color="transparent")
        edit.grid(row=2, column=0, sticky="ew", padx=16, pady=14)
        self.stat_value = tk.StringVar()
        ctk.CTkEntry(
            edit, textvariable=self.stat_value, width=160, height=40, corner_radius=12,
            border_color=LINE_SOFT, fg_color=BG, text_color=TEXT,
        ).pack(side="left")
        Btn(edit, variant="secondary", text="Alterar valor", width=140, command=self.apply_stat).pack(side="left", padx=8)
        return page

    def _page_backups(self, parent):
        page = ctk.CTkFrame(parent, fg_color="transparent")
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(2, weight=1)

        tools = ctk.CTkFrame(page, fg_color=ELEVATED, corner_radius=16, border_width=1, border_color=LINE_SOFT)
        tools.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 8))
        ctk.CTkLabel(
            tools, text="GERIR SAVE SELECIONADO",
            text_color=ACCENT, font=f_body(11, True), anchor="w",
        ).pack(fill="x", padx=14, pady=(12, 4))
        ctk.CTkLabel(
            tools,
            text="Duplica o progresso para o outro slot do LARP, exporta um .asav solto ou abre a pasta.",
            text_color=TEXT_DIM, font=f_body(12), anchor="w",
        ).pack(fill="x", padx=14, pady=(0, 8))
        tool_row = ctk.CTkFrame(tools, fg_color="transparent")
        tool_row.pack(fill="x", padx=12, pady=(0, 12))
        Btn(tool_row, variant="secondary", text="Duplicar p/ outro slot", width=190, command=self.duplicate_selected).pack(
            side="left",
        )
        Btn(tool_row, variant="ghost", text="Exportar cópia", width=140, command=self.export_selected).pack(
            side="left", padx=8,
        )
        Btn(tool_row, variant="ghost", text="Abrir pasta do save", width=160, command=self.open_selected_folder).pack(
            side="left",
        )

        bar = ctk.CTkFrame(page, fg_color="transparent")
        bar.grid(row=1, column=0, sticky="ew", padx=16, pady=(8, 10))
        ctk.CTkLabel(
            bar,
            text="Backups criados automaticamente ao gravar (0.bak-…). Feche o LARP antes de restaurar.",
            text_color=TEXT_DIM, font=f_body(12), anchor="w",
        ).pack(side="left", fill="x", expand=True)
        Btn(bar, variant="ghost", text="Atualizar lista", width=130, command=self.fill_backups).pack(side="right")

        host = ctk.CTkFrame(page, fg_color="transparent")
        host.grid(row=2, column=0, sticky="nsew", padx=16)
        self.backup_tree = self._tree(
            host,
            ("quando", "slot", "titulo", "arquivo", "tam"),
            ("Quando", "Slot", "Título no backup", "Arquivo", "Tam."),
            (150, 110, 240, 220, 90),
        )
        self._backup_rows = {}

        actions = ctk.CTkFrame(page, fg_color="transparent")
        actions.grid(row=3, column=0, sticky="ew", padx=16, pady=14)
        Btn(
            actions, variant="primary", text="Restaurar backup selecionado",
            width=240, command=self.restore_selected_backup,
        ).pack(side="left")
        Btn(
            actions, variant="ghost", text="Abrir pasta do backup",
            width=180, command=self.open_backup_folder,
        ).pack(side="left", padx=10)
        self.backup_hint = ctk.CTkLabel(
            actions, text="", text_color=TEXT_FAINT, font=f_body(11), anchor="w",
        )
        self.backup_hint.pack(side="left", fill="x", expand=True)
        return page

    def _tree(self, parent, columns, headings, widths, height=12):
        """Treeview com scroll vertical+horizontal, sem cortar conteúdo."""
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Premium.Treeview", background=ELEVATED, foreground=TEXT, fieldbackground=ELEVATED,
            borderwidth=0, rowheight=30, font=(BODY, 10),
        )
        style.configure(
            "Premium.Treeview.Heading", background=SURFACE_2, foreground=ACCENT,
            relief="flat", font=(BODY_B, 10),
        )
        style.map(
            "Premium.Treeview",
            background=[("selected", ACCENT)],
            foreground=[("selected", "#FFFFFF")],
        )
        wrap = ctk.CTkFrame(parent, fg_color="transparent")
        wrap.pack(fill="both", expand=True)
        wrap.grid_columnconfigure(0, weight=1)
        wrap.grid_rowconfigure(0, weight=1)

        tree = ttk.Treeview(wrap, columns=columns, show="headings", height=height, style="Premium.Treeview")
        for col, text, w in zip(columns, headings, widths):
            tree.heading(col, text=text)
            tree.column(col, width=w, minwidth=max(60, w // 2), stretch=True, anchor="w")

        ysb = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
        xsb = ttk.Scrollbar(wrap, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=ysb.set, xscrollcommand=xsb.set)
        tree.grid(row=0, column=0, sticky="nsew")
        ysb.grid(row=0, column=1, sticky="ns")
        xsb.grid(row=1, column=0, sticky="ew")
        return tree

    # ============================================================== bootstrap
    def _set_status(self, text: str, ok: bool = True):
        self.status.set(text)
        self.status_dot.configure(text_color=OK if ok else DANGER)

    def _bootstrap(self):
        self._set_status("Procurando LARP neste PC…")
        self._setup_status.configure(text="Procurando pastas do LARP…")
        self.after(2500, self._auto_refresh_tick)

        def work():
            profile = model.discover_best_profile()
            self.after(0, lambda: self._on_discovered(profile))

        threading.Thread(target=work, daemon=True).start()

    def _retry_discover(self):
        self._setup_status.configure(text="Buscando de novo…")
        self._set_status("Procurando LARP neste PC…")

        def work():
            profile = model.discover_best_profile()
            self.after(0, lambda: self._on_discovered(profile))

        threading.Thread(target=work, daemon=True).start()

    def _on_discovered(self, profile):
        if not profile:
            self._show_setup(True)
            self._setup_status.configure(text="Nada encontrado. Selecione a pasta do perfil, data ou Larp.")
            self._set_status("Selecione a pasta do seu save.", ok=False)
            return
        self._apply_profile(profile, autoload=True)

    def _apply_profile(self, path, autoload=False):
        resolved = model.resolve_profile(path)
        if not resolved or not model.looks_like_profile(resolved):
            self._show_setup(True)
            self._setup_status.configure(text="Essa pasta não parece um perfil LARP. Tente …\\data\\7952987A.")
            self._set_status("Pasta inválida.", ok=False)
            return
        self.profile.set(resolved)
        model.remember_profile(resolved)
        self._show_setup(False)
        self._autoload = bool(autoload)
        self.refresh_list()

    def browse(self):
        initial = self.profile.get().strip() or os.path.expanduser("~")
        if not os.path.isdir(initial):
            initial = os.path.expanduser("~")
        path = filedialog.askdirectory(
            title="Selecione a pasta do save / LARP / data / 7952987A",
            initialdir=initial,
        )
        if path:
            self._apply_profile(path, autoload=True)

    def _on_resize(self, event=None):
        if event is not None and event.widget is not self:
            return
        if self._resize_job is not None:
            try:
                self.after_cancel(self._resize_job)
            except Exception:
                pass
        self._resize_job = self.after(80, self._apply_responsive)

    def _apply_responsive(self):
        self._resize_job = None
        w = max(1, self.winfo_width())
        side_w = 220 if w < 1000 else (250 if w < 1280 else 280)
        panel_w = 220 if w < 1000 else (260 if w < 1280 else 300)
        if self._sidebar is not None:
            try:
                self._sidebar.configure(width=side_w)
            except Exception:
                pass
        if self._saves_panel is not None:
            try:
                self._saves_panel.configure(width=panel_w)
            except Exception:
                pass
        # bandeiras: botões menores na sidebar estreita pra nenhuma ser cortada
        if getattr(self, "_lang_btns", None):
            fw = 36 if side_w <= 220 else (42 if side_w <= 250 else 48)
            fh = 28 if side_w <= 220 else 30
            for btn in self._lang_btns.values():
                try:
                    btn.configure(width=fw, height=fh)
                except Exception:
                    pass

    def _auto_refresh_tick(self):
        """Atualiza a lista de saves sozinho, sem botão manual."""
        try:
            if not self._busy and self.profile.get().strip() and not self._setup.winfo_ismapped():
                self.refresh_list(quiet=True)
        except Exception:
            pass
        self.after(4000, self._auto_refresh_tick)

    def refresh_list(self, quiet=False):
        profile = self.profile.get().strip()
        if not profile:
            if not quiet:
                self._show_setup(True)
            return
        resolved = model.resolve_profile(profile)
        if resolved and resolved != profile:
            profile = resolved
            self.profile.set(profile)
        try:
            found = model.find_saves(profile)
        except Exception as exc:
            if not quiet:
                messagebox.showerror("Perfil", str(exc))
                self._show_setup(True)
            return
        cur_path = os.path.abspath(self.save.path) if self.save else None
        old_paths = [os.path.abspath(s["path"]) for s in self.saves]
        new_paths = [os.path.abspath(s["path"]) for s in found]
        labels = []
        for i, save in enumerate(found):
            title, slot, when, _flag = model.describe_save(save["path"])
            mark = " ★" if i == 0 else ""
            labels.append(f"  {slot}   {title}   {when}{mark}")

        if quiet and old_paths == new_paths and len(labels) == self.slot_list.size():
            # só atualiza textos (título/hora podem mudar)
            for i, text in enumerate(labels):
                try:
                    if self.slot_list.get(i) != text:
                        self.slot_list.delete(i)
                        self.slot_list.insert(i, text)
                except Exception:
                    break
            self.saves = found
            return

        self.slot_list.delete(0, "end")
        self.saves = found
        if not self.saves:
            if not quiet:
                self._set_status("Nenhum save de história nesta pasta.", ok=False)
            return
        model.remember_profile(profile)
        for text in labels:
            self.slot_list.insert("end", text)

        select = 0
        if cur_path:
            for i, save in enumerate(self.saves):
                if os.path.abspath(save["path"]) == cur_path:
                    select = i
                    break
        if not quiet:
            self.slot_list.selection_clear(0, "end")
            self.slot_list.selection_set(select)
            self.slot_list.activate(select)
            self.slot_list.see(select)
            self.fill_backups()
            self._set_status(f"{len(self.saves)} save(s) · mais recente no topo.")
            if self._autoload:
                self._autoload = False
                self.after(60, self.open_selected)
        else:
            # mantém seleção atual se ainda existir
            try:
                cur_sel = self.slot_list.curselection()
                if not cur_sel:
                    self.slot_list.selection_set(select)
            except Exception:
                pass
            self.fill_backups()

    def _selected_save_entry(self):
        sel = self.slot_list.curselection()
        if not sel:
            return None
        idx = sel[0]
        if idx < 0 or idx >= len(self.saves):
            return None
        return self.saves[idx]

    def duplicate_selected(self):
        entry = self._selected_save_entry()
        if not entry:
            messagebox.showinfo("Duplicar", "Selecione um save na lista.")
            return
        profile = self.profile.get().strip()
        others = model.other_story_saves(profile, entry["path"]) if profile else []
        if not others:
            messagebox.showinfo(
                "Duplicar",
                "Não há outro slot de história neste perfil para receber a cópia.\n"
                "Use Exportar cópia para salvar um arquivo .asav.",
            )
            return
        if len(others) == 1:
            dest = others[0]
        else:
            # escolhe o mais antigo / último da lista (não o recente)
            choices = "\n".join(
                f"{i + 1}. {o['slot']} — {o['header'].get('title') or '(sem nome)'}"
                for i, o in enumerate(others)
            )
            pick = simpledialog.askinteger(
                "Duplicar save",
                f"Para qual slot copiar?\n\n{choices}\n\nDigite o número:",
                minvalue=1,
                maxvalue=len(others),
                parent=self,
            )
            if not pick:
                return
            dest = others[pick - 1]

        src_title = entry["header"].get("title") or "(sem nome)"
        dest_title = dest["header"].get("title") or "(sem nome)"
        ok = messagebox.askyesno(
            "Duplicar save",
            f"Copiar o progresso de:\n  {entry['slot']} — {src_title}\n\n"
            f"para o slot:\n  {dest['slot']} — {dest_title}\n\n"
            "O save atual do destino vira backup 0.bak-…\n"
            "O título da cópia será «Cópia · …».\n"
            "Feche o LARP antes de continuar.",
        )
        if not ok or self._busy:
            return
        self._busy = True
        self._set_status("Duplicando save…")

        def work():
            err = None
            info = None
            try:
                info = model.duplicate_save(entry["path"], dest["path"])
            except Exception as exc:
                err = exc
            self.after(0, lambda: self._on_duplicated(info, err, dest["path"]))

        threading.Thread(target=work, daemon=True).start()

    def _on_duplicated(self, info, err, dest_path):
        self._busy = False
        if err is not None:
            messagebox.showerror("Duplicar", str(err))
            self._set_status("Falha ao duplicar.", ok=False)
            return
        self.refresh_list()
        for i, save in enumerate(self.saves):
            if os.path.abspath(save["path"]) == os.path.abspath(dest_path):
                self.slot_list.selection_clear(0, "end")
                self.slot_list.selection_set(i)
                self.slot_list.activate(i)
                self.after(80, self.open_selected)
                break
        self._set_status(f"Duplicado → {info['slot']} · {info['title']}")
        messagebox.showinfo(
            "Save duplicado",
            f"Cópia gravada em {info['slot']}:\n{info['title']}\n\n"
            "Abra o LARP de novo para ver os dois saves.",
        )

    def export_selected(self):
        entry = self._selected_save_entry()
        if not entry:
            messagebox.showinfo("Exportar", "Selecione um save na lista.")
            return
        title = entry["header"].get("title") or entry["slot"]
        safe = "".join(c if c.isalnum() or c in " -_" else "_" for c in title).strip() or entry["slot"]
        path = filedialog.asksaveasfilename(
            title="Exportar cópia do save",
            defaultextension=".asav",
            initialfile=f"{entry['slot']}_{safe}.asav",
            filetypes=[("ASAV save", "*.asav"), ("Todos", "*.*")],
        )
        if not path:
            return
        try:
            out = model.export_save_copy(entry["path"], path)
        except Exception as exc:
            messagebox.showerror("Exportar", str(exc))
            return
        self._set_status(f"Exportado: {out}")
        messagebox.showinfo("Exportar", f"Cópia salva em:\n{out}")

    def open_selected_folder(self):
        entry = self._selected_save_entry()
        if not entry:
            messagebox.showinfo("Pasta", "Selecione um save na lista.")
            return
        folder = entry.get("folder") or os.path.dirname(entry["path"])
        if not os.path.isdir(folder):
            messagebox.showinfo("Pasta", "Pasta do save não encontrada.")
            return
        os.startfile(folder)

    def _on_slot_click(self, _event=None):
        """Um clique na lista já abre o save."""
        if self._busy:
            return
        sel = self.slot_list.curselection()
        if not sel:
            return
        idx = sel[0]
        if idx < 0 or idx >= len(self.saves):
            return
        path = os.path.abspath(self.saves[idx]["path"])
        if self.save and os.path.abspath(self.save.path) == path:
            return
        if self._slot_open_after is not None:
            try:
                self.after_cancel(self._slot_open_after)
            except Exception:
                pass
        self._slot_open_after = self.after(120, self.open_selected)

    def open_selected(self):
        sel = self.slot_list.curselection()
        if not sel:
            messagebox.showinfo("Save", "Escolha um save na lista.")
            return
        if self._busy:
            return
        path = self.saves[sel[0]]["path"]
        self._busy = True
        self._set_status("Abrindo e decifrando…")

        def work():
            err = None
            save = None
            try:
                save = model.SaveFile(path, self.names)
            except Exception as exc:
                err = exc
            self.after(0, lambda: self._on_opened(save, err))

        threading.Thread(target=work, daemon=True).start()

    def _on_opened(self, save, err):
        self._busy = False
        if err is not None:
            messagebox.showerror("Não abriu", str(err))
            self._set_status("Falha ao abrir.", ok=False)
            return
        self.save = save
        self._fill_all()
        self._show_setup(False)
        self._show_page("inicio")
        self._set_status(f"Aberto: {self.save.title}")

    # ================================================================= fill
    def _fill_all(self):
        sf = self.save
        title, slot, when, _flag = model.describe_save(sf.path)
        self.header.configure(text=f"{title}  ·  {slot}  ·  {when}")
        self.card_slot.set(slot)

        clock = sf.clock()
        self.vars["titulo"].set(sf.title)
        self.vars["hora"].set(clock.get("hora", ""))
        self.vars["minuto"].set(clock.get("minuto", ""))
        self.vars["segundo"].set(clock.get("segundo", ""))
        self.vars["dia"].set(clock.get("dia", ""))
        self.vars["mes"].set(clock.get("mês", ""))
        self.vars["ano"].set(clock.get("ano", ""))
        h = clock.get("hora", 0) or 0
        m = clock.get("minuto", 0) or 0
        self.card_clock.set(f"{int(h):02d}:{int(m):02d}")

        vida, vmax = sf.health()
        self.vars["vida"].set(vida if vida is not None else "")
        self.vars["vidamax"].set(vmax if vmax is not None else "")
        if vida is not None and vmax is not None:
            self.card_health.set(f"{int(float(vida))}/{int(float(vmax))}")
        else:
            self.card_health.set("—")

        x, y, z = sf.position()
        self.vars["x"].set(x if x is not None else "")
        self.vars["y"].set(y if y is not None else "")
        self.vars["z"].set(z if z is not None else "")
        self.vars["cheat"].set(sf.money_cheated())
        for label, value in sf.relationships().items():
            if label in self.rel_vars:
                self.rel_vars[label].set("" if value is None else value)
        self._fill_wallets()
        self._fill_bank()
        self.fill_items()
        self._fill_attrs()
        self.fill_stats()
        self._refresh_money_card()

    def _refresh_money_card(self):
        if not self.save:
            self.card_money.set("—")
            return
        total = sum(int(w.amount) for w in self.save.wallets())
        # formato curto pra manter o metric card no mesmo tamanho dos outros
        if total >= 1_000_000:
            text = f"$ {total / 1_000_000:.1f}M".replace(".", ",")
        elif total >= 10_000:
            text = f"$ {total // 1000}k"
        else:
            text = f"$ {total}"
        self.card_money.set(text)

    def _fill_wallets(self):
        for child in self.money_box.winfo_children():
            child.destroy()
        self._wallet_vars = []
        wallets = self.save.wallets() if self.save else []
        box = Section(self.money_box, "Carteiras ativas")
        box.pack(fill="x", padx=8, pady=8)
        if not wallets:
            ctk.CTkLabel(box.body, text="Nenhuma carteira com dinheiro neste save.", text_color=TEXT_DIM, anchor="w").pack(fill="x")
            self._refresh_money_card()
            return
        for wallet in wallets:
            row = ctk.CTkFrame(box.body, fg_color=SURFACE_2, corner_radius=14)
            row.pack(fill="x", pady=5)
            inner = ctk.CTkFrame(row, fg_color="transparent")
            inner.pack(fill="x", padx=14, pady=12)
            left = ctk.CTkFrame(inner, fg_color="transparent")
            left.pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(left, text=wallet.label, text_color=TEXT, font=f_body(13, True), anchor="w").pack(fill="x")
            ctk.CTkLabel(left, text=wallet.slot_name, text_color=TEXT_FAINT, font=f_body(11), anchor="w").pack(fill="x")
            var = tk.StringVar(value=str(wallet.amount))
            ctk.CTkEntry(
                inner, textvariable=var, width=150, height=40, corner_radius=12,
                border_color=ACCENT, fg_color=BG, text_color=GOLD, font=f_body(14, True),
            ).pack(side="right")
            self._wallet_vars.append((wallet, var))
        self._refresh_money_card()

    def _fill_bank(self):
        self.bank_tree.delete(*self.bank_tree.get_children())
        self._bank_nodes = {}
        if not self.save:
            return
        for i, (path, value, node) in enumerate(self.save.bank_balances()):
            where = " / ".join(p for p in path if not str(p).startswith("$0x") and not str(p).isdigit())
            if "Savings" in where:
                where = "Poupança"
            elif "History" in where:
                where = "Histórico da conta"
            elif not where:
                where = "Conta corrente"
            iid = f"b{i}"
            self.bank_tree.insert("", "end", iid=iid, values=(where, value))
            self._bank_nodes[iid] = (path, node)

    def fill_items(self):
        if not self.save:
            return
        query = self.item_query.get().strip().lower()
        self.item_tree.delete(*self.item_tree.get_children())
        self._item_rows = {}
        for i, row in enumerate(self.save.item_rows(interesting_only=not query)):
            blob = f"{row.name} {row.slot} {row.label}".lower()
            if query and query not in blob:
                continue
            iid = f"i{i}"
            self.item_tree.insert("", "end", iid=iid, values=(row.label, row.name, row.slot, row.amount))
            self._item_rows[iid] = row
            if len(self._item_rows) >= 500:
                break

    def fill_catalog(self):
        if not hasattr(self, "catalog_tree"):
            return
        if not getattr(self, "_catalog_all", None):
            self._catalog_all = model.item_catalog()
        query = (self.catalog_query.get() if hasattr(self, "catalog_query") else "").strip().lower()
        self.catalog_tree.delete(*self.catalog_tree.get_children())
        self._catalog_rows = {}
        shown = 0
        for i, row in enumerate(self._catalog_all):
            blob = f"{row['kind']} {row['label']} {row['name']} {row['hash']}".lower()
            if query and query not in blob:
                continue
            iid = f"c{i}"
            self.catalog_tree.insert(
                "", "end", iid=iid,
                values=(row["kind"], row["label"], f"0x{row['hash']}"),
            )
            self._catalog_rows[iid] = row
            shown += 1
            if shown >= 800:
                break
        if hasattr(self, "catalog_hint"):
            total = len(self._catalog_all)
            self.catalog_hint.configure(
                text=f"{shown} de {total} itens · hashes do save + rótulos gta6database.com"
            )

    def add_catalog_item(self):
        if not self._need_save():
            return
        sel = self.catalog_tree.selection() if hasattr(self, "catalog_tree") else ()
        if not sel or sel[0] not in self._catalog_rows:
            messagebox.showinfo("Catálogo", "Selecione um item na lista do catálogo.")
            return
        row = self._catalog_rows[sel[0]]
        try:
            qty = int(self.catalog_qty.get())
        except ValueError:
            messagebox.showerror("Catálogo", "Quantidade precisa ser um número inteiro.")
            return
        if qty <= 0:
            messagebox.showerror("Catálogo", "Quantidade precisa ser maior que zero.")
            return
        try:
            slot = model.resolve_slot_for_item(row["name"], self.save.names)
            idx, new_qty = self.save.add_item(row["id"], slot, qty)
        except Exception as exc:
            messagebox.showerror("Catálogo", str(exc))
            return
        self.fill_items()
        self._fill_wallets()
        self._set_status(f"Adicionado {row['label']} ×{qty} (total {new_qty})")
        if hasattr(self, "catalog_hint"):
            self.catalog_hint.configure(text=f"OK · {row['label']} agora com {new_qty}")

    def _fill_attrs(self):
        self.attr_tree.delete(*self.attr_tree.get_children())
        self._attr_rows = {}
        if not self.save:
            return
        for label, data in self.save.attribute_sets():
            for i, value in enumerate(data):
                iid = f"a{label}-{i}"
                self.attr_tree.insert("", "end", iid=iid, values=(label, i, value))
                self._attr_rows[iid] = (data, i)

    def fill_stats(self):
        if not self.save:
            return
        self.stat_tree.delete(*self.stat_tree.get_children())
        self._stat_rows = {}
        for i, row in enumerate(self.save.search_stats(self.stat_query.get(), 400)):
            iid = f"s{i}"
            self.stat_tree.insert(
                "", "end", iid=iid,
                values=(row.group, row.base, row.qualifier, row.owner, row.value),
            )
            self._stat_rows[iid] = row

    def fill_backups(self):
        if not hasattr(self, "backup_tree"):
            return
        self.backup_tree.delete(*self.backup_tree.get_children())
        self._backup_rows = {}
        profile = self.profile.get().strip()
        if not profile:
            self.backup_hint.configure(text="Nenhum perfil carregado.")
            return
        try:
            rows = model.list_backups(profile)
        except Exception as exc:
            self.backup_hint.configure(text=str(exc))
            return
        for i, row in enumerate(rows):
            iid = f"bk{i}"
            size_kb = f"{row['size'] // 1024} KB"
            self.backup_tree.insert(
                "",
                "end",
                iid=iid,
                values=(row["when"], row["slot"], row["title"], row["name"], size_kb),
            )
            self._backup_rows[iid] = row
        self.backup_hint.configure(
            text=f"{len(rows)} backup(s) encontrado(s)." if rows else "Nenhum backup automático ainda."
        )

    def restore_selected_backup(self):
        sel = self.backup_tree.selection()
        if not sel or sel[0] not in self._backup_rows:
            messagebox.showinfo("Backups", "Selecione um backup na lista.")
            return
        row = self._backup_rows[sel[0]]
        ok = messagebox.askyesno(
            "Restaurar backup",
            f"Restaurar este backup no slot {row['slot']}?\n\n"
            f"{row['title']}\n{row['when']}\n{row['name']}\n\n"
            "O save atual será guardado como 0.bak-before-restore-…\n"
            "Feche o LARP antes de continuar.",
        )
        if not ok:
            return
        if self._busy:
            return
        self._busy = True
        self._set_status("Restaurando backup…")

        def work():
            err = None
            info = None
            try:
                info = model.restore_backup(row["path"], row["target"])
            except Exception as exc:
                err = exc
            self.after(0, lambda: self._on_backup_restored(info, err, row["target"]))

        threading.Thread(target=work, daemon=True).start()

    def _on_backup_restored(self, info, err, target):
        self._busy = False
        if err is not None:
            messagebox.showerror("Restaurar", str(err))
            self._set_status("Falha ao restaurar backup.", ok=False)
            return
        self.fill_backups()
        self.refresh_list()
        # reopen restored save if possible
        for i, save in enumerate(self.saves):
            if os.path.abspath(save["path"]) == os.path.abspath(target):
                self.slot_list.selection_clear(0, "end")
                self.slot_list.selection_set(i)
                self.slot_list.activate(i)
                self.after(80, self.open_selected)
                break
        self._set_status(f"Backup restaurado: {info['slot']} · {info['title']}")
        messagebox.showinfo(
            "Backup restaurado",
            f"Slot {info['slot']} voltou para:\n{info['title']}\n\n"
            "Abra o LARP de novo para carregar.",
        )

    def open_backup_folder(self):
        sel = self.backup_tree.selection()
        if not sel or sel[0] not in self._backup_rows:
            profile = self.profile.get().strip()
            path = profile if profile and os.path.isdir(profile) else None
        else:
            path = self._backup_rows[sel[0]]["folder"]
        if not path or not os.path.isdir(path):
            messagebox.showinfo("Pasta", "Nenhuma pasta de backup para abrir.")
            return
        os.startfile(path)

    def _on_item_select(self, _event):
        sel = self.item_tree.selection()
        if sel and sel[0] in self._item_rows:
            self.item_value.set(str(self._item_rows[sel[0]].amount))

    def _on_attr_select(self, _event):
        sel = self.attr_tree.selection()
        if sel and sel[0] in self._attr_rows:
            data, index = self._attr_rows[sel[0]]
            self.attr_value.set(str(data[index]))

    def _on_stat_select(self, _event):
        sel = self.stat_tree.selection()
        if sel and sel[0] in self._stat_rows:
            self.stat_value.set(str(self._stat_rows[sel[0]].value))

    def _on_bank_select(self, _event):
        sel = self.bank_tree.selection()
        if sel and sel[0] in self._bank_nodes:
            self.bank_value.set(str(self.bank_tree.item(sel[0], "values")[1]))

    def _preset_filter(self, text):
        self.item_query.set(text)
        self.fill_items()

    def _preset_stat(self, text):
        self.stat_query.set(text)
        self.fill_stats()

    def apply_item(self):
        sel = self.item_tree.selection()
        if not sel or sel[0] not in self._item_rows:
            messagebox.showinfo("Item", "Selecione um item.")
            return
        row = self._item_rows[sel[0]]
        try:
            row.quantities[row.index] = int(self.item_value.get())
        except ValueError:
            messagebox.showerror("Item", "Quantidade precisa ser um número inteiro.")
            return
        self.item_tree.item(sel[0], values=(row.label, row.name, row.slot, row.amount))
        self._fill_wallets()
        self._set_status(f"{row.name}: {row.amount}")

    def apply_attr(self):
        sel = self.attr_tree.selection()
        if not sel or sel[0] not in self._attr_rows:
            messagebox.showinfo("Atributo", "Selecione um atributo.")
            return
        data, index = self._attr_rows[sel[0]]
        try:
            data[index] = int(self.attr_value.get())
        except ValueError:
            messagebox.showerror("Atributo", "O valor precisa ser um número inteiro.")
            return
        label = self.attr_tree.item(sel[0], "values")[0]
        self.attr_tree.item(sel[0], values=(label, index, data[index]))
        self._set_status(f"Atributo {index}: {data[index]}")

    def apply_stat(self):
        sel = self.stat_tree.selection()
        if not sel or sel[0] not in self._stat_rows:
            messagebox.showinfo("Estatística", "Selecione uma linha.")
            return
        row = self._stat_rows[sel[0]]
        try:
            self.save.set_stat(row, self.stat_value.get())
        except ValueError:
            messagebox.showerror("Estatística", "Valor inválido para esse tipo.")
            return
        self.stat_tree.item(sel[0], values=(row.group, row.base, row.qualifier, row.owner, row.value))
        self._set_status(f"{row.base}: {row.value}")

    def apply_bank(self):
        sel = self.bank_tree.selection()
        if not sel or sel[0] not in self._bank_nodes:
            messagebox.showinfo("Banco", "Selecione um lançamento.")
            return
        path, node = self._bank_nodes[sel[0]]
        key = path[-1]
        try:
            node[key] = int(self.bank_value.get())
        except ValueError:
            messagebox.showerror("Banco", "Saldo precisa ser um número inteiro.")
            return
        where = self.bank_tree.item(sel[0], "values")[0]
        self.bank_tree.item(sel[0], values=(where, node[key]))
        self._set_status(f"Banco: {node[key]}")

    def _need_save(self):
        if not self.save:
            messagebox.showinfo("Save", "Abra um save primeiro.")
            return False
        return True

    def quick_full_health(self):
        if not self._need_save():
            return
        vmax = self.vars["vidamax"].get() or self.vars["vida"].get() or "100"
        self.vars["vida"].set(vmax)
        self.vars["vidamax"].set(vmax)
        self.card_health.set(f"{int(float(vmax))}/{int(float(vmax))}")
        self._set_status("Vida cheia (lembre de gravar).")

    def _set_health_pair(self, cur, mx):
        if not self._need_save():
            return
        self.vars["vida"].set(str(cur))
        self.vars["vidamax"].set(str(mx))
        self.card_health.set(f"{cur}/{mx}")
        self._set_status(f"Vida {cur}/{mx}")

    def quick_clock(self, hour, minute):
        if not self._need_save():
            return
        self.vars["hora"].set(str(hour))
        self.vars["minuto"].set(str(minute))
        self.vars["segundo"].set("0")
        self.card_clock.set(f"{hour:02d}:{minute:02d}")
        self._set_status(f"Relógio {hour:02d}:{minute:02d}")

    def quick_clear_cheat(self):
        if not self._need_save():
            return
        self.vars["cheat"].set("0")
        self._set_status("Flag de cheat limpa.")

    def quick_money(self, amount):
        if not self._need_save():
            return
        if not self._wallet_vars:
            messagebox.showinfo("Dinheiro", "Nenhuma carteira neste save.")
            return
        wallet, var = self._wallet_vars[0]
        var.set(str(amount))
        try:
            self.save.set_wallet(wallet, amount)
        except ValueError as exc:
            messagebox.showerror("Dinheiro", str(exc))
            return
        self._fill_wallets()
        self._set_status(f"Carteira: $ {amount:,}".replace(",", "."))

    def _set_rel_num(self, key, value):
        if not self._need_save():
            return
        if key in self.rel_vars:
            self.rel_vars[key].set(str(value))
            self._set_status(f"{key}: {value}")

    def quick_rel_max(self):
        if not self._need_save():
            return
        for key in ("relacionamento", "relacionamento Jason", "relacionamento Lucia", "nível"):
            if key in self.rel_vars:
                self.rel_vars[key].set("100")
        self._set_status("Relacionamentos no máximo.")

    def _apply_forms(self):
        sf = self.save
        sf.title = self.vars["titulo"].get()
        sf.set_clock("hora", self.vars["hora"].get() or 0)
        sf.set_clock("minuto", self.vars["minuto"].get() or 0)
        sf.set_clock("segundo", self.vars["segundo"].get() or 0)
        sf.set_clock("dia", self.vars["dia"].get() or 0)
        sf.set_clock("mês", self.vars["mes"].get() or 0)
        sf.set_clock("ano", self.vars["ano"].get() or 0)
        sf.set_health(self.vars["vida"].get() or 0, self.vars["vidamax"].get() or 0)
        sf.set_position(self.vars["x"].get() or 0, self.vars["y"].get() or 0, self.vars["z"].get() or 0)
        sf.set_money_cheated(self.vars["cheat"].get() or 0)
        for label, var in self.rel_vars.items():
            text = var.get().strip()
            if text == "":
                continue
            if label in ("desativado", "travado"):
                sf.set_relationship(label, text.lower() in ("1", "true", "sim", "yes"))
            else:
                sf.set_relationship(label, text)
        for wallet, var in self._wallet_vars:
            sf.set_wallet(wallet, int(var.get()))

    def save_file(self):
        if not self.save:
            messagebox.showinfo("Gravar", "Abra um save primeiro.")
            return
        if self._busy:
            return
        try:
            self._apply_forms()
        except ValueError as exc:
            messagebox.showerror("Valor inválido", str(exc))
            return
        others = []
        if self.also.get():
            for entry in self.saves:
                if os.path.abspath(entry["path"]) != os.path.abspath(self.save.path):
                    others.append(entry["path"])
        self._busy = True
        self._set_status("Cifrando e gravando…")

        def work():
            err = None
            written = []
            try:
                written = self.save.write(others)
            except Exception as exc:
                err = exc
            self.after(0, lambda: self._on_saved(written, err))

        threading.Thread(target=work, daemon=True).start()

    def _on_saved(self, written, err):
        self._busy = False
        if err is not None:
            messagebox.showerror("Não gravou", str(err))
            self._set_status("Falha ao gravar.", ok=False)
            return
        cur = os.path.abspath(self.save.path) if self.save else None
        self.refresh_list()
        if cur:
            for i, save in enumerate(self.saves):
                if os.path.abspath(save["path"]) == cur:
                    self.slot_list.selection_clear(0, "end")
                    self.slot_list.selection_set(i)
                    self.slot_list.activate(i)
                    break
            try:
                self.save = model.SaveFile(cur, self.names)
                self._fill_all()
            except Exception as exc:
                messagebox.showerror("Gravou, mas não reabriu", str(exc))
        self._set_status("Gravado: " + " | ".join(written))
        messagebox.showinfo(
            "Save gravado",
            "Backup .bak criado.\nFeche o LARP por completo e abra de novo para ver o save na lista.",
        )


def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
