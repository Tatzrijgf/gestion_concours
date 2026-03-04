import tkinter as tk
from tkinter import messagebox
from database import connect_db

def verifier_login(username, password):
    conn = connect_db()
    cursor = conn.cursor()

    query = "SELECT * FROM admin WHERE username=%s AND password=%s"
    cursor.execute(query, (username, password))

    result = cursor.fetchone()
    conn.close()

    return result

def ouvrir_dashboard():
    from dashboard import open_dashboard
    login_window.destroy()
    open_dashboard()

def login():
    user = entry_user.get()
    pwd = entry_pass.get()

    if verifier_login(user, pwd):
        ouvrir_dashboard()
    else:
        messagebox.showerror("Erreur", "Identifiants incorrects")

def open_login():
    global login_window, entry_user, entry_pass

    login_window = tk.Tk()
    login_window.title("Connexion Admin")
    login_window.geometry("300x200")

    tk.Label(login_window, text="Username").pack()
    entry_user = tk.Entry(login_window)
    entry_user.pack()

    tk.Label(login_window, text="Password").pack()
    entry_pass = tk.Entry(login_window, show="*")
    entry_pass.pack()

    tk.Button(login_window, text="Se connecter", command=login).pack(pady=10)

    login_window.mainloop()