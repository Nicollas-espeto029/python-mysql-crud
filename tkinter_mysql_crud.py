import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
from mysql.connector import errorcode

# ======== CONFIGURAÇÃO DO BANCO ========
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "123_456",  # <-- altere aqui
    "database": "loja"
}

# SQL para criar banco/tabela se não existirem
CREATE_DB_SQL = "CREATE DATABASE IF NOT EXISTS loja"
USE_DB_SQL = "USE loja"
CREATE_TABLE_SQL = (
    "CREATE TABLE IF NOT EXISTS produtos ("
    "  id INT AUTO_INCREMENT PRIMARY KEY,"
    "  nome VARCHAR(100) NOT NULL,"
    "  preco DECIMAL(10,2) NOT NULL,"
    "  estoque INT NOT NULL"
    ") ENGINE=InnoDB"
)

# ======== FUNÇÕES DE BANCO ========

def get_connection(with_db=True):
    cfg = DB_CONFIG.copy()
    if not with_db:
        cfg.pop("database", None)
    return mysql.connector.connect(**cfg)


def ensure_database_and_table():
    """Cria o banco e a tabela caso não existam."""
    try:
        conn = get_connection(with_db=False)
        cursor = conn.cursor()
        cursor.execute(CREATE_DB_SQL)
        cursor.execute(USE_DB_SQL)
        cursor.execute(CREATE_TABLE_SQL)
        conn.commit()
    except mysql.connector.Error as err:
        messagebox.showerror("Erro BD", f"Erro ao garantir banco/tabela: {err}")
        raise
    finally:
        try:
            cursor.close()
            conn.close()
        except Exception:
            pass


# ======== APLICATIVO TKINTER ========
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CRUD Produtos - Tkinter + MySQL")
        self.geometry("700x450")
        self.resizable(False, False)

        # Frame de formulário
        form_frame = tk.Frame(self, padx=10, pady=10)
        form_frame.pack(fill=tk.X)

        tk.Label(form_frame, text="Nome:").grid(row=0, column=0, sticky=tk.W)
        self.nome_var = tk.StringVar()
        tk.Entry(form_frame, textvariable=self.nome_var, width=30).grid(row=0, column=1, sticky=tk.W)

        tk.Label(form_frame, text="Preço:").grid(row=0, column=2, sticky=tk.W, padx=(10,0))
        self.preco_var = tk.StringVar()
        tk.Entry(form_frame, textvariable=self.preco_var, width=12).grid(row=0, column=3, sticky=tk.W)

        tk.Label(form_frame, text="Estoque:").grid(row=0, column=4, sticky=tk.W, padx=(10,0))
        self.estoque_var = tk.StringVar()
        tk.Entry(form_frame, textvariable=self.estoque_var, width=8).grid(row=0, column=5, sticky=tk.W)

        # Frame de botões
        btn_frame = tk.Frame(self, pady=5)
        btn_frame.pack(fill=tk.X)

        tk.Button(btn_frame, text="Adicionar", command=self.add_product, width=12).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Atualizar", command=self.update_product, width=12).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Deletar", command=self.delete_product, width=12).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Limpar", command=self.clear_form, width=12).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Atualizar lista", command=self.refresh_tree, width=12).pack(side=tk.RIGHT, padx=5)

        # Frame da tabela
        tree_frame = tk.Frame(self, padx=10, pady=10)
        tree_frame.pack(fill=tk.BOTH, expand=True)

        columns = ("id", "nome", "preco", "estoque")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", selectmode="browse")
        self.tree.heading("id", text="ID")
        self.tree.heading("nome", text="Nome")
        self.tree.heading("preco", text="Preço")
        self.tree.heading("estoque", text="Estoque")
        self.tree.column("id", width=50, anchor=tk.CENTER)
        self.tree.column("nome", width=320)
        self.tree.column("preco", width=100, anchor=tk.CENTER)
        self.tree.column("estoque", width=80, anchor=tk.CENTER)

        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=vsb.set)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.pack(fill=tk.BOTH, expand=True)

        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)

        # inicializa DB e carrega dados
        try:
            ensure_database_and_table()
        except Exception:
            # já mostrou mensagem; sai da aplicação
            self.destroy()
            return

        self.refresh_tree()

    # ---------- CRUD operations ----------
    def run_query(self, query, params=None, fetch=False):
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(query, params or ())
            if fetch:
                result = cursor.fetchall()
            else:
                result = None
            conn.commit()
            cursor.close()
            conn.close()
            return result
        except mysql.connector.Error as err:
            messagebox.showerror("Erro BD", f"Erro ao executar consulta: {err}")
            return None

    def refresh_tree(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        rows = self.run_query("SELECT id, nome, preco, estoque FROM produtos ORDER BY id", fetch=True)
        if rows:
            for r in rows:
                self.tree.insert("", tk.END, values=(r[0], r[1], float(r[2]), r[3]))

    def add_product(self):
        nome = self.nome_var.get().strip()
        try:
            preco = float(self.preco_var.get())
            estoque = int(self.estoque_var.get())
        except ValueError:
            messagebox.showwarning("Valor inválido", "Preço ou estoque têm formato inválido.")
            return
        if not nome:
            messagebox.showwarning("Campo vazio", "Informe o nome do produto.")
            return
        self.run_query("INSERT INTO produtos (nome, preco, estoque) VALUES (%s, %s, %s)", (nome, preco, estoque))
        messagebox.showinfo("Sucesso", "Produto adicionado.")
        self.clear_form()
        self.refresh_tree()

    def update_product(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Seleção", "Selecione um produto para atualizar.")
            return
        item = self.tree.item(selected)
        prod_id = item['values'][0]
        nome = self.nome_var.get().strip()
        try:
            preco = float(self.preco_var.get())
            estoque = int(self.estoque_var.get())
        except ValueError:
            messagebox.showwarning("Valor inválido", "Preço ou estoque têm formato inválido.")
            return
        if not nome:
            messagebox.showwarning("Campo vazio", "Informe o nome do produto.")
            return
        self.run_query("UPDATE produtos SET nome=%s, preco=%s, estoque=%s WHERE id=%s", (nome, preco, estoque, prod_id))
        messagebox.showinfo("Sucesso", "Produto atualizado.")
        self.clear_form()
        self.refresh_tree()

    def delete_product(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Seleção", "Selecione um produto para deletar.")
            return
        item = self.tree.item(selected)
        prod_id = item['values'][0]
        confirm = messagebox.askyesno("Confirmar", f"Deseja deletar o produto ID {prod_id} ?")
        if not confirm:
            return
        self.run_query("DELETE FROM produtos WHERE id=%s", (prod_id,))
        messagebox.showinfo("Sucesso", "Produto deletado.")
        self.clear_form()
        self.refresh_tree()

    def on_tree_select(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        item = self.tree.item(sel)
        _id, nome, preco, estoque = item['values']
        self.nome_var.set(nome)
        self.preco_var.set(str(preco))
        self.estoque_var.set(str(estoque))

    def clear_form(self):
        self.nome_var.set("")
        self.preco_var.set("")
        self.estoque_var.set("")
        self.tree.selection_remove(self.tree.selection())


if __name__ == "__main__":
    app = App()
    app.mainloop()
