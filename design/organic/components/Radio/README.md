# Radio

Botão de opção redondo para escolher um item de uma lista curta.

## Estrutura

```html
<label class="radio"><input type="radio" name="grupo"><span class="dot"></span>Texto</label>
```

O `<input>` real fica escondido e o `.dot` desenha o estado; o teclado e os leitores de tela continuam funcionando.

## Regras

- Agrupe com `role="radiogroup"` e um `aria-label`, ou com `<fieldset>` e `<legend>`.
- Marcado em oliva (`color-accent-2-700`): a terracota fica para ações.
- Mais de cinco opções ou texto longo: use cartões selecionáveis.
