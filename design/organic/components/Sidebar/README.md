# Sidebar

Menu lateral oliva escuro, com itens em pílula, para as áreas do professor, da coordenação e da administração.

## Partes

| Classe | O quê |
|---|---|
| `.sidebar` | O contêiner (`color-accent-2-800`) |
| `.sidebar-brand` | Círculo da marca + "Tutor" |
| `.sidebar-links` | A lista de itens |
| `.sidebar-link` | Um item; o atual leva `aria-current="page"` |
| `.sidebar-count` | Contador à direita do item (ex.: avisos novos) |

## Regras

- Cinco ou seis itens, cada um com ícone de traço e uma ou duas palavras.
- Item atual em `color-accent-2-700` com texto branco; os demais em `color-accent-2-200`.
- Rodapé opcional com a pessoa logada (avatar `color-accent-2-400`).
- Numa página fluida, o menu é um item de `flex-wrap`: em telas estreitas, vai para cima do conteúdo.
