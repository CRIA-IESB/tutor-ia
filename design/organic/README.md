# Organic

Design system do Tutor (CRIA / IESB): creme, terracota e oliva, cantos macios e títulos com personalidade.

> **Status:** provisório. Nasceu do arquivo *Telastuto.html* (desenho de telas v1) e vale até a TI do IESB enviar o manual da marca (item 56 do documento de respostas). Quando ele chegar, trocamos as cores e as fontes em `tokens.json`, e as telas acompanham.

## Como usar

É um sistema de **CSS puro**, sem JavaScript:

1. carregue `tokens.css` (gerado a partir de `tokens.json`) e depois `components/bundle.css`;
2. carregue as fontes do Google: `https://fonts.googleapis.com/css2?family=Caprasimo&family=Figtree:wght@400;600;700&display=swap` (o `bundle.css` já importa esse endereço);
3. use as classes dos componentes (`.btn`, `.card`, `.tag`…) ou as variáveis (`var(--color-accent)`, `var(--radius-pill)`…) em estilos próprios.

Os nomes das variáveis são os mesmos do arquivo original: uma tela feita com o CSS do *Telastuto* funciona com este sistema sem mudanças.

## Conteúdo e voz

O Tutor fala com alunos de qualquer curso, de Engenharia a Medicina e Arquitetura (item 6). A interface tem que ser simples, porque o suporte em produção é da TI (item 40).

- **Português do Brasil, frases curtas, "você".** Diga o que aconteceu e o próximo passo.
  - Sim: "Você usou as 10 interações de hoje. Amanhã você recebe novas."
  - Não: "Limite de requisições diárias excedido."
- **Sempre diga de onde veio a resposta.** Cada resposta mostra as fontes; quando o material não cobre a pergunta, o Tutor diz isso com clareza e não inventa.
- **Acolhedor, não infantil.** Nada de exclamações em excesso, gírias ou emoji na interface.
- **Nomes de coisas, não de sistemas.** "Material", "turma", "conversa"; nunca "chunk", "índice" ou "embedding" na tela.

## Fundamentos visuais

### Cores

| Papel | Token | Onde |
|---|---|---|
| Fundo | `color-bg` (creme) | Fundo de todas as páginas |
| Superfície | `color-surface` | Cartões, painéis laterais, campos, barra superior |
| Tinta | `color-text` | Texto principal e texto sobre a terracota |
| Marca | `color-accent` (terracota) | Botão primário, segmento ativo, foco |
| Apoio | `color-accent-2` (oliva) | Menu lateral (`-800`), estados de sucesso (`-100`) |
| Divisória | `color-divider` | Linhas e borda de botões secundários |

Cada cor tem uma escala de 100 a 900 (`color-neutral-*`, `color-accent-*`, `color-accent-2-*`), gerada no mesmo eixo de luminosidade: o passo 700 de qualquer família tem o mesmo peso visual.

**Regras de contraste** (o documento pede alto contraste na V1, item 57):

- Sobre `color-accent`, o texto é **sempre** `color-text` (4,5:1). Texto creme sobre terracota dá 3:1 e não passa.
- Terracota como cor de texto ou de link é `color-accent-700` (5,7:1).
- Texto secundário é `color-neutral-700`. `color-neutral-600` e mais claros nunca vão em texto pequeno.
- Menu lateral: fundo `color-accent-2-800`, texto `color-accent-2-200` (8:1), item ativo `color-accent-2-700` com texto branco (6,4:1).
- Campos, rádios e segmentados têm borda `color-neutral-600` (3,6:1). `color-divider` é só decorativa.

### Tipografia

- **Caprasimo** nos títulos e nos botões: arredondada, pesada, dá o tom amigável. Peso único (400).
- **Figtree** no texto: humanista e legível em tamanhos pequenos. Pesos 400, 600 e 700.

Escala: título 42 · 32 · 25 · 20px; texto 15px (corpo), 13px (apoio), 12px (rótulos), 11px (legendas, o mínimo da interface). Sobretítulos usam 10px em caixa alta com espaçamento de 0,1em, sempre em `color-accent-700`.

### Espaço, cantos e sombras

- **Espaço:** passo base de 4,4px (`space-1` a `space-8`). Painéis usam `space-6`; margens de página, `space-8`.
- **Cantos:** tudo é macio. Controles pequenos (botões, etiquetas, campos de uma linha, segmentados, itens do menu) são pílulas (`radius-pill`). Cartões e diálogos usam `radius-lg` × 1,15; bolhas e avisos, `radius-md`; trechos citados, `radius-sm`.
- **Sombras:** suaves e quentes, tingidas pela tinta (`shadow-sm` em cartões, `shadow-lg` em diálogos). Nada de sombra preta pura.

### Layout

- Páginas do professor e da administração: **menu lateral oliva** à esquerda e conteúdo no creme.
- Chat do aluno: **barra superior** na superfície, conversa à esquerda e o painel **"Fontes desta resposta"** à direita.
- Em telas estreitas, o menu e o painel de fontes vão para baixo do conteúdo. Toque mínimo de 44px.

## Iconografia

- Ícones de **traço**: 1,8px, `viewBox` 24, pontas e cantos arredondados, cor `currentColor`. O estilo é o do Lucide.
- Tamanhos de 15 a 20px, sempre ao lado de um texto. Ícone sozinho só em botão com `aria-label`.
- Ícones decorativos levam `aria-hidden="true"`.
- **Sem emoji** na interface.
- **Logo:** ainda não existe. Até o manual da marca, a identidade é um círculo `color-accent-500` (ou `-400` sobre o menu lateral) seguido da palavra "Tutor" em Caprasimo. O nome é configurável (item 60).

## Componentes

| Componente | Classes | Para quê |
|---|---|---|
| Button | `.btn` + `.btn-primary` · `.btn-secondary` · `.btn-ghost` · `.btn-icon` · `.btn-block` | Ações |
| Field | `.field`, `.input` | Campos de texto e áreas de texto |
| Radio | `.radio`, `.dot` | Escolha única em lista |
| Segmented | `.seg`, `.seg-opt` | Escolha única em linha (ex.: modo do tutor) |
| Card | `.card`, `.card-kicker`, `.card-title`, `.card-body`, `.card-meta`, `.elev-*` | Agrupar conteúdo |
| Tag | `.tag` + `.tag-accent` · `.tag-accent-2` · `.tag-neutral` · `.tag-outline` | Situação e filtros |
| Table | `.table` | Listas com colunas |
| Dialog | `.dialog-backdrop`, `.dialog` | Confirmações |
| Nav | `.nav`, `.nav-brand` | Barra superior |
| Sidebar | `.sidebar`, `.sidebar-brand`, `.sidebar-link` | Menu lateral do professor e da administração |
| Message | `.msg-student`, `.msg-tutor`, `.cite`, `.source-card`, `.notice` | Conversa com o tutor e citações |

## Ajustes em relação ao arquivo original

Feitos para cumprir a acessibilidade da V1, sem mudar o visual:

1. Botão primário e segmento ativo: texto `color-text` no lugar do creme (3:1 → 4,5:1).
2. Links, botão fantasma, etiqueta com contorno e sobretítulos: `color-accent-700` no lugar de `color-accent`.
3. Textos secundários feitos com transparência viraram `color-neutral-700`.
4. Borda de campos, rádios e segmentados: `color-neutral-600` no lugar da divisória (3,6:1).
5. Botões com altura mínima de 44px (alvo de toque).
