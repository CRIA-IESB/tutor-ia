# Field

Campo de texto em pílula (uma linha) ou com cantos `radius-md` (área de texto), sempre com rótulo.

## Estrutura

```html
<div class="field">
  <label for="turma">Código da turma</label>
  <input id="turma" class="input">
</div>
```

`textarea.input` vira área de texto: 90px de altura mínima, redimensiona na vertical.

## Regras

- Todo campo tem `<label>` ligado pelo `for`. Placeholder é exemplo, nunca rótulo.
- A borda é `color-neutral-600` (3,6:1): o campo precisa ser visível sem depender da cor de fundo.
- Mensagem de erro logo abaixo do campo, em `color-accent-800`, dizendo como resolver.
