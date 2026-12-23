# Aula 1 - Variáveis e tipos

Material fictício, escrito para os testes do Tutor. Os exemplos usam a linguagem Python.

Objetivos da aula: entender o que é um algoritmo, o que é uma variável e quais são os tipos básicos de dados.

## O que é um algoritmo

Algoritmo é uma sequência finita de passos, claros e ordenados, que resolve um problema. Uma receita de bolo é um algoritmo: tem os ingredientes (a entrada), o modo de preparo (o processamento) e o bolo pronto (a saída).

Um programa é um algoritmo escrito em uma linguagem de programação.

## Variáveis

Variável é um espaço na memória do computador, com um nome, que guarda um valor. O valor pode mudar durante a execução do programa.

A atribuição guarda um valor na variável. Em Python, usa-se o sinal de igual:

    idade = 20
    nome = "Ana"

O sinal de igual, na atribuição, não significa igualdade matemática. Ele significa "a variável à esquerda recebe o valor à direita".

## Nomes de variáveis

O nome de uma variável começa com letra ou sublinhado, não pode ter espaços e não pode ser uma palavra reservada da linguagem. Python diferencia maiúsculas de minúsculas: nota e Nota são variáveis diferentes.

Bons nomes dizem o que a variável guarda: media_final é melhor que m.

## Tipos básicos

Inteiro (int): números sem parte decimal. Exemplos: 7, -3, 2026.

Real (float): números com parte decimal. Exemplos: 3.14, -0.5, 10.0.

Texto (str): sequência de caracteres entre aspas. Exemplos: "Ana", "Rua 10".

Lógico (bool): só tem dois valores, True (verdadeiro) e False (falso).

A função type mostra o tipo de um valor. Por exemplo, type(7) devolve int.

## Conversão de tipos

A função input sempre devolve texto. Para fazer contas com o que o usuário digitou, é preciso converter:

    idade = int(input("Qual é a sua idade? "))
    altura = float(input("Qual é a sua altura? "))

As funções int, float e str convertem um valor para inteiro, real e texto.

## Operadores

Aritméticos: soma (+), subtração (-), multiplicação (*), divisão (/), divisão inteira (//), resto da divisão (%) e potência (**).

Exemplos: 7 / 2 resulta em 3.5, 7 // 2 resulta em 3 e 7 % 2 resulta em 1.

Relacionais: igual (==), diferente (!=), maior (>), menor (<), maior ou igual (>=) e menor ou igual (<=). O resultado de uma comparação é um valor lógico.

Lógicos: and (e), or (ou) e not (não).

## Exemplo completo: média de duas notas

    nota1 = float(input("Primeira nota: "))
    nota2 = float(input("Segunda nota: "))
    media = (nota1 + nota2) / 2
    print("Média:", media)

Entrada: as duas notas. Processamento: a soma dividida por dois. Saída: a média.
