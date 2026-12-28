"""Gera mensagens fictícias de clientes de uma loja e os rótulos da avaliadora fictícia.

Rodar de novo produz exatamente os mesmos arquivos (semente fixa).
"""
import csv
import itertools
import random
from pathlib import Path

PASTA = Path(__file__).parent
CATEGORIAS = ["Reclamação", "Dúvida", "Elogio", "Cancelamento"]
PRODUTOS = ["fone", "teclado", "mochila", "luminária", "cafeteira", "tênis", "relógio", "cadeira"]
MODELOS = {
    "Reclamação": [
        "O pedido do item {p} está atrasado e ninguém responde.",
        "Recebi {p} com defeito e quero uma solução.",
        "Produto {p}: veio diferente da foto do site.",
        "Já é a segunda vez que tenho problema com {p}.",
        "A caixa chegou aberta. Item: {p}.",
        "Paguei frete rápido e levou duas semanas. Item: {p}.",
        "Ótimo, mais um dia sem receber o pedido. Parabéns pela demora. Item: {p}.",
    ],
    "Dúvida": [
        "Qual é o prazo de entrega para {p}?",
        "Item {p}: tem garantia de quanto tempo?",
        "Vocês têm {p} em outra cor?",
        "Como faço para trocar o tamanho? Item: {p}.",
        "Posso retirar {p} na loja?",
        "Se eu desistir da compra, como funciona a devolução? Item: {p}.",
    ],
    "Elogio": [
        "Chegou antes do prazo, adorei! Item: {p}.",
        "Produto {p}: qualidade excelente, recomendo.",
        "O atendimento resolveu tudo em minutos. Pedido: {p}.",
        "Segunda compra de {p} e continuo satisfeito.",
        "Embalagem caprichada. Item: {p}.",
        "Demorou um pouco, mas valeu a espera. Item: {p}.",
    ],
    "Cancelamento": [
        "Quero cancelar a compra. Item: {p}.",
        "Não preciso mais de {p}, podem estornar?",
        "Comprei {p} por engano, cancelem por favor.",
        "Desisti da compra porque achei mais barato. Item: {p}.",
        "Cancelem o pedido, o prazo não me atende. Item: {p}.",
        "Como cancelo o pedido de {p}? Não quero mais.",
    ],
}
QTD_MENSAGENS = 200
QTD_ANA = 40
ERROS_ANA = 6  # rótulos trocados de propósito, para existir divergência


def gerar():
    sorteio = random.Random(42)
    todas = [
        (modelo.format(p=produto), categoria)
        for categoria in CATEGORIAS
        for modelo, produto in itertools.product(MODELOS[categoria], PRODUTOS)
    ]
    escolhidas = sorteio.sample(todas, QTD_MENSAGENS)
    canais = ["App", "Site", "WhatsApp"]
    mensagens = [
        {"id_mensagem": i, "canal": sorteio.choice(canais), "texto": texto}
        for i, (texto, _) in enumerate(escolhidas, 1)
    ]
    trocados = set(sorteio.sample(range(1, QTD_ANA + 1), ERROS_ANA))
    rotulos = []
    for i, (_, categoria) in enumerate(escolhidas[:QTD_ANA], 1):
        if i in trocados:
            categoria = sorteio.choice([c for c in CATEGORIAS if c != categoria])
        rotulos.append({"id_mensagem": i, "pessoa": "ana.ficticia", "categoria": categoria})
    gabarito = {i: c for i, (_, c) in enumerate(escolhidas, 1)}
    return mensagens, rotulos, gabarito


def gravar(nome, linhas):
    with open(PASTA / nome, "w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=list(linhas[0]), lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(linhas)


if __name__ == "__main__":
    mensagens, rotulos, _ = gerar()
    gravar("mensagens.csv", mensagens)
    gravar("rotulos_ana.csv", rotulos)
    print(f"{len(mensagens)} mensagens e {len(rotulos)} rótulos gravados")
