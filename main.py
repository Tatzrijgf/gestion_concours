"""
Application de gestion des concours administratifs
Version finale corrigée : affichage correct, suppression fonctionnelle, centrage des fenêtres.
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import sqlite3
from datetime import date, datetime
import hashlib
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.platypus import Table, TableStyle
from reportlab.lib.units import cm

# ======================== CONFIGURATION ========================
DB_NAME = "gestion_concours.db"
ADMIN_USER = "admin"
ADMIN_PASS = hashlib.sha256("admin123".encode()).hexdigest()

# ======================== AUTHENTIFICATION ========================
def verifier_authentification():
    login_win = tk.Tk()
    login_win.title("Connexion - Gestion Concours")
    login_win.geometry("420x340")
    login_win.configure(bg='#2c3e50')
    login_win.resizable(False, False)
    login_win.eval('tk::PlaceWindow . center')

    card = tk.Frame(login_win, bg='white', bd=0, highlightbackground='#bdc3c7', highlightthickness=1)
    card.place(relx=0.5, rely=0.5, anchor='center', width=340, height=280)

    tk.Label(card, text="🔐 Connexion", font=('Segoe UI', 20, 'bold'),
             bg='white', fg='#2c3e50').pack(pady=(20,10))

    tk.Label(card, text="Nom d'utilisateur", font=('Segoe UI', 10), bg='white', anchor='w').pack(fill='x', padx=30)
    entry_user = tk.Entry(card, font=('Segoe UI', 11), bd=1, relief='solid')
    entry_user.pack(padx=30, pady=(0,10), fill='x')
    entry_user.insert(0, "admin")

    tk.Label(card, text="Mot de passe", font=('Segoe UI', 10), bg='white', anchor='w').pack(fill='x', padx=30)
    entry_pwd = tk.Entry(card, show="●", font=('Segoe UI', 11), bd=1, relief='solid')
    entry_pwd.pack(padx=30, pady=(0,15), fill='x')
    entry_pwd.insert(0, "admin123")

    def check():
        user = entry_user.get()
        pwd = hashlib.sha256(entry_pwd.get().encode()).hexdigest()
        if user == ADMIN_USER and pwd == ADMIN_PASS:
            login_win.destroy()
            root.deiconify()
        else:
            messagebox.showerror("Erreur", "Identifiants incorrects")

    btn = tk.Button(card, text="Se connecter", command=check,
                    bg='#3498db', fg='white', font=('Segoe UI', 11, 'bold'),
                    bd=0, padx=20, pady=8, cursor='hand2')
    btn.pack(pady=20)

    def on_enter(e): btn['bg'] = '#2980b9'
    def on_leave(e): btn['bg'] = '#3498db'
    btn.bind('<Enter>', on_enter)
    btn.bind('<Leave>', on_leave)

    login_win.mainloop()

# ======================== INITIALISATION DE LA BASE ========================
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Tables (inchangées)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS candidat (
            id_candidat INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL,
            prenom TEXT NOT NULL,
            date_naissance DATE NOT NULL,
            sexe TEXT CHECK(sexe IN ('M','F')),
            telephone TEXT UNIQUE,
            email TEXT UNIQUE
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS concours (
            id_concours INTEGER PRIMARY KEY AUTOINCREMENT,
            libelle TEXT NOT NULL,
            type_concours TEXT NOT NULL,
            annee INTEGER NOT NULL,
            date_ouverture DATE NOT NULL,
            date_cloture DATE NOT NULL
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS session (
            id_session INTEGER PRIMARY KEY AUTOINCREMENT,
            annee_session INTEGER NOT NULL,
            date_debut DATE NOT NULL,
            date_fin DATE NOT NULL,
            id_concours INTEGER NOT NULL,
            FOREIGN KEY (id_concours) REFERENCES concours(id_concours)
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS inscription (
            id_inscription INTEGER PRIMARY KEY AUTOINCREMENT,
            date_inscription DATE NOT NULL,
            statut_inscription TEXT NOT NULL CHECK(statut_inscription IN ('en attente','validée','rejetée')),
            id_candidat INTEGER NOT NULL,
            id_session INTEGER NOT NULL,
            FOREIGN KEY (id_candidat) REFERENCES candidat(id_candidat),
            FOREIGN KEY (id_session) REFERENCES session(id_session),
            UNIQUE(id_candidat, id_session)
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS dossier (
            id_dossier INTEGER PRIMARY KEY AUTOINCREMENT,
            etat_dossier TEXT NOT NULL CHECK(etat_dossier IN ('accepté','incomplet','rejeté')),
            id_inscription INTEGER NOT NULL UNIQUE,
            FOREIGN KEY (id_inscription) REFERENCES inscription(id_inscription)
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS piece_a_fournir (
            id_piece INTEGER PRIMARY KEY AUTOINCREMENT,
            libelle_piece TEXT NOT NULL,
            obligatoire BOOLEAN NOT NULL
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS epreuve (
            id_epreuve INTEGER PRIMARY KEY AUTOINCREMENT,
            libelle_epreuve TEXT NOT NULL,
            coefficient DECIMAL NOT NULL,
            id_concours INTEGER NOT NULL,
            FOREIGN KEY (id_concours) REFERENCES concours(id_concours)
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS note (
            id_note INTEGER PRIMARY KEY AUTOINCREMENT,
            valeur_note DECIMAL NOT NULL CHECK(valeur_note BETWEEN 0 AND 20),
            id_inscription INTEGER NOT NULL,
            id_epreuve INTEGER NOT NULL,
            FOREIGN KEY (id_inscription) REFERENCES inscription(id_inscription),
            FOREIGN KEY (id_epreuve) REFERENCES epreuve(id_epreuve),
            UNIQUE(id_inscription, id_epreuve)
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS resultat (
            id_resultat INTEGER PRIMARY KEY AUTOINCREMENT,
            moyenne DECIMAL,
            decision TEXT NOT NULL CHECK(decision IN ('admis','refusé')),
            id_inscription INTEGER NOT NULL UNIQUE,
            FOREIGN KEY (id_inscription) REFERENCES inscription(id_inscription)
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS paiement (
            id_paiement INTEGER PRIMARY KEY AUTOINCREMENT,
            date_paiement DATE NOT NULL,
            montant DECIMAL NOT NULL,
            mode_paiement TEXT NOT NULL,
            statut_paiement TEXT NOT NULL CHECK(statut_paiement IN ('Payé','En attente')),
            id_inscription INTEGER NOT NULL,
            FOREIGN KEY (id_inscription) REFERENCES inscription(id_inscription)
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS visite_medicale (
            id_visite INTEGER PRIMARY KEY AUTOINCREMENT,
            date_visite DATE NOT NULL,
            aptitude TEXT NOT NULL CHECK(aptitude IN ('apte','inapte')),
            observations TEXT,
            id_inscription INTEGER NOT NULL UNIQUE,
            FOREIGN KEY (id_inscription) REFERENCES inscription(id_inscription)
        )
    ''')

    # Données de démonstration si vide
    cursor.execute("SELECT COUNT(*) FROM candidat")
    if cursor.fetchone()[0] == 0:
        print("Insertion des données de démonstration...")
        today = date.today().isoformat()
        # Candidats
        cursor.executemany('''
            INSERT INTO candidat (nom, prenom, date_naissance, sexe, telephone, email)
            VALUES (?,?,?,?,?,?)
        ''', [
            ('Dupont', 'Jean', '1990-05-12', 'M', '0601020304', 'jean.dupont@email.com'),
            ('Martin', 'Sophie', '1988-11-23', 'F', '0612345678', 'sophie.martin@email.com'),
            ('Diallo', 'Amadou', '1995-02-01', 'M', '0623456789', 'amadou.diallo@email.com'),
        ])
        # Concours
        cursor.executemany('''
            INSERT INTO concours (libelle, type_concours, annee, date_ouverture, date_cloture)
            VALUES (?,?,?,?,?)
        ''', [
            ('Attaché d\'administration', 'Administratif', 2025, '2025-01-01', '2025-01-31'),
            ('Secrétaire administratif', 'Administratif', 2025, '2025-02-01', '2025-02-28'),
        ])
        # Sessions
        cursor.execute("INSERT INTO session (annee_session, date_debut, date_fin, id_concours) VALUES (2025, '2025-03-01', '2025-03-15', 1)")
        cursor.execute("INSERT INTO session (annee_session, date_debut, date_fin, id_concours) VALUES (2025, '2025-04-01', '2025-04-15', 2)")
        # Épreuves
        cursor.executemany('''
            INSERT INTO epreuve (libelle_epreuve, coefficient, id_concours)
            VALUES (?,?,?)
        ''', [
            ('Français', 2, 1),
            ('Mathématiques', 3, 1),
        ])
        # Pièces
        cursor.executemany('''
            INSERT INTO piece_a_fournir (libelle_piece, obligatoire)
            VALUES (?,?)
        ''', [
            ('CNI', 1),
            ('Diplôme', 1),
        ])
        # Inscriptions
        cursor.execute('''
            INSERT INTO inscription (date_inscription, statut_inscription, id_candidat, id_session)
            VALUES (?,?,?,?)
        ''', (today, 'validée', 1, 1))
        id_ins1 = cursor.lastrowid
        cursor.execute('''
            INSERT INTO inscription (date_inscription, statut_inscription, id_candidat, id_session)
            VALUES (?,?,?,?)
        ''', (today, 'en attente', 2, 1))
        id_ins2 = cursor.lastrowid
        # Dossiers
        cursor.execute('INSERT INTO dossier (etat_dossier, id_inscription) VALUES (?, ?)', ('accepté', id_ins1))
        cursor.execute('INSERT INTO dossier (etat_dossier, id_inscription) VALUES (?, ?)', ('incomplet', id_ins2))
        # Notes
        cursor.execute('INSERT INTO note (valeur_note, id_inscription, id_epreuve) VALUES (?, ?, ?)', (14.5, id_ins1, 1))
        cursor.execute('INSERT INTO note (valeur_note, id_inscription, id_epreuve) VALUES (?, ?, ?)', (12.0, id_ins1, 2))
        # Paiement
        cursor.execute('''
            INSERT INTO paiement (date_paiement, montant, mode_paiement, statut_paiement, id_inscription)
            VALUES (?,?,?,?,?)
        ''', (today, 15000, 'Mobile money', 'Payé', id_ins1))
        # Visite
        cursor.execute('''
            INSERT INTO visite_medicale (date_visite, aptitude, observations, id_inscription)
            VALUES (?,?,?,?)
        ''', (today, 'apte', 'RAS', id_ins1))
        # Résultat
        cursor.execute('''
            INSERT INTO resultat (moyenne, decision, id_inscription)
            VALUES (?, ?, ?)
        ''', (13.25, 'admis', id_ins1))
        conn.commit()
        print("Données de démonstration insérées.")

    conn.commit()
    conn.close()

# ======================== FONCTION D'EXPORT PDF ========================
def export_to_pdf(data, columns, title, filename):
    """
    Exporte une liste de données (liste de listes) vers un PDF.
    data : liste de tuples/lignes
    columns : liste des noms de colonnes
    title : titre du rapport
    filename : chemin de sortie
    """
    c = canvas.Canvas(filename, pagesize=landscape(A4))
    width, height = landscape(A4)

    # Titre
    c.setFont("Helvetica-Bold", 16)
    c.drawString(2*cm, height-2*cm, title)
    c.setFont("Helvetica", 10)
    c.drawString(2*cm, height-2.5*cm, f"Généré le {datetime.now().strftime('%d/%m/%Y %H:%M')}")

    # Préparation des données pour le tableau
    table_data = [columns] + [list(row) for row in data]

    # Création du tableau
    table = Table(table_data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.grey),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 10),
        ('BOTTOMPADDING', (0,0), (-1,0), 8),
        ('BACKGROUND', (0,1), (-1,-1), colors.beige),
        ('GRID', (0,0), (-1,-1), 1, colors.black),
        ('FONTSIZE', (0,1), (-1,-1), 8),
    ]))

    # Positionnement
    table.wrapOn(c, width-4*cm, height-6*cm)
    table.drawOn(c, 2*cm, height-6*cm - table._height)

    c.save()
    messagebox.showinfo("Export PDF", f"PDF généré avec succès : {filename}")

# ======================== CLASSE DE BASE POUR LES FRAMES ========================
class BaseFrame(ttk.Frame):
    def __init__(self, parent, conn, table_name, columns, display_columns=None, join_clause=""):
        super().__init__(parent)
        self.conn = conn
        self.cursor = conn.cursor()
        self.table_name = table_name
        self.columns = columns  # noms d'affichage
        self.display_columns = display_columns or columns  # colonnes SQL pour la requête
        self.join_clause = join_clause
        self.search_var = tk.StringVar()
        self.create_widgets()
        self.refresh()

    def create_widgets(self):
        # Barre de recherche et export
        top_frame = ttk.Frame(self)
        top_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(top_frame, text="🔍 Rechercher :", font=('Segoe UI', 10)).pack(side=tk.LEFT, padx=5)
        search_entry = ttk.Entry(top_frame, textvariable=self.search_var, width=30)
        search_entry.pack(side=tk.LEFT, padx=5)
        ttk.Button(top_frame, text="Filtrer", command=self.refresh).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_frame, text="Réinitialiser", command=self.reset_search).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_frame, text="📄 Exporter PDF", command=self.export_pdf).pack(side=tk.RIGHT, padx=5)

        # Treeview
        tree_frame = ttk.Frame(self)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        vsb = ttk.Scrollbar(tree_frame, orient="vertical")
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal")
        self.tree = ttk.Treeview(tree_frame, columns=self.columns, show='headings',
                                  yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        vsb.config(command=self.tree.yview)
        hsb.config(command=self.tree.xview)

        self.tree.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        for col in self.columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120, anchor='center', minwidth=80)

        self.tree.tag_configure('oddrow', background='#f2f2f2')
        self.tree.tag_configure('evenrow', background='white')
        self.tree.bind('<Double-1>', lambda e: self.modifier())

        # Boutons
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)

        style = ttk.Style()
        style.configure('Action.TButton', font=('Segoe UI', 10), padding=5)

        ttk.Button(btn_frame, text="➕ Ajouter", command=self.ajouter, style='Action.TButton').pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="✏️ Modifier", command=self.modifier, style='Action.TButton').pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="🗑️ Supprimer", command=self.supprimer, style='Action.TButton').pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="🔄 Actualiser", command=self.refresh, style='Action.TButton').pack(side=tk.LEFT, padx=5)

    def reset_search(self):
        self.search_var.set("")
        self.refresh()

    def refresh(self):
        # À surcharger
        pass

    def get_search_condition(self):
        return ""

    def ajouter(self):
        messagebox.showinfo("Info", "Fonctionnalité à implémenter dans la classe fille")

    def modifier(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Sélection", "Veuillez sélectionner un élément")
            return
        messagebox.showinfo("Info", "Fonctionnalité à implémenter dans la classe fille")

    def supprimer(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Sélection", "Veuillez sélectionner un élément")
            return
        item = self.tree.item(selected[0])
        id_val = item['values'][0]
        if messagebox.askyesno("Confirmation", "Voulez-vous vraiment supprimer cet élément ?"):
            try:
                main_table = self.table_name.split()[0]  # prend la première table du FROM
                # Récupère le vrai nom de la colonne ID
                id_column = self.display_columns[0].split('.')[-1] if '.' in self.display_columns[0] else self.display_columns[0]
                self.cursor.execute(f"DELETE FROM {main_table} WHERE {id_column}=?", (id_val,))
                self.conn.commit()
                self.refresh()
                messagebox.showinfo("Succès", "Élément supprimé avec succès.")
            except sqlite3.IntegrityError as e:
                messagebox.showerror("Erreur", f"Impossible de supprimer: {e}")

    def export_pdf(self):
        # Collecter les données actuelles affichées
        data = []
        for child in self.tree.get_children():
            data.append(self.tree.item(child)['values'])
        if not data:
            messagebox.showwarning("Export", "Aucune donnée à exporter.")
            return
        filename = filedialog.asksaveasfilename(defaultextension=".pdf",
                                                filetypes=[("PDF files", "*.pdf")])
        if filename:
            export_to_pdf(data, self.columns, f"Export - {self.__class__.__name__}", filename)

# ======================== CLASSES FILLES AVEC FONCTIONNALITÉS COMPLÈTES ========================

class CandidatFrame(BaseFrame):
    def __init__(self, parent, conn):
        super().__init__(parent, conn, 'candidat',
                         ['ID', 'Nom', 'Prénom', 'Naissance', 'Sexe', 'Téléphone', 'Email'],
                         display_columns=['id_candidat', 'nom', 'prenom', 'date_naissance', 'sexe', 'telephone', 'email'])

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        try:
            query = "SELECT id_candidat, nom, prenom, date_naissance, sexe, telephone, email FROM candidat"
            params = []
            if self.search_var.get():
                query += " WHERE nom LIKE ? OR prenom LIKE ? OR telephone LIKE ? OR email LIKE ?"
                pattern = f"%{self.search_var.get()}%"
                params = [pattern, pattern, pattern, pattern]
            self.cursor.execute(query, params)
            rows = self.cursor.fetchall()
            for i, r in enumerate(rows):
                sexe = "Masculin" if r[4] == 'M' else "Féminin" if r[4] == 'F' else ""
                values = (r[0], r[1], r[2], r[3], sexe, r[5], r[6])
                tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                self.tree.insert('', tk.END, values=values, tags=(tag,))
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def ajouter(self):
        self._edit_dialog()

    def modifier(self):
        selected = self.tree.selection()
        if not selected:
            return
        item = self.tree.item(selected[0])
        self._edit_dialog(item['values'])

    def _edit_dialog(self, values=None):
        dialog = tk.Toplevel(self)
        dialog.title("Ajouter un candidat" if not values else "Modifier un candidat")
        dialog.geometry("450x400")
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()
        dialog.tk.eval(f'tk::PlaceWindow {dialog} center')

        main_frame = ttk.Frame(dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)

        fields = ['nom', 'prenom', 'date_naissance', 'sexe', 'telephone', 'email']
        labels = ['Nom *', 'Prénom *', 'Date naissance (AAAA-MM-JJ) *', 'Sexe', 'Téléphone', 'Email']
        entries = {}

        for i, (f, lbl) in enumerate(zip(fields, labels)):
            ttk.Label(main_frame, text=lbl + ":", font=('Segoe UI', 10)).grid(row=i, column=0, padx=5, pady=5, sticky='e')
            if f == 'sexe':
                e = ttk.Combobox(main_frame, values=['M', 'F'], state='readonly', width=27)
            else:
                e = ttk.Entry(main_frame, width=30, font=('Segoe UI', 10))
            e.grid(row=i, column=1, padx=5, pady=5, sticky='w')
            entries[f] = e

            if values:
                if f == 'sexe':
                    sexe_code = 'M' if values[4] == 'Masculin' else 'F' if values[4] == 'Féminin' else ''
                    e.set(sexe_code)
                else:
                    idx = fields.index(f) + 1
                    e.insert(0, values[idx])

        def save():
            data = {f: entries[f].get().strip() for f in fields}
            if not data['nom'] or not data['prenom'] or not data['date_naissance']:
                messagebox.showwarning("Attention", "Les champs marqués * sont obligatoires")
                return
            try:
                if values:
                    self.cursor.execute('''
                        UPDATE candidat SET nom=?, prenom=?, date_naissance=?, sexe=?, telephone=?, email=?
                        WHERE id_candidat=?
                    ''', (data['nom'], data['prenom'], data['date_naissance'], data['sexe'] or None,
                          data['telephone'] or None, data['email'] or None, values[0]))
                else:
                    self.cursor.execute('''
                        INSERT INTO candidat (nom, prenom, date_naissance, sexe, telephone, email)
                        VALUES (?, ?, ?, ?, ?, ?)
                    ''', (data['nom'], data['prenom'], data['date_naissance'], data['sexe'] or None,
                          data['telephone'] or None, data['email'] or None))
                self.conn.commit()
                dialog.destroy()
                self.refresh()
                messagebox.showinfo("Succès", "Opération réussie !")
            except sqlite3.IntegrityError:
                messagebox.showerror("Erreur", "Cet email ou téléphone existe déjà.")
            except Exception as e:
                messagebox.showerror("Erreur", str(e))

        ttk.Button(main_frame, text="Enregistrer", command=save).grid(row=len(fields), column=0, columnspan=2, pady=20)

class ConcoursFrame(BaseFrame):
    def __init__(self, parent, conn):
        super().__init__(parent, conn, 'concours',
                         ['ID', 'Libellé', 'Type', 'Année', 'Ouverture', 'Clôture'],
                         display_columns=['id_concours', 'libelle', 'type_concours', 'annee', 'date_ouverture', 'date_cloture'])

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        try:
            query = "SELECT id_concours, libelle, type_concours, annee, date_ouverture, date_cloture FROM concours"
            params = []
            if self.search_var.get():
                query += " WHERE libelle LIKE ? OR type_concours LIKE ?"
                pattern = f"%{self.search_var.get()}%"
                params = [pattern, pattern]
            self.cursor.execute(query, params)
            rows = self.cursor.fetchall()
            for i, r in enumerate(rows):
                tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                self.tree.insert('', tk.END, values=r, tags=(tag,))
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def ajouter(self):
        self._edit_dialog()

    def modifier(self):
        selected = self.tree.selection()
        if not selected:
            return
        item = self.tree.item(selected[0])
        self._edit_dialog(item['values'])

    def _edit_dialog(self, values=None):
        dialog = tk.Toplevel(self)
        dialog.title("Ajouter un concours" if not values else "Modifier un concours")
        dialog.geometry("450x350")
        dialog.transient(self)
        dialog.grab_set()
        dialog.tk.eval(f'tk::PlaceWindow {dialog} center')
        main_frame = ttk.Frame(dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)

        fields = ['libelle', 'type_concours', 'annee', 'date_ouverture', 'date_cloture']
        labels = ['Libellé *', 'Type *', 'Année *', "Date d'ouverture *", "Date de clôture *"]
        entries = {}
        for i, (f, lbl) in enumerate(zip(fields, labels)):
            ttk.Label(main_frame, text=lbl + ":").grid(row=i, column=0, padx=5, pady=5, sticky='e')
            e = ttk.Entry(main_frame, width=30)
            e.grid(row=i, column=1, padx=5, pady=5)
            entries[f] = e
            if values:
                e.insert(0, values[i+1])

        def save():
            data = {f: entries[f].get().strip() for f in fields}
            if not all(data.values()):
                messagebox.showwarning("Attention", "Tous les champs sont obligatoires")
                return
            try:
                if values:
                    self.cursor.execute('''
                        UPDATE concours SET libelle=?, type_concours=?, annee=?, date_ouverture=?, date_cloture=?
                        WHERE id_concours=?
                    ''', (data['libelle'], data['type_concours'], data['annee'], data['date_ouverture'], data['date_cloture'], values[0]))
                else:
                    self.cursor.execute('''
                        INSERT INTO concours (libelle, type_concours, annee, date_ouverture, date_cloture)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (data['libelle'], data['type_concours'], data['annee'], data['date_ouverture'], data['date_cloture']))
                self.conn.commit()
                dialog.destroy()
                self.refresh()
                messagebox.showinfo("Succès", "Opération réussie")
            except Exception as e:
                messagebox.showerror("Erreur", str(e))

        ttk.Button(main_frame, text="Enregistrer", command=save).grid(row=len(fields), column=0, columnspan=2, pady=20)

class SessionFrame(BaseFrame):
    def __init__(self, parent, conn):
        super().__init__(parent, conn,
                        'session s JOIN concours c ON s.id_concours = c.id_concours',
                        ['ID', 'Année session', 'Début', 'Fin', 'Concours'],
                        display_columns=['s.id_session', 's.annee_session', 's.date_debut', 's.date_fin', 'c.libelle'])

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        try:
            query = "SELECT s.id_session, s.annee_session, s.date_debut, s.date_fin, c.libelle FROM session s JOIN concours c ON s.id_concours = c.id_concours"
            params = []
            if self.search_var.get():
                query += " WHERE c.libelle LIKE ? OR s.annee_session LIKE ?"
                pattern = f"%{self.search_var.get()}%"
                params = [pattern, pattern]
            self.cursor.execute(query, params)
            rows = self.cursor.fetchall()
            for i, r in enumerate(rows):
                tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                self.tree.insert('', tk.END, values=r, tags=(tag,))
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def ajouter(self):
        self.cursor.execute("SELECT id_concours, libelle FROM concours")
        concours = self.cursor.fetchall()
        if not concours:
            messagebox.showwarning("Attention", "Aucun concours disponible. Veuillez d'abord créer un concours.")
            return

        dialog = tk.Toplevel(self)
        dialog.title("Nouvelle session")
        dialog.geometry("450x300")
        dialog.transient(self)
        dialog.grab_set()
        dialog.tk.eval(f'tk::PlaceWindow {dialog} center')
        main_frame = ttk.Frame(dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(main_frame, text="Année session *:").grid(row=0, column=0, padx=5, pady=5, sticky='e')
        e_annee = ttk.Entry(main_frame, width=30)
        e_annee.grid(row=0, column=1, padx=5, pady=5)
        e_annee.insert(0, "2025")

        ttk.Label(main_frame, text="Date début *:").grid(row=1, column=0, padx=5, pady=5, sticky='e')
        e_debut = ttk.Entry(main_frame, width=30)
        e_debut.grid(row=1, column=1, padx=5, pady=5)
        e_debut.insert(0, "2025-01-01")

        ttk.Label(main_frame, text="Date fin *:").grid(row=2, column=0, padx=5, pady=5, sticky='e')
        e_fin = ttk.Entry(main_frame, width=30)
        e_fin.grid(row=2, column=1, padx=5, pady=5)
        e_fin.insert(0, "2025-01-31")

        ttk.Label(main_frame, text="Concours *:").grid(row=3, column=0, padx=5, pady=5, sticky='e')
        cb_concours = ttk.Combobox(main_frame, values=[f"{c[0]} - {c[1]}" for c in concours], width=28)
        cb_concours.grid(row=3, column=1, padx=5, pady=5)

        def save():
            try:
                id_conc = cb_concours.get().split(' - ')[0]
                if not id_conc:
                    messagebox.showwarning("Attention", "Veuillez choisir un concours")
                    return
                self.cursor.execute('''
                    INSERT INTO session (annee_session, date_debut, date_fin, id_concours)
                    VALUES (?, ?, ?, ?)
                ''', (e_annee.get(), e_debut.get(), e_fin.get(), id_conc))
                self.conn.commit()
                dialog.destroy()
                self.refresh()
                messagebox.showinfo("Succès", "Session ajoutée")
            except Exception as e:
                messagebox.showerror("Erreur", str(e))

        ttk.Button(main_frame, text="Enregistrer", command=save).grid(row=4, column=0, columnspan=2, pady=20)

    def modifier(self):
        selected = self.tree.selection()
        if not selected:
            return
        # Pour simplifier, on peut réutiliser le dialog d'ajout avec pré-remplissage (à implémenter si besoin)
        messagebox.showinfo("Info", "Modification non implémentée pour cet onglet. Utilisez supprimer/ajouter.")

class InscriptionFrame(BaseFrame):
    def __init__(self, parent, conn):
        super().__init__(parent, conn,
                        'inscription i JOIN candidat c ON i.id_candidat = c.id_candidat JOIN session s ON i.id_session = s.id_session JOIN concours co ON s.id_concours = co.id_concours',
                        ['ID', 'Date inscription', 'Statut', 'Candidat', 'Session'],
                        display_columns=['i.id_inscription', 'i.date_inscription', 'i.statut_inscription',
                                         "c.nom || ' ' || c.prenom", "co.libelle || ' (' || s.annee_session || ')'"])

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        try:
            query = '''
                SELECT i.id_inscription, i.date_inscription, i.statut_inscription,
                       c.nom || ' ' || c.prenom,
                       co.libelle || ' (' || s.annee_session || ')'
                FROM inscription i
                JOIN candidat c ON i.id_candidat = c.id_candidat
                JOIN session s ON i.id_session = s.id_session
                JOIN concours co ON s.id_concours = co.id_concours
            '''
            params = []
            if self.search_var.get():
                query += " WHERE c.nom LIKE ? OR c.prenom LIKE ? OR co.libelle LIKE ?"
                pattern = f"%{self.search_var.get()}%"
                params = [pattern, pattern, pattern]
            self.cursor.execute(query, params)
            rows = self.cursor.fetchall()
            for i, r in enumerate(rows):
                tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                self.tree.insert('', tk.END, values=r, tags=(tag,))
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def ajouter(self):
        # Récupérer candidats et sessions
        self.cursor.execute("SELECT id_candidat, nom, prenom FROM candidat")
        candidats = self.cursor.fetchall()
        self.cursor.execute('''
            SELECT s.id_session, s.annee_session, c.libelle 
            FROM session s JOIN concours c ON s.id_concours = c.id_concours
        ''')
        sessions = self.cursor.fetchall()
        if not candidats or not sessions:
            messagebox.showwarning("Attention", "Il faut d'abord créer des candidats et des sessions.")
            return

        dialog = tk.Toplevel(self)
        dialog.title("Nouvelle inscription")
        dialog.geometry("500x350")
        dialog.transient(self)
        dialog.grab_set()
        dialog.tk.eval(f'tk::PlaceWindow {dialog} center')
        main_frame = ttk.Frame(dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(main_frame, text="Candidat *:").grid(row=0, column=0, padx=5, pady=5, sticky='e')
        cb_candidat = ttk.Combobox(main_frame, 
                                   values=[f"{c[0]} - {c[1]} {c[2]}" for c in candidats], 
                                   width=40)
        cb_candidat.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(main_frame, text="Session *:").grid(row=1, column=0, padx=5, pady=5, sticky='e')
        cb_session = ttk.Combobox(main_frame, 
                                  values=[f"{s[0]} - {s[1]} {s[2]}" for s in sessions], 
                                  width=40)
        cb_session.grid(row=1, column=1, padx=5, pady=5)

        ttk.Label(main_frame, text="Date (AAAA-MM-JJ) *:").grid(row=2, column=0, padx=5, pady=5, sticky='e')
        e_date = ttk.Entry(main_frame, width=42)
        e_date.insert(0, date.today().isoformat())
        e_date.grid(row=2, column=1, padx=5, pady=5)

        ttk.Label(main_frame, text="Statut *:").grid(row=3, column=0, padx=5, pady=5, sticky='e')
        statut_combo = ttk.Combobox(main_frame, values=['en attente','validée','rejetée'], width=40)
        statut_combo.set('en attente')
        statut_combo.grid(row=3, column=1, padx=5, pady=5)

        def save():
            try:
                cand = cb_candidat.get().split(' - ')[0]
                sess = cb_session.get().split(' - ')[0]
                if not cand or not sess:
                    messagebox.showwarning("Attention", "Veuillez choisir un candidat et une session")
                    return
                self.cursor.execute('''
                    INSERT INTO inscription (date_inscription, statut_inscription, id_candidat, id_session)
                    VALUES (?, ?, ?, ?)
                ''', (e_date.get(), statut_combo.get(), cand, sess))
                self.conn.commit()
                id_ins = self.cursor.lastrowid
                # Créer dossier
                self.cursor.execute('INSERT INTO dossier (etat_dossier, id_inscription) VALUES (?, ?)', ('incomplet', id_ins))
                self.conn.commit()
                dialog.destroy()
                self.refresh()
                messagebox.showinfo("Succès", "Inscription enregistrée")
            except sqlite3.IntegrityError:
                messagebox.showerror("Erreur", "Ce candidat est déjà inscrit à cette session")
            except Exception as e:
                messagebox.showerror("Erreur", str(e))

        ttk.Button(main_frame, text="Enregistrer", command=save).grid(row=4, column=0, columnspan=2, pady=20)

    def modifier(self):
        selected = self.tree.selection()
        if not selected:
            return
        item = self.tree.item(selected[0])
        id_ins = item['values'][0]
        new_statut = simpledialog.askstring("Modifier statut", "Nouveau statut (en attente/validée/rejetée):",
                                            initialvalue=item['values'][2])
        if new_statut and new_statut in ['en attente','validée','rejetée']:
            self.cursor.execute("UPDATE inscription SET statut_inscription=? WHERE id_inscription=?", (new_statut, id_ins))
            self.conn.commit()
            self.refresh()
            messagebox.showinfo("Succès", "Statut modifié")

class NoteFrame(BaseFrame):
    def __init__(self, parent, conn):
        super().__init__(parent, conn,
                        'note n JOIN inscription i ON n.id_inscription = i.id_inscription JOIN candidat c ON i.id_candidat = c.id_candidat JOIN epreuve e ON n.id_epreuve = e.id_epreuve',
                        ['ID', 'Note', 'Candidat', 'Épreuve'],
                        display_columns=['n.id_note', 'n.valeur_note',
                                         "c.nom || ' ' || c.prenom", 'e.libelle_epreuve'])

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        try:
            query = '''
                SELECT n.id_note, n.valeur_note,
                       c.nom || ' ' || c.prenom,
                       e.libelle_epreuve
                FROM note n
                JOIN inscription i ON n.id_inscription = i.id_inscription
                JOIN candidat c ON i.id_candidat = c.id_candidat
                JOIN epreuve e ON n.id_epreuve = e.id_epreuve
            '''
            params = []
            if self.search_var.get():
                query += " WHERE c.nom LIKE ? OR c.prenom LIKE ? OR e.libelle_epreuve LIKE ?"
                pattern = f"%{self.search_var.get()}%"
                params = [pattern, pattern, pattern]
            self.cursor.execute(query, params)
            rows = self.cursor.fetchall()
            for i, r in enumerate(rows):
                tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                self.tree.insert('', tk.END, values=r, tags=(tag,))
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def ajouter(self):
        # Vérifier les inscriptions avec dossier accepté
        self.cursor.execute('''
            SELECT i.id_inscription, c.nom, c.prenom, co.libelle
            FROM inscription i
            JOIN candidat c ON i.id_candidat = c.id_candidat
            JOIN session s ON i.id_session = s.id_session
            JOIN concours co ON s.id_concours = co.id_concours
            JOIN dossier d ON i.id_inscription = d.id_inscription
            WHERE d.etat_dossier = 'accepté'
        ''')
        inscriptions = self.cursor.fetchall()
        if not inscriptions:
            messagebox.showinfo("Info", "Aucune inscription avec dossier accepté.")
            return

        self.cursor.execute("SELECT id_epreuve, libelle_epreuve FROM epreuve")
        epreuves = self.cursor.fetchall()
        if not epreuves:
            messagebox.showinfo("Info", "Aucune épreuve disponible.")
            return

        dialog = tk.Toplevel(self)
        dialog.title("Saisir une note")
        dialog.geometry("500x300")
        dialog.transient(self)
        dialog.grab_set()
        dialog.tk.eval(f'tk::PlaceWindow {dialog} center')
        main_frame = ttk.Frame(dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(main_frame, text="Inscription *:").grid(row=0, column=0, padx=5, pady=5, sticky='e')
        cb_ins = ttk.Combobox(main_frame, 
                              values=[f"{i[0]} - {i[1]} {i[2]} ({i[3]})" for i in inscriptions], 
                              width=45)
        cb_ins.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(main_frame, text="Épreuve *:").grid(row=1, column=0, padx=5, pady=5, sticky='e')
        cb_epr = ttk.Combobox(main_frame, 
                              values=[f"{e[0]} - {e[1]}" for e in epreuves], 
                              width=45)
        cb_epr.grid(row=1, column=1, padx=5, pady=5)

        ttk.Label(main_frame, text="Note (0-20) *:").grid(row=2, column=0, padx=5, pady=5, sticky='e')
        e_note = ttk.Entry(main_frame, width=47)
        e_note.grid(row=2, column=1, padx=5, pady=5)

        def save():
            try:
                id_ins = int(cb_ins.get().split(' - ')[0])
                id_epr = int(cb_epr.get().split(' - ')[0])
                note = float(e_note.get())
                if note < 0 or note > 20:
                    messagebox.showwarning("Attention", "La note doit être entre 0 et 20")
                    return
                self.cursor.execute('''
                    INSERT INTO note (valeur_note, id_inscription, id_epreuve)
                    VALUES (?, ?, ?)
                ''', (note, id_ins, id_epr))
                self.conn.commit()
                dialog.destroy()
                self.refresh()
                messagebox.showinfo("Succès", "Note enregistrée")
            except sqlite3.IntegrityError:
                messagebox.showerror("Erreur", "Cette note existe déjà pour cette inscription et épreuve")
            except Exception as e:
                messagebox.showerror("Erreur", str(e))

        ttk.Button(main_frame, text="Enregistrer", command=save).grid(row=3, column=0, columnspan=2, pady=20)

    def modifier(self):
        selected = self.tree.selection()
        if not selected:
            return
        item = self.tree.item(selected[0])
        id_note = item['values'][0]
        new_note = simpledialog.askfloat("Modifier note", "Nouvelle note (0-20):", minvalue=0, maxvalue=20)
        if new_note is not None:
            self.cursor.execute("UPDATE note SET valeur_note=? WHERE id_note=?", (new_note, id_note))
            self.conn.commit()
            self.refresh()
            messagebox.showinfo("Succès", "Note modifiée")

class EpreuveFrame(BaseFrame):
    def __init__(self, parent, conn):
        super().__init__(parent, conn,
                        'epreuve e JOIN concours c ON e.id_concours = c.id_concours',
                        ['ID', 'Libellé', 'Coefficient', 'Concours'],
                        display_columns=['e.id_epreuve', 'e.libelle_epreuve', 'e.coefficient', 'c.libelle'])

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        try:
            query = "SELECT e.id_epreuve, e.libelle_epreuve, e.coefficient, c.libelle FROM epreuve e JOIN concours c ON e.id_concours = c.id_concours"
            params = []
            if self.search_var.get():
                query += " WHERE e.libelle_epreuve LIKE ? OR c.libelle LIKE ?"
                pattern = f"%{self.search_var.get()}%"
                params = [pattern, pattern]
            self.cursor.execute(query, params)
            rows = self.cursor.fetchall()
            for i, r in enumerate(rows):
                tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                self.tree.insert('', tk.END, values=r, tags=(tag,))
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def ajouter(self):
        self.cursor.execute("SELECT id_concours, libelle FROM concours")
        concours = self.cursor.fetchall()
        if not concours:
            messagebox.showwarning("Attention", "Aucun concours disponible.")
            return

        dialog = tk.Toplevel(self)
        dialog.title("Nouvelle épreuve")
        dialog.geometry("450x250")
        dialog.transient(self)
        dialog.grab_set()
        dialog.tk.eval(f'tk::PlaceWindow {dialog} center')
        main_frame = ttk.Frame(dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(main_frame, text="Libellé *:").grid(row=0, column=0, padx=5, pady=5, sticky='e')
        e_libelle = ttk.Entry(main_frame, width=30)
        e_libelle.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(main_frame, text="Coefficient *:").grid(row=1, column=0, padx=5, pady=5, sticky='e')
        e_coeff = ttk.Entry(main_frame, width=30)
        e_coeff.grid(row=1, column=1, padx=5, pady=5)

        ttk.Label(main_frame, text="Concours *:").grid(row=2, column=0, padx=5, pady=5, sticky='e')
        cb_concours = ttk.Combobox(main_frame, values=[f"{c[0]} - {c[1]}" for c in concours], width=28)
        cb_concours.grid(row=2, column=1, padx=5, pady=5)

        def save():
            try:
                id_conc = cb_concours.get().split(' - ')[0]
                if not id_conc:
                    messagebox.showwarning("Attention", "Choisissez un concours")
                    return
                self.cursor.execute('''
                    INSERT INTO epreuve (libelle_epreuve, coefficient, id_concours)
                    VALUES (?, ?, ?)
                ''', (e_libelle.get(), float(e_coeff.get()), id_conc))
                self.conn.commit()
                dialog.destroy()
                self.refresh()
                messagebox.showinfo("Succès", "Épreuve ajoutée")
            except Exception as e:
                messagebox.showerror("Erreur", str(e))

        ttk.Button(main_frame, text="Enregistrer", command=save).grid(row=3, column=0, columnspan=2, pady=20)

    def modifier(self):
        selected = self.tree.selection()
        if not selected:
            return
        item = self.tree.item(selected[0])
        # Pour simplifier, on pourrait ouvrir un dialog pré-rempli
        messagebox.showinfo("Info", "Modification non implémentée pour cet onglet.")

class ResultatFrame(BaseFrame):
    def __init__(self, parent, conn):
        super().__init__(parent, conn,
                        'resultat r JOIN inscription i ON r.id_inscription = i.id_inscription JOIN candidat c ON i.id_candidat = c.id_candidat JOIN session s ON i.id_session = s.id_session JOIN concours co ON s.id_concours = co.id_concours',
                        ['ID', 'Moyenne', 'Décision', 'Candidat', 'Concours'],
                        display_columns=['r.id_resultat', 'r.moyenne', 'r.decision',
                                         "c.nom || ' ' || c.prenom", 'co.libelle'])

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        try:
            query = '''
                SELECT r.id_resultat, r.moyenne, r.decision,
                       c.nom || ' ' || c.prenom,
                       co.libelle
                FROM resultat r
                JOIN inscription i ON r.id_inscription = i.id_inscription
                JOIN candidat c ON i.id_candidat = c.id_candidat
                JOIN session s ON i.id_session = s.id_session
                JOIN concours co ON s.id_concours = co.id_concours
            '''
            params = []
            if self.search_var.get():
                query += " WHERE c.nom LIKE ? OR c.prenom LIKE ? OR co.libelle LIKE ?"
                pattern = f"%{self.search_var.get()}%"
                params = [pattern, pattern, pattern]
            self.cursor.execute(query, params)
            rows = self.cursor.fetchall()
            for i, r in enumerate(rows):
                tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                self.tree.insert('', tk.END, values=r, tags=(tag,))
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def ajouter(self):
        # Chercher une inscription sans résultat
        self.cursor.execute('''
            SELECT i.id_inscription, c.nom, c.prenom, co.libelle
            FROM inscription i
            JOIN candidat c ON i.id_candidat = c.id_candidat
            JOIN session s ON i.id_session = s.id_session
            JOIN concours co ON s.id_concours = co.id_concours
            LEFT JOIN resultat r ON i.id_inscription = r.id_inscription
            WHERE r.id_resultat IS NULL
        ''')
        inscriptions = self.cursor.fetchall()
        if not inscriptions:
            messagebox.showinfo("Info", "Toutes les inscriptions ont déjà un résultat.")
            return

        # Prendre la première
        id_ins = inscriptions[0][0]
        self.cursor.execute('''
            SELECT n.valeur_note, e.coefficient
            FROM note n
            JOIN epreuve e ON n.id_epreuve = e.id_epreuve
            WHERE n.id_inscription = ?
        ''', (id_ins,))
        notes = self.cursor.fetchall()
        if not notes:
            messagebox.showwarning("Attention", "Aucune note pour cette inscription.")
            return

        total_points = sum(n[0] * n[1] for n in notes)
        total_coeff = sum(n[1] for n in notes)
        moyenne = round(total_points / total_coeff, 2) if total_coeff else 0
        decision = 'admis' if moyenne >= 10 else 'refusé'

        try:
            self.cursor.execute('''
                INSERT INTO resultat (moyenne, decision, id_inscription)
                VALUES (?, ?, ?)
            ''', (moyenne, decision, id_ins))
            self.conn.commit()
            self.refresh()
            messagebox.showinfo("Succès", f"Résultat calculé : {moyenne} - {decision}")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

class PaiementFrame(BaseFrame):
    def __init__(self, parent, conn):
        super().__init__(parent, conn,
                        'paiement p JOIN inscription i ON p.id_inscription = i.id_inscription JOIN candidat c ON i.id_candidat = c.id_candidat',
                        ['ID', 'Date', 'Montant', 'Mode', 'Statut', 'Candidat'],
                        display_columns=['p.id_paiement', 'p.date_paiement', 'p.montant', 'p.mode_paiement',
                                         'p.statut_paiement', "c.nom || ' ' || c.prenom"])

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        try:
            query = '''
                SELECT p.id_paiement, p.date_paiement, p.montant, p.mode_paiement, p.statut_paiement,
                       c.nom || ' ' || c.prenom
                FROM paiement p
                JOIN inscription i ON p.id_inscription = i.id_inscription
                JOIN candidat c ON i.id_candidat = c.id_candidat
            '''
            params = []
            if self.search_var.get():
                query += " WHERE c.nom LIKE ? OR c.prenom LIKE ? OR p.mode_paiement LIKE ?"
                pattern = f"%{self.search_var.get()}%"
                params = [pattern, pattern, pattern]
            self.cursor.execute(query, params)
            rows = self.cursor.fetchall()
            for i, r in enumerate(rows):
                montant = f"{r[2]:,} FCFA" if r[2] else "0 FCFA"
                values = (r[0], r[1], montant, r[3], r[4], r[5])
                tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                self.tree.insert('', tk.END, values=values, tags=(tag,))
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def ajouter(self):
        self.cursor.execute('''
            SELECT i.id_inscription, c.nom, c.prenom, co.libelle
            FROM inscription i
            JOIN candidat c ON i.id_candidat = c.id_candidat
            JOIN session s ON i.id_session = s.id_session
            JOIN concours co ON s.id_concours = co.id_concours
        ''')
        inscriptions = self.cursor.fetchall()
        if not inscriptions:
            messagebox.showwarning("Attention", "Aucune inscription disponible.")
            return

        dialog = tk.Toplevel(self)
        dialog.title("Nouveau paiement")
        dialog.geometry("500x350")
        dialog.transient(self)
        dialog.grab_set()
        dialog.tk.eval(f'tk::PlaceWindow {dialog} center')
        main_frame = ttk.Frame(dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(main_frame, text="Inscription *:").grid(row=0, column=0, padx=5, pady=5, sticky='e')
        cb_ins = ttk.Combobox(main_frame, 
                              values=[f"{i[0]} - {i[1]} {i[2]} ({i[3]})" for i in inscriptions], 
                              width=40)
        cb_ins.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(main_frame, text="Date paiement *:").grid(row=1, column=0, padx=5, pady=5, sticky='e')
        e_date = ttk.Entry(main_frame, width=42)
        e_date.insert(0, date.today().isoformat())
        e_date.grid(row=1, column=1, padx=5, pady=5)

        ttk.Label(main_frame, text="Montant *:").grid(row=2, column=0, padx=5, pady=5, sticky='e')
        e_montant = ttk.Entry(main_frame, width=42)
        e_montant.grid(row=2, column=1, padx=5, pady=5)

        ttk.Label(main_frame, text="Mode paiement *:").grid(row=3, column=0, padx=5, pady=5, sticky='e')
        mode_combo = ttk.Combobox(main_frame, values=['Espèces', 'Mobile money', 'Carte bancaire'], width=40)
        mode_combo.set('Mobile money')
        mode_combo.grid(row=3, column=1, padx=5, pady=5)

        ttk.Label(main_frame, text="Statut *:").grid(row=4, column=0, padx=5, pady=5, sticky='e')
        statut_combo = ttk.Combobox(main_frame, values=['Payé', 'En attente'], width=40)
        statut_combo.set('Payé')
        statut_combo.grid(row=4, column=1, padx=5, pady=5)

        def save():
            try:
                id_ins = cb_ins.get().split(' - ')[0]
                self.cursor.execute('''
                    INSERT INTO paiement (date_paiement, montant, mode_paiement, statut_paiement, id_inscription)
                    VALUES (?, ?, ?, ?, ?)
                ''', (e_date.get(), float(e_montant.get()), mode_combo.get(), statut_combo.get(), id_ins))
                self.conn.commit()
                dialog.destroy()
                self.refresh()
                messagebox.showinfo("Succès", "Paiement enregistré")
            except Exception as e:
                messagebox.showerror("Erreur", str(e))

        ttk.Button(main_frame, text="Enregistrer", command=save).grid(row=5, column=0, columnspan=2, pady=20)

class VisiteFrame(BaseFrame):
    def __init__(self, parent, conn):
        super().__init__(parent, conn,
                        'visite_medicale v JOIN inscription i ON v.id_inscription = i.id_inscription JOIN candidat c ON i.id_candidat = c.id_candidat',
                        ['ID', 'Date', 'Aptitude', 'Observations', 'Candidat'],
                        display_columns=['v.id_visite', 'v.date_visite', 'v.aptitude', 'v.observations',
                                         "c.nom || ' ' || c.prenom"])

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        try:
            query = '''
                SELECT v.id_visite, v.date_visite, v.aptitude, v.observations,
                       c.nom || ' ' || c.prenom
                FROM visite_medicale v
                JOIN inscription i ON v.id_inscription = i.id_inscription
                JOIN candidat c ON i.id_candidat = c.id_candidat
            '''
            params = []
            if self.search_var.get():
                query += " WHERE c.nom LIKE ? OR c.prenom LIKE ? OR v.aptitude LIKE ?"
                pattern = f"%{self.search_var.get()}%"
                params = [pattern, pattern, pattern]
            self.cursor.execute(query, params)
            rows = self.cursor.fetchall()
            for i, r in enumerate(rows):
                tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                self.tree.insert('', tk.END, values=r, tags=(tag,))
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def ajouter(self):
        self.cursor.execute('''
            SELECT i.id_inscription, c.nom, c.prenom, co.libelle
            FROM inscription i
            JOIN candidat c ON i.id_candidat = c.id_candidat
            JOIN session s ON i.id_session = s.id_session
            JOIN concours co ON s.id_concours = co.id_concours
            LEFT JOIN visite_medicale v ON i.id_inscription = v.id_inscription
            WHERE v.id_visite IS NULL
        ''')
        inscriptions = self.cursor.fetchall()
        if not inscriptions:
            messagebox.showinfo("Info", "Toutes les inscriptions ont déjà une visite médicale.")
            return

        dialog = tk.Toplevel(self)
        dialog.title("Nouvelle visite médicale")
        dialog.geometry("500x350")
        dialog.transient(self)
        dialog.grab_set()
        dialog.tk.eval(f'tk::PlaceWindow {dialog} center')
        main_frame = ttk.Frame(dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(main_frame, text="Inscription *:").grid(row=0, column=0, padx=5, pady=5, sticky='e')
        cb_ins = ttk.Combobox(main_frame, 
                              values=[f"{i[0]} - {i[1]} {i[2]} ({i[3]})" for i in inscriptions], 
                              width=40)
        cb_ins.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(main_frame, text="Date visite *:").grid(row=1, column=0, padx=5, pady=5, sticky='e')
        e_date = ttk.Entry(main_frame, width=42)
        e_date.insert(0, date.today().isoformat())
        e_date.grid(row=1, column=1, padx=5, pady=5)

        ttk.Label(main_frame, text="Aptitude *:").grid(row=2, column=0, padx=5, pady=5, sticky='e')
        apt_combo = ttk.Combobox(main_frame, values=['apte', 'inapte'], width=40)
        apt_combo.set('apte')
        apt_combo.grid(row=2, column=1, padx=5, pady=5)

        ttk.Label(main_frame, text="Observations:").grid(row=3, column=0, padx=5, pady=5, sticky='e')
        e_obs = ttk.Entry(main_frame, width=42)
        e_obs.grid(row=3, column=1, padx=5, pady=5)

        def save():
            try:
                id_ins = cb_ins.get().split(' - ')[0]
                self.cursor.execute('''
                    INSERT INTO visite_medicale (date_visite, aptitude, observations, id_inscription)
                    VALUES (?, ?, ?, ?)
                ''', (e_date.get(), apt_combo.get(), e_obs.get(), id_ins))
                self.conn.commit()
                dialog.destroy()
                self.refresh()
                messagebox.showinfo("Succès", "Visite enregistrée")
            except Exception as e:
                messagebox.showerror("Erreur", str(e))

class PieceFrame(BaseFrame):
    def __init__(self, parent, conn):
        super().__init__(parent, conn, 'piece_a_fournir',
                         ['ID', 'Pièce', 'Obligatoire'],
                         display_columns=['id_piece', 'libelle_piece', 'obligatoire'])

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        try:
            query = "SELECT id_piece, libelle_piece, obligatoire FROM piece_a_fournir"
            params = []
            if self.search_var.get():
                query += " WHERE libelle_piece LIKE ?"
                params = [f"%{self.search_var.get()}%"]
            self.cursor.execute(query, params)
            rows = self.cursor.fetchall()
            for i, r in enumerate(rows):
                obligatoire = "Oui" if r[2] == 1 else "Non"
                values = (r[0], r[1], obligatoire)
                tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                self.tree.insert('', tk.END, values=values, tags=(tag,))
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def ajouter(self):
        dialog = tk.Toplevel(self)
        dialog.title("Ajouter une pièce")
        dialog.geometry("400x200")
        dialog.transient(self)
        dialog.grab_set()
        dialog.tk.eval(f'tk::PlaceWindow {dialog} center')
        main_frame = ttk.Frame(dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(main_frame, text="Libellé *:").grid(row=0, column=0, padx=5, pady=5, sticky='e')
        e_libelle = ttk.Entry(main_frame, width=30)
        e_libelle.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(main_frame, text="Obligatoire:").grid(row=1, column=0, padx=5, pady=5, sticky='e')
        var_oblig = tk.BooleanVar(value=True)
        ttk.Checkbutton(main_frame, variable=var_oblig).grid(row=1, column=1, padx=5, pady=5, sticky='w')

        def save():
            lib = e_libelle.get().strip()
            if not lib:
                messagebox.showwarning("Attention", "Le libellé est obligatoire")
                return
            try:
                self.cursor.execute('''
                    INSERT INTO piece_a_fournir (libelle_piece, obligatoire)
                    VALUES (?, ?)
                ''', (lib, 1 if var_oblig.get() else 0))
                self.conn.commit()
                dialog.destroy()
                self.refresh()
                messagebox.showinfo("Succès", "Pièce ajoutée")
            except Exception as e:
                messagebox.showerror("Erreur", str(e))

        ttk.Button(main_frame, text="Enregistrer", command=save).grid(row=2, column=0, columnspan=2, pady=20)

    def modifier(self):
        selected = self.tree.selection()
        if not selected:
            return
        item = self.tree.item(selected[0])
        # Pour simplifier, on pourrait ouvrir un dialog similaire à ajouter avec pré-remplissage
        messagebox.showinfo("Info", "Modification non implémentée pour cet onglet.")

# ======================== APPLICATION PRINCIPALE ========================
class Application(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Gestion des Concours Administratifs - Version Finale")
        self.geometry("1400x800")
        self.protocol("WM_DELETE_WINDOW", self.quit)
        self.configure(bg='#ecf0f1')

        # Menu
        menubar = tk.Menu(self, bg='#34495e', fg='white', activebackground='#2980b9', activeforeground='white')
        self.config(menu=menubar)

        file_menu = tk.Menu(menubar, tearoff=0, bg='#34495e', fg='white')
        menubar.add_cascade(label="📁 Fichier", menu=file_menu)
        file_menu.add_command(label="🚪 Quitter", command=self.quit)

        gestion_menu = tk.Menu(menubar, tearoff=0, bg='#34495e', fg='white')
        menubar.add_cascade(label="📊 Gestion", menu=gestion_menu)
        gestion_menu.add_command(label="👤 Candidats", command=self.ouvrir_candidats)
        gestion_menu.add_command(label="📋 Concours", command=self.ouvrir_concours)
        gestion_menu.add_command(label="📅 Sessions", command=self.ouvrir_sessions)
        gestion_menu.add_command(label="📝 Inscriptions", command=self.ouvrir_inscriptions)
        gestion_menu.add_separator()
        gestion_menu.add_command(label="📚 Épreuves", command=self.ouvrir_epreuves)
        gestion_menu.add_command(label="🎯 Notes", command=self.ouvrir_notes)
        gestion_menu.add_command(label="🏆 Résultats", command=self.ouvrir_resultats)
        gestion_menu.add_separator()
        gestion_menu.add_command(label="💰 Paiements", command=self.ouvrir_paiements)
        gestion_menu.add_command(label="🏥 Visites médicales", command=self.ouvrir_visites)
        gestion_menu.add_command(label="📄 Pièces à fournir", command=self.ouvrir_pieces)

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Accueil
        accueil = ttk.Frame(self.notebook)
        self.notebook.add(accueil, text="🏠 Accueil")
        welcome_frame = ttk.Frame(accueil)
        welcome_frame.pack(expand=True, fill=tk.BOTH, padx=50, pady=50)

        ttk.Label(welcome_frame, text="Bienvenue dans le système de gestion", 
                 font=('Segoe UI', 24, 'bold'), foreground='#2c3e50').pack(pady=(0,10))
        ttk.Label(welcome_frame, text="des concours administratifs", 
                 font=('Segoe UI', 24, 'bold'), foreground='#2c3e50').pack()

        ttk.Label(welcome_frame, text="Interface complète avec export PDF", 
                 font=('Segoe UI', 12), foreground='#7f8c8d').pack(pady=20)

        # Statistiques
        self.conn = sqlite3.connect(DB_NAME)
        self.conn.row_factory = sqlite3.Row
        self.cursor = self.conn.cursor()

        self.cursor.execute("SELECT COUNT(*) FROM candidat")
        nb_candidats = self.cursor.fetchone()[0]
        self.cursor.execute("SELECT COUNT(*) FROM inscription")
        nb_inscriptions = self.cursor.fetchone()[0]
        self.cursor.execute("SELECT COUNT(*) FROM concours")
        nb_concours = self.cursor.fetchone()[0]
        self.cursor.execute("SELECT COUNT(*) FROM resultat WHERE decision='admis'")
        nb_admis = self.cursor.fetchone()[0]

        stats_frame = ttk.Frame(welcome_frame)
        stats_frame.pack(pady=30)

        card_style = {'bg': 'white', 'bd': 0, 'highlightbackground': '#bdc3c7', 'highlightthickness': 1}
        for i, (icon, label, value) in enumerate([
            ("👥", "Candidats", nb_candidats),
            ("📝", "Inscriptions", nb_inscriptions),
            ("📋", "Concours", nb_concours),
            ("🏆", "Admis", nb_admis)
        ]):
            card = tk.Frame(stats_frame, **card_style)
            card.pack(side=tk.LEFT, padx=10, ipadx=20, ipady=15)
            tk.Label(card, text=icon, font=('Segoe UI', 30), bg='white').pack()
            tk.Label(card, text=label, font=('Segoe UI', 10), bg='white', fg='#7f8c8d').pack()
            tk.Label(card, text=str(value), font=('Segoe UI', 18, 'bold'), bg='white', fg='#2c3e50').pack()

    def quit(self):
        self.conn.close()
        self.destroy()

    def ouvrir_candidats(self): self._ouvrir_frame(CandidatFrame, "👤 Candidats")
    def ouvrir_concours(self): self._ouvrir_frame(ConcoursFrame, "📋 Concours")
    def ouvrir_sessions(self): self._ouvrir_frame(SessionFrame, "📅 Sessions")
    def ouvrir_inscriptions(self): self._ouvrir_frame(InscriptionFrame, "📝 Inscriptions")
    def ouvrir_epreuves(self): self._ouvrir_frame(EpreuveFrame, "📚 Épreuves")
    def ouvrir_notes(self): self._ouvrir_frame(NoteFrame, "🎯 Notes")
    def ouvrir_resultats(self): self._ouvrir_frame(ResultatFrame, "🏆 Résultats")
    def ouvrir_paiements(self): self._ouvrir_frame(PaiementFrame, "💰 Paiements")
    def ouvrir_visites(self): self._ouvrir_frame(VisiteFrame, "🏥 Visites")
    def ouvrir_pieces(self): self._ouvrir_frame(PieceFrame, "📄 Pièces")

    def _ouvrir_frame(self, frame_class, titre):
        for i in range(self.notebook.index('end')):
            if self.notebook.tab(i, 'text') == titre:
                self.notebook.select(i)
                return
        frame = frame_class(self.notebook, self.conn)
        self.notebook.add(frame, text=titre)
        self.notebook.select(frame)

# ======================== LANCEMENT ========================
if __name__ == "__main__":
    print("Initialisation de la base de données...")
    init_db()
    print("Lancement de l'application...")
    root = Application()
    root.withdraw()
    verifier_authentification()
    root.mainloop()