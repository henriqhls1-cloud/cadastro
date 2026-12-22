import tkinter as tk
from tkinter import messagebox

# Função para cadastrar cliente

def cadastrar_cliente():
    nome = entry_nome.get()
    email = entry_email.get()
    if nome and email:
        messagebox.showinfo('Sucesso', f'Cliente {nome} cadastrado com sucesso!')
    else:
        messagebox.showwarning('Atenção', 'Por favor, preencha todos os campos.')

# Configuração da janela principal
root = tk.Tk()
root.title('Cadastro Fácil')
root.geometry('300x200')

# Ícone da janela
root.iconbitmap('logo.ico')

# Labels e Entrys
label_nome = tk.Label(root, text='Nome:')
label_nome.pack()
entry_nome = tk.Entry(root)
entry_nome.pack()

label_email = tk.Label(root, text='Email:')
label_email.pack()
entry_email = tk.Entry(root)
entry_email.pack()

# Botão de cadastro
botao_cadastrar = tk.Button(root, text='Cadastrar', command=cadastrar_cliente)
botao_cadastrar.pack()

# Iniciar a interface
root.mainloop()