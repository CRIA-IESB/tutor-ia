# Dialog

Janela de confirmação sobre um fundo escurecido, para decisões que não dá para desfazer com um clique.

## Estrutura

`.dialog-backdrop` (fundo) › `.dialog` com `role="dialog"` › `.dialog-title`, `.dialog-body`, `.dialog-actions`.

## Regras

- Título como pergunta ("Publicar as novas regras?") e corpo dizendo a consequência.
- Ação principal à direita, como `.btn-primary`; a outra como `.btn-ghost`.
- O foco entra no diálogo ao abrir, `Esc` fecha e o foco volta para quem abriu.
- Não use para avisos que não pedem decisão: para isso, use um bloco na própria tela.
