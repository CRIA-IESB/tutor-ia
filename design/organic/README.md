# Tutor — Design System IESB

Design system do Tutor (CRIA / IESB), alinhado à identidade visual institucional do IESB. A interface utiliza vermelho como cor de destaque, vinho na navegação, superfícies brancas, tons neutros e tipografia Inter.

> **Status:** em adaptação. As telas estão sendo atualizadas individualmente para adotar a identidade visual do IESB, mantendo a estrutura e os componentes existentes do projeto. A biblioteca Organic continua sendo utilizada como base de estilos.

## Como usar

O projeto utiliza CSS para a apresentação visual, sem exigir uma nova biblioteca JavaScript para os estilos.

As telas carregam a biblioteca existente:

```html
<link rel="stylesheet" href="ds/organic/components/bundle.css">
```

As personalizações da identidade visual do IESB são aplicadas nos arquivos das telas, dentro do bloco `<style>` do `<helmet>`.

A fonte utilizada é Inter, disponibilizada pelo Google Fonts:

```html
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
```

Para personalizar uma tela:

1. Preserve a estrutura HTML e os componentes existentes.
2. Utilize as classes disponíveis na biblioteca Organic quando forem compatíveis.
3. Aplique as cores, fontes, bordas e demais ajustes visuais da identidade IESB.
4. Preserve os comportamentos, as interações e a lógica implementada em cada tela.

**Importante:** não é necessário criar outra pasta `components` nem substituir a biblioteca Organic. A pasta existente deve ser mantida.

## Conteúdo e voz

O Tutor atende alunos de diferentes cursos do IESB. A interface deve ser simples, acessível e compreensível, tanto para estudantes quanto para professores.

- **Português do Brasil e frases curtas.** Utilize uma linguagem clara e trate o usuário por "você".
  - Sim: "Você usou as 10 interações de hoje. Amanhã você recebe novas."
  - Não: "Limite de requisições diárias excedido."
- **Transparência nas respostas.** Sempre que possível, indique as fontes utilizadas. Quando o material não cobrir uma pergunta, o Tutor deve informar isso com clareza, sem inventar informações.
- **Acolhedor, mas profissional.** Evite gírias, excesso de exclamações e emojis na interface.
- **Linguagem familiar.** Prefira termos como "material", "turma" e "conversa", evitando termos técnicos de implementação na interface.

## Fundamentos visuais

### Cores

A paleta utiliza as cores institucionais do IESB como referência.

| Papel | Token / cor | Onde utilizar |
|---|---|---|
| Fundo | `#F7F7F8` | Fundo geral das páginas |
| Superfície | `#FFFFFF` | Cartões, painéis, campos e áreas de conteúdo |
| Texto principal | `#1D1D1B` | Títulos e textos principais |
| Texto secundário | `#626366` / `#808285` | Descrições, legendas e informações auxiliares |
| Vermelho institucional | `#D92936` | Botões primários, destaques e elementos ativos |
| Vermelho escuro | `#A31A26` | Links, textos de destaque e estados de interação |
| Vinho | `#66121F` | Menu lateral e elementos de identidade |
| Cinza claro | `#F4F4F5` | Fundos secundários e áreas de agrupamento |
| Cinza de borda | `#D9D9DC` | Bordas, divisórias e separação de elementos |

**Regras de utilização:**

- O vermelho deve destacar ações importantes, sem dominar toda a interface.
- O vinho é utilizado principalmente na navegação lateral.
- O branco deve predominar nos cartões e áreas de conteúdo.
- Os tons de cinza organizam a hierarquia visual e facilitam a leitura.
- Utilize texto branco sobre fundos escuros, como vinho e vermelho, garantindo contraste adequado.
- Evite utilizar muitas cores de destaque na mesma seção.

### Tipografia

- **Inter:** fonte principal da interface, utilizada em títulos, subtítulos, botões, campos e textos.
- Pesos disponíveis: 400 (regular), 500 (médio), 600 (semibold) e 700 (negrito).

Escala recomendada:

| Elemento | Tamanho |
|---|---:|
| Título principal | 32–34px |
| Título de seção | 19–22px |
| Texto principal | 14–16px |
| Texto auxiliar | 12–13px |
| Legendas | 11–12px |

Os títulos devem ter destaque sem comprometer a organização e a leitura da página.

### Espaçamento, cantos e sombras

- **Espaçamento:** utilize intervalos consistentes, preferencialmente múltiplos de 4px.
- **Cartões:** mantenha espaçamento interno confortável e separação clara entre seções.
- **Cantos:** utilize bordas arredondadas entre 8px e 18px, conforme o componente.
- **Sombras:** prefira sombras discretas para destacar cartões e painéis.
- **Consistência:** botões, campos, cartões e etiquetas devem manter padrões semelhantes entre as telas.

### Layout

- **Páginas do professor:** menu lateral vinho à esquerda e área principal em fundo neutro.
- **Páginas do aluno:** priorize uma navegação simples e uma área de conteúdo organizada.
- **Painéis laterais:** utilize superfícies claras e separação visual em relação ao conteúdo principal.
- **Telas estreitas:** reorganize colunas e painéis para evitar rolagem horizontal desnecessária.
- **Responsividade:** mantenha os elementos legíveis e os controles acessíveis em diferentes tamanhos de tela.

## Iconografia

- Utilize ícones de traço, preferencialmente no estilo Lucide.
- Mantenha espessura aproximada de 1,8px e `viewBox` de 24 × 24.
- Utilize tamanhos entre 15px e 20px, conforme a importância do elemento.
- Prefira ícones acompanhados de texto.
- Ícones decorativos devem utilizar `aria-hidden="true"`.
- Botões com ícones sem texto devem possuir `aria-label`.
- Evite emojis como substitutos de ícones funcionais.

## Componentes

A biblioteca existente `ds/organic/components/bundle.css` continua sendo utilizada como base. As telas podem combinar suas classes com estilos próprios para manter a identidade visual do IESB.

| Componente | Classes / elementos | Para quê |
|---|---|---|
| Button | `.btn`, `.btn-primary`, `.btn-secondary`, `.btn-ghost` | Ações e comandos |
| Field | `.field`, `.input` | Campos de texto e áreas de texto |
| Radio | `input[type="radio"]` | Escolha única |
| Checkbox | `input[type="checkbox"]` | Seleção de opções |
| Segmented | `.seg`, `.seg-opt` | Seleção de opções em linha |
| Card | `.card`, `.card-kicker`, `.card-title`, `.card-meta` | Agrupamento de informações |
| Tag | `.tag`, `.tag-accent`, `.tag-accent-2`, `.tag-neutral` | Situações e indicadores |
| Table | `.table` | Informações organizadas em colunas |
| Nav | `.sidebar`, `.sidebar-brand`, `.sidebar-link` | Navegação lateral |
| Message | `.msg-student`, `.msg-tutor` | Mensagens da conversa |
| Source | `.source-card`, `.source-where`, `.cite` | Exibição das fontes das respostas |

Os estilos podem ser complementados dentro de cada tela, sem alterar desnecessariamente os arquivos originais da biblioteca.

## Organização dos estilos

Atualmente, as personalizações visuais estão aplicadas nos próprios arquivos da pasta `telas/`, dentro dos blocos `<style>`.

Exemplo da estrutura:

```text
Tutor/
├── ds/
│   └── organic/
│       └── components/
│           └── bundle.css
├── telas/
│   ├── Inicio.dc.html
│   ├── Chat.dc.html
│   ├── ConfigurarTutor.dc.html
│   ├── Relatorios.dc.html
│   └── ...
└── README.md
```

A biblioteca Organic deve ser preservada como dependência visual do projeto.

**Evolução futura:** quando as telas estiverem estabilizadas, os estilos compartilhados poderão ser centralizados em um arquivo como `telas/iesb-theme.css`. Isso permitirá reutilizar cores, fontes, botões e padrões de componentes sem repetir as mesmas regras em cada tela.

## Boas práticas

1. Manter a identidade visual consistente em todas as telas.
2. Reutilizar os componentes existentes sempre que possível.
3. Evitar alterações desnecessárias na biblioteca Organic.
4. Preservar a lógica JavaScript e os comportamentos dos componentes.
5. Não criar funcionalidades novas apenas durante ajustes visuais.
6. Garantir contraste adequado entre texto e fundo.
7. Manter a responsividade em diferentes resoluções.
8. Testar cada tela no navegador após modificar seu código.
9. Utilizar nomes de classes claros e evitar duplicação excessiva de CSS.
10. Centralizar estilos compartilhados quando a identidade visual estiver consolidada.