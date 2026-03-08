import tkinter as tk
from tkinter import messagebox

from app.core.auth_service import AuthService


class LoginView(tk.Frame):
    def __init__(self, master: tk.Tk, on_login_success):
        self.colors = {
            "bg": "#0f172a",
            "card": "#111827",
            "stroke": "#1f2937",
            "text": "#e5e7eb",
            "muted": "#94a3b8",
            "input_bg": "#0b1220",
            "accent": "#22d3ee",
            "accent2": "#f59e0b",
            "primary": "#14b8a6",
            "primary_hover": "#0d9488",
            "secondary": "#f59e0b",
            "secondary_hover": "#d97706",
        }

        super().__init__(master, bg=self.colors["bg"])
        self.master = master
        self.on_login_success = on_login_success
        self.auth = AuthService()
        self._animating = True
        self._canvas_width = 0
        self._bubbles = []

        self.master.title("Secure Vault - Login")
        self.master.configure(bg=self.colors["bg"])
        self.pack(fill="both", expand=True, padx=24, pady=24)

        self.accent_canvas = tk.Canvas(self, height=90, bg=self.colors["bg"], highlightthickness=0)
        self.accent_canvas.pack(fill="x")
        self.accent_canvas.bind("<Configure>", self._on_canvas_resize)
        self._setup_animation()

        self.card = tk.Frame(
            self,
            bg=self.colors["card"],
            highlightbackground=self.colors["stroke"],
            highlightthickness=1,
        )
        self.card.pack(pady=10, ipadx=16, ipady=16)

        title = tk.Label(
            self.card,
            text="Secure Vault",
            font=("Trebuchet MS", 18, "bold"),
            fg=self.colors["text"],
            bg=self.colors["card"],
        )
        title.grid(row=0, column=0, columnspan=2, pady=(0, 12))

        tk.Label(
            self.card,
            text="Username",
            font=("Calibri", 11, "bold"),
            fg=self.colors["muted"],
            bg=self.colors["card"],
        ).grid(row=1, column=0, sticky="e", padx=(0, 10), pady=6)
        self.username_entry = tk.Entry(self.card, width=26)
        self._style_entry(self.username_entry)
        self.username_entry.grid(row=1, column=1, pady=6)

        tk.Label(
            self.card,
            text="Password",
            font=("Calibri", 11, "bold"),
            fg=self.colors["muted"],
            bg=self.colors["card"],
        ).grid(row=2, column=0, sticky="e", padx=(0, 10), pady=6)
        self.password_entry = tk.Entry(self.card, width=26, show="*")
        self._style_entry(self.password_entry)
        self.password_entry.grid(row=2, column=1, pady=6)

        tk.Label(
            self.card,
            text="Role",
            font=("Calibri", 11, "bold"),
            fg=self.colors["muted"],
            bg=self.colors["card"],
        ).grid(row=3, column=0, sticky="e", padx=(0, 10), pady=6)
        self.role_var = tk.StringVar(value="user")
        self.role_menu = tk.OptionMenu(self.card, self.role_var, "user", "admin")
        self.role_menu.configure(
            bg=self.colors["input_bg"],
            fg=self.colors["text"],
            activebackground=self.colors["accent"],
            activeforeground="#0b1220",
            highlightthickness=0,
            relief="flat",
            width=22,
            cursor="hand2",
        )
        self.role_menu["menu"].configure(
            bg=self.colors["card"],
            fg=self.colors["text"],
            activebackground=self.colors["accent"],
            activeforeground="#0b1220",
            relief="flat",
        )
        self.role_menu.grid(row=3, column=1, sticky="w", pady=6)

        self.login_btn = tk.Button(self.card, text="Login", width=12, command=self.login)
        self._style_button(self.login_btn, primary=True)
        self.login_btn.grid(row=4, column=0, pady=(12, 6))

        self.register_btn = tk.Button(self.card, text="Register", width=12, command=self.register)
        self._style_button(self.register_btn, primary=False)
        self.register_btn.grid(row=4, column=1, pady=(12, 6))

        tk.Label(
            self.card,
            text="Tip: Password must be 8+ characters",
            font=("Calibri", 10),
            fg=self.colors["muted"],
            bg=self.colors["card"],
        ).grid(row=5, column=0, columnspan=2, pady=(8, 0))

        self.username_entry.focus_set()
        self.bind("<Destroy>", self._on_destroy)

    def _style_entry(self, entry: tk.Entry):
        entry.configure(
            bg=self.colors["input_bg"],
            fg=self.colors["text"],
            insertbackground=self.colors["text"],
            relief="flat",
            highlightthickness=1,
            highlightcolor=self.colors["accent"],
            highlightbackground=self.colors["stroke"],
        )

    def _style_button(self, button: tk.Button, primary: bool):
        if primary:
            base = self.colors["primary"]
            hover = self.colors["primary_hover"]
            fg = "#052e2b"
        else:
            base = self.colors["secondary"]
            hover = self.colors["secondary_hover"]
            fg = "#1f1300"

        button.configure(
            bg=base,
            fg=fg,
            activebackground=hover,
            activeforeground=fg,
            relief="flat",
            bd=0,
            cursor="hand2",
            font=("Calibri", 11, "bold"),
        )
        button.bind("<Enter>", lambda _e: button.configure(bg=hover))
        button.bind("<Leave>", lambda _e: button.configure(bg=base))

    def _setup_animation(self):
        for i in range(6):
            radius = 10 + i * 3
            x = 20 + i * 90
            y = 30 + (i % 2) * 18
            color = self.colors["accent"] if i % 2 == 0 else self.colors["accent2"]
            bubble_id = self.accent_canvas.create_oval(
                x,
                y,
                x + radius * 2,
                y + radius * 2,
                fill=color,
                outline="",
            )
            self._bubbles.append({"id": bubble_id, "dx": 0.6 + i * 0.15, "r": radius})
        self._animate()

    def _on_canvas_resize(self, event):
        self._canvas_width = event.width

    def _animate(self):
        if not self._animating:
            return
        width = self._canvas_width or self.accent_canvas.winfo_width()
        for bubble in self._bubbles:
            self.accent_canvas.move(bubble["id"], bubble["dx"], 0)
            x1, y1, x2, y2 = self.accent_canvas.coords(bubble["id"])
            if x1 > width + 20:
                diameter = bubble["r"] * 2
                self.accent_canvas.coords(bubble["id"], -diameter, y1, 0, y2)
        self.after(40, self._animate)

    def _on_destroy(self, _event):
        self._animating = False

    def register(self):
        username = self.username_entry.get()
        password = self.password_entry.get()
        role = self.role_var.get()

        ok, msg = self.auth.register_user(username, password, role)
        if ok:
            messagebox.showinfo("Success", msg)
        else:
            messagebox.showerror("Error", msg)

    def login(self):
        username = self.username_entry.get()
        password = self.password_entry.get()

        ok, msg, user = self.auth.login_user(username, password)
        if ok:
            messagebox.showinfo("Success", msg)
            self.on_login_success(user)
        else:
            messagebox.showerror("Login Failed", msg)
