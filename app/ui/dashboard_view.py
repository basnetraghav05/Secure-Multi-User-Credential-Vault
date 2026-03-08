from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from app.core.auth_service import AuthService
from app.core.password_utils import score_password
from app.core.vault_service import VaultService


class DashboardView(tk.Frame):
    def __init__(self, master: tk.Tk, user: dict, on_logout):
        self.colors = {
            "bg": "#0f172a",
            "card": "#111827",
            "stroke": "#1f2937",
            "text": "#e5e7eb",
            "muted": "#94a3b8",
            "accent": "#22d3ee",
            "accent2": "#f59e0b",
            "primary": "#14b8a6",
            "primary_hover": "#0d9488",
            "danger": "#ef4444",
            "danger_hover": "#dc2626",
        }

        super().__init__(master, bg=self.colors["bg"])
        self.master = master
        self.user = user
        self.on_logout = on_logout
        self.vault = VaultService()
        self.auth = AuthService()
        self._animating = True
        self._canvas_width = 0
        self._bubbles = []
        self._credential_cache = {}
        self._target_user_id = user["id"]

        self.master.title("Secure Vault - Dashboard")
        self.master.configure(bg=self.colors["bg"])
        self.pack(fill="both", expand=True, padx=24, pady=24)

        self._configure_styles()

        self.accent_canvas = tk.Canvas(self, height=70, bg=self.colors["bg"], highlightthickness=0)
        self.accent_canvas.pack(fill="x")
        self.accent_canvas.bind("<Configure>", self._on_canvas_resize)
        self._setup_animation()

        header = tk.Label(
            self,
            text="Credential Vault",
            font=("Trebuchet MS", 18, "bold"),
            fg=self.colors["text"],
            bg=self.colors["bg"],
        )
        header.pack(pady=(6, 10))

        if user["role"] == "admin":
            self._build_admin_selector()

        content = tk.Frame(self, bg=self.colors["bg"])
        content.pack(fill="both", expand=True)

        self._build_form(content)
        self._build_list(content)
        self._refresh_list()

        self.bind("<Destroy>", self._on_destroy)

    def _configure_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Vault.Treeview",
            background=self.colors["card"],
            fieldbackground=self.colors["card"],
            foreground=self.colors["text"],
            bordercolor=self.colors["stroke"],
            rowheight=24,
        )
        style.configure(
            "Vault.Treeview.Heading",
            background=self.colors["stroke"],
            foreground=self.colors["text"],
            font=("Calibri", 11, "bold"),
        )

    def _build_admin_selector(self):
        selector_frame = tk.Frame(self, bg=self.colors["bg"])
        selector_frame.pack(pady=(0, 8))

        label = tk.Label(
            selector_frame,
            text="View user:",
            font=("Calibri", 11, "bold"),
            fg=self.colors["muted"],
            bg=self.colors["bg"],
        )
        label.pack(side="left", padx=(0, 8))

        ok, _, users = self.auth.list_users()
        self._user_lookup = {f"{u[1]} ({u[2]})": u[0] for u in users} if ok else {}
        options = list(self._user_lookup.keys()) or [f"{self.user['username']} ({self.user['role']})"]

        self._user_var = tk.StringVar(value=options[0])
        self._user_combo = ttk.Combobox(selector_frame, textvariable=self._user_var, values=options, state="readonly")
        self._user_combo.pack(side="left")
        self._user_combo.bind("<<ComboboxSelected>>", lambda _e: self._on_user_change())
        self._on_user_change()

    def _build_form(self, parent: tk.Frame):
        form = tk.Frame(parent, bg=self.colors["card"], highlightbackground=self.colors["stroke"], highlightthickness=1)
        form.pack(side="left", fill="y", padx=(0, 16), ipadx=14, ipady=12)

        tk.Label(
            form,
            text="Add / Edit Credential",
            font=("Calibri", 12, "bold"),
            fg=self.colors["text"],
            bg=self.colors["card"],
        ).grid(row=0, column=0, columnspan=2, pady=(0, 10))

        tk.Label(form, text="Site", fg=self.colors["muted"], bg=self.colors["card"]).grid(
            row=1, column=0, sticky="e", padx=(0, 10), pady=6
        )
        self.site_entry = tk.Entry(form, width=26)
        self._style_entry(self.site_entry)
        self.site_entry.grid(row=1, column=1, pady=6)

        tk.Label(form, text="Login", fg=self.colors["muted"], bg=self.colors["card"]).grid(
            row=2, column=0, sticky="e", padx=(0, 10), pady=6
        )
        self.login_entry = tk.Entry(form, width=26)
        self._style_entry(self.login_entry)
        self.login_entry.grid(row=2, column=1, pady=6)

        tk.Label(form, text="Password", fg=self.colors["muted"], bg=self.colors["card"]).grid(
            row=3, column=0, sticky="e", padx=(0, 10), pady=6
        )
        self.password_entry = tk.Entry(form, width=26, show="*")
        self._style_entry(self.password_entry)
        self.password_entry.grid(row=3, column=1, pady=6)
        self.password_entry.bind("<KeyRelease>", lambda _e: self._update_strength())

        self.show_pw_var = tk.BooleanVar(value=False)
        show_pw = tk.Checkbutton(
            form,
            text="Show",
            variable=self.show_pw_var,
            command=self._toggle_password,
            fg=self.colors["muted"],
            bg=self.colors["card"],
            activebackground=self.colors["card"],
            activeforeground=self.colors["text"],
            selectcolor=self.colors["card"],
        )
        show_pw.grid(row=4, column=1, sticky="w")

        self.strength_label = tk.Label(
            form,
            text="Strength: 0/5",
            fg=self.colors["muted"],
            bg=self.colors["card"],
            font=("Calibri", 10, "bold"),
        )
        self.strength_label.grid(row=5, column=0, columnspan=2, pady=(6, 4))

        btn_row = tk.Frame(form, bg=self.colors["card"])
        btn_row.grid(row=6, column=0, columnspan=2, pady=(8, 0))

        self.add_btn = tk.Button(btn_row, text="Add", width=10, command=self._on_add)
        self._style_button(self.add_btn, primary=True)
        self.add_btn.pack(side="left", padx=4)

        self.update_btn = tk.Button(btn_row, text="Update", width=10, command=self._on_update)
        self._style_button(self.update_btn, primary=True)
        self.update_btn.pack(side="left", padx=4)

        self.delete_btn = tk.Button(btn_row, text="Delete", width=10, command=self._on_delete)
        self._style_button(self.delete_btn, primary=False)
        self.delete_btn.pack(side="left", padx=4)

        self.export_btn = tk.Button(form, text="Export Backup", width=22, command=self._on_export)
        self._style_button(self.export_btn, primary=True)
        self.export_btn.grid(row=7, column=0, columnspan=2, pady=(10, 0))

        logout_btn = tk.Button(form, text="Logout", width=22, command=self.on_logout)
        self._style_button(logout_btn, primary=False)
        logout_btn.grid(row=8, column=0, columnspan=2, pady=(8, 0))

    def _build_list(self, parent: tk.Frame):
        list_frame = tk.Frame(parent, bg=self.colors["bg"])
        list_frame.pack(side="left", fill="both", expand=True)

        self.tree = ttk.Treeview(
            list_frame,
            columns=("id", "site", "login", "created"),
            show="headings",
            style="Vault.Treeview",
        )
        self.tree.heading("id", text="ID")
        self.tree.heading("site", text="Site")
        self.tree.heading("login", text="Login")
        self.tree.heading("created", text="Created")

        self.tree.column("id", width=40, anchor="center")
        self.tree.column("site", width=140, anchor="w")
        self.tree.column("login", width=140, anchor="w")
        self.tree.column("created", width=160, anchor="w")

        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", lambda _e: self._on_select())

    def _style_entry(self, entry: tk.Entry):
        entry.configure(
            bg="#0b1220",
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
            base = self.colors["danger"]
            hover = self.colors["danger_hover"]
            fg = "#2b0a0a"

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

    def _update_strength(self):
        score = score_password(self.password_entry.get())
        self.strength_label.configure(text=f"Strength: {score}/5")

    def _toggle_password(self):
        self.password_entry.configure(show="" if self.show_pw_var.get() else "*")

    def _refresh_list(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        creds = self.vault.get_credentials(self.user, self._target_user_id)
        self._credential_cache = {c["id"]: c for c in creds}
        for cred in creds:
            self.tree.insert(
                "",
                "end",
                values=(cred["id"], cred["site"], cred["login_username"], cred["created_at"][:19]),
            )

    def _on_select(self):
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0], "values")
        cred_id = int(values[0])
        cred = self._credential_cache.get(cred_id)
        if not cred:
            return
        self.site_entry.delete(0, tk.END)
        self.site_entry.insert(0, cred["site"])
        self.login_entry.delete(0, tk.END)
        self.login_entry.insert(0, cred["login_username"])
        self.password_entry.delete(0, tk.END)
        self.password_entry.insert(0, cred["password"])
        self._update_strength()

    def _on_add(self):
        site = self.site_entry.get().strip()
        login = self.login_entry.get().strip()
        password = self.password_entry.get()

        ok, msg = self.vault.add_credential(
            self.user, site, login, password, target_user_id=self._target_user_id
        )
        if not ok and "reuse" in msg.lower():
            proceed = messagebox.askyesno("Reuse detected", "Password reuse detected. Add anyway?")
            if proceed:
                ok, msg = self.vault.add_credential(
                    self.user,
                    site,
                    login,
                    password,
                    allow_reuse=True,
                    target_user_id=self._target_user_id,
                )
        if ok:
            messagebox.showinfo("Success", msg)
            self._refresh_list()
        else:
            messagebox.showerror("Error", msg)

    def _on_update(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Select", "Select a credential to update.")
            return

        cred_id = int(self.tree.item(selected[0], "values")[0])
        site = self.site_entry.get().strip()
        login = self.login_entry.get().strip()
        password = self.password_entry.get()

        ok, msg = self.vault.update_credential(
            self.user, cred_id, site, login, password, target_user_id=self._target_user_id
        )
        if not ok and "reuse" in msg.lower():
            proceed = messagebox.askyesno("Reuse detected", "Password reuse detected. Update anyway?")
            if proceed:
                ok, msg = self.vault.update_credential(
                    self.user,
                    cred_id,
                    site,
                    login,
                    password,
                    allow_reuse=True,
                    target_user_id=self._target_user_id,
                )
        if ok:
            messagebox.showinfo("Success", msg)
            self._refresh_list()
        else:
            messagebox.showerror("Error", msg)

    def _on_delete(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Select", "Select a credential to delete.")
            return
        cred_id = int(self.tree.item(selected[0], "values")[0])
        confirm = messagebox.askyesno("Confirm", "Delete selected credential?")
        if not confirm:
            return
        ok, msg = self.vault.delete_credential(self.user, cred_id)
        if ok:
            messagebox.showinfo("Deleted", msg)
            self._refresh_list()
        else:
            messagebox.showerror("Error", msg)

    def _on_export(self):
        ok, msg, _path = self.vault.export_backup(self.user, self._target_user_id)
        if ok:
            messagebox.showinfo("Exported", msg)
        else:
            messagebox.showerror("Error", msg)

    def _on_user_change(self):
        if self.user["role"] != "admin":
            self._target_user_id = self.user["id"]
            return
        selection = self._user_var.get()
        self._target_user_id = self._user_lookup.get(selection, self.user["id"])
        self._refresh_list()

    def _setup_animation(self):
        for i in range(5):
            radius = 10 + i * 3
            x = 30 + i * 100
            y = 22 + (i % 2) * 14
            color = self.colors["accent"] if i % 2 == 0 else self.colors["accent2"]
            bubble_id = self.accent_canvas.create_oval(
                x,
                y,
                x + radius * 2,
                y + radius * 2,
                fill=color,
                outline="",
            )
            self._bubbles.append({"id": bubble_id, "dx": 0.5 + i * 0.12, "r": radius})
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
