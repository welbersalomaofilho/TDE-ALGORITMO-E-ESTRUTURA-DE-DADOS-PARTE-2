# ERP do restaurante - TDE de Algoritmos e Estruturas de Dados(v3)
import math

# ÁRVORE AVL (chave configurável)
class NoAVL:
    __slots__ = ("dados", "esquerda", "direita", "altura")

    def __init__(self, dados):
        self.dados = dados
        self.esquerda = None
        self.direita = None
        self.altura = 1


class AVL:
    def __init__(self, campo="codigo"):
        self.raiz = None
        self.campo = campo          # campo do registro usado como chave

    #  utilitários de altura / balanceamento 

    @staticmethod
    def _altura(no):
        return no.altura if no else 0

    def _atualizar_altura(self, no):
        he = self._altura(no.esquerda)
        hd = self._altura(no.direita)
        no.altura = 1 + (he if he > hd else hd)

    def _fator(self, no):
        return self._altura(no.esquerda) - self._altura(no.direita) if no else 0

    def _rotacao_direita(self, y):
        x = y.esquerda
        y.esquerda = x.direita
        x.direita = y
        self._atualizar_altura(y)
        self._atualizar_altura(x)
        return x

    def _rotacao_esquerda(self, x):
        y = x.direita
        x.direita = y.esquerda
        y.esquerda = x
        self._atualizar_altura(x)
        self._atualizar_altura(y)
        return y

    def _balancear(self, no):
        #Rebalanceia o nó (serve para inserção E remoção).
        self._atualizar_altura(no)
        fator = self._fator(no)

        if fator > 1:                                   # pesado à esquerda
            if self._fator(no.esquerda) < 0:            # caso LR
                no.esquerda = self._rotacao_esquerda(no.esquerda)
            return self._rotacao_direita(no)            # caso LL

        if fator < -1:                                  # pesado à direita
            if self._fator(no.direita) > 0:             # caso RL
                no.direita = self._rotacao_direita(no.direita)
            return self._rotacao_esquerda(no)           # caso RR

        return no

    # inserção 

    def inserir(self, dados):
        #Insere o registro. Retorna False se a chave já existir.
        if self.buscar(dados[self.campo]) is not None:
            return False
        self.raiz = self._inserir(self.raiz, dados)
        return True

    def _inserir(self, no, dados):
        if no is None:
            return NoAVL(dados)

        if dados[self.campo] < no.dados[self.campo]:
            no.esquerda = self._inserir(no.esquerda, dados)
        else:
            no.direita = self._inserir(no.direita, dados)

        return self._balancear(no)

    # busca (iterativa, O(log n)) 

    def buscar(self, chave):
        campo = self.campo
        atual = self.raiz
        while atual is not None:
            if chave == atual.dados[campo]:
                return atual
            atual = atual.esquerda if chave < atual.dados[campo] else atual.direita
        return None

    # remoção

    def remover(self, chave):
        self.raiz = self._remover(self.raiz, chave)

    def _remover(self, no, chave):
        if no is None:
            return None

        campo = self.campo

        if chave < no.dados[campo]:
            no.esquerda = self._remover(no.esquerda, chave)
        elif chave > no.dados[campo]:
            no.direita = self._remover(no.direita, chave)
        else:
            if no.esquerda is None:
                return no.direita
            if no.direita is None:
                return no.esquerda

            sucessor = no.direita
            while sucessor.esquerda is not None:
                sucessor = sucessor.esquerda

            no.dados = sucessor.dados
            no.direita = self._remover(no.direita, sucessor.dados[campo])

        return self._balancear(no)

    # travessias (geradores: não criam listas intermediárias)

    def em_ordem(self):
        yield from self._em_ordem(self.raiz)

    def _em_ordem(self, no):
        if no is not None:
            yield from self._em_ordem(no.esquerda)
            yield no.dados
            yield from self._em_ordem(no.direita)

    def pre_ordem(self):
        yield from self._pre_ordem(self.raiz)

    def _pre_ordem(self, no):
        if no is not None:
            yield no.dados
            yield from self._pre_ordem(no.esquerda)
            yield from self._pre_ordem(no.direita)

    def pos_ordem(self):
        yield from self._pos_ordem(self.raiz)

    def _pos_ordem(self, no):
        if no is not None:
            yield from self._pos_ordem(no.esquerda)
            yield from self._pos_ordem(no.direita)
            yield no.dados

# MERGE SORT (estável, com função-chave)


def merge_sort(lista, chave, decrescente=True):
    if len(lista) <= 1:
        return lista[:]

    meio = len(lista) // 2
    esquerda = merge_sort(lista[:meio], chave, decrescente)
    direita = merge_sort(lista[meio:], chave, decrescente)
    return _intercalar(esquerda, direita, chave, decrescente)


def _intercalar(esquerda, direita, chave, decrescente):
    resultado = []
    i = 0
    j = 0

    while i < len(esquerda) and j < len(direita):
        a = chave(esquerda[i])
        b = chave(direita[j])
        pegar_esquerda = a >= b if decrescente else a <= b

        if pegar_esquerda:          # empate -> esquerda (mantém estabilidade)
            resultado.append(esquerda[i])
            i += 1
        else:
            resultado.append(direita[j])
            j += 1

    resultado.extend(esquerda[i:])
    resultado.extend(direita[j:])
    return resultado


# FILA DE PRIORIDADE (HEAP BINÁRIO)
# Cada entrada é (prioridade, ordem_de_chegada, codigo).
# Maior prioridade sai primeiro; em empate, quem chegou antes.
# Os códigos que estão na fila ficam numa AVL própria, para
# saber se um código já está na fila em O(log n).

class FilaPrioridade:
    def __init__(self):
        self._heap = []
        self._contador = 0
        self._codigos = AVL("codigo")

    @staticmethod
    def _chave(entrada):
        return (entrada[0], -entrada[1])

    def _antes(self, i, j):
        return self._chave(self._heap[i]) > self._chave(self._heap[j])

    def _trocar(self, i, j):
        self._heap[i], self._heap[j] = self._heap[j], self._heap[i]

    def inserir(self, codigo, prioridade):
        if self._codigos.buscar(codigo) is not None:
            return False

        self._heap.append((prioridade, self._contador, codigo))
        self._contador += 1
        self._codigos.inserir({"codigo": codigo})
        self._subir(len(self._heap) - 1)
        return True

    def _subir(self, i):
        while i > 0:
            pai = (i - 1) // 2
            if not self._antes(i, pai):
                break
            self._trocar(i, pai)
            i = pai

    def remover_maior(self):
        if not self._heap:
            return None

        topo = self._heap[0]
        ultimo = self._heap.pop()

        if self._heap:
            self._heap[0] = ultimo
            self._descer(0)

        self._codigos.remover(topo[2])
        return topo

    def _descer(self, i):
        n = len(self._heap)

        while True:
            maior = i
            for filho in (2 * i + 1, 2 * i + 2):
                if filho < n and self._antes(filho, maior):
                    maior = filho

            if maior == i:
                break

            self._trocar(i, maior)
            i = maior

    def listar_ordenado(self):
        #Lista na ordem real de atendimento, sem alterar o heap.
        return merge_sort(self._heap, self._chave, decrescente=True)

    def __len__(self):
        return len(self._heap)

    def __contains__(self, codigo):
        return self._codigos.buscar(codigo) is not None



# ENTRADA DE DADOS
def pedir_texto(msg):
    while True:
        texto = input(msg).strip()
        if texto:
            return texto
        print("Esse campo é obrigatório!")


def pedir_numero(msg):
    while True:
        try:
            n = float(input(msg))
            if math.isfinite(n) and n >= 0:
                return n
        except ValueError:
            pass
        print("Digite um número válido (0 ou mais).")


def pedir_inteiro(msg):
    while True:
        try:
            n = int(input(msg))
            if n >= 0:
                return n
        except ValueError:
            pass
        print("Digite um número inteiro (0 ou mais).")


def fmt(n):
    #10.0 -> '10' | 2.5 -> '2.5
    return f"{n:g}"


# SISTEMA
class ERP:
    def __init__(self):
        self.insumos = AVL("codigo")
        # Índice de nomes: registros {"chave": nome em minúsculas, "codigo": código}
        self.indice_nomes = AVL("chave")
        self.fornecedores = AVL("codigo")
        self._cadastros_insumos = 0         # gera o "seq" (ordem de cadastro)
        self._cadastros_fornecedores = 0
        self.pilha = []             # histórico de baixas: (codigo, quantidade)
        self.fila = FilaPrioridade()

    # exibição

    @staticmethod
    def mostrar_insumo(x):
        print(
            f'{x["codigo"]} - {x["nome"]} | estoque: {fmt(x["quantidade"])} '
            f'| mínimo: {fmt(x["minimo"])} | validade (dias): {x["validade"]} '
            f'| consumo: {fmt(x["consumo"])}'
        )

    @staticmethod
    def mostrar_fornecedor(f):
        print(f'{f["codigo"]} - {f["nome"]} | total comprado: R$ {f["valor"]:.2f}')

    # insumos

    def registrar_insumo(self, dados):
        #Guarda o insumo na AVL e no índice de nomes, anotando a ordem de cadastro.
        self._cadastros_insumos += 1
        dados["seq"] = self._cadastros_insumos
        self.insumos.inserir(dados)
        self.indice_nomes.inserir({"chave": dados["nome"].lower(), "codigo": dados["codigo"]})

    def registrar_fornecedor(self, dados):
        #Guarda o fornecedor na AVL, anotando a ordem de cadastro.
        self._cadastros_fornecedores += 1
        dados["seq"] = self._cadastros_fornecedores
        self.fornecedores.inserir(dados)

    def cadastrar_insumo(self):
        codigo = pedir_texto("Código: ")
        if self.insumos.buscar(codigo) is not None:
            print("Já tem um insumo com esse código.")
            return

        nome = pedir_texto("Nome: ")
        if self.indice_nomes.buscar(nome.lower()) is not None:
            print("Já tem um insumo com esse nome.")
            return

        self.registrar_insumo({
            "codigo": codigo,
            "nome": nome,
            "quantidade": pedir_numero("Quantidade em estoque: "),
            "minimo": pedir_numero("Estoque mínimo: "),
            "validade": pedir_inteiro("Dias pra vencer: "),
            "consumo": 0,
        })
        print("Insumo cadastrado!")

    def consultar_insumo(self):
        nome = pedir_texto("Nome do insumo: ")
        no_nome = self.indice_nomes.buscar(nome.lower())
        no = self.insumos.buscar(no_nome.dados["codigo"]) if no_nome is not None else None

        if no is None:
            print("Não encontrei esse insumo.")
        else:
            self.mostrar_insumo(no.dados)

    def alterar_insumo(self):
        no = self.insumos.buscar(pedir_texto("Código do insumo: "))
        if no is None:
            print("Não encontrei esse insumo.")
            return

        dados = no.dados
        nome = pedir_texto("Novo nome: ")
        dono = self.indice_nomes.buscar(nome.lower())
        if dono is not None and dono.dados["codigo"] != dados["codigo"]:
            print("Já tem outro insumo com esse nome.")
            return

        # Lê tudo antes de alterar, para não deixar o insumo pela metade.
        quantidade = pedir_numero("Nova quantidade: ")
        minimo = pedir_numero("Novo estoque mínimo: ")
        validade = pedir_inteiro("Novos dias pra vencer: ")

        self.indice_nomes.remover(dados["nome"].lower())
        dados.update(nome=nome, quantidade=quantidade, minimo=minimo, validade=validade)
        self.indice_nomes.inserir({"chave": nome.lower(), "codigo": dados["codigo"]})
        print("Insumo alterado!")

    def remover_insumo(self):
        no = self.insumos.buscar(pedir_texto("Código do insumo: "))
        if no is None:
            print("Não encontrei esse insumo.")
            return

        # Lê antes de remover: a AVL pode reaproveitar o nó.
        codigo, nome = no.dados["codigo"], no.dados["nome"]
        self.insumos.remover(codigo)
        self.indice_nomes.remover(nome.lower())
        print("Insumo removido!")

    def listar_insumos(self):
        vazio = True
        for insumo in self.insumos.em_ordem():
            self.mostrar_insumo(insumo)
            vazio = False
        if vazio:
            print("Nenhum insumo cadastrado.")

    def listar_travessias(self):
        if self.insumos.raiz is None:
            print("Nenhum insumo cadastrado.")
            return

        for titulo, travessia in (
            ("EM ORDEM", self.insumos.em_ordem),
            ("PRÉ-ORDEM", self.insumos.pre_ordem),
            ("PÓS-ORDEM", self.insumos.pos_ordem),
        ):
            print(f"\n--- {titulo} ---")
            for insumo in travessia():
                self.mostrar_insumo(insumo)

    # fornecedores (AVL por código)

    def cadastrar_fornecedor(self):
        codigo = pedir_texto("Código: ")
        if self.fornecedores.buscar(codigo) is not None:
            print("Já tem um fornecedor com esse código.")
            return

        self.registrar_fornecedor({
            "codigo": codigo,
            "nome": pedir_texto("Nome: "),
            "valor": pedir_numero("Valor total comprado (R$): "),
        })
        print("Fornecedor cadastrado!")

    def consultar_fornecedor(self):
        no = self.fornecedores.buscar(pedir_texto("Código do fornecedor: "))
        if no is None:
            print("Não encontrei esse fornecedor.")
        else:
            self.mostrar_fornecedor(no.dados)

    def alterar_fornecedor(self):
        no = self.fornecedores.buscar(pedir_texto("Código do fornecedor: "))
        if no is None:
            print("Não encontrei esse fornecedor.")
            return

        no.dados["nome"] = pedir_texto("Novo nome: ")
        no.dados["valor"] = pedir_numero("Novo valor comprado: ")
        print("Fornecedor alterado!")

    def remover_fornecedor(self):
        codigo = pedir_texto("Código do fornecedor: ")
        if self.fornecedores.buscar(codigo) is None:
            print("Não encontrei esse fornecedor.")
        else:
            self.fornecedores.remover(codigo)
            print("Fornecedor removido!")

    def listar_fornecedores(self):
        vazio = True
        for f in self.fornecedores.em_ordem():
            self.mostrar_fornecedor(f)
            vazio = False
        if vazio:
            print("Nenhum fornecedor cadastrado.")

    # estoque (pilha)

    def dar_baixa(self):
        no = self.insumos.buscar(pedir_texto("Código do insumo: "))
        if no is None:
            print("Não encontrei esse insumo.")
            return

        qtd = pedir_numero("Quantidade que saiu: ")
        if qtd <= 0 or qtd > no.dados["quantidade"]:
            print("Quantidade inválida (zero ou maior que o estoque).")
            return

        no.dados["quantidade"] -= qtd
        no.dados["consumo"] += qtd
        self.pilha.append((no.dados["codigo"], qtd))
        print("Baixa registrada!")

    def desfazer_baixa(self):
        if not self.pilha:
            print("Não tem nenhuma baixa pra desfazer.")
            return

        codigo, qtd = self.pilha.pop()
        no = self.insumos.buscar(codigo)

        if no is None:
            print(f"Baixa descartada: o insumo {codigo} não existe mais.")
            return

        no.dados["quantidade"] += qtd
        no.dados["consumo"] -= qtd
        print(f"Baixa desfeita: {codigo} - {fmt(qtd)}")

    def ver_historico(self):
        if not self.pilha:
            print("Histórico vazio.")
            return
        for i in range(len(self.pilha) - 1, -1, -1):     # mais recente primeiro
            codigo, qtd = self.pilha[i]
            print(f"{codigo} - {fmt(qtd)}")

    # compras (heap) 

    def gerar_pedidos(self):
        #Entra na fila o insumo abaixo do mínimo ou que vence em até 7 dias.
        candidatos = []
        for i in self.insumos.em_ordem():
            if i["quantidade"] < i["minimo"] or i["validade"] <= 7:
                candidatos.append(i)

        # A AVL percorre por código; a fila precisa receber os pedidos na ORDEM DE
        # CADASTRO (como na v2), pois é a ordem de chegada que desempata prioridades.
        candidatos = merge_sort(candidatos, lambda i: i["seq"], decrescente=False)

        novos = 0
        for i in candidatos:
            prioridade = (i["minimo"] - i["quantidade"]) + (30 - i["validade"])
            if self.fila.inserir(i["codigo"], prioridade):
                novos += 1

        print(f"{novos} pedido(s) gerado(s)!")

    def ver_fila(self):
        if not self.fila:
            print("Fila vazia.")
            return
        for prioridade, _, codigo in self.fila.listar_ordenado():
            print(f"Insumo {codigo} | prioridade: {fmt(prioridade)}")

    def atender_pedido(self):
        pedido = self.fila.remover_maior()
        if pedido is None:
            print("Fila vazia.")
            return

        codigo = pedido[2]
        no = self.insumos.buscar(codigo)

        if no is None:
            print(f"Pedido descartado: o insumo {codigo} não existe mais.")
            return

        # Simulando que a compra chegou.
        no.dados["quantidade"] = no.dados["minimo"] * 2
        no.dados["validade"] = 30
        print(f"Pedido atendido: {codigo}")

    # relatórios 

    def filtrar_abaixo_do_minimo(self):
        encontrou = False
        for i in self.insumos.em_ordem():
            if i["quantidade"] < i["minimo"]:
                self.mostrar_insumo(i)
                encontrou = True
        if not encontrou:
            print("Nenhum insumo abaixo do mínimo.")

    def ranking_insumos(self):
        ranking = merge_sort(list(self.insumos.em_ordem()),
                              lambda i: (i["consumo"], -i["seq"]))    # empate: cadastro primeiro
        if not ranking:
            print("Nenhum insumo cadastrado.")
            return
        for i in ranking:
            self.mostrar_insumo(i)

    def ranking_fornecedores(self):
        ranking = merge_sort(list(self.fornecedores.em_ordem()),
                              lambda f: (f["valor"], -f["seq"]))      # empate: cadastro primeiro
        if not ranking:
            print("Nenhum fornecedor cadastrado.")
            return
        for f in ranking:
            self.mostrar_fornecedor(f)

    # menus 

    @staticmethod
    def _escolher(opcoes, escolha):
        #Executa a opção de número "escolha" (1..len) da lista de (rótulo, função).
        if escolha.isdigit() and 1 <= int(escolha) <= len(opcoes):
            opcoes[int(escolha) - 1][1]()
        else:
            print("Opção inválida.")

    def _menu(self, opcoes):
        print("\n" + "  ".join(f"{n}-{rotulo}" for n, (rotulo, _) in enumerate(opcoes, 1)))
        self._escolher(opcoes, input("Opção: ").strip())

    def menu_insumos(self):
        self._menu([
            ("Cadastrar", self.cadastrar_insumo),
            ("Consultar por nome", self.consultar_insumo),
            ("Alterar", self.alterar_insumo),
            ("Remover", self.remover_insumo),
            ("Listar", self.listar_insumos),
            ("Travessias da AVL", self.listar_travessias),
        ])

    def menu_fornecedores(self):
        self._menu([
            ("Cadastrar", self.cadastrar_fornecedor),
            ("Consultar por código", self.consultar_fornecedor),
            ("Alterar", self.alterar_fornecedor),
            ("Remover", self.remover_fornecedor),
            ("Listar", self.listar_fornecedores),
        ])

    def menu_estoque(self):
        self._menu([
            ("Dar baixa", self.dar_baixa),
            ("Desfazer última baixa", self.desfazer_baixa),
            ("Ver histórico de baixas", self.ver_historico),
        ])

    def menu_compras(self):
        self._menu([
            ("Gerar pedidos", self.gerar_pedidos),
            ("Ver fila de prioridade", self.ver_fila),
            ("Atender pedido mais urgente", self.atender_pedido),
        ])

    def menu_relatorios(self):
        self._menu([
            ("Insumos abaixo do mínimo", self.filtrar_abaixo_do_minimo),
            ("Ranking de insumos por consumo", self.ranking_insumos),
            ("Ranking de fornecedores por valor", self.ranking_fornecedores),
        ])

    def executar(self):
        principal = [
            ("Insumos", self.menu_insumos),
            ("Fornecedores", self.menu_fornecedores),
            ("Estoque", self.menu_estoque),
            ("Compras", self.menu_compras),
            ("Relatórios", self.menu_relatorios),
        ]

        while True:
            print("\n===== ERP RESTAURANTE =====")
            print("  ".join(f"{n}-{rotulo}" for n, (rotulo, _) in enumerate(principal, 1))
                  + "  0-Sair")
            opcao = input("Opção: ").strip()

            if opcao == "0":
                break
            self._escolher(principal, opcao)


if __name__ == "__main__":
    ERP().executar()
