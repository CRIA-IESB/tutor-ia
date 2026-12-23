# Apostila - Probabilidade

Material fictício, escrito para os testes do Tutor.

## Conceitos iniciais

Experimento aleatório é aquele cujo resultado não pode ser previsto com certeza, mesmo repetido nas mesmas condições. Exemplo: lançar um dado.

Espaço amostral é o conjunto de todos os resultados possíveis do experimento. No lançamento de um dado, o espaço amostral é {1, 2, 3, 4, 5, 6}.

Evento é qualquer subconjunto do espaço amostral. Exemplo: sair número par, que é o evento {2, 4, 6}.

## Probabilidade clássica

Quando todos os resultados têm a mesma chance, a probabilidade de um evento A é o número de casos favoráveis dividido pelo número de casos possíveis.

Exemplo: a probabilidade de sair número par em um dado é 3 / 6 = 1/2.

## Propriedades

A probabilidade de qualquer evento fica entre 0 e 1. A probabilidade do espaço amostral inteiro é 1.

A probabilidade do evento complementar, ou seja, de A não acontecer, é 1 menos a probabilidade de A.

## Regra da soma

A probabilidade de acontecer A ou B é a probabilidade de A, mais a probabilidade de B, menos a probabilidade de A e B acontecerem juntos.

Eventos mutuamente exclusivos não podem acontecer ao mesmo tempo. Nesse caso, a probabilidade de A ou B é só a soma das duas probabilidades.

Exemplo: em um baralho de 52 cartas, a probabilidade de tirar um rei ou uma carta de copas é 4/52 + 13/52 - 1/52 = 16/52 = 4/13. O rei de copas é subtraído porque foi contado duas vezes.

## Probabilidade condicional

A probabilidade de A dado B é a probabilidade de A acontecer sabendo que B aconteceu. Calcula-se dividindo a probabilidade de A e B juntos pela probabilidade de B.

Exemplo: em um dado, a probabilidade de ter saído 6 sabendo que saiu número par é 1/3, porque entre os três resultados pares só um é o 6.

## Eventos independentes e regra do produto

Dois eventos são independentes quando um não muda a probabilidade do outro. Nesse caso, a probabilidade de os dois acontecerem é o produto das duas probabilidades.

Exemplo: no lançamento de duas moedas, a probabilidade de saírem duas caras é 1/2 vezes 1/2 = 1/4.

## Teorema de Bayes

O teorema de Bayes inverte uma probabilidade condicional: a probabilidade de A dado B é a probabilidade de B dado A, vezes a probabilidade de A, dividida pela probabilidade de B.

Exemplo: uma doença atinge 1% da população. O teste dá positivo em 90% dos doentes e em 5% dos sadios. A probabilidade de um teste dar positivo é 0,90 vezes 0,01 mais 0,05 vezes 0,99, que dá 0,0585. A probabilidade de a pessoa estar doente, dado que o teste deu positivo, é 0,009 / 0,0585, aproximadamente 15,4%.

O resultado é baixo porque a doença é rara: a maior parte dos testes positivos vem das pessoas sadias, que são muito mais numerosas.
