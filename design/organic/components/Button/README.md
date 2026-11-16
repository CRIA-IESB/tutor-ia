# Button

Botões em pílula, com texto em Caprasimo, para as ações da tela.

## Variantes

| Classe | Quando |
|---|---|
| `.btn .btn-primary` | A ação principal da tela. Uma por área. |
| `.btn .btn-secondary` | Ações de apoio ao lado da principal. |
| `.btn .btn-ghost` | Ações discretas ou destrutivas leves ("Desativar", "Cancelar"). |
| `.btn .btn-icon` | Só ícone (anexar, microfone). Exige `aria-label`. |
| `.btn-block` | Ocupa a largura toda (celular, painéis estreitos). |

## Regras

- O texto do primário é sempre `color-text`, nunca creme: creme sobre terracota dá 3:1.
- Desativado: atributo `disabled` (ou `aria-disabled="true"` em links). Fica em `color-neutral-300`.
- Altura mínima de 44px, para o toque no celular.
- Use `<button>` para ações e `<a class="btn">` para navegação.
- Verbo no infinitivo e curto: "Começar", "Enviar", "Aprovar".
