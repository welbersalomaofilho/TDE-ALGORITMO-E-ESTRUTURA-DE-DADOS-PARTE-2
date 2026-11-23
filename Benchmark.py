from __future__ import annotations

import ast
import contextlib
import csv
import gc
import io
import random
import statistics
import sys
import time
from pathlib import Path

# Alterar para False antes de produzir os resultados definitivos do relatório.
MODO_TESTE = False
REPETICOES = 3 if MODO_TESTE else 5
TAMANHOS = [100, 500, 1000] if MODO_TESTE else [100, 1000, 10000]
CENARIOS = ["aleatorio", "crescente", "decrescente"]
SEED = 20261121
PASTA_SAIDA = "resultados_teste" if MODO_TESTE else "resultados_benchmark"

ROTULOS = {
    "insercao": "Cadastro de insumos",
    "busca_codigo": "Busca de insumo por código",
    "busca_nome": "Busca de insumo por nome",
    "remocao": "Remoção de insumos (10%)",
    "listagem": "Percurso completo dos insumos",
    "listagem_ordenada": "Listagem ordenada por código",
    "ranking_insumos": "Ranking de insumos por consumo",
    "fila_gerar": "Fila: gerar pedidos",
    "fila_atender": "Fila: atender todos",
    "forn_cadastro": "Fornecedores: cadastro",
    "forn_busca": "Fornecedores: busca por código",
}

# CARREGAMENTO DOS CÓDIGOS
def carregar_base(path):
    fonte = Path(path).read_text(encoding="utf-8")
    arvore = ast.parse(fonte, filename=str(path))
    # O v2 termina com um while True interativo (menu principal).
    arvore.body = [n for n in arvore.body if not isinstance(n, ast.While)]
    ns = {"__name__": "__benchmark_base__"}
    exec(compile(arvore, str(path), "exec"), ns)
    return ns


def carregar_otimizado(path):
    fonte = Path(path).read_text(encoding="utf-8")
    ns = {"__name__": "__benchmark_otimizado__"}   # o guard __main__ do v3 não dispara
    exec(compile(fonte, str(path), "exec"), ns)
    return ns

# DADOS DE TESTE
def item(i):
    return {"codigo": f"I{i:06d}", "nome": f"Insumo {i:06d}",
            "quantidade": float((i * 7) % 100 + 20),
            "minimo": float((i * 3) % 50 + 10),
            "validade": (i * 11) % 31,
            "consumo": float((i * 13) % 1000)}


def dados(n, cenario):
    d = [item(i) for i in range(1, n + 1)]
    if cenario == "aleatorio":
        random.Random(SEED + n).shuffle(d)
    elif cenario == "decrescente":
        d.reverse()
    return d


def consultas(d):
    #Exatamente 1000 consultas: 500 existentes e 500 inexistentes.

    #Para n=100, algumas consultas existentes são repetidas, com reposição.
    
    r = random.Random(SEED + len(d) * 17)
    existentes = [x["codigo"] for x in d]
    q = []
    for _ in range(500):
        q.append(existentes[r.randrange(len(existentes))])
    for i in range(500):
        q.append(f"X{len(d)+i:06d}")
    r.shuffle(q)
    return q


def remocoes(d):
    r = random.Random(SEED + len(d) * 31)
    c = [x["codigo"] for x in d]
    r.shuffle(c)
    return c[:max(1, len(c) // 10)]


def nome_de(codigo):
    #Nome do insumo correspondente ao código (ou um nome que não existe).
    return "Insumo " + codigo[1:] if codigo.startswith("I") else "Inexistente " + codigo


def fornecedores(d):
    return [{"codigo": x["codigo"], "nome": x["nome"], "valor": x["consumo"]} for x in d]


def pedidos_esperados(d):
    #{codigo: prioridade} do que o gerar_pedidos deve colocar na fila.
    return {x["codigo"]: (x["minimo"] - x["quantidade"]) + (30 - x["validade"])
            for x in d if x["quantidade"] < x["minimo"] or x["validade"] <= 7}

# MEDIÇÃO
def tempo(fn):
    reativar = gc.isenabled()
    gc.disable()
    try:
        t = time.perf_counter()
        valor = fn()
        return time.perf_counter() - t, valor
    finally:
        if reativar:
            gc.enable()


def medir(fn, preparar, finalizar=None, silenciar_saida=False):
    #Mede fn(estado) REPETICOES vezes. Retorna (média, desvio, resultado).
    #preparar():        cria o estado de cada repetição (fora do tempo medido).
    #fn(estado):        a operação medida.
    #finalizar(estado): valida/resume o estado depois da medição (fora do tempo).
    #Sem ele, o resultado é o valor retornado por fn.
    xs = []
    resultado = None

    for _ in range(REPETICOES):
        estado = preparar()
        gc.collect()    # lixo da preparação não pode cair dentro da medição

        # Instala o redirecionamento ANTES do cronômetro; evita medir sua criação.
        if silenciar_saida:
            with silencio():
                t, valor = tempo(lambda: fn(estado))
        else:
            t, valor = tempo(lambda: fn(estado))
        xs.append(t)
        resultado = finalizar(estado) if finalizar else valor

    return statistics.mean(xs), statistics.stdev(xs) if len(xs) > 1 else 0.0, resultado


def silencio():#Descarta os print() das funções reais (gerar_pedidos, atender_pedido).
    return contextlib.redirect_stdout(io.StringIO())

# CONSTRUÇÃO E VALIDAÇÃO DAS ESTRUTURAS
def copias(d):
    return [dict(x) for x in d]


def preparar_v2(base, d, com_fila=False):
    #Recarrega os globais do v2 (alterando as listas no lugar, sem trocá-las).
    base["lista_insumos"][:] = copias(d)
    base["fila"].clear()
    if com_fila:
        with silencio():
            base["gerar_pedidos"]()


def construir_erp(opt, d, com_fila=False):
    #ERP do v3 com insumos na AVL e o índice de nomes preenchido.
    e = opt["ERP"]()
    for x in d:
        e.registrar_insumo(dict(x))         # anota o "seq" (ordem de cadastro)
    if com_fila:
        with silencio():
            e.gerar_pedidos()
    return e


def validar_avl(arv): #Confere ordenação e balanceamento da AVL e devolve a quantidade de nós.
    codigos = [x[arv.campo] for x in arv.em_ordem()]
    if codigos != sorted(codigos):
        raise AssertionError("AVL fora de ordem")

    def altura(no):
        if no is None:
            return 0
        he, hd = altura(no.esquerda), altura(no.direita)
        if abs(he - hd) > 1 or no.altura != 1 + max(he, hd):
            raise AssertionError("AVL desbalanceada")
        return 1 + max(he, hd)

    altura(arv.raiz)
    return len(codigos)


def ordem_atendimento(atender, restantes): #Chama atender() até esvaziar a fila e devolve os códigos na ordem em que saíram.
    saida = io.StringIO()
    with contextlib.redirect_stdout(saida):
        while restantes():
            atender()
    prefixo = "Pedido atendido: "
    return [l[len(prefixo):] for l in saida.getvalue().splitlines() if l.startswith(prefixo)]


def validar_ordem_fila(base, opt, d):
    prio = pedidos_esperados(d)
    indice = {x["codigo"]: i for i, x in enumerate(d)}

    esperado = sorted(prio, key=lambda c: (-prio[c], indice[c]))

    preparar_v2(base, d, com_fila=True)
    real2 = ordem_atendimento(base["atender_pedido"], lambda: len(base["fila"]))

    e = construir_erp(opt, d, com_fila=True)
    real3 = ordem_atendimento(e.atender_pedido, lambda: len(e.fila))

    if real2 != esperado:
        raise AssertionError("v2: ordem de atendimento da fila inesperada")
    if real3 != esperado:
        raise AssertionError("v3: ordem de atendimento da fila diverge da v2 (desempate)")

    return len(prio)

# OPERAÇÕES
def principal(base, opt, d, q, rm):
    n = len(d)
    buscar2, ordenar2 = base["buscar"], base["ordenar"]
    ERP, sort3 = opt["ERP"], opt["merge_sort"]

    existentes = {x["codigo"] for x in d}
    forn = fornecedores(d)
    saidas = []

    def registrar(op, m2, m3, esperado=None):
        if esperado is not None and (m2[2] != esperado or m3[2] != esperado):
            raise AssertionError(f"{op} divergente: v2={m2[2]} v3={m3[2]} esperado={esperado}")
        saidas.append((op, m2, m3))

    # Cadastro de insumos (mesma lógica do cadastrar_insumo, sem input)
    def cadastrar_v2(estado):
        lista, itens = estado
        for y in itens:
            if buscar2(lista, "codigo", y["codigo"]) == -1:
                lista.append(y)

    def cadastrar_v3(estado):
        e, itens = estado
        for y in itens:
            if (e.insumos.buscar(y["codigo"]) is None
                    and e.indice_nomes.buscar(y["nome"].lower()) is None):
                e.registrar_insumo(y)

    registrar(
        "insercao",
        medir(cadastrar_v2, lambda: ([], copias(d)), lambda s: len(s[0])),
        medir(cadastrar_v3, lambda: (ERP(), copias(d)), lambda s: validar_avl(s[0].insumos)),
        n)

    # Estruturas já montadas para as operações de consulta
    lista2 = copias(d)
    e3 = construir_erp(opt, d)
    lista3 = list(e3.insumos.em_ordem())    # entrada do ranking da v3 (ordem de código)

    # Busca por código
    def codigo_v2(lista):
        return sum(buscar2(lista, "codigo", x) != -1 for x in q)

    def codigo_v3(e):
        return sum(e.insumos.buscar(x) is not None for x in q)

    registrar(
        "busca_codigo",
        medir(codigo_v2, lambda: lista2),
        medir(codigo_v3, lambda: e3),
        sum(1 for x in q if x in existentes))

    # Busca por nome (mesma lógica do consultar_insumo)
    nomes_q = [nome_de(c) for c in q]

    def nome_v2(lista):
        return sum(buscar2(lista, "nome", x) != -1 for x in nomes_q)

    def nome_v3(e):
        achou = 0
        for x in nomes_q:
            no_nome = e.indice_nomes.buscar(x.lower())
            if no_nome is not None and e.insumos.buscar(no_nome.dados["codigo"]) is not None:
                achou += 1
        return achou

    registrar(
        "busca_nome",
        medir(nome_v2, lambda: lista2),
        medir(nome_v3, lambda: e3),
        sum(1 for x in q if x in existentes))

    # Remoção de 10% (mesma lógica do remover_insumo) 
    def remover_v2(lista):
        for c in rm:
            p = buscar2(lista, "codigo", c)
            if p != -1:
                lista.pop(p)

    def remover_v3(e):
        for c in rm:
            no = e.insumos.buscar(c)
            if no is not None:
                nome = no.dados["nome"]     # ler antes: a AVL pode reaproveitar o nó
                e.insumos.remover(c)
                e.indice_nomes.remover(nome.lower())

    registrar(
        "remocao",
        medir(remover_v2, lambda: copias(d), len),
        medir(remover_v3, lambda: construir_erp(opt, d), lambda e: validar_avl(e.insumos)),
        n - len(rm))

    # Listagem: percorrer todos os insumos 
    # v2 percorre a lista em ordem de cadastro; v3 percorre a AVL em ordem de código.
    # Ambas visitam n registros, mas NÃO produzem a mesma ordem de saída.
    # Não inclui impressão nem formatação dos registros.
    def listar_v2(lista):
        return sum(1 for _ in lista)

    def listar_v3(e):
        return sum(1 for _ in e.insumos.em_ordem())

    registrar(
        "listagem",
        medir(listar_v2, lambda: lista2),
        medir(listar_v3, lambda: e3),
        n)
    

    # Listagem ordenada por código
    # v2: Insertion Sort original, seguido de inversão.
    # v3: travessia em ordem da árvore AVL.
    # Ambas devem retornar os mesmos códigos em ordem crescente.

    def listar_ordenada_v2(lista):
        return list(reversed(ordenar2(lista, "codigo")))

    def listar_ordenada_v3(e):
        return list(e.insumos.em_ordem())


    # Medir as duas versões.
    m2 = medir(listar_ordenada_v2, lambda: lista2)
    m3 = medir(listar_ordenada_v3, lambda: e3)


    # Verificar se os resultados são equivalentes.
    cod2 = [x["codigo"] for x in m2[2]]
    cod3 = [x["codigo"] for x in m3[2]]

    if cod2 != cod3 or cod2 != sorted(cod2):
        raise AssertionError("Listagens ordenadas divergentes")


    # Registrar os tempos e as quantidades.
    registrar(
        "listagem_ordenada",
        (m2[0], m2[1], len(cod2)),
        (m3[0], m3[1], len(cod3)),
        n
    )

    # Ranking por consumo 
    # v2 ordena a lista em ordem de cadastro; v3 ordena o que sai da AVL (ordem de
    # código) com desempate pelo "seq". A saída tem que ser idêntica, empates inclusos.
    def ranking_v2(lista):
        return ordenar2(lista, "consumo")

    def ranking_v3(lista):
        return sort3(lista, lambda i: (i["consumo"], -i["seq"]))

    m2 = medir(ranking_v2, lambda: lista2)
    m3 = medir(ranking_v3, lambda: lista3)
    cod2 = [x["codigo"] for x in m2[2]]
    cod3 = [x["codigo"] for x in m3[2]]
    consumos = [x["consumo"] for x in m2[2]]
    if cod2 != cod3 or any(a < b for a, b in zip(consumos, consumos[1:])):
        raise AssertionError("Ranking divergente ou fora de ordem")
    registrar("ranking_insumos", (m2[0], m2[1], len(cod2)), (m3[0], m3[1], len(cod3)), n)

    # Fila: gerar pedidos (funções reais)
    def gerar_v2(_):
        base["gerar_pedidos"]()

    def gerar_v3(e):
        e.gerar_pedidos()

    n_pedidos = validar_ordem_fila(base, opt, d)     # também valida a ordem de atendimento

    registrar(
        "fila_gerar",
        medir(gerar_v2, lambda: preparar_v2(base, d), lambda _: len(base["fila"]), silenciar_saida=True),
        medir(gerar_v3, lambda: construir_erp(opt, d), lambda e: len(e.fila), silenciar_saida=True),
        n_pedidos)

    # Fila: atender todos os pedidos (funções reais)
    def atender_v2(_):
        while base["fila"]:
            base["atender_pedido"]()

    def atender_v3(e):
        while len(e.fila):
            e.atender_pedido()

    registrar(
        "fila_atender",
        medir(atender_v2, lambda: preparar_v2(base, d, com_fila=True), lambda _: len(base["fila"]), silenciar_saida=True),
        medir(atender_v3, lambda: construir_erp(opt, d, com_fila=True), lambda e: len(e.fila), silenciar_saida=True),
        0)

    #  Fornecedores: cadastro (mesma lógica do cadastrar_fornecedor) 
    def forn_cad_v2(estado):
        lista, itens = estado
        for f in itens:
            if buscar2(lista, "codigo", f["codigo"]) == -1:
                lista.append(f)

    def forn_cad_v3(estado):
        e, itens = estado
        for f in itens:
            if e.fornecedores.buscar(f["codigo"]) is None:
                e.registrar_fornecedor(f)

    registrar(
        "forn_cadastro",
        medir(forn_cad_v2, lambda: ([], copias(forn)), lambda s: len(s[0])),
        medir(forn_cad_v3, lambda: (ERP(), copias(forn)), lambda s: validar_avl(s[0].fornecedores)),
        n)

    # Fornecedores: busca por código 
    lista_f = copias(forn)
    e_f = ERP()
    for f in forn:
        e_f.registrar_fornecedor(dict(f))

    def forn_busca_v2(lista):
        return sum(buscar2(lista, "codigo", x) != -1 for x in q)

    def forn_busca_v3(e):
        return sum(e.fornecedores.buscar(x) is not None for x in q)

    registrar(
        "forn_busca",
        medir(forn_busca_v2, lambda: lista_f),
        medir(forn_busca_v3, lambda: e_f),
        sum(1 for x in q if x in existentes))

    return saidas


# SAÍDA: TABELA, CSV E GRÁFICOS
def fmt_tempo(s):
    if s >= 1:
        return f"{s:.3f} s"
    if s >= 1e-3:
        return f"{s * 1e3:.3f} ms"
    return f"{s * 1e6:.1f} µs"


CAMPOS = ["cenario", "n", "operacao", "repeticoes",
          "v2_media_s", "v2_desvio_s", "v3_media_s", "v3_desvio_s", "speedup"]


def salvar_csv(linhas, pasta):
    caminho = pasta / "resultados_benchmark.csv"
    with open(caminho, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        w.writeheader()
        for l in linhas:
            w.writerow({**l,
                        "v2_media_s": f"{l['v2_media_s']:.9f}", "v2_desvio_s": f"{l['v2_desvio_s']:.9f}",
                        "v3_media_s": f"{l['v3_media_s']:.9f}", "v3_desvio_s": f"{l['v3_desvio_s']:.9f}",
                        "speedup": f"{l['speedup']:.2f}"})
    return caminho


def gerar_graficos(linhas, pasta):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib não instalado: gráficos não gerados (pip install matplotlib).")
        return []

    gerados = []

    def eixo_n(ax):
        ax.set_xscale("log")
        ax.set_xticks(TAMANHOS)
        ax.set_xticklabels([str(n) for n in TAMANHOS])
        ax.minorticks_off()
        ax.set_xlabel("n (itens)")
        ax.grid(True, which="both", alpha=0.3)

    # Um gráfico por operação: tempo médio (com desvio) em cada cenário
    for op, rotulo in ROTULOS.items():
        fig, eixos = plt.subplots(1, len(CENARIOS), figsize=(15, 4.3), sharey=True)
        for ax, cenario in zip(eixos, CENARIOS):
            ls = [l for l in linhas if l["operacao"] == op and l["cenario"] == cenario]
            ns = [l["n"] for l in ls]
            ax.errorbar(ns, [l["v2_media_s"] for l in ls], yerr=[l["v2_desvio_s"] for l in ls],
                        marker="o", capsize=3, label="v2 (listas)")
            ax.errorbar(ns, [l["v3_media_s"] for l in ls], yerr=[l["v3_desvio_s"] for l in ls],
                        marker="s", capsize=3, label="v3 (otimizada)")
            ax.set_yscale("log")
            ax.set_title(f"Entrada {cenario}")
            eixo_n(ax)
        eixos[0].set_ylabel("tempo médio (s)")
        eixos[0].legend()
        fig.suptitle(f"{rotulo}: v2 x v3 (média de {REPETICOES} repetições, ± desvio-padrão)")
        fig.tight_layout()
        caminho = pasta / f"grafico_{op}.png"
        fig.savefig(caminho, dpi=200)
        plt.close(fig)
        gerados.append(caminho)

    # Resumo: speedup (v2 / v3) de todas as operações; acima de 1 = v3 mais rápida
    fig, eixos = plt.subplots(1, len(CENARIOS), figsize=(16, 5.6), sharey=True)
    for ax, cenario in zip(eixos, CENARIOS):
        for op, rotulo in ROTULOS.items():
            ls = [l for l in linhas if l["operacao"] == op and l["cenario"] == cenario]
            ax.plot([l["n"] for l in ls], [l["speedup"] for l in ls], marker="o", label=rotulo)
        ax.axhline(1, color="gray", linestyle="--", linewidth=1)
        ax.set_yscale("log")
        ax.set_title(f"Entrada {cenario}")
        eixo_n(ax)
    eixos[0].set_ylabel("speedup (tempo v2 / tempo v3)")
    handles, rotulos = eixos[0].get_legend_handles_labels()
    fig.legend(handles, rotulos, loc="lower center", ncol=5, fontsize=8)
    fig.suptitle("Ganho da v3 sobre a v2 (acima da linha tracejada = v3 mais rápida)")
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    caminho = pasta / "grafico_speedup.png"
    fig.savefig(caminho, dpi=200)
    plt.close(fig)
    gerados.append(caminho)

    return gerados


# PROGRAMA PRINCIPAL
def main():
    aqui = Path(__file__).resolve().parent
    p_base = Path(sys.argv[1]) if len(sys.argv) > 1 else aqui / "v2.py"
    p_opt = Path(sys.argv[2]) if len(sys.argv) > 2 else aqui / "v3.py"

    for p in (p_base, p_opt):
        if not p.exists():
            sys.exit(f"Arquivo não encontrado: {p}")

    base = carregar_base(p_base)
    opt = carregar_otimizado(p_opt)

    faltando = [f"v2: {nome}" for nome in ("lista_insumos", "fila", "buscar", "ordenar",
                                           "gerar_pedidos", "atender_pedido")
                if nome not in base]
    faltando += [f"v3: {nome}" for nome in ("ERP", "merge_sort") if nome not in opt]
    if faltando:
        sys.exit("Não encontrei: " + ", ".join(faltando))

    pasta = aqui / PASTA_SAIDA
    pasta.mkdir(exist_ok=True)

    print("MODO:", "TESTE RÁPIDO (não usar no relatório)" if MODO_TESTE else "RESULTADOS DEFINITIVOS")
    print("Observação: bibliotecas prontas (sorted/set/dict) são usadas somente na validação do benchmark.")
    linhas = []
    print(f"{'cenário':<12}{'n':>7}  {'operação':<16}{'v2':>14}{'v3':>14}{'speedup':>10}")

    for cenario in CENARIOS:
        for n in TAMANHOS:
            d = dados(n, cenario)
            q = consultas(d)
            rm = remocoes(d)

            for op, (mb, sb, _), (mo, so, _) in principal(base, opt, d, q, rm):
                speedup = mb / mo if mo > 0 else float("inf")
                linhas.append({"cenario": cenario, "n": n, "operacao": op,
                               "repeticoes": REPETICOES,
                               "v2_media_s": mb, "v2_desvio_s": sb,
                               "v3_media_s": mo, "v3_desvio_s": so,
                               "speedup": speedup})
                print(f"{cenario:<12}{n:>7}  {op:<16}{fmt_tempo(mb):>14}{fmt_tempo(mo):>14}{speedup:>9.2f}x",
                      flush=True)

    print(f"\nCSV: {salvar_csv(linhas, pasta)}")
    for g in gerar_graficos(linhas, pasta):
        print(f"Gráfico: {g}")


if __name__ == "__main__":
    main()