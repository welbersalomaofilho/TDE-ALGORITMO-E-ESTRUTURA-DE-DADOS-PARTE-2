
# ERP do restaurante - TDE de Algoritmos e Estruturas de Dados

lista_insumos = []
lista_fornecedores = []
pilha = []   # só uso append e pop, então o último a entrar é o primeiro a sair
fila = []    # na hora de tirar eu procuro o que tem maior prioridade


# funções que usei em várias partes

def pedir_texto(msg):
    # fica pedindo até o usuário digitar alguma coisa
    while True:
        texto = input(msg).strip()
        if texto != "":
            return texto
        print("Esse campo é obrigatório!")


def pedir_numero(msg):
    # só aceita número e não deixa negativo
    while True:
        try:
            n = float(input(msg))
            if n >= 0:
                return n
        except ValueError:
            pass
        print("Digite um número válido (0 ou mais).")


def buscar(lista, campo, valor):
    # busca linear: olha um por um até achar. Devolve a posição ou -1 se não achar
    # melhor caso O(1), pior caso O(n)
    for i in range(len(lista)):
        if lista[i][campo] == valor:
            return i
    return -1


def ordenar(lista, campo):
    # insertion sort, do maior pro menor
    # pega cada item e vai empurrando os menores pra direita até achar o lugar dele
    # melhor caso O(n) (já ordenada), pior caso O(n²)
    nova = lista[:]   # copia pra não bagunçar a lista original
    for i in range(1, len(nova)):
        atual = nova[i]
        j = i - 1
        while j >= 0 and nova[j][campo] < atual[campo]:
            nova[j + 1] = nova[j]
            j = j - 1
        nova[j + 1] = atual
    return nova


# insumos 

def mostrar_insumo(x):
    print(x["codigo"], "-", x["nome"], "| estoque:", x["quantidade"], "| mínimo:", x["minimo"],
          "| validade (dias):", x["validade"], "| consumo:", x["consumo"])


def cadastrar_insumo():
    codigo = pedir_texto("Código: ")
    if buscar(lista_insumos, "codigo", codigo) != -1:
        print("Já tem um insumo com esse código.")
        return
    novo = {
        "codigo": codigo,
        "nome": pedir_texto("Nome: "),
        "quantidade": pedir_numero("Quantidade em estoque: "),
        "minimo": pedir_numero("Estoque mínimo: "),
        "validade": int(pedir_numero("Dias pra vencer: ")),
        "consumo": 0
    }
    lista_insumos.append(novo)
    print("Insumo cadastrado!")


def consultar_insumo():
    pos = buscar(lista_insumos, "nome", pedir_texto("Nome do insumo: "))
    if pos == -1:
        print("Não encontrei esse insumo.")
    else:
        mostrar_insumo(lista_insumos[pos])


def alterar_insumo():
    pos = buscar(lista_insumos, "codigo", pedir_texto("Código do insumo: "))
    if pos == -1:
        print("Não encontrei esse insumo.")
        return
    lista_insumos[pos]["nome"] = pedir_texto("Novo nome: ")
    lista_insumos[pos]["quantidade"] = pedir_numero("Nova quantidade: ")
    lista_insumos[pos]["minimo"] = pedir_numero("Novo estoque mínimo: ")
    lista_insumos[pos]["validade"] = int(pedir_numero("Novos dias pra vencer: "))
    print("Insumo alterado!")


def remover_insumo():
    pos = buscar(lista_insumos, "codigo", pedir_texto("Código do insumo: "))
    if pos == -1:
        print("Não encontrei esse insumo.")
    else:
        lista_insumos.pop(pos)
        print("Insumo removido!")


# fornecedores

def mostrar_fornecedor(f):
    print(f["codigo"], "-", f["nome"], "| total comprado: R$", f["valor"])


def cadastrar_fornecedor():
    codigo = pedir_texto("Código: ")
    if buscar(lista_fornecedores, "codigo", codigo) != -1:
        print("Já tem um fornecedor com esse código.")
        return
    novo = {
        "codigo": codigo,
        "nome": pedir_texto("Nome: "),
        "valor": pedir_numero("Valor total comprado (R$): ")
    }
    lista_fornecedores.append(novo)
    print("Fornecedor cadastrado!")


def consultar_fornecedor():
    pos = buscar(lista_fornecedores, "codigo", pedir_texto("Código do fornecedor: "))
    if pos == -1:
        print("Não encontrei esse fornecedor.")
    else:
        mostrar_fornecedor(lista_fornecedores[pos])


def alterar_fornecedor():
    pos = buscar(lista_fornecedores, "codigo", pedir_texto("Código do fornecedor: "))
    if pos == -1:
        print("Não encontrei esse fornecedor.")
        return
    lista_fornecedores[pos]["nome"] = pedir_texto("Novo nome: ")
    lista_fornecedores[pos]["valor"] = pedir_numero("Novo valor comprado: ")
    print("Fornecedor alterado!")


def remover_fornecedor():
    pos = buscar(lista_fornecedores, "codigo", pedir_texto("Código do fornecedor: "))
    if pos == -1:
        print("Não encontrei esse fornecedor.")
    else:
        lista_fornecedores.pop(pos)
        print("Fornecedor removido!")


# pilha (baixas no estoque)

def dar_baixa():
    pos = buscar(lista_insumos, "codigo", pedir_texto("Código do insumo: "))
    if pos == -1:
        print("Não encontrei esse insumo.")
        return
    qtd = pedir_numero("Quantidade que saiu: ")
    if qtd <= 0 or qtd > lista_insumos[pos]["quantidade"]:
        print("Quantidade inválida (zero ou maior que o estoque).")
        return
    lista_insumos[pos]["quantidade"] = lista_insumos[pos]["quantidade"] - qtd
    lista_insumos[pos]["consumo"] = lista_insumos[pos]["consumo"] + qtd
    pilha.append({"codigo": lista_insumos[pos]["codigo"], "quantidade": qtd})   # empilha
    print("Baixa registrada!")


def desfazer_baixa():
    if len(pilha) == 0:
        print("Não tem nenhuma baixa pra desfazer.")
        return
    baixa = pilha.pop()   # tira só a última (topo da pilha)
    pos = buscar(lista_insumos, "codigo", baixa["codigo"])
    if pos != -1:   # se o insumo foi removido depois, não tem o que devolver
        lista_insumos[pos]["quantidade"] = lista_insumos[pos]["quantidade"] + baixa["quantidade"]
        lista_insumos[pos]["consumo"] = lista_insumos[pos]["consumo"] - baixa["quantidade"]
    print("Baixa desfeita:", baixa["codigo"], "-", baixa["quantidade"])


def ver_historico():
    # mostra do topo pra base, ou seja, da baixa mais recente pra mais antiga
    if len(pilha) == 0:
        print("Histórico vazio.")
    for i in range(len(pilha) - 1, -1, -1):
        print(pilha[i]["codigo"], "-", pilha[i]["quantidade"])


# fila de prioridade (pedidos de compra)

def gerar_pedidos():
    # entra na fila o insumo que está abaixo do mínimo ou vence em até 7 dias
    # prioridade = o quanto falta de estoque + o quão perto está de vencer
    # (quanto maior o número, mais urgente)
    for insumo in lista_insumos:
        precisa = insumo["quantidade"] < insumo["minimo"] or insumo["validade"] <= 7
        if precisa and buscar(fila, "codigo", insumo["codigo"]) == -1:
            prioridade = (insumo["minimo"] - insumo["quantidade"]) + (30 - insumo["validade"])
            fila.append({"codigo": insumo["codigo"], "prioridade": prioridade})
    print("Pedidos gerados!")


def ver_fila():
    if len(fila) == 0:
        print("Fila vazia.")
    for pedido in fila:
        print("Insumo", pedido["codigo"], "| prioridade:", pedido["prioridade"])


def atender_pedido():
    if len(fila) == 0:
        print("Fila vazia.")
        return
    # procura o de maior prioridade. Uso > e não >=, então se empatar sai o que chegou primeiro
    maior = 0
    for i in range(1, len(fila)):
        if fila[i]["prioridade"] > fila[maior]["prioridade"]:
            maior = i
    pedido = fila.pop(maior)
    pos = buscar(lista_insumos, "codigo", pedido["codigo"])
    if pos != -1:   # simulando que a compra chegou
        lista_insumos[pos]["quantidade"] = lista_insumos[pos]["minimo"] * 2
        lista_insumos[pos]["validade"] = 30
    print("Pedido atendido:", pedido["codigo"])


# relatórios

def listar_insumos():
    if len(lista_insumos) == 0:
        print("Nenhum insumo cadastrado.")
    for insumo in lista_insumos:
        mostrar_insumo(insumo)


def listar_fornecedores():
    if len(lista_fornecedores) == 0:
        print("Nenhum fornecedor cadastrado.")
    for fornecedor in lista_fornecedores:
        mostrar_fornecedor(fornecedor)


def filtrar_abaixo_do_minimo():
    for insumo in lista_insumos:
        if insumo["quantidade"] < insumo["minimo"]:
            mostrar_insumo(insumo)


def ranking_insumos():
    for insumo in ordenar(lista_insumos, "consumo"):
        mostrar_insumo(insumo)


def ranking_fornecedores():
    for fornecedor in ordenar(lista_fornecedores, "valor"):
        mostrar_fornecedor(fornecedor)


# menus (match/case precisa de Python 3.10 ou mais novo) 

def menu_insumos():
    print("\n1-Cadastrar  2-Consultar por nome  3-Alterar  4-Remover  5-Listar")
    match input("Opção: "):
        case "1": cadastrar_insumo()
        case "2": consultar_insumo()
        case "3": alterar_insumo()
        case "4": remover_insumo()
        case "5": listar_insumos()
        case _: print("Opção inválida.")


def menu_fornecedores():
    print("\n1-Cadastrar  2-Consultar por código  3-Alterar  4-Remover  5-Listar")
    match input("Opção: "):
        case "1": cadastrar_fornecedor()
        case "2": consultar_fornecedor()
        case "3": alterar_fornecedor()
        case "4": remover_fornecedor()
        case "5": listar_fornecedores()
        case _: print("Opção inválida.")


def menu_estoque():
    print("\n1-Dar baixa  2-Desfazer última baixa  3-Ver histórico de baixas")
    match input("Opção: "):
        case "1": dar_baixa()
        case "2": desfazer_baixa()
        case "3": ver_historico()
        case _: print("Opção inválida.")


def menu_compras():
    print("\n1-Gerar pedidos  2-Ver fila de prioridade  3-Atender pedido mais urgente")
    match input("Opção: "):
        case "1": gerar_pedidos()
        case "2": ver_fila()
        case "3": atender_pedido()
        case _: print("Opção inválida.")


def menu_relatorios():
    print("\n1-Insumos abaixo do mínimo  2-Ranking de insumos por consumo  3-Ranking de fornecedores por valor")
    match input("Opção: "):
        case "1": filtrar_abaixo_do_minimo()
        case "2": ranking_insumos()
        case "3": ranking_fornecedores()
        case _: print("Opção inválida.")


# programa principal

while True:
    print("\n===== ERP RESTAURANTE =====")
    print("1-Insumos  2-Fornecedores  3-Estoque  4-Compras  5-Relatórios  0-Sair")
    match input("Opção: "):
        case "0": break
        case "1": menu_insumos()
        case "2": menu_fornecedores()
        case "3": menu_estoque()
        case "4": menu_compras()
        case "5": menu_relatorios()
        case _: print("Opção inválida.")