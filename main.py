import tkinter as tk

from app.storage.db import init_db
from app.ui.login_view import LoginView
from app.ui.dashboard_view import DashboardView


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.geometry("920x560")
        init_db()
        self.current_view = None
        self.show_login()

    def clear_view(self):
        if self.current_view is not None:
            self.current_view.destroy()

    def show_login(self):
        self.clear_view()
        self.current_view = LoginView(self.root, self.show_dashboard)

    def show_dashboard(self, user: dict):
        self.clear_view()
        self.current_view = DashboardView(self.root, user, self.show_login)


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
