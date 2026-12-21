'use strict';
(() => {
  function initGlobalUI() {
    // 1. Injeta CSS crítico no final do <head> vencendo paginas.css e iesb.css
    if (!document.getElementById('iesb-global-override')) {
      const overrideCss = document.createElement('style');
      overrideCss.id = 'iesb-global-override';
      overrideCss.textContent = `
        html:not([data-theme="dark"]):not([data-theme="mono"]) body .app-layout .sidebar,
        html:not([data-theme="dark"]):not([data-theme="mono"]) body .app-layout aside.sidebar {
          background: #8B111E !important;
          background-color: #8B111E !important;
          background-image: none !important;
          color: #ffffff !important;
          border-right: 0 !important;
        }
        html[data-theme="dark"] body .app-layout .sidebar,
        html[data-theme="dark"] body .app-layout aside.sidebar {
          background: #1C1C1C !important;
          background-color: #1C1C1C !important;
          color: #D4D4D8 !important;
          border-right: 0 !important;
        }
        html[data-theme="mono"] body .app-layout .sidebar,
        html[data-theme="mono"] body .app-layout aside.sidebar {
          background: #F7E4E4 !important;
          background-color: #F7E4E4 !important;
          color: #4A0E17 !important;
          border-right: 1px solid #EED2D4 !important;
        }
        html:not([data-theme="mono"]) .sidebar .brand,
        html:not([data-theme="mono"]) .sidebar .nav-item,
        html:not([data-theme="mono"]) .sidebar .sidebar-bottom,
        html:not([data-theme="mono"]) .sidebar .sidebar-bottom small,
        html:not([data-theme="mono"]) .sidebar .sidebar-bottom button,
        html:not([data-theme="mono"]) .sidebar .logout {
          color: #ffffff !important;
        }
        html:not([data-theme="mono"]) .sidebar .nav-item.active {
          background: #D92936 !important;
          color: #ffffff !important;
        }
        html:not([data-theme="mono"]) .sidebar .nav-item img,
        html:not([data-theme="mono"]) .sidebar .nav-item svg {
          filter: brightness(0) invert(1) !important;
        }
        html body .app-layout .content,
        html body .app-layout main.content {
          flex: 1 1 auto !important;
          width: auto !important;
          max-width: none !important;
          margin: 0 !important;
        }
        html body .app-layout .content > .topbar,
        html body .app-layout main.content > header.topbar {
          width: calc(100% + 80px) !important;
          max-width: none !important;
          margin-left: -40px !important;
          margin-right: -40px !important;
        }
        .game-area, .game-banner, .prototype-disclaimer {
          display: none !important;
        }
      `;
      document.head.appendChild(overrideCss);
    }

    // 2. Ajusta o menu lateral (caso o PHP ainda renderize Simulados ou falte Minhas dúvidas)
    const sidebarMenu = document.querySelector('.sidebar-menu');
    if (sidebarMenu) {
      sidebarMenu.querySelectorAll('.nav-item, a').forEach((item) => {
        const label = (item.textContent || '').trim().toLowerCase();
        const href = (item.getAttribute('href') || '').toLowerCase();
        if (label === 'ranking' || label === 'simulados' || href.includes('ranking') || href.includes('simulado')) {
          item.remove();
        }
      });

      const hasDuvidas = Array.from(sidebarMenu.querySelectorAll('a')).some((a) =>
        (a.getAttribute('href') || '').includes('duvidas') || (a.textContent || '').toLowerCase().includes('dúvidas')
      );
      if (!hasDuvidas) {
        const duvidasLink = document.createElement('a');
        duvidasLink.href = 'duvidas.php';
        duvidasLink.className = 'nav-item';
        duvidasLink.innerHTML = `<img src="assets/icons/question.svg" alt="">Minhas dúvidas`;
        const desempenhoItem = Array.from(sidebarMenu.children).find((el) =>
          (el.textContent || '').trim().toLowerCase().includes('desempenho')
        );
        if (desempenhoItem) sidebarMenu.insertBefore(duvidasLink, desempenhoItem);
        else sidebarMenu.appendChild(duvidasLink);
      }
    }
    document.querySelectorAll('.game-area, .game-banner, .prototype-disclaimer').forEach((el) => el.remove());

    // 3. Favicon oficial IESB
    const faviconSvg = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%238B111E'/%3E%3Cpath d='M7 9h5a4 4 0 0 1 4 4v11a3 3 0 0 0-3-3H7zM25 9h-5a4 4 0 0 0-4 4v11a3 3 0 0 1 3-3h6z' fill='none' stroke='%23ffffff' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E";
    let linkIcon = document.querySelector("link[rel*='icon']");
    if (!linkIcon) {
      linkIcon = document.createElement('link');
      linkIcon.rel = 'icon';
      document.head.appendChild(linkIcon);
    }
    linkIcon.type = 'image/svg+xml';
    linkIcon.href = faviconSvg;

    // 4. Seletor de Disciplina no cabeçalho com bullet setinha (▾) e dropdown
    const DISCIPLINAS = [
      { id: 'redes', nome: 'Redes de Computadores', turma: 'Turma A', codigo: 'ENGCD202' },
      { id: 'calc1', nome: 'Cálculo 1', turma: 'Turma A', codigo: 'MAT101' },
      { id: 'calc2', nome: 'Cálculo 2', turma: 'Turma A', codigo: 'MAT102' }
    ];

    function setupDisciplineSelector() {
      const crumb = document.querySelector('.topbar .crumb');
      if (!crumb || crumb.closest('.crumb-wrapper')) return;

      const savedDiscId = localStorage.getItem('tutor_disciplina_id');
      const savedDisc = DISCIPLINAS.find((d) => d.id === savedDiscId);
      if (savedDisc) {
        const strong = crumb.querySelector('strong');
        if (strong) strong.textContent = `${savedDisc.nome} · ${savedDisc.turma}`;
        const subTitle = document.querySelector('.page-title p');
        if (subTitle && subTitle.textContent.includes('Explore')) {
          subTitle.textContent = `Explore ${savedDisc.nome} com um tutor orientado ao seu objetivo de aprendizagem.`;
        }
      }

      const wrapper = document.createElement('div');
      wrapper.className = 'crumb-wrapper';
      crumb.parentNode.insertBefore(wrapper, crumb);
      wrapper.appendChild(crumb);

      if (!crumb.querySelector('.crumb-arrow')) {
        const arrow = document.createElement('span');
        arrow.className = 'crumb-arrow';
        arrow.textContent = '▾';
        crumb.appendChild(arrow);
      }

      const currentStrongText = (crumb.querySelector('strong')?.textContent || '').trim();
      const pop = document.createElement('div');
      pop.className = 'discipline-popover is-hidden';
      pop.innerHTML = `<div class="discipline-pop-title">SELECIONE A DISCIPLINA</div>`
        + DISCIPLINAS.map((d) => {
          const fullLabel = `${d.nome} · ${d.turma}`;
          const isCurrent = currentStrongText.includes(d.nome);
          return `<button type="button" class="discipline-option ${isCurrent ? 'active' : ''}" data-disc-id="${d.id}" data-disc-label="${fullLabel}" data-disc-nome="${d.nome}">
            <span>${d.nome}<small>${d.codigo} · ${d.turma}</small></span>
            <span>${isCurrent ? '✓' : ''}</span>
          </button>`;
        }).join('');
      wrapper.appendChild(pop);

      crumb.addEventListener('click', (e) => {
        e.stopPropagation();
        const willOpen = pop.classList.contains('is-hidden');
        pop.classList.toggle('is-hidden', !willOpen);
        wrapper.classList.toggle('is-open', willOpen);
      });

      pop.querySelectorAll('.discipline-option').forEach((btn) => {
        btn.addEventListener('click', () => {
          const discId = btn.dataset.discId;
          const discLabel = btn.dataset.discLabel;
          const discNome = btn.dataset.discNome;

          localStorage.setItem('tutor_disciplina_id', discId);
          const strong = crumb.querySelector('strong');
          if (strong) strong.textContent = discLabel;

          const subTitle = document.querySelector('.page-title p');
          if (subTitle && subTitle.textContent.includes('Explore')) {
            subTitle.textContent = `Explore ${discNome} com um tutor orientado ao seu objetivo de aprendizagem.`;
          }

          pop.querySelectorAll('.discipline-option').forEach((b) => {
            const active = b === btn;
            b.classList.toggle('active', active);
            b.lastElementChild.textContent = active ? '✓' : '';
          });

          pop.classList.add('is-hidden');
          wrapper.classList.remove('is-open');
        });
      });

      document.addEventListener('click', (e) => {
        if (!wrapper.contains(e.target)) {
          pop.classList.add('is-hidden');
          wrapper.classList.remove('is-open');
        }
      });
    }
    setupDisciplineSelector();

    // =====================================================================
    // 5. TELAS INTERNAS NO PADRÃO EXATO DO FIGMA (apontando para tutor.php)
    // =====================================================================
    function hideNativeMainContent() {
      const content = document.querySelector('.content');
      const topbar = content?.querySelector('.topbar');
      if (!content) return null;
      Array.from(content.children).forEach((el) => {
        if (el !== topbar && el.id !== 'profile-subviews-host') {
          el.classList.add('is-hidden');
        }
      });
      return content;
    }

    function renderBancoDeProvasFigma() {
      const h1Text = (document.querySelector('.content h1')?.textContent || '').trim().toLowerCase();
      const isProvas = location.pathname.includes('provas') || h1Text.includes('banco de provas');
      if (!isProvas) return;

      const content = hideNativeMainContent();
      if (!content || document.getElementById('figma-view-provas')) return;

      const sec = document.createElement('section');
      sec.id = 'figma-view-provas';
      sec.className = 'figma-page-wrap';
      sec.innerHTML = `
        <div class="figma-page-head">
          <div>
            <h1>Banco de provas antigas</h1>
            <p>Provas aprovadas pelo professor da sua turma. Elas alimentam o cartão "Treino pela prova" no chat. A prova que você envia já vale no seu treino logo após o envio.</p>
          </div>
          <button type="button" class="button-primary" id="btn-a5-enviar-prova">Enviar prova</button>
        </div>

        <div class="figma-filters-box">
          <div class="figma-field">
            <label for="a5-filtro-materia">Matéria</label>
            <select id="a5-filtro-materia">
              <option value="todas">Redes de Computadores</option>
              <option value="calc1">Cálculo 1</option>
              <option value="calc2">Cálculo 2</option>
            </select>
          </div>
          <div class="figma-field">
            <label for="a5-filtro-semestre">Semestre</label>
            <select id="a5-filtro-semestre">
              <option value="todos">Todos</option>
              <option value="2026.1">2026.1</option>
              <option value="2025.2">2025.2</option>
              <option value="2025.1">2025.1</option>
            </select>
          </div>
          <div class="figma-field">
            <label for="a5-filtro-busca">Buscar</label>
            <input id="a5-filtro-busca" type="text" placeholder="Assunto da prova">
          </div>
        </div>

        <div class="figma-table-card">
          <table class="figma-table" id="a5-tabela-provas">
            <thead>
              <tr>
                <th>Prova</th>
                <th>Matéria</th>
                <th>Semestre</th>
                <th>Enviada por</th>
                <th>Situação</th>
                <th>Ações</th>
              </tr>
            </thead>
            <tbody id="a5-tbody-provas">
              <tr data-semestre="2026.1">
                <td><strong>P1 — Sub-redes, desempenho de links e segurança</strong></td>
                <td>Redes de Computadores</td>
                <td>2026.1</td>
                <td>Professor da turma</td>
                <td><span class="figma-badge is-ok">Aprovada</span></td>
                <td><a href="tutor.php?objetivo=Treino+pela+prova&prova=P1" class="figma-action-link">Abrir</a></td>
              </tr>
              <tr data-semestre="2025.2">
                <td><strong>P2 — Cabeamento, endereçamento IPv4, CIDR e VLSM</strong></td>
                <td>Redes de Computadores</td>
                <td>2025.2</td>
                <td>Você</td>
                <td><span class="figma-badge is-ok">Aprovada · +20 pts</span></td>
                <td><a href="tutor.php?objetivo=Treino+pela+prova&prova=P2" class="figma-action-link">Abrir</a></td>
              </tr>
              <tr data-semestre="2025.2">
                <td><strong>Prova final — Redes de Computadores</strong></td>
                <td>Redes de Computadores</td>
                <td>2025.2</td>
                <td>Você</td>
                <td><span class="figma-badge is-warn">Em análise</span></td>
                <td><button type="button" class="figma-action-link" onclick="alert('Sua prova está em análise pelo professor da disciplina.')">Acompanhar</button></td>
              </tr>
              <tr data-semestre="2025.1">
                <td><strong>P1 — Camada física e enlace</strong></td>
                <td>Redes de Computadores</td>
                <td>2025.1</td>
                <td>Colega da turma</td>
                <td><span class="figma-badge is-bad">Reprovada</span></td>
                <td><button type="button" class="figma-action-link" onclick="alert('Motivo: arquivo digitalizado ilegível. Envie novamente em PDF nítido.')">Ver motivo</button></td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="figma-note-box">
          A prova que você envia vale no seu Treino pela prova logo após o envio. Para a turma, só depois da aprovação do professor. Provas aprovadas pontuam no seu desempenho.
        </div>
      `;
      content.appendChild(sec);

      const semSelect = document.getElementById('a5-filtro-semestre');
      const buscaInput = document.getElementById('a5-filtro-busca');
      const filtrar = () => {
        const sem = semSelect.value;
        const q = buscaInput.value.trim().toLowerCase();
        document.querySelectorAll('#a5-tbody-provas tr').forEach((tr) => {
          const okSem = sem === 'todos' || tr.dataset.semestre === sem;
          const okTxt = !q || tr.textContent.toLowerCase().includes(q);
          tr.hidden = !(okSem && okTxt);
        });
      };
      semSelect?.addEventListener('change', filtrar);
      buscaInput?.addEventListener('input', filtrar);

      document.getElementById('btn-a5-enviar-prova')?.addEventListener('click', () => {
        const modal = document.createElement('div');
        modal.className = 'figma-modal-backdrop';
        modal.innerHTML = `
          <div class="figma-modal">
            <h3>Enviar prova antiga (PDF)</h3>
            <p>Ela fica disponível imediatamente no seu Treino pela prova e vai para aprovação do professor da turma.</p>
            <div class="figma-field" style="margin-bottom:10px;">
              <label>Título da prova</label>
              <input id="modal-prova-titulo" type="text" placeholder="Ex.: P1 — Protocolos TCP/UDP">
            </div>
            <div class="figma-field" style="margin-bottom:12px;">
              <label>Semestre</label>
              <select id="modal-prova-sem">
                <option value="2026.1">2026.1</option>
                <option value="2025.2">2025.2</option>
              </select>
            </div>
            <div class="figma-field" style="margin-bottom:16px;">
              <label>Arquivo PDF</label>
              <input type="file" accept=".pdf">
            </div>
            <div style="display:flex;justify-content:flex-end;gap:8px;">
              <button type="button" class="button-outline" id="modal-prova-cancelar">Cancelar</button>
              <button type="button" class="button-primary" id="modal-prova-confirmar">Enviar prova</button>
            </div>
          </div>
        `;
        document.body.appendChild(modal);
        modal.querySelector('#modal-prova-cancelar').onclick = () => modal.remove();
        modal.querySelector('#modal-prova-confirmar').onclick = () => {
          const titulo = modal.querySelector('#modal-prova-titulo').value.trim() || 'Prova enviada pelo aluno';
          const sem = modal.querySelector('#modal-prova-sem').value;
          const tr = document.createElement('tr');
          tr.dataset.semestre = sem;
          tr.innerHTML = `
            <td><strong>${titulo}</strong></td>
            <td>Redes de Computadores</td>
            <td>${sem}</td>
            <td>Você</td>
            <td><span class="figma-badge is-warn">Em análise (disponível no seu treino)</span></td>
            <td><a href="tutor.php?objetivo=Treino+pela+prova&prova=P1" class="figma-action-link">Treinar agora</a></td>
          `;
          document.getElementById('a5-tbody-provas')?.prepend(tr);
          modal.remove();
        };
      });
    }

    function renderHistoricoFigma() {
      const h1Text = (document.querySelector('.content h1')?.textContent || '').trim().toLowerCase();
      const isHist = location.pathname.includes('historico') || h1Text.includes('histórico');
      if (!isHist) return;

      const content = hideNativeMainContent();
      if (!content || document.getElementById('figma-view-historico')) return;

      const sec = document.createElement('section');
      sec.id = 'figma-view-historico';
      sec.className = 'figma-page-wrap';
      sec.innerHTML = `
        <div class="figma-page-head">
          <div>
            <h1>Histórico de conversas</h1>
            <p>Retome uma sessão anterior do ponto onde você parou. Tudo fica salvo na sua conta institucional.</p>
          </div>
          <a href="tutor.php" class="button-primary">+ Nova conversa</a>
        </div>

        <div class="figma-filters-box is-2col">
          <div class="figma-field">
            <label for="a4-busca">Buscar por palavra-chave</label>
            <input id="a4-busca" type="text" placeholder="Ex.: sub-redes, cálculo de IP, camada de transporte...">
          </div>
          <div class="figma-field">
            <label for="a4-disc">Disciplina</label>
            <select id="a4-disc">
              <option value="todas">Todas as matérias</option>
              <option value="redes">Redes de Computadores</option>
              <option value="calc1">Cálculo 1</option>
            </select>
          </div>
        </div>

        <div class="figma-list-stack" id="a4-lista-sessoes">
          <div class="figma-row-card" data-disc="redes">
            <div>
              <strong>Treino pela prova P1 · Cálculo de sub-redes e máscara CIDR</strong>
              <span class="meta">Redes de Computadores · Turma A · 4 perguntas · Hoje às 14:20</span>
            </div>
            <a href="tutor.php?view=chat" class="button-outline">Retomar</a>
          </div>

          <div class="figma-row-card" data-disc="redes">
            <div>
              <strong>Tirar dúvidas · Diferença entre TCP e UDP na camada de transporte</strong>
              <span class="meta">Redes de Computadores · Turma A · 6 perguntas · Ontem</span>
            </div>
            <a href="tutor.php?view=chat" class="button-outline">Retomar</a>
          </div>

          <div class="figma-row-card" data-disc="redes">
            <div>
              <strong>Montar plano de estudos · Revisão para P1</strong>
              <span class="meta">Redes de Computadores · Turma A · 3 perguntas · 01/12/2026</span>
            </div>
            <a href="tutor.php?view=chat" class="button-outline">Retomar</a>
          </div>
        </div>

        <button type="button" class="figma-action-link" id="btn-exportar-txt">
          ↓ Exportar conversa em TXT (acessível para leitor de tela)
        </button>
      `;
      content.appendChild(sec);

      const buscaInput = document.getElementById('a4-busca');
      const discSelect = document.getElementById('a4-disc');
      const filtrar = () => {
        const q = buscaInput.value.trim().toLowerCase();
        const d = discSelect.value;
        document.querySelectorAll('#a4-lista-sessoes .figma-row-card').forEach((card) => {
          const okDisc = d === 'todas' || card.dataset.disc === d;
          const okTxt = !q || card.textContent.toLowerCase().includes(q);
          card.hidden = !(okDisc && okTxt);
        });
      };
      buscaInput?.addEventListener('input', filtrar);
      discSelect?.addEventListener('change', filtrar);

      document.getElementById('btn-exportar-txt')?.addEventListener('click', () => {
        const texto = [
          'HISTÓRICO DE CONVERSAS — TUTOR IA IESB',
          'Aluno: Aluno IESB | Disciplina: Redes de Computadores (Turma A)',
          '------------------------------------------------------------',
          '1. Treino pela prova P1 · Cálculo de sub-redes e máscara CIDR (Hoje)',
          '2. Tirar dúvidas · Diferença entre TCP e UDP (Ontem)',
          '3. Montar plano de estudos · Revisão para P1 (01/12/2026)'
        ].join('\n');
        const blob = new Blob([texto], { type: 'text/plain;charset=utf-8' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'historico-tutor-iesb.txt';
        a.click();
        URL.revokeObjectURL(url);
      });
    }

    function renderDesempenhoFigma() {
      const h1Text = (document.querySelector('.content h1')?.textContent || '').trim().toLowerCase();
      const isDesemp = location.pathname.includes('desempenho') || h1Text.includes('desempenho');
      if (!isDesemp) return;

      const content = hideNativeMainContent();
      if (!content || document.getElementById('figma-view-desempenho')) return;

      const sec = document.createElement('section');
      sec.id = 'figma-view-desempenho';
      sec.className = 'figma-page-wrap';
      sec.innerHTML = `
        <div class="figma-page-head">
          <div>
            <h1>Meu desempenho</h1>
            <p>Um resumo simples para você acompanhar seu ritmo. Sem rankings, sem medalhas, sem comparação com colegas. O professor recebe um resumo das participações para considerar na nota de participação.</p>
          </div>
        </div>

        <div class="a6-kpi-grid">
          <div class="a6-kpi-card">
            <span class="kpi-label">Perguntas feitas</span>
            <strong class="kpi-val">28</strong>
            <span class="kpi-sub">em 2 matérias</span>
          </div>
          <div class="a6-kpi-card">
            <span class="kpi-label">Tópicos estudados</span>
            <strong class="kpi-val">9</strong>
            <span class="kpi-sub">de 14 do semestre</span>
          </div>
          <div class="a6-kpi-card">
            <span class="kpi-label">Respostas avaliadas</span>
            <strong class="kpi-val">18</strong>
            <span class="kpi-sub">17 úteis</span>
          </div>
          <div class="a6-kpi-card">
            <span class="kpi-label">Provas enviadas</span>
            <strong class="kpi-val">2</strong>
            <span class="kpi-sub">1 aprovada</span>
          </div>
        </div>

        <div class="a6-section-card">
          <h2>Tópicos que precisam de revisão</h2>
          <div class="a6-topic-row">
            <div>
              <strong>Cálculo de sub-redes e máscara VLSM</strong>
              <span>Redes de Computadores · 4 perguntas nesta semana</span>
            </div>
            <a href="tutor.php?objetivo=Treino+pela+prova&prova=P1" class="button-outline">Treinar tópico</a>
          </div>
          <div class="a6-topic-row">
            <div>
              <strong>Controle de congestionamento TCP</strong>
              <span>Redes de Computadores · 2 perguntas nesta semana</span>
            </div>
            <a href="tutor.php?objetivo=Treino+pela+prova&prova=P2" class="button-outline">Treinar tópico</a>
          </div>
        </div>

        <div class="figma-note-box">
          <strong>Como funciona a participação:</strong> O professor vê quantas perguntas você fez e quais tópicos você treinou nesta matéria, para poder compor a nota de participação. Ele não vê o texto das suas conversas.
        </div>
      `;
      content.appendChild(sec);
    }

    function renderMinhasDuvidasFigma() {
      const isDuvidas = location.pathname.includes('duvidas');
      if (!isDuvidas) return;

      const content = hideNativeMainContent();
      if (!content || document.getElementById('figma-view-duvidas')) return;

      const sec = document.createElement('section');
      sec.id = 'figma-view-duvidas';
      sec.className = 'figma-page-wrap';
      sec.innerHTML = `
        <div class="figma-page-head">
          <div>
            <h1>Minhas dúvidas</h1>
            <p>Acompanhe dúvidas marcadas no chat para revisão ou encaminhadas ao professor da disciplina.</p>
          </div>
          <a href="tutor.php" class="button-primary">+ Tirar dúvida com o tutor</a>
        </div>

        <div class="figma-filters-box is-2col">
          <div class="figma-field">
            <label for="duvidas-busca">Buscar dúvida</label>
            <input id="duvidas-busca" type="text" placeholder="Ex.: CIDR, gateway padrão, latência...">
          </div>
          <div class="figma-field">
            <label for="duvidas-status">Situação</label>
            <select id="duvidas-status">
              <option value="todas">Todas</option>
              <option value="respondida">Respondida pelo professor</option>
              <option value="pendente">Aguardando professor</option>
            </select>
          </div>
        </div>

        <div class="figma-list-stack" id="duvidas-lista">
          <div class="figma-row-card" data-status="respondida">
            <div>
              <span class="figma-badge is-ok" style="margin-bottom:6px;">Respondida pelo professor</span>
              <strong>Como calcular o endereço de broadcast quando a máscara é /26?</strong>
              <span class="meta">Redes de Computadores · Resposta do prof.: "Com /26 temos 6 bits de host (64 endereços por bloco). O último endereço do bloco é sempre o broadcast."</span>
            </div>
            <a href="tutor.php?view=chat" class="button-outline">Praticar no chat</a>
          </div>

          <div class="figma-row-card" data-status="pendente">
            <div>
              <span class="figma-badge is-warn" style="margin-bottom:6px;">Aguardando professor</span>
              <strong>Na P1 vai cair cálculo de atraso de transmissão e propagação juntos?</strong>
              <span class="meta">Redes de Computadores · Enviada ontem às 19:15</span>
            </div>
            <a href="tutor.php?view=chat" class="button-outline">Estudar tópico</a>
          </div>
        </div>
      `;
      content.appendChild(sec);

      const busca = document.getElementById('duvidas-busca');
      const status = document.getElementById('duvidas-status');
      const filtrar = () => {
        const q = busca.value.trim().toLowerCase();
        const st = status.value;
        document.querySelectorAll('#duvidas-lista .figma-row-card').forEach((card) => {
          const okSt = st === 'todas' || card.dataset.status === st;
          const okQ = !q || card.textContent.toLowerCase().includes(q);
          card.hidden = !(okSt && okQ);
        });
      };
      busca?.addEventListener('input', filtrar);
      status?.addEventListener('change', filtrar);
    }

    renderBancoDeProvasFigma();
    renderHistoricoFigma();
    renderDesempenhoFigma();
    renderMinhasDuvidasFigma();

    // 6. Preferências persistentes e Menu do Perfil (S9)
    const prefs = {
      theme: localStorage.getItem('tutor_theme') || 'default',
      lang: localStorage.getItem('tutor_lang') || 'pt',
      font: localStorage.getItem('tutor_font') || 'md',
      contrast: localStorage.getItem('tutor_contrast') || 'normal',
      focus: localStorage.getItem('tutor_focus') === 'true'
    };

    function applyPreferences() {
      document.documentElement.dataset.theme = prefs.theme === 'default' ? '' : prefs.theme;
      document.documentElement.dataset.font = prefs.font;
      document.documentElement.dataset.contrast = prefs.contrast === 'high' ? 'high' : '';
      document.documentElement.dataset.focus = prefs.focus ? 'true' : '';
      document.documentElement.lang = prefs.lang === 'en' ? 'en' : prefs.lang === 'es' ? 'es' : 'pt-BR';

      document.querySelectorAll('[data-set-theme]').forEach((b) => {
        b.classList.toggle('active', b.dataset.setTheme === prefs.theme);
      });
      document.querySelectorAll('[data-set-lang]').forEach((b) => {
        b.classList.toggle('active', b.dataset.setLang === prefs.lang);
      });
      document.querySelectorAll('[data-set-font]').forEach((b) => {
        b.classList.toggle('active', b.dataset.setFont === prefs.font);
      });
      const chkContrast = document.getElementById('toggle-high-contrast');
      if (chkContrast) chkContrast.checked = prefs.contrast === 'high';
      const chkFocus = document.getElementById('toggle-focus-mode');
      if (chkFocus) chkFocus.checked = prefs.focus;
    }

    function setPreference(key, val) {
      prefs[key] = val;
      localStorage.setItem(`tutor_${key}`, String(val));
      applyPreferences();
    }

    const contentContainer = document.querySelector('.content');
    let nativeChildren = [];

    function ensureProfileViews() {
      if (!contentContainer || document.getElementById('view-meu-perfil')) return;

      nativeChildren = Array.from(contentContainer.children).filter(
        (el) => !el.classList.contains('topbar') && !el.classList.contains('is-hidden')
      );

      const host = document.createElement('div');
      host.id = 'profile-subviews-host';
      host.innerHTML = `
        <section id="view-meu-perfil" class="aluno-subview is-hidden">
          <div class="subview-head">
            <div>
              <h1>Meu perfil</h1>
              <p>Seus dados vêm do IESB e não podem ser editados aqui. Você pode mudar o apelido, o tema, o idioma e a acessibilidade.</p>
            </div>
            <button type="button" class="button-outline" data-close-profile-view>← Voltar</button>
          </div>

          <div class="figma-card">
            <strong style="font-size:14px;">Dados do IESB (somente leitura)</strong>
            <div class="profile-grid-3">
              <div class="profile-field"><label>Nome</label><input type="text" value="Aluno IESB" readonly></div>
              <div class="profile-field"><label>Matrícula</label><input type="text" value="2312045" readonly></div>
              <div class="profile-field"><label>E-mail institucional</label><input type="text" value="aluno@iesb.edu.br" readonly></div>
              <div class="profile-field"><label>Curso</label><input type="text" value="Análise e Desenvolvimento de Sistemas" readonly></div>
              <div class="profile-field"><label>Turmas</label><input type="text" value="T2024A · Redes de Computadores" readonly></div>
              <div class="profile-field"><label for="input-apelido-perfil">Apelido de exibição</label><input id="input-apelido-perfil" type="text" value="${localStorage.getItem('tutor_apelido') || 'Aluno'}"></div>
            </div>
            <button type="button" class="button-primary" id="btn-salvar-apelido">Salvar apelido</button>
          </div>

          <div class="x1-bottom-grid">
            <div class="figma-card">
              <span style="color:var(--red-dark);font-size:10px;font-weight:800;">TEMA</span>
              <h3 style="margin:6px 0 4px;font-size:15px;">Aparência da interface</h3>
              <p style="font-size:12px;color:var(--muted);margin:0 0 10px;">Todos começam no Padrão IESB.</p>
              <div class="choice-pills-inline">
                <button type="button" class="choice-pill-btn active" data-set-theme="default">Padrão IESB</button>
                <button type="button" class="choice-pill-btn" data-set-theme="mono">Monocromático</button>
                <button type="button" class="choice-pill-btn" data-set-theme="dark">Noite</button>
              </div>
            </div>

            <div class="figma-card">
              <span style="color:var(--red-dark);font-size:10px;font-weight:800;">IDIOMA DO SISTEMA</span>
              <h3 style="margin:6px 0 4px;font-size:15px;">Menus, botões e avisos</h3>
              <p style="font-size:12px;color:var(--muted);margin:0 0 10px;">Português é o padrão para todos.</p>
              <div class="choice-pills-inline">
                <button type="button" class="choice-pill-btn active" data-set-lang="pt">Português</button>
                <button type="button" class="choice-pill-btn" data-set-lang="en">English</button>
                <button type="button" class="choice-pill-btn" data-set-lang="es">Español</button>
              </div>
            </div>

            <div class="figma-card">
              <span style="color:var(--red-dark);font-size:10px;font-weight:800;">ACESSIBILIDADE</span>
              <h3 style="margin:6px 0 4px;font-size:15px;">Contraste e fonte</h3>
              <p style="font-size:12px;color:var(--muted);margin:0 0 10px;">A troca é imediata e fica lembrada neste navegador.</p>
              <div class="choice-pills-inline">
                <button type="button" class="choice-pill-btn active" data-open-profile-view="acessibilidade">Configurar acessibilidade</button>
              </div>
            </div>

            <div class="figma-card">
              <span style="color:var(--red-dark);font-size:10px;font-weight:800;">TERMOS DE USO E LGPD</span>
              <h3 style="margin:6px 0 4px;font-size:15px;">Aceito em 02/09/2026, versão 1.0</h3>
              <p style="font-size:12px;color:var(--muted);margin:0 0 10px;">Consulte o texto aceito ou peça a revogação do aceite à coordenação.</p>
              <button type="button" class="button-outline" data-open-profile-view="lgpd">Ver termos aceitos</button>
            </div>
          </div>
        </section>

        <section id="view-acessibilidade" class="aluno-subview is-hidden">
          <div class="subview-head">
            <div>
              <h1>Acessibilidade, tema e idioma</h1>
              <p>A troca é imediata e fica salva neste navegador. Todos começam no Padrão IESB e em português.</p>
            </div>
            <button type="button" class="button-outline" data-close-profile-view>← Voltar</button>
          </div>

          <div class="figma-card" style="margin-bottom:14px;">
            <div class="toggle-row">
              <label class="switch-ui">
                <input type="checkbox" id="toggle-high-contrast">
                <span class="switch-slider"></span>
              </label>
              <div>
                <strong style="display:block;font-size:13.5px;">Alto contraste</strong>
                <span style="font-size:12px;color:var(--muted);">Usa cores com contraste mínimo AA (4,5:1).</span>
              </div>
            </div>

            <div style="margin:12px 0;">
              <strong style="display:block;font-size:13px;">Tamanho da fonte</strong>
              <div class="choice-pills-inline">
                <button type="button" class="choice-pill-btn" data-set-font="sm">A-</button>
                <button type="button" class="choice-pill-btn active" data-set-font="md">A</button>
                <button type="button" class="choice-pill-btn" data-set-font="lg">A+</button>
                <button type="button" class="choice-pill-btn" data-set-font="xl">A++</button>
              </div>
            </div>

            <div class="toggle-row">
              <label class="switch-ui">
                <input type="checkbox" id="toggle-focus-mode">
                <span class="switch-slider"></span>
              </label>
              <div>
                <strong style="display:block;font-size:13.5px;">Modo foco</strong>
                <span style="font-size:12px;color:var(--muted);">Menos elementos na tela e sem animações, para quem tem TDAH.</span>
              </div>
            </div>
          </div>

          <div class="figma-card" style="margin-bottom:14px;">
            <strong style="display:block;font-size:13px;">Tema</strong>
            <div class="choice-pills-inline" style="margin-bottom:16px;">
              <button type="button" class="choice-pill-btn active" data-set-theme="default">Padrão IESB</button>
              <button type="button" class="choice-pill-btn" data-set-theme="mono">Monocromático</button>
              <button type="button" class="choice-pill-btn" data-set-theme="dark">Noite</button>
            </div>

            <strong style="display:block;font-size:13px;">Idioma do sistema</strong>
            <div class="choice-pills-inline">
              <button type="button" class="choice-pill-btn active" data-set-lang="pt">Português</button>
              <button type="button" class="choice-pill-btn" data-set-lang="en">English</button>
              <button type="button" class="choice-pill-btn" data-set-lang="es">Español</button>
            </div>
          </div>

          <div class="info-footer-box">
            <strong style="display:block;font-size:11px;margin-bottom:4px;">Pré-visualização</strong>
            <span style="color:var(--text);font-size:13.5px;">Assim o texto das respostas do tutor aparece com as opções escolhidas.</span>
          </div>
        </section>

        <section id="view-lgpd" class="aluno-subview is-hidden">
          <div class="subview-head">
            <div>
              <h1>Termos de uso e LGPD</h1>
              <p>Aceito em 02/09/2026 · Versão 1.0 · Ambiente institucional IESB.</p>
            </div>
            <button type="button" class="button-outline" data-close-profile-view>← Voltar</button>
          </div>
          <div class="figma-card" style="line-height:1.65;font-size:13.5px;">
            <p><strong>1. Finalidade educacional:</strong> O Tutor IA utiliza exclusivamente os materiais didáticos disponibilizados pelos docentes das disciplinas matriculadas no IESB.</p>
            <p><strong>2. Privacidade e dados pessoais:</strong> Suas perguntas e avaliações de resposta são armazenadas para acompanhamento pedagógico da turma e melhoria do material, em conformidade com a Lei Geral de Proteção de Dados (Lei nº 13.709/2018).</p>
            <p><strong>3. Revogação ou dúvidas:</strong> Caso deseje solicitar revisão ou revogação de aceite, entre em contato com a coordenação do curso.</p>
          </div>
        </section>
      `;
      contentContainer.appendChild(host);
    }

    function openProfileSubview(name) {
      ensureProfileViews();
      nativeChildren.forEach((el) => el.classList.add('is-hidden'));
      document.querySelectorAll('#profile-subviews-host .aluno-subview').forEach((sec) => {
        sec.classList.toggle('is-hidden', sec.id !== `view-${name}`);
      });
      document.getElementById('profile-popover')?.classList.add('is-hidden');
      window.scrollTo({ top: 0, behavior: 'instant' });
    }

    function closeProfileSubview() {
      document.querySelectorAll('#profile-subviews-host .aluno-subview').forEach((sec) => {
        sec.classList.add('is-hidden');
      });
      nativeChildren.forEach((el) => el.classList.remove('is-hidden'));
    }

    ensureProfileViews();

    const topbarActions = document.querySelector('.topbar-actions');
    if (topbarActions && !document.getElementById('profile-popover')) {
      const userDisplayName = topbarActions.querySelector('.avatar-name')?.textContent.trim() || 'Aluno';
      const userInitials = topbarActions.querySelector('.avatar')?.textContent.trim() || 'AL';

      const pop = document.createElement('div');
      pop.id = 'profile-popover';
      pop.className = 'profile-popover is-hidden';
      pop.innerHTML = `
        <div class="profile-pop-head">
          <div class="profile-pop-dot">${userInitials}</div>
          <div>
            <strong>${userDisplayName}</strong>
            <span>Aluno · Turma A</span>
          </div>
        </div>

        <div class="profile-pop-label">TEMA</div>
        <button type="button" class="theme-option-btn active" data-set-theme="default">
          <span class="theme-swatch"><span class="swatch-pill" style="background:linear-gradient(90deg,#8B111E 50%,#fff 50%);"></span> Padrão IESB</span>
          <span style="font-size:10.5px;color:var(--muted);">padrão</span>
        </button>
        <button type="button" class="theme-option-btn" data-set-theme="mono">
          <span class="theme-swatch"><span class="swatch-pill" style="background:linear-gradient(90deg,#4A0E17 50%,#F7E4E4 50%);"></span> Monocromático</span>
        </button>
        <button type="button" class="theme-option-btn" data-set-theme="dark">
          <span class="theme-swatch"><span class="swatch-pill" style="background:linear-gradient(90deg,#141414 50%,#D92936 50%);"></span> Noite</span>
        </button>

        <div class="profile-pop-label">IDIOMA DO SISTEMA</div>
        <div class="lang-pills-row">
          <button type="button" class="lang-pill-btn active" data-set-lang="pt">Português</button>
          <button type="button" class="lang-pill-btn" data-set-lang="en">English</button>
          <button type="button" class="lang-pill-btn" data-set-lang="es">Español</button>
        </div>
        <div class="profile-pop-note">Português e Padrão IESB são o padrão para todos. A troca é imediata.</div>

        <div class="profile-pop-links">
          <button type="button" class="profile-pop-link" data-open-profile-view="meu-perfil">Meu perfil e apelido</button>
          <button type="button" class="profile-pop-link" data-open-profile-view="acessibilidade">Acessibilidade, tema e idioma</button>
          <button type="button" class="profile-pop-link" data-open-profile-view="lgpd">Termos de uso e LGPD</button>
          <button type="button" class="profile-pop-link" style="color:var(--red-dark);" id="btn-pop-sair">Sair</button>
        </div>
      `;
      topbarActions.appendChild(pop);

      const togglePop = (e) => {
        e.stopPropagation();
        pop.classList.toggle('is-hidden');
      };
      topbarActions.querySelector('.avatar')?.addEventListener('click', togglePop);
      topbarActions.querySelector('.avatar-name')?.addEventListener('click', togglePop);
      document.addEventListener('click', (e) => {
        if (!pop.contains(e.target) && !e.target.closest('.avatar') && !e.target.closest('.avatar-name')) {
          pop.classList.add('is-hidden');
        }
      });

      document.getElementById('btn-pop-sair')?.addEventListener('click', () => {
        const logoutBtn = document.querySelector('.logout, a[href*="logout"], a[href*="sair"]');
        if (logoutBtn) logoutBtn.click();
      });
    }

    document.addEventListener('click', (e) => {
      const themeBtn = e.target.closest('[data-set-theme]');
      if (themeBtn) setPreference('theme', themeBtn.dataset.setTheme);

      const langBtn = e.target.closest('[data-set-lang]');
      if (langBtn) setPreference('lang', langBtn.dataset.setLang);

      const fontBtn = e.target.closest('[data-set-font]');
      if (fontBtn) setPreference('font', fontBtn.dataset.setFont);

      const openViewBtn = e.target.closest('[data-open-profile-view]');
      if (openViewBtn) openProfileSubview(openViewBtn.dataset.openProfileView);

      const closeViewBtn = e.target.closest('[data-close-profile-view]');
      if (closeViewBtn) closeProfileSubview();
    });

    document.getElementById('toggle-high-contrast')?.addEventListener('change', (e) => {
      setPreference('contrast', e.target.checked ? 'high' : 'normal');
    });
    document.getElementById('toggle-focus-mode')?.addEventListener('change', (e) => {
      setPreference('focus', e.target.checked);
    });
    document.getElementById('btn-salvar-apelido')?.addEventListener('click', () => {
      const val = document.getElementById('input-apelido-perfil')?.value.trim();
      if (val) {
        localStorage.setItem('tutor_apelido', val);
        const nameEl = document.querySelector('.avatar-name');
        if (nameEl) nameEl.textContent = val;
        const btn = document.getElementById('btn-salvar-apelido');
        btn.textContent = 'Apelido salvo!';
        setTimeout(() => { btn.textContent = 'Salvar apelido'; }, 1800);
      }
    });

    applyPreferences();

    // =====================================================================
    // 7. LÓGICA DO CHAT E TREINO PELA PROVA (tutor.php)
    // =====================================================================
    const home = document.getElementById('page-home');
    const chat = document.getElementById('page-chat');
    if (!home || !chat) return;

    const token = document.querySelector('meta[name="csrf-token"]')?.content || '';
    const conversation = document.getElementById('conversation');
    const alertBox = document.getElementById('chat-alert');
    const input = document.getElementById('pergunta');
    const sendButton = document.getElementById('send-button');
    const indicator = document.getElementById('sending-indicator');
    const usage = document.getElementById('usage');
    const credits = document.getElementById('creditos');
    const summary = document.getElementById('recent-summary');
    const resume = document.getElementById('resume-chat');
    const startForm = document.getElementById('start-form');
    let pending = false;
    let semCreditos = false;
    let provaSelecionada = 'P1';
    let interactions = conversation.querySelectorAll('.user-row').length;

    const existingStyle = document.getElementById('treino-prova-styles');
    if (existingStyle) existingStyle.remove();
    const st = document.createElement('style');
    st.id = 'treino-prova-styles';
    st.textContent = `
      .prova-selector{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin-top:14px;padding:14px 16px;background:var(--surface,#fff);border:1px solid var(--line,#e6e7ea);border-radius:14px}
      .prova-selector>span{display:inline-flex;align-items:center;gap:6px;font-size:13px;font-weight:700;color:var(--text,#1d1d1b);margin-right:4px}
      .prova-pill{display:inline-flex;align-items:center;gap:7px;border:1px solid var(--line,#e6e7ea);background:var(--bg,#f6f6f8);color:var(--text,#1d1d1b);border-radius:999px;padding:7px 14px;font-size:12.5px;font-weight:700;cursor:pointer;transition:all .15s ease}
      .prova-pill:hover{background:var(--rose-soft,#fff5f6);border-color:var(--red,#d92936)}
      .prova-pill.is-selected{background:var(--rose,#fceaea);border-color:var(--red,#d92936);color:var(--red-dark,#a31a26)}
      #page-chat .bubble:has(.topicos-card-box){max-width:100%!important;width:100%!important}
      .topicos-card-box{background:var(--bg,#F6F6F8);border-radius:14px;padding:18px 20px;margin-top:6px;width:100%}
      .topicos-intro{margin:0 0 12px!important;font-size:13.5px;font-weight:600;line-height:1.5;color:var(--text,#1d1d1b)}
      .topicos-grid{display:grid!important;grid-template-columns:1fr!important;gap:8px!important;margin:12px 0!important;width:100%!important}
      .topico-card{display:flex!important;align-items:center!important;gap:11px!important;width:100%!important;text-align:left!important;padding:11px 14px!important;background:var(--surface,#fff)!important;border:1px solid var(--line,#e6e7ea)!important;border-radius:10px!important;color:var(--text,#1d1d1b)!important;font-family:inherit!important;font-size:13px!important;line-height:1.4!important;cursor:pointer!important;transition:all .15s ease!important}
      .topico-card:hover{border-color:var(--red,#d92936)!important;background:var(--rose-soft,#fff5f6)!important}
      .topico-card.is-selected{border-color:var(--red,#d92936)!important;background:var(--surface,#fff)!important;box-shadow:0 0 0 1px var(--red,#d92936)!important}
      .topico-check{flex-shrink:0!important;width:18px!important;height:18px!important;border-radius:5px!important;border:1.5px solid var(--line,#d5c3c6)!important;display:grid!important;place-items:center!important;color:transparent!important;background:var(--surface,#fff)!important;transition:all .15s ease!important}
      .topico-card.is-selected .topico-check{border-color:var(--red,#d92936)!important;background:var(--red,#d92936)!important;color:#fff!important}
      .topico-texto{flex:1!important;font-weight:700!important;white-space:normal!important}
      .topico-num{flex-shrink:0!important;font-size:11.5px!important;font-weight:600!important;color:var(--muted,#6f686a)!important}
      .topicos-actions{display:flex!important;align-items:center!important;flex-wrap:wrap!important;gap:8px!important;margin-top:12px!important}
      .topicos-actions .button-primary:disabled{cursor:not-allowed!important;opacity:.45!important}
    `;
    document.head.append(st);

    function switchView(which, replace = false) {
      closeProfileSubview();
      const isChat = which === 'chat';
      home.classList.toggle('is-hidden', isChat);
      chat.classList.toggle('is-hidden', !isChat);
      document.body.dataset.view = isChat ? 'chat' : 'inicio';
      const url = new URL(location.href);
      if (isChat) url.searchParams.set('view', 'chat');
      else url.searchParams.delete('view');
      history[replace ? 'replaceState' : 'pushState']({ view: which }, '', url.pathname + url.search);
      window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
      if (isChat) requestAnimationFrame(() => { conversation.scrollTop = conversation.scrollHeight; });
    }

    function showError(message) {
      if (!alertBox) return;
      alertBox.textContent = message;
      alertBox.hidden = false;
    }

    function clearError() {
      if (!alertBox) return;
      alertBox.textContent = '';
      alertBox.hidden = true;
    }

    function renderCreditos(textoBruto) {
      if (!credits) return;
      const fonte = String(textoBruto ?? credits.textContent ?? '');
      const match = fonte.match(/(\d+)/);
      if (!match) return;

      const restantes = parseInt(match[1], 10);
      credits.textContent = restantes === 1
        ? 'Resta 1 interação hoje'
        : `Restam ${restantes} interações hoje`;

      credits.classList.toggle('is-low', restantes > 0 && restantes <= 5);
      credits.classList.toggle('is-empty', restantes === 0);

      if (restantes === 0) {
        semCreditos = true;
        if (input) {
          input.disabled = true;
          input.placeholder = 'Limite diário de interações atingido.';
        }
        if (sendButton) sendButton.disabled = true;
        showError('Você atingiu o limite de interações de hoje. Volte amanhã para continuar estudando com o tutor.');
      }
    }
    renderCreditos();

    function initTreinoProvaHome() {
      const grid = startForm?.querySelector('.objectives-grid');
      if (!grid || grid.querySelector('input[value="Treino pela prova"]')) return;

      const label = document.createElement('label');
      label.className = 'choice';
      label.innerHTML = '<input type="radio" name="objetivo" value="Treino pela prova">'
        + '<span class="choice-surface">'
        + '<span class="choice-icon"><img src="assets/icons/file.svg" alt=""></span>'
        + '<strong>Treino pela prova</strong>'
        + '<small>O tutor lê a prova, lista os tópicos e pergunta quais você quer estudar</small>'
        + '</span>';
      grid.append(label);

      const selector = document.createElement('div');
      selector.className = 'prova-selector is-hidden';
      selector.id = 'prova-selector';
      selector.innerHTML = '<span>Qual prova você quer treinar?</span>'
        + '<button type="button" class="prova-pill is-selected" data-prova="P1">Prova P1 · turno diurno (8 tópicos)</button>'
        + '<button type="button" class="prova-pill" data-prova="P2">Prova P2 (6 tópicos)</button>';
      grid.insertAdjacentElement('afterend', selector);

      selector.querySelectorAll('.prova-pill').forEach((btn) => {
        btn.addEventListener('click', () => {
          provaSelecionada = btn.dataset.prova;
          selector.querySelectorAll('.prova-pill').forEach((b) => b.classList.toggle('is-selected', b === btn));
        });
      });

      startForm.addEventListener('change', (e) => {
        if (e.target.name === 'objetivo') {
          selector.classList.toggle('is-hidden', e.target.value !== 'Treino pela prova');
        }
      });

      const params = new URLSearchParams(location.search);
      if (params.get('objetivo') === 'Treino pela prova') {
        const radio = label.querySelector('input');
        if (radio) {
          radio.checked = true;
          selector.classList.remove('is-hidden');
          if (params.get('prova')) {
            provaSelecionada = params.get('prova');
            selector.querySelectorAll('.prova-pill').forEach((b) => {
              b.classList.toggle('is-selected', b.dataset.prova === provaSelecionada);
            });
          }
        }
      }
    }
    initTreinoProvaHome();

    function enhanceTopicosProva(mdContainer) {
      const bubble = mdContainer.closest('.bubble');
      if (!bubble || bubble.querySelector('.topicos-card-box')) return;

      const raw = (mdContainer.textContent || '').trim();
      if (!/Ela cobra estes tópicos:/i.test(raw)) return;

      const topicos = [];
      const listItems = mdContainer.querySelectorAll('ol li');
      if (listItems.length) {
        listItems.forEach((li, idx) => {
          const txt = li.textContent.trim();
          if (txt) topicos.push({ num: String(idx + 1), titulo: txt });
        });
      } else {
        raw.split('\n').map((l) => l.trim()).filter(Boolean).forEach((line) => {
          const m = line.match(/^(\d+)\.\s+(.+)$/);
          if (m) topicos.push({ num: m[1], titulo: m[2] });
        });
      }
      if (!topicos.length) return;

      const introMatch = raw.match(/^(.*?Ela cobra estes tópicos:)/i);
      const introTexto = introMatch ? `${introMatch[1]} Quais você quer estudar?` : 'Quais tópicos você quer estudar?';

      const selecionados = new Set();
      const wrapper = document.createElement('div');
      wrapper.className = 'topicos-card-box';

      const header = document.createElement('p');
      header.className = 'topicos-intro';
      header.textContent = introTexto;

      const grid = document.createElement('div');
      grid.className = 'topicos-grid';

      const actions = document.createElement('div');
      actions.className = 'topicos-actions';

      const btnEstudar = document.createElement('button');
      btnEstudar.type = 'button';
      btnEstudar.className = 'button-primary';
      btnEstudar.disabled = true;
      btnEstudar.textContent = 'Estudar os 0 selecionados';

      const btnTodos = document.createElement('button');
      btnTodos.type = 'button';
      btnTodos.className = 'button-outline';
      btnTodos.textContent = 'Todos os tópicos';

      function atualizarEstado() {
        const qtd = selecionados.size;
        btnEstudar.disabled = qtd === 0 || pending || semCreditos;
        btnEstudar.textContent = `Estudar os ${qtd} selecionados`;
      }

      topicos.forEach((t) => {
        const card = document.createElement('button');
        card.type = 'button';
        card.className = 'topico-card';
        card.setAttribute('aria-pressed', 'false');
        card.innerHTML = `<span class="topico-check" aria-hidden="true"><svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg></span>`
          + `<span class="topico-texto"></span>`
          + `<span class="topico-num">Tópico ${t.num}</span>`;
        card.querySelector('.topico-texto').textContent = t.titulo;

        card.addEventListener('click', () => {
          if (selecionados.has(t.num)) {
            selecionados.delete(t.num);
            card.classList.remove('is-selected');
            card.setAttribute('aria-pressed', 'false');
          } else {
            selecionados.add(t.num);
            card.classList.add('is-selected');
            card.setAttribute('aria-pressed', 'true');
          }
          atualizarEstado();
        });
        grid.append(card);
      });

      btnTodos.addEventListener('click', () => {
        grid.querySelectorAll('.topico-card').forEach((card, idx) => {
          const t = topicos[idx];
          if (t) {
            selecionados.add(t.num);
            card.classList.add('is-selected');
            card.setAttribute('aria-pressed', 'true');
          }
        });
        atualizarEstado();
      });

      btnEstudar.addEventListener('click', () => {
        if (!selecionados.size || pending || semCreditos) return;
        const ordenados = [...selecionados].sort((a, b) => Number(a) - Number(b));
        const nomes = ordenados.map((n) => {
          const item = topicos.find((x) => x.num === n);
          return `${n} (${item ? item.titulo : ''})`;
        });
        input.value = ordenados.length === 1
          ? `Quero estudar o tópico ${nomes[0]}.`
          : `Quero estudar os tópicos: ${nomes.join(', ')}.`;
        document.getElementById('chat-form').requestSubmit();
      });

      actions.append(btnEstudar, btnTodos);
      wrapper.append(header, grid, actions);

      mdContainer.style.display = 'none';
      mdContainer.insertAdjacentElement('afterend', wrapper);
    }

    function scanTopicos() {
      conversation.querySelectorAll('.assistant-row .bubble > div[data-md], .assistant-row .bubble > div').forEach((el) => {
        if (!el.classList.contains('topicos-card-box') && !el.classList.contains('avaliacao')) {
          enhanceTopicosProva(el);
        }
      });
    }

    const observer = new MutationObserver(() => scanTopicos());
    observer.observe(conversation, { childList: true, subtree: true });
    scanTopicos();

    function addMessage(role, text, meta = {}) {
      conversation.querySelector('#chat-empty')?.remove();
      const row = document.createElement('div');
      row.className = `bubble-row ${role === 'user' ? 'user-row' : 'assistant-row'}`;

      const respId = meta.resposta_id ?? meta.id ?? '';
      if (role !== 'user' && respId) {
        row.dataset.respostaId = String(respId);
      }

      const bubble = document.createElement('div');
      bubble.className = 'bubble';
      const label = document.createElement('strong');
      label.textContent = role === 'user' ? 'Você' : 'T';
      const body = document.createElement('div');

      if (role !== 'user') {
        body.dataset.md = '1';
        if (typeof window.renderMarkdown === 'function') {
          window.renderMarkdown(body, text, meta.fontes || []);
        } else {
          body.textContent = text;
        }
      } else {
        body.textContent = text;
      }

      bubble.append(label, body);
      row.append(bubble);
      conversation.append(row);
      conversation.scrollTop = conversation.scrollHeight;
    }

    async function api(acao, extra = {}) {
      // Na página servida pelo Django, a ponte do api.js fala com a API
      if (window.tutorApi) return window.tutorApi(acao, extra);

      const body = new URLSearchParams({
        acao,
        action: acao,
        csrf: token,
        csrf_token: token,
        ...extra
      });
      const response = await fetch('tutor.php', {
        method: 'POST',
        credentials: 'same-origin',
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8',
          'X-Requested-With': 'XMLHttpRequest'
        },
        body
      });

      const rawText = await response.text();
      let data;
      try {
        data = JSON.parse(rawText);
      } catch {
        throw new Error('Resposta inválida do servidor ao processar a solicitação.');
      }

      if (data.creditos !== undefined) renderCreditos(data.creditos);
      if (!response.ok || !data.ok) {
        throw new Error(data.error || data.erro || 'Não foi possível concluir a ação.');
      }
      return data;
    }

    function setBusy(state) {
      pending = state;
      if (!semCreditos) {
        if (sendButton) sendButton.disabled = state;
        if (input) input.disabled = state;
      }
      if (indicator) indicator.hidden = !state;
      conversation.querySelectorAll('.topicos-actions .button-primary').forEach((btn) => {
        const box = btn.closest('.topicos-card-box');
        const hasSel = box ? box.querySelectorAll('.topico-card.is-selected').length > 0 : false;
        btn.disabled = state || semCreditos || !hasSel;
      });
    }

    startForm?.addEventListener('submit', async (event) => {
      event.preventDefault();
      if (pending) return;
      clearError();
      const form = new FormData(startForm);
      const objetivo = form.get('objetivo');
      const modo = 'Socrático';
      try {
        setBusy(true);
        const payload = { objetivo, modo };
        if (objetivo === 'Treino pela prova') {
          payload.prova = provaSelecionada;
        }
        const data = await api('iniciar', payload);
        const sub = document.getElementById('session-subtitle');
        const metaSide = document.getElementById('sidebar-meta');
        if (sub) sub.textContent = `${data.objetivo || objetivo}`;
        if (metaSide) metaSide.textContent = `${data.objetivo || objetivo}`;

        if (data.mensagens && Array.isArray(data.mensagens)) {
          conversation.innerHTML = '';
          data.mensagens.forEach((m) => addMessage(m.role, m.content, m));
        } else if (data.resposta) {
          conversation.innerHTML = '';
          addMessage('assistant', data.resposta, data);
        }

        switchView('chat');
        input?.focus();
      } catch (error) {
        const homeAlert = home.querySelector('.alert') || alertBox;
        if (homeAlert) {
          homeAlert.textContent = error.message;
          homeAlert.hidden = false;
        }
        showError(error.message);
      } finally {
        setBusy(false);
      }
    });

    document.getElementById('chat-form')?.addEventListener('submit', async (event) => {
      event.preventDefault();
      if (pending || semCreditos) return;
      const pergunta = input.value.trim();
      if (!pergunta) return;
      clearError();
      addMessage('user', pergunta);
      input.value = '';
      try {
        setBusy(true);
        const data = await api('perguntar', { pergunta });
        addMessage('assistant', data.resposta, data);
        interactions += 1;
        if (usage) usage.textContent = `${interactions} interações nesta conversa`;
        if (summary) summary.textContent = `Conversa ativa com ${interactions} pergunta(s) enviada(s).`;
        if (resume) resume.hidden = false;
      } catch (error) {
        showError(error.message);
      } finally {
        setBusy(false);
        if (!semCreditos) input?.focus();
      }
    });

    document.getElementById('reset-chat')?.addEventListener('click', async () => {
      if (pending) return;
      clearError();
      try {
        setBusy(true);
        await api('nova');
        conversation.innerHTML = '<div class="chat-empty" id="chat-empty"><div class="empty-icon"><img src="assets/icons/network.svg" alt=""></div><h2>Vamos começar?</h2><p>Envie sua pergunta sobre a matéria.</p></div>';
        interactions = 0;
        if (usage) usage.textContent = '';
        if (summary) summary.textContent = 'Nenhuma conversa iniciada nesta sessão.';
        if (resume) resume.hidden = true;
      } catch (error) {
        showError(error.message);
      } finally {
        setBusy(false);
      }
    });

    input?.addEventListener('keydown', (event) => {
      if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();
        document.getElementById('chat-form').requestSubmit();
      }
    });

    document.getElementById('back-home')?.addEventListener('click', () => switchView('inicio'));
    resume?.addEventListener('click', () => switchView('chat'));
    window.addEventListener('popstate', (event) => switchView(event.state?.view || 'inicio', true));
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initGlobalUI);
  } else {
    initGlobalUI();
  }
})();

// Revisão do chat sobre o HTML e os formulários existentes do Tutor.
(() => {
  const home = document.getElementById('page-home');
  const chat = document.getElementById('page-chat');
  const inicio = document.getElementById('start-form');
  const conversa = document.getElementById('conversation');
  const formulario = document.getElementById('chat-form');
  const pergunta = document.getElementById('pergunta');
  const enviar = document.getElementById('send-button');
  const imagem = document.getElementById('imagem');
  const token = inicio?.querySelector('input[name="csrf"]');

  if (!home || !chat || !inicio || !conversa || !formulario ||
      !pergunta || !enviar || !token) return;

  document.body.classList.add('tutor-chat-revisado');

  // Abre o chat no primeiro acesso e mantém a navegação do histórico existente.
  if (document.body.dataset.view !== 'chat') {
    home.classList.add('is-hidden');
    chat.classList.remove('is-hidden');
    document.body.dataset.view = 'chat';

    const url = new URL(window.location.href);
    url.searchParams.set('view', 'chat');
    history.replaceState({ ...history.state, view: 'chat' }, '', url);
  }

  const menuChat = document.querySelector('.sidebar-menu [data-home]');
  if (menuChat) {
    const texto = Array.from(menuChat.childNodes)
      .find((no) => no.nodeType === Node.TEXT_NODE && no.textContent.trim());
    if (texto) texto.textContent = 'Chat';
  }

  const voltar = document.getElementById('back-home');
  if (voltar) voltar.textContent = 'Opções de estudo';

  const opcoes = Array.from(inicio.querySelectorAll('.objectives-grid .choice'))
    .map((opcao) => ({
      valor: opcao.querySelector('input[name="objetivo"]')?.value,
      titulo: opcao.querySelector('strong')?.textContent.trim(),
      descricao: opcao.querySelector('small')?.textContent.trim(),
      icone: opcao.querySelector('img')?.getAttribute('src')
    }))
    .filter((opcao) => opcao.valor && opcao.titulo &&
      opcao.valor !== 'Treino pela prova');

  function campoOculto(nome, valor) {
    const campo = document.createElement('input');
    campo.type = 'hidden';
    campo.name = nome;
    campo.value = valor;
    return campo;
  }

  function criarAtalho(opcao) {
    const form = document.createElement('form');
    form.method = 'post';
    form.action = inicio.action;
    form.append(
      token.cloneNode(true),
      campoOculto('acao', 'iniciar'),
      campoOculto('objetivo', opcao.valor),
      campoOculto('sugestao', opcao.titulo + ': ')
    );

    const botao = document.createElement('button');
    botao.type = 'submit';
    botao.className = 'chat-atalho';

    if (opcao.icone) {
      const icone = document.createElement('img');
      icone.src = opcao.icone;
      icone.alt = '';
      botao.append(icone);
    }

    const texto = document.createElement('span');
    const titulo = document.createElement('strong');
    titulo.textContent = opcao.titulo;
    texto.append(titulo);

    if (opcao.descricao) {
      const descricao = document.createElement('small');
      descricao.textContent = opcao.descricao;
      texto.append(descricao);
    }

    botao.append(texto);
    form.append(botao);
    return form;
  }

  function prepararBoasVindas() {
    const vazio = conversa.querySelector('#empty-chat, #chat-empty');
    if (conversa.querySelector('.bubble-row')) {
      vazio?.remove();
      return;
    }
    if (!vazio || vazio.classList.contains('chat-boas-vindas')) return;

    // O script original do chat já reconhece e remove #chat-empty.
    vazio.id = 'chat-empty';
    vazio.classList.add('chat-boas-vindas');

    const logo = document.createElement('img');
    logo.src = 'assets/iesb-logo.png';
    logo.alt = 'IESB';

    const titulo = document.createElement('h2');
    titulo.textContent = 'Olá, aluno!';

    const subtitulo = document.createElement('p');
    subtitulo.textContent = 'Como posso ajudá-lo hoje?';

    const atalhos = document.createElement('div');
    atalhos.className = 'chat-atalhos';
    atalhos.append(...opcoes.map(criarAtalho));

    vazio.replaceChildren(logo, titulo, subtitulo, atalhos);

    const provas = document.querySelector('.sidebar-menu a[href="provas.php"]');
    if (provas) {
      const link = document.createElement('a');
      link.href = provas.href;
      link.className = 'text-button';
      link.textContent = 'Banco de provas';
      vazio.append(link);
    }
  }

  prepararBoasVindas();
  new MutationObserver(prepararBoasVindas)
    .observe(conversa, { childList: true });

  pergunta.maxLength = 1000;
  pergunta.placeholder = 'Digite sua dúvida sobre a matéria…';

  const contador = document.createElement('span');
  contador.id = 'chat-contador';
  contador.className = 'chat-contador';
  enviar.before(contador);

  const descricoes = pergunta.getAttribute('aria-describedby');
  pergunta.setAttribute('aria-describedby',
    [descricoes, contador.id].filter(Boolean).join(' '));

  function atualizarEnvio() {
    const tamanho = pergunta.value.length;
    contador.textContent = `${tamanho}/${pergunta.maxLength}`;

    const semConteudo = !pergunta.value.trim() && !imagem?.files?.length;
    const desabilitado = pergunta.disabled || semConteudo ||
      tamanho > pergunta.maxLength;

    if (enviar.disabled !== desabilitado) {
      enviar.disabled = desabilitado;
    }
  }

  pergunta.addEventListener('input', atualizarEnvio);
  imagem?.addEventListener('change', atualizarEnvio);
  document.getElementById('imagem-remover')
    ?.addEventListener('click', atualizarEnvio);

  const estadoEnvio = new MutationObserver(atualizarEnvio);
  estadoEnvio.observe(pergunta, {
    attributes: true,
    attributeFilter: ['disabled']
  });
  estadoEnvio.observe(enviar, {
    attributes: true,
    attributeFilter: ['disabled']
  });

  formulario.addEventListener('submit', (evento) => {
    if (pergunta.value.length <= pergunta.maxLength) return;
    evento.preventDefault();
    evento.stopImmediatePropagation();
  }, true);

  atualizarEnvio();
})();

(() => {
  const sidebar = document.querySelector('.app-layout .sidebar');
  const rodape = sidebar?.querySelector('.sidebar-bottom');
  const saldo = document.querySelector('#page-chat #creditos');

  if (!rodape || !saldo || sidebar.querySelector('.progresso-aluno')) return;

  const cartao = document.createElement('section');
  cartao.className = 'progresso-aluno';
  cartao.setAttribute('aria-labelledby', 'progresso-aluno-titulo');
  cartao.innerHTML = `
    <h2 id="progresso-aluno-titulo">Seu progresso</h2>
    <dl>
      <div>
        <dt>Medalha atual</dt>
        <dd>Indisponível</dd>
      </div>
      <div>
        <dt>Créditos</dt>
        <dd data-progresso-creditos>—</dd>
      </div>
    </dl>
    <p>O progresso da próxima medalha ainda não está disponível.</p>
    <a href="desempenho.php">Ver meu desempenho</a>
  `;

  const campoSaldo = cartao.querySelector('[data-progresso-creditos]');

  function atualizarSaldo() {
    const numero = saldo.textContent.match(/\d+/)?.[0];
    campoSaldo.textContent = numero ?? '—';
  }

  rodape.prepend(cartao);
  atualizarSaldo();

  new MutationObserver(atualizarSaldo).observe(saldo, {
    childList: true,
    characterData: true,
    subtree: true
  });
})();

(() => {
  if (!/(^|\/)desempenho\.php$/.test(location.pathname)) return;

  function montarDesempenho() {
    const anterior = document.querySelector('.figma-page-wrap');
    if (!anterior || document.querySelector('.desempenho-painel')) return;

    const dadosReais = anterior.hasAttribute('data-dados-reais');
    const bancoIndisponivel = /banco (?:está )?indisponível/i.test(anterior.textContent);
    const cartoes = [...anterior.querySelectorAll('.a6-kpi-card')];

    function lerIndicador(rotulo) {
      if (!dadosReais) return null;

      const cartao = cartoes.find((item) =>
        rotulo.test(item.querySelector('.kpi-label')?.textContent.trim() || '')
      );
      const valor = cartao?.querySelector('.kpi-val')?.textContent.trim();
      if (!valor) return null;

      return {
        valor,
        detalhe: cartao.querySelector('.kpi-sub')?.textContent.trim() || ''
      };
    }

    const creditos = lerIndicador(/^Créditos(?: restantes)?$/i);
    const colaboracao = lerIndicador(/^Provas enviadas$/i);
    const sequencia = !bancoIndisponivel && lerIndicador(/^Dias seguidos$/i);
    const grafico = dadosReais && !bancoIndisponivel
      ? anterior.querySelector('.semana')
      : null;

    const painel = document.createElement('section');
    painel.className = 'desempenho-painel';
    painel.setAttribute('aria-labelledby', 'desempenho-titulo');
    painel.innerHTML = `
      <header class="desempenho-cabecalho">
        <h1 id="desempenho-titulo">Seu desempenho</h1>
      </header>

      <div class="desempenho-resumo">
        <article class="desempenho-card">
          <span class="desempenho-rotulo">Créditos</span>
          <strong class="desempenho-valor" data-campo="creditos">—</strong>
          <p data-campo="creditos-detalhe">Saldo indisponível.</p>
        </article>

        <article class="desempenho-card">
          <span class="desempenho-rotulo">Colaboração</span>
          <strong class="desempenho-valor" data-campo="provas">—</strong>
          <p data-campo="provas-detalhe">Dados de envio e aprovação indisponíveis.</p>
        </article>
      </div>

      <article class="desempenho-card desempenho-desafio">
        <span class="desempenho-rotulo">Desafio da semana</span>
        <h2>Progresso do desafio</h2>
        <div class="desempenho-trilho" aria-hidden="true"></div>
        <p>Meta, progresso e recompensa indisponíveis.</p>
      </article>

      <div class="desempenho-detalhes">
        <article class="desempenho-card" data-campo="semana">
          <h2>Sua semana</h2>
          <ul class="desempenho-dias" aria-hidden="true">
            <li>seg</li><li>ter</li><li>qua</li><li>qui</li>
            <li>sex</li><li>sáb</li><li>dom</li>
          </ul>
          <p data-campo="semana-detalhe">Histórico de interações indisponível.</p>
        </article>

        <div class="desempenho-coluna">
          <article class="desempenho-card">
            <h2>Conquistas</h2>
            <ul class="desempenho-tags">
              <li data-campo="sequencia" hidden></li>
            </ul>
            <p>Dados de medalhas indisponíveis.</p>
          </article>

          <article class="desempenho-card">
            <h2>Origem dos créditos</h2>
            <dl class="desempenho-origem">
              <div><dt>Saldo inicial</dt><dd>—</dd></div>
              <div><dt>Interações com o sistema</dt><dd>—</dd></div>
              <div><dt>Créditos concedidos</dt><dd>—</dd></div>
              <div><dt>Créditos usados</dt><dd>—</dd></div>
              <div><dt>Saldo de créditos</dt><dd data-campo="saldo">—</dd></div>
            </dl>
          </article>
        </div>
      </div>
    `;

    const campo = (nome) => painel.querySelector(`[data-campo="${nome}"]`);

    if (creditos) {
      campo('creditos').textContent = creditos.valor;
      campo('saldo').textContent = creditos.valor;
      campo('creditos-detalhe').textContent = creditos.detalhe || 'Saldo atual';
    }

    if (colaboracao) {
      campo('provas').textContent = colaboracao.valor;
      campo('provas-detalhe').textContent = colaboracao.detalhe || 'Provas enviadas';
    }

    if (sequencia && Number(sequencia.valor) > 0) {
      const dias = Number(sequencia.valor);
      campo('sequencia').textContent = dias === 1 ? '1 dia seguido' : `${dias} dias seguidos`;
      campo('sequencia').hidden = false;
    }

    if (grafico) {
      const descricao = grafico.parentElement.querySelector('.meta');
      campo('semana').querySelector('.desempenho-dias').replaceWith(grafico);
      campo('semana-detalhe').textContent = descricao?.textContent.trim() ||
        'Perguntas registradas por dia nesta semana.';
    }

    if (dadosReais) {
      const outros = document.createElement('details');
      outros.className = 'desempenho-card desempenho-outros';

      const resumo = document.createElement('summary');
      resumo.textContent = 'Outros indicadores e dúvidas com o professor';
      outros.append(resumo);

      anterior.querySelector('.figma-page-head')?.remove();
      outros.append(anterior);
      painel.append(outros);
    } else {
      anterior.remove();
    }

    return painel;
  }

  function iniciar() {
    // Espera o script original montar a página antes de adaptar os cartões.
    requestAnimationFrame(() => {
      const anterior = document.querySelector('.figma-page-wrap');
      if (!anterior || document.querySelector('.desempenho-painel')) return;

      // Mantém a posição original no conteúdo, inclusive quando o bloco antigo é movido.
      const ponto = document.createElement('div');
      anterior.before(ponto);

      const painel = montarDesempenho();
      if (painel) montarDesempenhoNaPagina(ponto, painel);
    });
  }

  function montarDesempenhoNaPagina(ponto, painel) {
    ponto.replaceWith(painel);
    document.body.classList.add('desempenho-revisado');
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', iniciar, { once: true });
  } else {
    iniciar();
  }
})();

(() => {
  function instalarTelasAluno() {
    const conteudo = document.querySelector('.content');
    const menu = document.querySelector('.sidebar-menu');
    const chat = document.getElementById('page-chat');

    if (!conteudo || !menu || document.body.dataset.role === 'professor') return;

    const rotaConquistas = '#minhas-conquistas';
    const link = document.createElement('a');
    link.className = 'nav-item';
    link.href = chat ? rotaConquistas : `tutor.php?view=chat${rotaConquistas}`;
    link.textContent = 'Minhas conquistas';

    const desempenho = menu.querySelector('a[href="desempenho.php"]');
    if (desempenho) desempenho.after(link);
    else menu.append(link);

    if (!chat) return;

    const conquistas = document.createElement('section');
    conquistas.id = 'tela-minhas-conquistas';
    conquistas.hidden = true;
    conquistas.setAttribute('aria-labelledby', 'titulo-minhas-conquistas');
    conquistas.innerHTML = `
      <a class="button-outline" href="#chat">← Voltar ao chat</a>
      <h1 id="titulo-minhas-conquistas" tabindex="-1">Minhas conquistas</h1>
      <p>As medalhas já conquistadas serão exibidas quando o histórico estiver disponível.</p>
      <h2>Medalhas do Tutor</h2>
      <ul class="conquistas-medalhas"></ul>
    `;

    const medalhas = [
      ['Iniciante', '5 dias de uso'],
      ['Constante', '7 dias seguidos'],
      ['Desafiador', 'Metade dos desafios do período'],
      ['Colaborador', 'Uma prova aprovada'],
      ['Frequente', '15 dias de uso'],
      ['Dedicado', '30 dias de uso'],
      ['Mestre dos desafios', 'Todos os desafios do período'],
      ['Preparado para a prova', 'Um treino pela prova concluído']
    ];

    const lista = conquistas.querySelector('.conquistas-medalhas');
    for (const [nome, criterio] of medalhas) {
      const item = document.createElement('li');
      const imagem = document.createElement('img');
      imagem.src = 'assets/icons/medal.svg';
      imagem.alt = '';

      const titulo = document.createElement('strong');
      titulo.textContent = nome;

      const regra = document.createElement('small');
      regra.textContent = criterio;

      const estado = document.createElement('small');
      estado.textContent = 'Status indisponível';

      item.append(imagem, titulo, regra, estado);
      lista.append(item);
    }

    conteudo.append(conquistas);

    const linkChat = menu.querySelector('[data-home]');
    const chatEstavaAtivo = linkChat?.classList.contains('active');

    function atualizarTela() {
      const aberta = location.hash === rotaConquistas;
      const mudou = conquistas.hidden === aberta;
      conquistas.hidden = !aberta;
      link.classList.toggle('active', aberta);

      if (aberta) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');

      if (chatEstavaAtivo) linkChat.classList.toggle('active', !aberta);

      if (aberta && mudou) {
        conquistas.querySelector('h1').focus({ preventScroll: true });
        window.scrollTo(0, 0);
      }
    }

    window.addEventListener('hashchange', atualizarTela);

    // Permite passar de Conquistas para o perfil pelo menu do cabeçalho.
    document.addEventListener('click', (evento) => {
      if (!evento.target.closest('[data-open-profile-view]') ||
          location.hash !== rotaConquistas) return;

      const url = new URL(location.href);
      url.hash = '';
      history.replaceState(history.state, '', url);
      atualizarTela();
    }, true);

    link.addEventListener('click', () => {
      const fechar = document.querySelector(
        '#profile-subviews-host .aluno-subview:not(.is-hidden) [data-close-profile-view]'
      );
      fechar?.click();
    });

    atualizarTela();
    instalarGravacao();
  }

  function instalarGravacao() {
    const rodape = document.querySelector('#chat-form .composer-footer');
    if (!rodape || document.getElementById('dialogo-gravar-audio')) return;

    const abrir = document.createElement('button');
    abrir.type = 'button';
    abrir.className = 'button-outline';
    abrir.textContent = 'Gravar áudio';

    const dialogo = document.createElement('dialog');
    dialogo.id = 'dialogo-gravar-audio';
    dialogo.setAttribute('aria-labelledby', 'titulo-gravar-audio');
    dialogo.innerHTML = `
      <h2 id="titulo-gravar-audio">Gravar áudio</h2>
      <p>Grave uma dúvida ou um trecho autorizado da aula. Depois, você pode ouvir e baixar o áudio.</p>
      <p data-gravacao-status role="status">O microfone será solicitado ao iniciar.</p>
      <audio controls hidden></audio>
      <div class="gravacao-acoes">
        <button type="button" class="button-primary" data-gravar>Iniciar gravação</button>
        <button type="button" class="button-outline" data-parar disabled>Parar</button>
        <a class="button-outline" data-baixar hidden>Baixar áudio</a>
        <button type="button" class="button-outline" data-fechar>Fechar</button>
      </div>
    `;

    document.body.append(dialogo);
    rodape.prepend(abrir);

    const iniciar = dialogo.querySelector('[data-gravar]');
    const parar = dialogo.querySelector('[data-parar]');
    const baixar = dialogo.querySelector('[data-baixar]');
    const status = dialogo.querySelector('[data-gravacao-status]');
    const player = dialogo.querySelector('audio');

    let gravador;
    let urlAudio;
    let tentativa = 0;

    function limparAudio() {
      if (urlAudio) URL.revokeObjectURL(urlAudio);
      urlAudio = undefined;
      player.pause();
      player.removeAttribute('src');
      player.load();
      player.hidden = true;
      baixar.removeAttribute('href');
      baixar.hidden = true;
    }

    abrir.addEventListener('click', () => dialogo.showModal());
    dialogo.querySelector('[data-fechar]')
      .addEventListener('click', () => dialogo.close());

    iniciar.addEventListener('click', async () => {
      if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
        status.textContent = 'A gravação requer um navegador compatível e acesso por HTTPS.';
        return;
      }

      const pedido = ++tentativa;
      iniciar.disabled = true;
      status.textContent = 'Aguardando permissão do microfone…';
      let stream;

      try {
        stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        if (!dialogo.open || pedido !== tentativa) {
          stream.getTracks().forEach((faixa) => faixa.stop());
          return;
        }

        const atual = new MediaRecorder(stream);
        const partes = [];
        gravador = atual;

        atual.addEventListener('dataavailable', (evento) => {
          if (evento.data.size) partes.push(evento.data);
        });

        atual.addEventListener('stop', () => {
          stream.getTracks().forEach((faixa) => faixa.stop());
          if (gravador !== atual || !dialogo.open) return;

          gravador = undefined;
          parar.disabled = true;
          iniciar.disabled = false;

          if (!partes.length) {
            status.textContent = 'Nenhum áudio foi capturado. Tente gravar novamente.';
            return;
          }

          const tipo = atual.mimeType || partes[0].type;
          const audio = new Blob(partes, { type: tipo });
          urlAudio = URL.createObjectURL(audio);
          player.src = urlAudio;
          player.hidden = false;

          const extensao = tipo.includes('mp4') ? 'm4a'
            : tipo.includes('ogg') ? 'ogg' : 'webm';

          baixar.href = urlAudio;
          baixar.download = `gravacao-tutor.${extensao}`;
          baixar.hidden = false;
          status.textContent = 'Gravação concluída. Ouça ou baixe o áudio.';
        });

        atual.addEventListener('error', () => {
          stream.getTracks().forEach((faixa) => faixa.stop());
          if (gravador !== atual || !dialogo.open) return;
          gravador = undefined;
          parar.disabled = true;
          iniciar.disabled = false;
          status.textContent = 'Não foi possível concluir a gravação.';
        });

        atual.start();
        limparAudio();
        status.textContent = 'Gravando…';
        parar.disabled = false;
      } catch {
        stream?.getTracks().forEach((faixa) => faixa.stop());
        if (pedido !== tentativa) return;
        gravador = undefined;
        iniciar.disabled = false;
        status.textContent = 'Não foi possível usar o microfone. Confira a permissão no navegador.';
      }
    });

    parar.addEventListener('click', () => {
      if (gravador?.state !== 'recording') return;
      parar.disabled = true;
      gravador.stop();
    });

    dialogo.addEventListener('close', () => {
      tentativa += 1;
      const atual = gravador;
      gravador = undefined;
      if (atual?.state === 'recording') atual.stop();
      atual?.stream.getTracks().forEach((faixa) => faixa.stop());
      limparAudio();
      iniciar.disabled = false;
      parar.disabled = true;
      status.textContent = 'O microfone será solicitado ao iniciar.';
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', instalarTelasAluno, { once: true });
  } else {
    instalarTelasAluno();
  }
})();