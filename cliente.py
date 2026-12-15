import socket
import threading


# A função de receber_mensagens recebe e mostra as mensagens enviadas pelo servidor.

def receber_mensagens(ligacao):

    ficheiro = ligacao.makefile("r", encoding="utf-8")

    while True:

        mensagem = ficheiro.readline()

        if mensagem == "":
            print("\nA ligacao ao servidor foi terminada.")
            break

        print("\n" + mensagem.strip())

    ficheiro.close()

# PROGRAMA PRINCIPAL DO CLIENTE

print("====================================")
print("          CHAT GDPR")
print("====================================")

nome = input("Introduza o seu nome: ")

while nome == "":
    print("O nome nao pode estar vazio.")
    nome = input("Introduza o seu nome: ")

# Criar a ligacao ao servidor.
cliente = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

# Para executar no mesmo computador, utilizar 127.0.0.1 (se for em outro computador substituir pelo ip deste ccomputador).
ip_servidor = input("IP do servidor (127.0.0.1 para este computador): ")

if ip_servidor == "":
    ip_servidor = "127.0.0.1"

try:

    cliente.connect((ip_servidor, 5000))

    # Enviar o nome ao servidor.
    cliente.sendall((nome + "\n").encode("utf-8"))

    print("\nLigado ao servidor!")
    print("Escreva as suas mensagens.")
    print("Escreva 'exit' para sair do chat.\n")

    # Criar uma thread para receber mensagens enquanto escrevemos.
    thread_receber = threading.Thread(
        target=receber_mensagens,
        args=(cliente,)
    )

    thread_receber.start()

    # Ciclo que permite enviar varias mensagens.
    while True:

        mensagem = input()

        if mensagem.lower() == "exit":
            break

        cliente.sendall((mensagem + "\n").encode("utf-8"))

    cliente.close()
    print("Desligado do chat.")

except:
    print("Nao foi possivel ligar ao servidor.")
    print("Verifique o IP e confirme se o servidor esta iniciado.")
