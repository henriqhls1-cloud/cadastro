import tkinter as tk
from tkinter import messagebox

class Cliente:
    def __init__(self, nome, email, telefone):
        self.nome = nome
        self.email = email
        self.telefone = telefone

class Cadastro:
    def __init__(self, root):
        self.root = root
        self.root.title("Cadastro de Clientes")

        self.clientes = []

        self.label_nome = tk.Label(root, text="Nome:")
        self.label_nome.pack()

        self.entry_nome = tk.Entry(root)
        self.entry_nome.pack()

        self.label_email = tk.Label(root, text="Email:")
        self.label_email.pack()

        self.entry_email = tk.Entry(root)
        self.entry_email.pack()

        self.label_telefone = tk.Label(root, text="Telefone:")
        self.label_telefone.pack()

        self.entry_telefone = tk.Entry(root)
        self.entry_telefone.pack()

        self.button_adicionar = tk.Button(root, text="Adicionar Cliente", command=self.adicionar_cliente)
        self.button_adicionar.pack()

        self.button_listar = tk.Button(root, text="Listar Clientes", command=self.listar_clientes)
        self.button_listar.pack()

    def adicionar_cliente(self):
        nome = self.entry_nome.get()
        email = self.entry_email.get()
        telefone = self.entry_telefone.get()

        if nome and email and telefone:
            cliente = Cliente(nome, email, telefone)
            self.clientes.append(cliente)
            messagebox.showinfo("Sucesso", "Cliente adicionado com sucesso!")
            self.limpar_campos()
        else:
            messagebox.showwarning("Atenção", "Por favor, preencha todos os campos.")

    def listar_clientes(self):
        if not self.clientes:
            messagebox.showinfo("Lista de Clientes", "Nenhum cliente cadastrado.")
            return
        lista = "Clientes Cadastrados:\n"
        for cliente in self.clientes:
            lista += f"Nome: {cliente.nome}, Email: {cliente.email}, Telefone: {cliente.telefone}\n"
        messagebox.showinfo("Lista de Clientes", lista)

    def limpar_campos(self):
        self.entry_nome.delete(0, tk.END)
        self.entry_email.delete(0, tk.END)
        self.entry_telefone.delete(0, tk.END)

if __name__ == '__main__':
    root = tk.Tk()
    app = Cadastro(root)
    root.mainloop()