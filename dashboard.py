import tkinter as tk
from tkinter import ttk

def open_dashboard():
    dash = tk.Tk()
    dash.title("Gestion Concours Administratifs")
    dash.geometry("800x500")
    dash.configure(bg="#f4f6f9")

    style = ttk.Style()
    style.theme_use("clam")

    style.configure("TButton",
                    font=("Segoe UI", 11),
                    padding=10)

    style.configure("Title.TLabel",
                    font=("Segoe UI", 18, "bold"),
                    background="#f4f6f9",
                    foreground="#2c3e50")

    # Sidebar
    sidebar = tk.Frame(dash, bg="#2c3e50", width=200)
    sidebar.pack(side="left", fill="y")

    tk.Label(sidebar, text="ADMIN PANEL",
             bg="#2c3e50",
             fg="white",
             font=("Segoe UI", 14, "bold")).pack(pady=20)

    buttons = [
        "Dashboard",
        "Candidats",
        "Inscriptions",
        "Notes",
        "Classement",
        "Paiements",
        "Déconnexion"
    ]

    for btn in buttons:
        tk.Button(sidebar,
                  text=btn,
                  bg="#34495e",
                  fg="white",
                  bd=0,
                  relief="flat",
                  font=("Segoe UI", 10),
                  activebackground="#1abc9c",
                  activeforeground="white",
                  cursor="hand2"
                  ).pack(fill="x", pady=2, padx=10)

    # Main content
    content = tk.Frame(dash, bg="#f4f6f9")
    content.pack(side="right", expand=True, fill="both")

    ttk.Label(content, text="Tableau de Bord",
              style="Title.TLabel").pack(pady=30)

    cards_frame = tk.Frame(content, bg="#f4f6f9")
    cards_frame.pack()

    def create_card(title, color):
        card = tk.Frame(cards_frame, bg=color, width=180, height=100)
        card.pack(side="left", padx=15)
        card.pack_propagate(False)

        tk.Label(card,
                 text=title,
                 bg=color,
                 fg="white",
                 font=("Segoe UI", 12, "bold")
                 ).pack(expand=True)

    create_card("Total Candidats", "#3498db")
    create_card("Admis", "#27ae60")
    create_card("En Attente", "#f39c12")
    create_card("Échecs", "#e74c3c")

    dash.mainloop()