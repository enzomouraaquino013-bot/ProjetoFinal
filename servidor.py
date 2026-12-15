import socket
import threading
import re

# Lista onde ficam guardados os clientes ligados ao servidor.
# (Cada cliente e guardado num dicionario com o nome e a ligacao).
clientes = []

# O Lock ajuda a evitar que duas threads alterem a lista
# de clientes exatamente ao mesmo tempo.
bloqueio_lista = threading.Lock()


# Função: detetar_dados
# Verifica se uma mensagem contem dados pessoais.

def detetar_dados(mensagem):

    # Deteção de email
    padrao_email = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"

    # Deteção de numero de telefone portugues
    padrao_telefone = r"\b(?:\+351\s?)?(?:2\d{2}|9\d{2})[\s.-]?\d{3}[\s.-]?\d{3}\b"

    # Deteção simples de endereco IPv4
    padrao_ip = r"\b(?:\d{1,3}\.){3}\d{1,3}\b"

    # Deteção de data no formato DD/MM/AAAA, DD-MM-AAAA ou DD.MM.AAAA
    padrao_data = r"\b(?:0?[1-9]|[12]\d|3[01])[/.-](?:0?[1-9]|1[0-2])[/.-](?:19|20)\d{2}\b"

    # Deteção aproximada de nomes completos.
    # Pode identificar algumas frases como se fossem nomes.
    padrao_nome = r"\b[A-ZÁÀÂÃÉÊÍÓÔÕÚÇ][a-záàâãéêíóôõúç]+\s+[A-ZÁÀÂÃÉÊÍÓÔÕÚÇ][a-záàâãéêíóôõúç]+\b"

    if re.search(padrao_email, mensagem):
        return "email"

    elif re.search(padrao_telefone, mensagem):
        return "numero de telefone"

    elif re.search(padrao_ip, mensagem):
        return "endereco IP"

    elif re.search(padrao_data, mensagem):
        return "data"

    elif re.search(padrao_nome, mensagem):
        return "possivel nome completo"

    else:
        return ""

# A função mostrar_clientes mostra os nomes dos clientes por ordem alfabetica.

def mostrar_clientes():

    nomes = []

    bloqueio_lista.acquire()

    for cliente in clientes:
        nomes.append(cliente["nome"])

    bloqueio_lista.release()

    # Ordenacao manual
    for i in range(len(nomes)):
        for j in range(i + 1, len(nomes)):
            if nomes[i].lower() > nomes[j].lower():
                nomes[i], nomes[j] = nomes[j], nomes[i]

    print("\n--- UTILIZADORES LIGADOS ---")

    if len(nomes) == 0:
        print("Nao existem utilizadores ligados.")
    else:
        for nome in nomes:
            print(nome)

    print("---------------------------\n")

# A função de enviar_para_todos envia uma mensagem para todos os clientes, exceto o remetente (aquele que envia).

def enviar_para_todos(mensagem, remetente):

    clientes_copia = []

    bloqueio_lista.acquire()

    for cliente in clientes:
        clientes_copia.append(cliente)

    bloqueio_lista.release()

    for cliente in clientes_copia:

        if cliente["ligacao"] != remetente:

            try:
                cliente["ligacao"].sendall((mensagem + "\n").encode("utf-8"))
            except:
                print("Nao foi possivel enviar uma mensagem a um cliente.")

# A função tratar_cliente faz com que cada cliente tem uma thread propria.

def tratar_cliente(ligacao, endereco):

    nome = "Utilizador desconhecido"
    ficheiro = ligacao.makefile("r", encoding="utf-8")

    try:
        # A primeira linha enviada pelo cliente e o seu nome.
        nome = ficheiro.readline().strip()

        if nome == "":
            ligacao.close()
            return

        cliente = {"nome": nome, "ligacao": ligacao}

        bloqueio_lista.acquire()
        clientes.append(cliente)
        bloqueio_lista.release()

        print(nome, "ligou-se ao servidor.")
        mostrar_clientes()

        ligacao.sendall("Ligacao efetuada com sucesso!\n".encode("utf-8"))
        enviar_para_todos("*** " + nome + " entrou no chat ***", ligacao)

        # Recebe mensagens enquanto o cliente estiver ligado.
        while True:

            mensagem = ficheiro.readline()

            if mensagem == "":
                break

            mensagem = mensagem.strip()

            if mensagem != "":

                # Verificar se a mensagem contem dados pessoais.
                tipo_dado = detetar_dados(mensagem)

                if tipo_dado != "":
                    aviso = "ALERTA: mensagem bloqueada. Foi detetado: " + tipo_dado
                    ligacao.sendall((aviso + "\n").encode("utf-8"))

                    print("Mensagem de", nome, "bloqueada. Motivo:", tipo_dado)

                else:

                    # Se a mensagem comecar por @, e uma mensagem privada.
                    # Exemplo: @Ana Ola, como estas?
                    if mensagem[0] == "@":

                        partes = mensagem.split(" ", 1)

                        if len(partes) == 2:

                            destinatario = partes[0][1:]
                            texto = "[PRIVADO] " + nome + ": " + partes[1]
                            encontrado = False

                            clientes_copia = []

                            bloqueio_lista.acquire()
                            for cliente in clientes:
                                clientes_copia.append(cliente)
                            bloqueio_lista.release()

                            for cliente in clientes_copia:
                                if cliente["nome"].lower() == destinatario.lower():
                                    cliente["ligacao"].sendall((texto + "\n").encode("utf-8"))
                                    encontrado = True
                                    break

                            if encontrado:
                                ligacao.sendall(("Mensagem privada enviada para " + destinatario + "\n").encode("utf-8"))
                            else:
                                ligacao.sendall(("Utilizador " + destinatario + " nao encontrado.\n").encode("utf-8"))

                        else:
                            ligacao.sendall("Formato privado: @nome mensagem\n".encode("utf-8"))

                    else:
                        texto = nome + ": " + mensagem
                        print(texto)
                        enviar_para_todos(texto, ligacao)

    except:
        print("Ocorreu um erro na ligacao de", endereco)

    finally:
        # Remover o cliente da lista quando sair.
        bloqueio_lista.acquire()

        for i in range(len(clientes)):
            if clientes[i]["ligacao"] == ligacao:
                del clientes[i]
                break

        bloqueio_lista.release()

        print(nome, "desligou-se do servidor.")
        mostrar_clientes()
        enviar_para_todos("*** " + nome + " saiu do chat ***", ligacao)

        ficheiro.close()
        ligacao.close()

# PROGRAMA PRINCIPAL DO SERVIDOR
servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

# O servidor fica a aguardar ligacoes na porta 5000.
servidor.bind(("0.0.0.0", 5000))
servidor.listen()

print("====================================")
print("       SERVIDOR DE CHAT GDPR")
print("====================================")
print("Servidor iniciado.")
print("A aguardar utilizadores...\n")

while True:

    ligacao, endereco = servidor.accept()

    # Criar uma thread para tratar este cliente sem bloquear os outros.
    thread_cliente = threading.Thread(
        target=tratar_cliente,
        args=(ligacao, endereco)
    )

    thread_cliente.start()
