import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime, timedelta

# CONFIG
DB_FILE = "Library_Record_System.db"

COLORS = {
    "header": "#898AC4",
    "bg": "#E3E6F0",
    "label": "#C0C9EE",     
    "add": "#213448",
    "update": "#91C4C3",
    "delete": "#94B4C1",
    "clear": "#87BAC3",
    "status": "#000000",
    "returned": "#5DADE2",
    "recover": "#87BAC3"
}


FONT_TITLE = ("Playfair Display", 26, "bold")
FONT_LABEL = ("Playfair Display", 12)
FONT_BUTTON = ("Playfair Display", 11, "bold")
FONT_STATUS = ("Playfair Display", 10)


class LibrarySystem:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Library Record System")
        self.root.geometry("1200x750")
        self.root.configure(bg=COLORS["bg"])

        # Database
        self.conn = sqlite3.connect(DB_FILE)
        self.cursor = self.conn.cursor()
        self.selected_id = None
        self.deleted_stack = []  # store last 5 deleted IDs
        self.setup_database()

        # UI
        self.create_header()
        self.create_form()
        self.create_buttons()
        self.create_search_bar()
        self.create_treeview()
        self.create_status_bar()

        self.load_records()

    # DATABASE
    def setup_database(self):
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_name TEXT,
                last_name TEXT,
                time_in TEXT,
                time_out TEXT,
                book_title TEXT,
                borrow_date TEXT,
                expected_return_date TEXT,
                is_deleted INTEGER DEFAULT 0,
                deleted_at TEXT
            )
        """)
        self.conn.commit()

    # UI
    def create_header(self):
        tk.Label(
            self.root,
            text="Library Record System",
            font=FONT_TITLE,
            bg=COLORS["header"],
            fg="white",
            pady=15
        ).pack(fill="x", padx=10, pady=10)

    def create_form(self):
        frame = tk.Frame(self.root, bg=COLORS["bg"])
        frame.pack(fill="x", padx=20)

        self.first_name = self.create_entry(frame, "First Name:", 0)
        self.last_name = self.create_entry(frame, "Last Name:", 1)
        self.time_in = self.create_entry(frame, "Time In:", 2)
        self.time_out = self.create_entry(frame, "Time Out:", 3)
        self.book_title = self.create_entry(frame, "Book Title:", 4)
        self.borrow_date = self.create_entry(frame, "Borrow Date (YYYY-MM-DD):", 5)
        self.expected_return = self.create_entry(frame, "Expected Return:", 6)

    def create_entry(self, parent, text, row):
        tk.Label(parent, text=text, bg=COLORS["label"],
                 width=22, anchor="w", font=FONT_LABEL).grid(row=row, column=0, padx=5, pady=5)
        entry = tk.Entry(parent, width=30, font=FONT_LABEL)
        entry.grid(row=row, column=1, padx=5, pady=5)
        return entry

    def create_buttons(self):
        frame = tk.Frame(self.root, bg=COLORS["bg"])
        frame.pack(pady=10)

        self.create_button(frame, "Add", COLORS["add"], self.add_record)
        self.create_button(frame, "Update", COLORS["update"], self.update_record)
        self.create_button(frame, "Delete", COLORS["delete"], self.delete_record)
        self.create_button(frame, "Clear", COLORS["clear"], self.clear_fields)
        self.create_button(frame, "Returned", COLORS["returned"], self.mark_returned)
        self.create_button(frame, "Recover", COLORS["recover"], self.recover_record)

    def create_button(self, parent, text, color, cmd):
        tk.Button(parent, text=text, width=14, bg=color,
                  fg="white", font=FONT_BUTTON, command=cmd).pack(side="left", padx=5)

    # SEARCH BAR
    def create_search_bar(self):
        frame = tk.Frame(self.root, bg=COLORS["bg"])
        frame.pack(fill="x", padx=20, pady=5)

        tk.Label(frame, text="Search:", bg=COLORS["label"],
                 width=10, anchor="w", font=FONT_LABEL).pack(side="left")

        self.search_entry = tk.Entry(frame, width=30, font=FONT_LABEL)
        self.search_entry.pack(side="left", padx=5)
        self.search_entry.bind("<KeyRelease>", self.live_search)

        tk.Button(frame, text="Reset", bg=COLORS["clear"],
                  fg="white", font=FONT_BUTTON, command=self.load_records).pack(side="left", padx=5)

    def create_treeview(self):
        frame = tk.Frame(self.root, bg=COLORS["bg"])
        frame.pack(fill="both", expand=True, padx=20, pady=10)

        columns = ("ID", "First", "Last", "In", "Out", "Book Title", "Borrowed", "Expected Return")
        self.tree = ttk.Treeview(frame, columns=columns, show="headings", selectmode="browse")

        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=140)

        self.tree.column("ID", width=50)
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

    def create_status_bar(self):
        self.status = tk.Label(self.root, text="Ready", anchor="w",
                               bg=COLORS["status"], fg="white", font=FONT_STATUS)
        self.status.pack(fill="x", padx=10, pady=5)

    # LOGIC
    def calculate_expected_return(self):
        try:
            date = datetime.strptime(self.borrow_date.get(), "%Y-%m-%d")
            return (date + timedelta(days=7)).strftime("%Y-%m-%d")
        except:
            return ""

    def clear_fields(self):
        for e in [self.first_name, self.last_name, self.time_in,
                  self.time_out, self.book_title, self.borrow_date, self.expected_return]:
            e.delete(0, tk.END)
        self.selected_id = None
        self.tree.selection_remove(self.tree.selection())

    def on_select(self, _=None):
        item = self.tree.selection()
        if not item:
            return

        values = self.tree.item(item[0], "values")
        self.selected_id = values[0]

        entries = [self.first_name, self.last_name, self.time_in,
                   self.time_out, self.book_title, self.borrow_date, self.expected_return]
        for e, v in zip(entries, values[1:]):
            e.delete(0, tk.END)
            e.insert(0, v)

    # CRUD
    def add_record(self):
        expected = self.calculate_expected_return()
        self.cursor.execute("""
            INSERT INTO records
            (first_name, last_name, time_in, time_out, book_title, borrow_date, expected_return_date)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            self.first_name.get(), self.last_name.get(),
            self.time_in.get(), self.time_out.get(),
            self.book_title.get(), self.borrow_date.get(), expected
        ))
        self.conn.commit()
        self.load_records()
        self.clear_fields()
        self.status.config(text="Record added")

    def update_record(self):
        if not self.selected_id:
            messagebox.showwarning("Selection Error", "Select a record to update")
            return

        expected = self.calculate_expected_return()
        self.cursor.execute("""
            UPDATE records SET
            first_name=?, last_name=?, time_in=?, time_out=?,
            book_title=?, borrow_date=?, expected_return_date=?
            WHERE id=?
        """, (
            self.first_name.get(), self.last_name.get(),
            self.time_in.get(), self.time_out.get(),
            self.book_title.get(), self.borrow_date.get(),
            expected, self.selected_id
        ))
        self.conn.commit()
        self.load_records()
        self.status.config(text="Record updated")

    def delete_record(self):
        if not self.selected_id:
            messagebox.showwarning("Delete Error", "Select a record to delete")
            return

        # Soft delete
        self.cursor.execute("""
            UPDATE records
            SET is_deleted = 1,
                deleted_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (self.selected_id,))

        # Add to stack (keep max 5)
        self.deleted_stack.append(self.selected_id)
        if len(self.deleted_stack) > 5:
            self.deleted_stack.pop(0)

        self.conn.commit()
        self.load_records()
        self.clear_fields()
        self.status.config(text="Record deleted (recoverable)")

    def mark_returned(self):
        if not self.selected_id:
            messagebox.showwarning("Returned Error", "Select a record to mark as returned")
            return

        # Soft delete
        self.cursor.execute("""
            UPDATE records
            SET is_deleted = 1,
                deleted_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (self.selected_id,))

        # Add to stack (keep max 5)
        self.deleted_stack.append(self.selected_id)
        if len(self.deleted_stack) > 5:
            self.deleted_stack.pop(0)

        self.conn.commit()
        self.clear_fields()
        self.load_records()
        self.status.config(text="Book marked as returned (archived)")

    # RECOVER: one at a time, last deleted first
    def recover_record(self):
        if not self.deleted_stack:
            messagebox.showwarning("Recover Error", "No recently deleted record to recover")
            return

        last_id = self.deleted_stack.pop()  # last deleted record
        self.cursor.execute("""
            UPDATE records
            SET is_deleted = 0,
                deleted_at = NULL
            WHERE id = ?
        """, (last_id,))

        self.conn.commit()
        self.load_records()
        self.status.config(text=f"Record ID {last_id} recovered")

    # SEARCH
    def live_search(self, _=None):
        keyword = self.search_entry.get().strip()
        self.tree.delete(*self.tree.get_children())
        self.selected_id = None

        if keyword == "":
            return self.load_records()

        query = """
            SELECT * FROM records
            WHERE is_deleted = 0
              AND (first_name LIKE ?
               OR last_name LIKE ?
               OR book_title LIKE ?)
        """
        like = f"%{keyword}%"
        for row in self.cursor.execute(query, (like, like, like)):
            self.tree.insert("", "end", values=row)

        self.status.config(text=f"Search results for '{keyword}'")

    def load_records(self):
        self.tree.delete(*self.tree.get_children())
        self.selected_id = None
        for row in self.cursor.execute("SELECT * FROM records WHERE is_deleted = 0"):
            self.tree.insert("", "end", values=row)
        self.search_entry.delete(0, tk.END)
        self.status.config(text="Records loaded")


# RUN
if __name__ == "__main__":
    root = tk.Tk()
    app = LibrarySystem(root)
    root.mainloop()