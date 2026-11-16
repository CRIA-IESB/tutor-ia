# Segmented

Controle segmentado em pílula para trocar entre poucas opções na mesma linha, como o modo do tutor.

## Estrutura

```html
<div class="seg" role="radiogroup" aria-label="Modo do tutor">
  <label class="seg-opt"><input type="radio" name="modo" checked>Socrático</label>
  <label class="seg-opt"><input type="radio" name="modo">Avaliador</label>
</div>
```

## Regras

- De duas a quatro opções, com rótulos de uma ou duas palavras.
- A opção ativa fica terracota com texto `color-text`.
- Explique a opção escolhida num texto curto ao lado (ex.: "Guia com perguntas, sem entregar a resposta pronta").
- Em telas estreitas, as opções quebram de linha.
