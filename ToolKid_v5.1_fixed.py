import ast
import gc
import operator
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import messagebox

from PIL import ImageGrab, ImageTk


class SafeCalculator:
    """eval() kullanmadan güvenli matematiksel işlem."""

    OPERATORS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
    }

    @classmethod
    def evaluate(cls, expression):
        tree = ast.parse(expression, mode="eval")
        return cls._evaluate_node(tree.body)

    @classmethod
    def _evaluate_node(cls, node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value

        if isinstance(node, ast.BinOp) and type(node.op) in cls.OPERATORS:
            left = cls._evaluate_node(node.left)
            right = cls._evaluate_node(node.right)

            if isinstance(node.op, ast.Pow) and abs(right) > 100:
                raise ValueError("Üs değeri çok büyük.")

            result = cls.OPERATORS[type(node.op)](left, right)

            if isinstance(result, complex) or abs(result) > 10**100:
                raise ValueError("Sonuç sınır dışında.")

            return result

        if isinstance(node, ast.UnaryOp) and type(node.op) in cls.OPERATORS:
            return cls.OPERATORS[type(node.op)](
                cls._evaluate_node(node.operand)
            )

        raise ValueError("Desteklenmeyen ifade.")


class ToolKidUXPro:

    APP_NAME = "ToolKid"

    BG = "#11111b"
    SURFACE = "#1e1e2e"
    SURFACE_HOVER = "#313244"
    TEXT = "#cdd6f4"
    MUTED = "#a6adc8"
    ACCENT = "#cba6f7"
    GREEN = "#a6e3a1"
    BLUE = "#89b4fa"
    RED = "#f38ba8"
    YELLOW = "#f9e2af"

    def __init__(self, root):

        self.root = root
        self.root.title("ToolKid v5.1")

        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg=self.BG)

        self.home = Path.home()
        self.desktop = self.home / "Desktop"

        self.notes_path = self.home / "ToolKid_Notes.txt"
        self.notes_text = self._load_notes()

        self.active_mode = "kutu"

        self.mini_w = 85
        self.mini_h = 95

        self.panel_w = 380
        self.panel_h = 480

        self.pos_x = 150.0
        self.pos_y = 150.0

        self.vx = 0.0
        self.vy = 0.0

        self.friction = 0.94
        self.bounce = -0.65

        self.is_dragging = False

        self.last_mouse_x = 0
        self.last_mouse_y = 0

        self._closing = False
        self._autosave_job = None

        self._snip_window = None
        self._color_window = None

        self._screen_image = None
        self._screen_photo = None

        self._notes_widget = None
        self._calc_result = None

        self.root.protocol("WM_DELETE_WINDOW", self.guvenli_kapat)

        self.kutu_arayuz_kur()

        self.root.after(16, self.fizik_cekirdegi)

    # ============================================================
    # NOT SİSTEMİ
    # ============================================================

    def _load_notes(self):

        try:
            if self.notes_path.exists():
                return self.notes_path.read_text(encoding="utf-8")
        except OSError:
            pass

        return ""

    def _save_notes(self):

        try:
            self.notes_path.write_text(
                self.notes_text,
                encoding="utf-8"
            )

        except OSError as exc:
            messagebox.showerror(
                "Notlar kaydedilemedi",
                str(exc),
                parent=self.root
            )

    def _schedule_notes_save(self):

        if self._autosave_job is not None:
            try:
                self.root.after_cancel(self._autosave_job)
            except tk.TclError:
                pass

        self._autosave_job = self.root.after(
            650,
            self._autosave_notes
        )

    def _autosave_notes(self):

        self._autosave_job = None

        if self._notes_widget is not None:
            if self._notes_widget.winfo_exists():
                self.notes_text = self._notes_widget.get(
                    "1.0",
                    "end-1c"
                )

        self._save_notes()

    # ============================================================
    # DOSYA KAYIT SİSTEMİ
    # ============================================================

    def _save_capture(self, image, prefix="SS"):

        self.desktop.mkdir(
            parents=True,
            exist_ok=True
        )

        stamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )[:-3]

        path = self.desktop / f"{prefix}_{stamp}.png"

        image.save(
            path,
            "PNG",
            optimize=True
        )

        return path

    # ============================================================
    # FİZİK MOTORU
    # ============================================================

    def fizik_cekirdegi(self):

        if self._closing:
            return

        if self.active_mode == "kutu" and not self.is_dragging:

            if abs(self.vx) > 0.05 or abs(self.vy) > 0.05:

                self.vx *= self.friction
                self.vy *= self.friction

                self.pos_x += self.vx
                self.pos_y += self.vy

                screen_w = self.root.winfo_screenwidth()
                screen_h = self.root.winfo_screenheight()

                max_x = max(0, screen_w - self.mini_w)
                max_y = max(0, screen_h - self.mini_h)

                if self.pos_x < 0:
                    self.pos_x = 0
                    self.vx *= self.bounce

                elif self.pos_x > max_x:
                    self.pos_x = max_x
                    self.vx *= self.bounce

                if self.pos_y < 0:
                    self.pos_y = 0
                    self.vy *= self.bounce

                elif self.pos_y > max_y:
                    self.pos_y = max_y
                    self.vy *= self.bounce

                self.root.geometry(
                    f"{self.mini_w}x{self.mini_h}"
                    f"+{int(self.pos_x)}+{int(self.pos_y)}"
                )

        self.root.after(
            16,
            self.fizik_cekirdegi
        )

    def fizik_basla(self, event):

        self.is_dragging = True

        self.last_mouse_x = event.x_root
        self.last_mouse_y = event.y_root

        self.vx = 0.0
        self.vy = 0.0

    def fizik_surukle(self, event):

        dx = event.x_root - self.last_mouse_x
        dy = event.y_root - self.last_mouse_y

        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()

        self.pos_x = max(
            0.0,
            min(
                self.pos_x + dx,
                float(max(0, screen_w - self.mini_w))
            )
        )

        self.pos_y = max(
            0.0,
            min(
                self.pos_y + dy,
                float(max(0, screen_h - self.mini_h))
            )
        )

        self.root.geometry(
            f"{self.mini_w}x{self.mini_h}"
            f"+{int(self.pos_x)}+{int(self.pos_y)}"
        )

        self.vx = dx * 1.5
        self.vy = dy * 1.5

        self.last_mouse_x = event.x_root
        self.last_mouse_y = event.y_root

    def fizik_bitir(self, event=None):
        self.is_dragging = False

    # ============================================================
    # ARAYÜZ YARDIMCILARI
    # ============================================================

    def widget_temizle(self):

        for child in self.root.winfo_children():
            child.destroy()

        self._notes_widget = None
        self._calc_result = None

    def sahne_temizle(self):

        if not hasattr(self, "stage"):
            return

        if not self.stage.winfo_exists():
            return

        for child in self.stage.winfo_children():
            child.destroy()

        self._notes_widget = None
        self._calc_result = None

    def _make_button(
        self,
        parent,
        text,
        command,
        bg=None,
        fg=None,
        **kwargs
    ):

        return tk.Button(
            parent,
            text=text,
            command=command,
            font=("Segoe UI", 9, "bold"),
            bg=bg or self.SURFACE_HOVER,
            fg=fg or self.TEXT,
            activebackground=self.ACCENT,
            activeforeground=self.BG,
            relief="flat",
            bd=0,
            cursor="hand2",
            padx=8,
            pady=6,
            **kwargs
        )

    # ============================================================
    # MİNİ WIDGET
    # ============================================================

    def kutu_arayuz_kur(self):

        self.active_mode = "kutu"

        self.widget_temizle()

        self.root.geometry(
            f"{self.mini_w}x{self.mini_h}"
            f"+{int(self.pos_x)}+{int(self.pos_y)}"
        )

        drag_handle = tk.Frame(
            self.root,
            bg=self.SURFACE_HOVER,
            height=12,
            cursor="fleur"
        )

        drag_handle.pack(fill="x")

        drag_handle.bind(
            "<ButtonPress-1>",
            self.fizik_basla
        )

        drag_handle.bind(
            "<B1-Motion>",
            self.fizik_surukle
        )

        drag_handle.bind(
            "<ButtonRelease-1>",
            self.fizik_bitir
        )

        content = tk.Frame(
            self.root,
            bg=self.BG
        )

        content.pack(
            fill="both",
            expand=True,
            padx=4,
            pady=4
        )

        tk.Label(
            content,
            text="⚡ TKid",
            font=("Segoe UI", 9, "bold"),
            fg=self.ACCENT,
            bg=self.BG
        ).pack(pady=2)

        self._make_button(
            content,
            "AÇ",
            self.panel_arayuz_kur,
            self.GREEN,
            self.BG
        ).pack(fill="x", pady=2)

        self._make_button(
            content,
            "KAPAT",
            self.guvenli_kapat,
            self.RED,
            self.BG
        ).pack(fill="x", pady=2)

    # ============================================================
    # ANA PANEL
    # ============================================================

    def panel_arayuz_kur(self):
        self.active_mode = "panel"
        self.vx = 0.0
        self.vy = 0.0
        self.is_dragging = False

        # Mini widget konumunu pencere boyutunu değiştirmeden önce al.
        self.pos_x = float(self.root.winfo_x())
        self.pos_y = float(self.root.winfo_y())

        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()

        # Panelin tamamını ekran sınırları içinde tut.
        panel_x = min(max(0, int(self.pos_x)), max(0, screen_w - self.panel_w))
        panel_y = min(max(0, int(self.pos_y)), max(0, screen_h - self.panel_h))

        self.widget_temizle()

        self.root.geometry(
            f"{self.panel_w}x{self.panel_h}+{panel_x}+{panel_y}"
        )

        # Modern Üst Kontrol Paneli
        top_bar = tk.Frame(self.root, bg="#1e1e2e", height=35)
        top_bar.pack(fill="x")

        tk.Label(
            top_bar,
            text="🚀 TOOLKID DASHBOARD",
            font=("Segoe UI", 10, "bold"),
            fg="#cba6f7",
            bg="#1e1e2e"
        ).pack(side="left", padx=12, pady=8)

        btn_back = tk.Button(
            top_bar,
            text="🗕 GİZLE",
            font=("Segoe UI", 8, "bold"),
            bg="#313244",
            fg="#cdd6f4",
            relief="flat",
            bd=0,
            padx=10,
            cursor="hand2",
            command=self.kutu_arayuz_kur
        )
        btn_back.pack(side="right", padx=8, pady=6)

        # Kartların sahnesi
        self.stage = tk.Frame(self.root, bg="#11111b")
        self.stage.pack(fill="both", expand=True, padx=15, pady=15)

        self.grid_menu_yukle()

        # ============================================================
        # ARAÇ MENÜSÜ
        # ============================================================
    def grid_menu_yukle(self):

        self.sahne_temizle()

        self.stage.columnconfigure(
            (0, 1),
            weight=1,
            uniform="cards"
        )

        self.stage.rowconfigure(
            (0, 1, 2),
            weight=1,
            uniform="rows"
        )

        cards = [
            (
                "Panoyu Kaydet",
                "Panodaki görseli masaüstüne kaydeder.",
                "💾",
                self.GREEN,
                self.islem_panodan_resim
            ),
            (
                "Ekran Alıntısı",
                "Seçtiğin bölgeyi PNG olarak kaydeder.",
                "✂",
                self.BLUE,
                self.islem_ekran_alintisi
            ),
            (
                "Renk Damlalığı",
                "Ekrandan HEX rengini kopyalar.",
                "🎨",
                "#b4befe",
                self.islem_renk_secici
            ),
            (
                "Akıllı Notlar",
                "Otomatik kaydedilen hızlı not alanı.",
                "📝",
                self.YELLOW,
                self.mod_notlar_yukle
            ),
            (
                "Hızlı Hesap",
                "Güvenli matematiksel ifade hesaplayıcı.",
                "🧮",
                self.RED,
                self.mod_hesap_yukle
            )
        ]

        for index, (
            title,
            desc,
            icon,
            color,
            command
        ) in enumerate(cards):

            row, col = divmod(index, 2)

            card = tk.Frame(
                self.stage,
                bg=self.SURFACE,
                cursor="hand2"
            )

            card.grid(
                row=row,
                column=col,
                padx=6,
                pady=6,
                sticky="nsew"
            )

            icon_label = tk.Label(
                card,
                text=icon,
                font=("Segoe UI Emoji", 18),
                fg=color,
                bg=self.SURFACE
            )

            icon_label.pack(pady=(10, 2))

            title_label = tk.Label(
                card,
                text=title,
                font=("Segoe UI", 10, "bold"),
                fg=self.TEXT,
                bg=self.SURFACE
            )

            title_label.pack()

            desc_label = tk.Label(
                card,
                text=desc,
                font=("Segoe UI", 8),
                fg=self.MUTED,
                bg=self.SURFACE,
                wraplength=145,
                justify="center"
            )

            desc_label.pack(pady=(3, 10))

            widgets = (
                card,
                icon_label,
                title_label,
                desc_label
            )

            def invoke(event=None, callback=command):
                callback()

            def hover(
                event,
                targets=widgets,
                color=self.SURFACE_HOVER
            ):
                for widget in targets:
                    widget.configure(bg=color)

            def leave(
                event,
                targets=widgets,
                color=self.SURFACE
            ):
                for widget in targets:
                    widget.configure(bg=color)

            for widget in widgets:

                widget.bind("<Button-1>", invoke)
                widget.bind("<Enter>", hover)
                widget.bind("<Leave>", leave)

    # ============================================================
    # PANO GÖRSELİ KAYDETME
    # ============================================================

    def islem_panodan_resim(self):

        try:

            image = ImageGrab.grabclipboard()

            if image is None:

                messagebox.showwarning(
                    "Pano boş",
                    "Panoda kaydedilebilecek bir görsel bulunamadı.",
                    parent=self.root
                )

                return

            path = self._save_capture(
                image,
                "SS"
            )

            messagebox.showinfo(
                "ToolKid",
                f"Görsel kaydedildi:\n{path}",
                parent=self.root
            )

        except Exception as exc:

            messagebox.showerror(
                "Kayıt hatası",
                str(exc),
                parent=self.root
            )

    # ============================================================
    # EKRAN ALINTISI
    # ============================================================

    def islem_ekran_alintisi(self):

        self.root.withdraw()

        self.root.after(
            250,
            self.ekran_dondur_ve_snip
        )

    def ekran_dondur_ve_snip(self):

        try:

            self._screen_image = ImageGrab.grab(
                all_screens=True
            )

            self._snip_window = tk.Toplevel(
                self.root
            )

            self._snip_window.attributes(
                "-fullscreen",
                True,
                "-topmost",
                True
            )

            self._snip_window.configure(
                bg="black",
                cursor="crosshair"
            )

            self._screen_photo = ImageTk.PhotoImage(
                self._screen_image
            )

            canvas = tk.Canvas(
                self._snip_window,
                bg="black",
                bd=0,
                highlightthickness=0,
                cursor="crosshair"
            )

            canvas.pack(
                fill="both",
                expand=True
            )

            canvas.create_image(
                0,
                0,
                image=self._screen_photo,
                anchor="nw"
            )

            state = {
                "x": None,
                "y": None,
                "rect": None
            }

            def start(event):

                state["x"] = event.x
                state["y"] = event.y

                state["rect"] = canvas.create_rectangle(
                    event.x,
                    event.y,
                    event.x,
                    event.y,
                    outline=self.BLUE,
                    width=2
                )

            def drag(event):

                if state["rect"] is not None:

                    canvas.coords(
                        state["rect"],
                        state["x"],
                        state["y"],
                        event.x,
                        event.y
                    )

            def finish(event):

                if state["x"] is None:
                    return

                x1, x2 = sorted(
                    (state["x"], event.x)
                )

                y1, y2 = sorted(
                    (state["y"], event.y)
                )

                try:

                    if x2 - x1 > 5 and y2 - y1 > 5:

                        cropped = self._screen_image.crop(
                            (x1, y1, x2, y2)
                        )

                        path = self._save_capture(
                            cropped,
                            "Alinti"
                        )

                        self._close_capture_window(
                            self._snip_window
                        )

                        messagebox.showinfo(
                            "ToolKid",
                            f"Ekran alıntısı kaydedildi:\n{path}",
                            parent=self.root
                        )

                    else:

                        self._close_capture_window(
                            self._snip_window
                        )

                except Exception as exc:

                    self._close_capture_window(
                        self._snip_window
                    )

                    messagebox.showerror(
                        "Kayıt hatası",
                        str(exc),
                        parent=self.root
                    )

            canvas.bind(
                "<ButtonPress-1>",
                start
            )

            canvas.bind(
                "<B1-Motion>",
                drag
            )

            canvas.bind(
                "<ButtonRelease-1>",
                finish
            )

            self._snip_window.bind(
                "<Escape>",
                lambda event: self._close_capture_window(
                    self._snip_window
                )
            )

            self._snip_window.focus_force()

        except Exception as exc:

            self.root.deiconify()

            messagebox.showerror(
                "Ekran alıntısı başlatılamadı",
                str(exc),
                parent=self.root
            )

    def _close_capture_window(self, window):

        try:

            if window is not None and window.winfo_exists():
                window.destroy()

        except tk.TclError:
            pass

        self._snip_window = None
        self._screen_image = None
        self._screen_photo = None

        if not self._closing:

            self.root.deiconify()
            self.root.lift()
            self.root.attributes("-topmost", True)

        gc.collect()

    # ============================================================
    # RENK DAMLALIĞI
    # ============================================================

    def islem_renk_secici(self):

        self.root.withdraw()

        self.root.after(
            250,
            self.ekran_dondur_ve_renk
        )

    def ekran_dondur_ve_renk(self):

        try:

            try:

                import ctypes

                ctypes.windll.user32.SetProcessDPIAware()

            except Exception:
                pass

            self._screen_image = ImageGrab.grab(
                all_screens=True
            )

            self._color_window = tk.Toplevel(
                self.root
            )

            self._color_window.attributes(
                "-fullscreen",
                True,
                "-topmost",
                True
            )

            self._color_window.configure(
                bg="black",
                cursor="crosshair"
            )

            screen_w = self._color_window.winfo_screenwidth()
            screen_h = self._color_window.winfo_screenheight()

            if self._screen_image.size != (screen_w, screen_h):

                self._screen_image = self._screen_image.resize(
                    (screen_w, screen_h)
                )

            self._screen_photo = ImageTk.PhotoImage(
                self._screen_image
            )

            canvas = tk.Canvas(
                self._color_window,
                bd=0,
                highlightthickness=0,
                width=screen_w,
                height=screen_h,
                cursor="crosshair"
            )

            canvas.pack(
                fill="both",
                expand=True
            )

            canvas.create_image(
                0,
                0,
                image=self._screen_photo,
                anchor="nw"
            )

            def pick(event):

                try:

                    x = min(
                        max(event.x, 0),
                        self._screen_image.width - 1
                    )

                    y = min(
                        max(event.y, 0),
                        self._screen_image.height - 1
                    )

                    rgb = self._screen_image.convert(
                        "RGB"
                    ).getpixel((x, y))

                    hex_code = "#{:02X}{:02X}{:02X}".format(
                        *rgb
                    )

                    self.root.clipboard_clear()
                    self.root.clipboard_append(hex_code)
                    self.root.update_idletasks()

                    self._close_color_window()

                    messagebox.showinfo(
                        "ToolKid",
                        f"Renk panoya kopyalandı.\n"
                        f"{hex_code}\nRGB: {rgb}",
                        parent=self.root
                    )

                except Exception as exc:

                    self._close_color_window()

                    messagebox.showerror(
                        "Renk seçilemedi",
                        str(exc),
                        parent=self.root
                    )

            canvas.bind(
                "<Button-1>",
                pick
            )

            self._color_window.bind(
                "<Escape>",
                lambda event: self._close_color_window()
            )

            self._color_window.focus_force()

        except Exception as exc:

            self.root.deiconify()

            messagebox.showerror(
                "Renk damlalığı başlatılamadı",
                str(exc),
                parent=self.root
            )

    def _close_color_window(self):

        try:

            if (
                self._color_window is not None
                and self._color_window.winfo_exists()
            ):

                self._color_window.destroy()

        except tk.TclError:
            pass

        self._color_window = None
        self._screen_image = None
        self._screen_photo = None

        if not self._closing:

            self.root.deiconify()
            self.root.lift()
            self.root.attributes("-topmost", True)

        gc.collect()

    # ============================================================
    # AKILLI NOTLAR
    # ============================================================

    def mod_notlar_yukle(self):

        self.sahne_temizle()

        tk.Label(
            self.stage,
            text="📝 Akıllı Notlar",
            font=("Segoe UI", 11, "bold"),
            fg=self.YELLOW,
            bg=self.BG
        ).pack(pady=(0, 7))

        self._notes_widget = tk.Text(
            self.stage,
            font=("Consolas", 10),
            bg=self.SURFACE,
            fg=self.TEXT,
            insertbackground=self.TEXT,
            selectbackground="#45475a",
            relief="flat",
            bd=0,
            padx=8,
            pady=8,
            undo=True,
            wrap="word"
        )

        self._notes_widget.pack(
            fill="both",
            expand=True,
            pady=5
        )

        self._notes_widget.insert(
            "1.0",
            self.notes_text
        )

        self._notes_widget.bind(
            "<KeyRelease>",
            self._on_notes_changed
        )

        self._notes_widget.bind(
            "<<Paste>>",
            self._on_notes_changed
        )

        self._notes_widget.bind(
            "<<Cut>>",
            self._on_notes_changed
        )

        tk.Label(
            self.stage,
            text=f"Otomatik kayıt • {self.notes_path}",
            font=("Segoe UI", 7),
            fg=self.MUTED,
            bg=self.BG,
            anchor="w"
        ).pack(
            fill="x",
            pady=(0, 5)
        )

        self._make_button(
            self.stage,
            "↩ MENÜYE DÖN",
            self.grid_menu_yukle
        ).pack(fill="x")

    def _on_notes_changed(self, event=None):

        if (
            self._notes_widget is not None
            and self._notes_widget.winfo_exists()
        ):

            self.notes_text = self._notes_widget.get(
                "1.0",
                "end-1c"
            )

            self._schedule_notes_save()

    # ============================================================
    # HIZLI HESAP
    # ============================================================

    def mod_hesap_yukle(self):

        self.sahne_temizle()

        tk.Label(
            self.stage,
            text="🧮 Hızlı Hesap",
            font=("Segoe UI", 11, "bold"),
            fg=self.RED,
            bg=self.BG
        ).pack(pady=10)

        self.calc_input = tk.Entry(
            self.stage,
            font=("Consolas", 14),
            bg=self.SURFACE,
            fg=self.TEXT,
            insertbackground=self.TEXT,
            relief="flat",
            justify="center"
        )

        self.calc_input.pack(
            fill="x",
            padx=8,
            pady=10,
            ipady=7
        )

        self.calc_input.bind(
            "<KeyRelease>",
            self.hizli_hesapla
        )

        self.calc_input.bind(
            "<Return>",
            self.hizli_hesapla
        )

        self._calc_result = tk.Label(
            self.stage,
            text="Bir işlem yaz…",
            font=("Segoe UI", 11, "bold"),
            fg=self.GREEN,
            bg=self.BG,
            wraplength=330
        )

        self._calc_result.pack(pady=20)

        self._make_button(
            self.stage,
            "↩ MENÜYE DÖN",
            self.grid_menu_yukle
        ).pack(
            side="bottom",
            fill="x",
            pady=5
        )

        self.calc_input.focus_set()

    def hizli_hesapla(self, event=None):

        expression = self.calc_input.get().strip()

        if not expression:

            self._calc_result.configure(
                text="Bir işlem yaz…",
                fg=self.GREEN
            )

            return

        try:

            result = SafeCalculator.evaluate(
                expression
            )

            if isinstance(result, float):
                result_text = f"{result:.12g}"
            else:
                result_text = str(result)

            self._calc_result.configure(
                text=f"Sonuç: {result_text}",
                fg=self.GREEN
            )

        except ZeroDivisionError:

            self._calc_result.configure(
                text="Sıfıra bölme yapılamaz.",
                fg=self.RED
            )

        except Exception:

            self._calc_result.configure(
                text="Geçersiz matematiksel ifade.",
                fg=self.RED
            )

    # ============================================================
    # GÜVENLİ KAPATMA
    # ============================================================

    def guvenli_kapat(self):

        if self._closing:
            return

        self._closing = True

        if self._autosave_job is not None:

            try:
                self.root.after_cancel(
                    self._autosave_job
                )

            except tk.TclError:
                pass

        if self._notes_widget is not None:

            try:

                if self._notes_widget.winfo_exists():

                    self.notes_text = self._notes_widget.get(
                        "1.0",
                        "end-1c"
                    )

            except tk.TclError:
                pass

        try:

            self.notes_path.write_text(
                self.notes_text,
                encoding="utf-8"
            )

        except OSError:
            pass

        for window in (
            self._snip_window,
            self._color_window
        ):

            try:

                if window is not None and window.winfo_exists():
                    window.destroy()

            except tk.TclError:
                pass

        try:
            self.root.destroy()

        except tk.TclError:
            pass


def main():

    root = tk.Tk()

    ToolKidUXPro(root)

    root.mainloop()


if __name__ == "__main__":
    main()