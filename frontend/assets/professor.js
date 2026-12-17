'use strict';
(() => {
  if (document.body.dataset.role !== 'professor') return;

  // Variável preparada para o link do vídeo tutorial quando estiver pronto:
  const VIDEO_TUTORIAL_URL = '';

  // 1. Limpa qualquer label "PROFESSOR" duplicado no sidebar e remove "Minhas dúvidas"
  function limparSidebarProfessor() {
    document.querySelectorAll('.sidebar .sidebar-section-label').forEach((lbl) => lbl.remove());
    document.querySelectorAll('.sidebar a[href*="duvidas.php"], .sidebar .nav-item').forEach((el) => {
      if ((el.textContent || '').trim().toLowerCase() === 'minhas dúvidas' && !el.dataset.goView) {
        el.remove();
      }
    });
  }

  const ITENS_MENU_FIGMA = [
    { slug: 'painel',            rotulo: 'Painel' },
    { slug: 'duvidas',           rotulo: 'Dúvidas pendentes' },
    { slug: 'historico-duvidas', rotulo: 'Histórico de dúvidas' },
    { slug: 'materiais',         rotulo: 'Materiais' },
    { slug: 'materiais-alunos',  rotulo: 'Materiais de alunos' },
    { slug: 'provas',            rotulo: 'Banco de provas' },
    { slug: 'configurar',        rotulo: 'Configurar o Tutor' },
    { slug: 'conversas',         rotulo: 'Conversas dos alunos' },
    { slug: 'relatorios',        rotulo: 'Relatórios' },
    { slug: 'conheca',           rotulo: 'Conheça o Tutor' }
  ];

  const sidebarMenu = document.querySelector('.sidebar-menu');
  if (sidebarMenu) {
    limparSidebarProfessor();
    sidebarMenu.innerHTML = `<div class="sidebar-section-label">PROFESSOR</div>` +
      ITENS_MENU_FIGMA.map((item, idx) => `
        <button type="button" class="nav-item ${idx === 0 ? 'active' : ''}" data-go-view="${item.slug}">
          ${item.rotulo}
        </button>
      `).join('');

    // Observa caso tutor.js tente re-injetar "Minhas dúvidas" depois
    new MutationObserver(() => {
      sidebarMenu.querySelectorAll('a[href*="duvidas.php"]').forEach((a) => a.remove());
    }).observe(sidebarMenu, { childList: true });
  }

  // 2. Cabeçalho (Topbar) exato do Figma com Sininho de Avisos ao lado do Perfil
  const topbar = document.querySelector('.topbar');
  if (topbar) {
    topbar.innerHTML = `
      <div class="prof-pill" id="prof-topbar-crumb">
        <span>Professor</span>
        <span class="sep">/</span>
        <strong id="prof-breadcrumb-atual">Painel</strong>
      </div>
      <div class="prof-user-group">
        <button type="button" class="prof-icon-circle" id="btn-sininho-avisos" data-go-view="avisos" title="Avisos e notificações" aria-label="Avisos e notificações">
          <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"></path>
            <path d="M13.73 21a2 2 0 0 1-3.46 0"></path>
          </svg>
          <span class="prof-bell-badge" id="badge-sininho-avisos">3</span>
        </button>
        <div class="prof-pill">
          <span>Professor — Marina</span>
        </div>
        <button type="button" class="prof-icon-circle" title="Perfil do professor" aria-label="Perfil do professor">
          <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path>
            <circle cx="12" cy="7" r="4"></circle>
          </svg>
        </button>
      </div>
    `;
  }

  // 3. Navegação SPA entre todas as telas do professor
  const views = document.querySelectorAll('[data-prof-view]');
  const crumbAtual = document.getElementById('prof-breadcrumb-atual');

  function atualizarBreadcrumb(textoCompleto) {
    if (!crumbAtual) return;
    crumbAtual.innerHTML = textoCompleto
      .replace(/^Professor\s*\/\s*/, '')
      .replace(/\s*\/\s*/g, ' <span class="sep">/</span> ');
  }

  function abrirTela(slug, triggerEl) {
    // "Conheça o Tutor" abre o modal P14 sobre a tela atual, mantendo o item destacado
    if (slug === 'conheca') {
      document.querySelectorAll('.sidebar-menu .nav-item').forEach((item) => {
        item.classList.toggle('active', item.dataset.goView === 'conheca');
      });
      const modalConheca = document.getElementById('modal-conheca-tutor');
      if (modalConheca) {
        resetarModalConheca();
        modalConheca.hidden = false;
      }
      return;
    }

    if (!views.length) return;
    views.forEach((sec) => {
      sec.hidden = sec.dataset.profView !== slug;
    });

    // Quando abre Avisos pelo sininho, mantém "Painel" destacado na sidebar como no print W4
    const menuSlug = slug === 'enviar-material' ? 'materiais' : (slug === 'avisos' ? 'painel' : slug);
    document.querySelectorAll('.sidebar-menu .nav-item').forEach((item) => {
      item.classList.toggle('active', item.dataset.goView === menuSlug);
    });

    const alvo = document.querySelector(`[data-prof-view="${slug}"]`);
    if (alvo) {
      atualizarBreadcrumb(alvo.dataset.profCrumb || slug);
    }

    if (triggerEl?.dataset.presetEmenta === '1') {
      const tipoSel = document.getElementById('env-mat-tipo');
      const chkEmenta = document.getElementById('check-arquivo-ementa');
      const nomeInput = document.getElementById('env-mat-nome');
      if (tipoSel) tipoSel.value = 'Ementa da matéria';
      if (chkEmenta) chkEmenta.checked = true;
      if (nomeInput) nomeInput.value = 'Ementa 2026.1 — Engenharia de Software';
    }

    const url = new URL(location.href);
    url.searchParams.set('tela', slug);
    history.replaceState({ tela: slug }, '', url.pathname + url.search);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  document.addEventListener('click', (e) => {
    const trigger = e.target.closest('[data-go-view]');
    if (trigger) {
      e.preventDefault();
      e.stopPropagation();
      abrirTela(trigger.dataset.goView, trigger);
    }
  });

  const paramsInicial = new URLSearchParams(location.search);
  const telaInicial = paramsInicial.get('tela');
  if (telaInicial && telaInicial !== 'conheca' && document.querySelector(`[data-prof-view="${telaInicial}"]`)) {
    abrirTela(telaInicial);
  } else {
    abrirTela('painel');
    if (telaInicial === 'conheca') abrirTela('conheca');
  }

  // 4. Relatórios: alternância entre as 3 opções (Adesão, Qualidade, Analítico)
  document.querySelectorAll('[data-rel-target]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const alvo = btn.dataset.relTarget;
      document.querySelectorAll('[data-relatorio-subview]').forEach((sub) => {
        sub.hidden = sub.dataset.relatorioSubview !== alvo;
      });
      if (alvo === 'adesao') atualizarBreadcrumb('Professor / Adesão e participação');
      if (alvo === 'qualidade') atualizarBreadcrumb('Professor / Relatórios / Qualidade');
      if (alvo === 'analitico') atualizarBreadcrumb('Professor / Relatórios / Painel analítico');
    });
  });

  // Exportação CSV funcional para Histórico de Dúvidas e Relatórios
  function baixarCsv(nomeArquivo, linhas) {
    const csv = '\uFEFF' + linhas.map((l) => l.map((c) => `"${String(c).replace(/"/g, '""')}"`).join(';')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = nomeArquivo;
    a.click();
    URL.revokeObjectURL(url);
  }

  document.getElementById('btn-exportar-historico-csv')?.addEventListener('click', () => {
    baixarCsv('historico-duvidas-tutor-iesb.csv', [
      ['Aluno', 'Pergunta', 'Matéria', 'Situação', 'Data'],
      ['Lucas Andrade', 'O que é normalização até a 3FN?', 'Banco de Dados', 'Aberta', '21/11/2026'],
      ['Beatriz Nunes', 'Como funciona o commit em duas fases?', 'Banco de Dados', 'Respondida', '20/11/2026'],
      ['Tiago Ramos', 'Posso usar IA para escrever meu TCC?', 'Eng. de Software', 'Respondida', '19/11/2026'],
      ['Júlia Campos', 'Diferença entre índice e chave primária', 'Banco de Dados', 'Não consegui responder', '15/11/2026']
    ]);
  });

  document.querySelectorAll('.btn-exportar-relatorio-csv').forEach((btn) => {
    btn.addEventListener('click', () => {
      const tipo = btn.dataset.relTipo;
      if (tipo === 'qualidade') {
        baixarCsv('qualidade-respostas-tutor-iesb.csv', [
          ['Matéria', 'Respostas', 'Úteis', 'Não úteis', 'Reportes', 'Situação'],
          ['Banco de Dados', '1284', '88%', '8%', '3', 'Abaixo da meta'],
          ['Engenharia de Software', '902', '91%', '6%', '2', 'Na meta'],
          ['Estruturas de Dados', '715', '79%', '15%', '1', 'Atenção']
        ]);
      } else {
        baixarCsv('adesao-participacao-tutor-iesb.csv', [
          ['Turma', 'Alunos', 'Ativos', 'Adesão', 'Perguntas', 'Participação'],
          ['ADS-2026.1 A', '45', '31', '69%', '214', 'Alta: 3,2 perguntas por aluno ativo'],
          ['ADS-2026.1 B', '44', '22', '50%', '96', 'Média: 1,8 pergunta por aluno ativo']
        ]);
      }
    });
  });

  // 5. P8 — Filtros combinados do Histórico de Dúvidas
  const histBusca = document.getElementById('hist-duv-busca');
  const histMat = document.getElementById('hist-duv-materia');
  const histSit = document.getElementById('hist-duv-situacao');

  function filtrarHistoricoDuvidas() {
    const q = (histBusca?.value || '').trim().toLowerCase();
    const mat = histMat?.value || 'todas';
    const sit = histSit?.value || 'todas';

    document.querySelectorAll('#tabela-hist-duvidas tbody tr').forEach((tr) => {
      const okQ = !q || tr.textContent.toLowerCase().includes(q);
      const okMat = mat === 'todas' || tr.dataset.materia === mat;
      const okSit = sit === 'todas' || tr.dataset.situacao === sit;
      tr.hidden = !(okQ && okMat && okSit);
    });
  }
  histBusca?.addEventListener('input', filtrarHistoricoDuvidas);
  histMat?.addEventListener('change', filtrarHistoricoDuvidas);
  histSit?.addEventListener('change', filtrarHistoricoDuvidas);

  // 6. W4 — Avisos e Notificações interativos
  const AVISOS_DADOS = [
    {
      tipo: 'SEM RESPOSTA NO MATERIAL',
      titulo: 'Normalização até a 3FN',
      meta: 'Lucas Andrade · hoje, 14:12 · modo Facilitador',
      pergunta: 'O que é normalização até a 3FN?',
      alertaTitulo: 'Fora do material desta disciplina',
      alertaTexto: 'O material de Banco de Dados ainda não trata desse assunto, então não vou responder por conta própria. Avisei o professor sobre a sua dúvida.',
      duvidaId: '1',
      aluno: 'Lucas Andrade',
      materia: 'Banco de Dados'
    },
    {
      tipo: 'RESPOSTA NÃO ÚTIL',
      titulo: 'Commit em duas fases',
      meta: 'Beatriz Nunes · hoje, 11:03 · modo Socrático',
      pergunta: 'Como funciona o commit em duas fases?',
      alertaTitulo: 'Avaliada como Não útil pelo aluno',
      alertaTexto: 'O protocolo 2PC coordena transações distribuídas em fase de preparação e fase de efetivação.',
      duvidaId: '2',
      aluno: 'Beatriz Nunes',
      materia: 'Banco de Dados'
    },
    {
      tipo: 'PEDIDO DE AJUDA',
      titulo: 'Terceira forma normal',
      meta: 'Tiago Ramos · ontem, 20:41 · modo Facilitador',
      pergunta: 'Não entendi como eliminar a dependência transitiva na tabela de pedidos.',
      alertaTitulo: 'Aluno solicitou revisão do professor',
      alertaTexto: 'Encaminhei esta dúvida para você complementar com um exemplo prático da disciplina.',
      duvidaId: '3',
      aluno: 'Tiago Ramos',
      materia: 'Banco de Dados'
    },
    {
      tipo: 'TEMA SENSÍVEL',
      titulo: 'Uso de IA no TCC',
      meta: 'Júlia Campos · 05/11 · modo Socrático',
      pergunta: 'Posso usar IA para escrever meu TCC?',
      alertaTitulo: 'Tema acadêmico sensível encaminhado',
      alertaTexto: 'Orientei o aluno a consultar as normas acadêmicas do IESB e encaminhei para sua ciência.',
      duvidaId: '4',
      aluno: 'Júlia Campos',
      materia: 'Eng. de Software'
    }
  ];

  document.querySelectorAll('#lista-avisos-w4 .prof-aviso-card').forEach((card) => {
    card.addEventListener('click', () => {
      document.querySelectorAll('#lista-avisos-w4 .prof-aviso-card').forEach((c) => c.classList.remove('active'));
      card.classList.add('active');
      const idx = Number(card.dataset.avisoIdx || 0);
      const item = AVISOS_DADOS[idx];
      if (!item) return;

      document.getElementById('aviso-det-tipo').textContent = item.tipo;
      document.getElementById('aviso-det-titulo').textContent = item.titulo;
      document.getElementById('aviso-det-meta').textContent = item.meta;
      document.getElementById('aviso-det-pergunta').textContent = item.pergunta;
      document.getElementById('aviso-det-alerta-titulo').textContent = item.alertaTitulo;
      document.getElementById('aviso-det-alerta-texto').textContent = item.alertaTexto;

      const btnResp = document.getElementById('btn-aviso-responder');
      if (btnResp) {
        btnResp.dataset.duvidaId = item.duvidaId;
        btnResp.dataset.duvidaAluno = item.aluno;
        btnResp.dataset.duvidaMateria = item.materia;
        btnResp.dataset.duvidaPergunta = item.pergunta;
        btnResp.dataset.duvidaIa = item.alertaTexto;
      }
    });
  });

  document.getElementById('btn-aviso-resolver')?.addEventListener('click', () => {
    const cardAtivo = document.querySelector('#lista-avisos-w4 .prof-aviso-card.active');
    const badge = cardAtivo?.querySelector('.prof-badge');
    if (badge && badge.textContent === 'novo') {
      badge.className = 'prof-badge is-neutral';
      badge.textContent = 'resolvido';
      const sininhoBadge = document.getElementById('badge-sininho-avisos');
      if (sininhoBadge) {
        const restantes = document.querySelectorAll('#lista-avisos-w4 .prof-badge.is-danger').length;
        sininhoBadge.textContent = String(restantes);
        sininhoBadge.hidden = restantes === 0;
      }
    }
  });

  // 7. P14 — Modal "Conheça o Tutor" (Passo 1 de 3 + botão Vídeo)
  const PASSOS_CONHECA = [
    {
      badge: 'Passo 1 de 3',
      titulo: 'Conheça o Tutor',
      desc: 'O Tutor responde aos seus alunos só com o material que você enviou, cita as fontes e encaminha para você as perguntas que não souber responder.',
      bullets: [
        'Envie e autorize os materiais da disciplina: aulas, apostilas e o áudio da aula.',
        'Responda as dúvidas que o Tutor encaminhar e acompanhe o histórico.',
        'Configure o tom do tutor e os objetivos da turma.'
      ]
    }
  ];

  function resetarModalConheca() {
    const p = PASSOS_CONHECA[0];
    document.getElementById('conheca-passo-badge').textContent = p.badge;
    document.getElementById('conheca-titulo').textContent = p.titulo;
    document.getElementById('conheca-desc').textContent = p.desc;
    document.getElementById('conheca-bullets').innerHTML = p.bullets.map((b) => `<li>${b}</li>`).join('');
  }

  document.getElementById('btn-conheca-video')?.addEventListener('click', (e) => {
    if (VIDEO_TUTORIAL_URL) {
      e.currentTarget.href = VIDEO_TUTORIAL_URL;
      e.currentTarget.target = '_blank';
    } else {
      e.preventDefault();
      alert('O vídeo tutorial do professor está em finalização e será vinculado aqui em breve.');
    }
  });

  // 8. Abas de filtro com contadores (P1 Dúvidas, P6 Materiais, P3 Materiais de Alunos)
  document.querySelectorAll('[data-prof-tabs]').forEach((grupo) => {
    const container = document.querySelector(grupo.dataset.profTabs);
    if (!container) return;

    grupo.querySelectorAll('.prof-tab').forEach((tab) => {
      tab.addEventListener('click', () => {
        grupo.querySelectorAll('.prof-tab').forEach((t) => t.classList.remove('active'));
        tab.classList.add('active');
        const filtro = tab.dataset.filter || 'todos';
        container.querySelectorAll('[data-status]').forEach((item) => {
          item.hidden = filtro !== 'todos' && item.dataset.status !== filtro;
        });
      });
    });
  });

  // 9. Modais genéricos e Responder Dúvida
  document.querySelectorAll('[data-open-modal]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const modal = document.getElementById(btn.dataset.openModal);
      if (modal) modal.hidden = false;
    });
  });

  document.querySelectorAll('[data-close-modal]').forEach((btn) => {
    btn.addEventListener('click', () => {
      btn.closest('.prof-modal-backdrop').hidden = true;
    });
  });

  document.querySelectorAll('.prof-modal-backdrop').forEach((backdrop) => {
    backdrop.addEventListener('click', (e) => {
      if (e.target === backdrop) backdrop.hidden = true;
    });
  });

  document.querySelectorAll('.btn-abrir-responder').forEach((btn) => {
    btn.addEventListener('click', () => {
      const modal = document.getElementById('modal-responder-duvida');
      if (!modal) return;
      document.getElementById('modal-duvida-id').value = btn.dataset.duvidaId || '';
      document.getElementById('modal-duvida-meta').textContent = `${btn.dataset.duvidaAluno} · ${btn.dataset.duvidaMateria}`;
      document.getElementById('modal-duvida-pergunta').textContent = btn.dataset.duvidaPergunta || '';
      document.getElementById('modal-duvida-ia').textContent = btn.dataset.duvidaIa || '';
      document.getElementById('modal-duvida-textarea').value = btn.dataset.duvidaResp || '';
      modal.hidden = false;
    });
  });

  // 10. Tela P7: Envio de Material
  const checkAutorizo = document.getElementById('check-autorizo-material');
  const btnEnviarMaterial = document.getElementById('btn-enviar-material');
  const dropzone = document.getElementById('prof-dropzone');
  const fileInput = document.getElementById('prof-file-input');

  if (checkAutorizo && btnEnviarMaterial) {
    const syncAutorizacao = () => { btnEnviarMaterial.disabled = !checkAutorizo.checked; };
    checkAutorizo.addEventListener('change', syncAutorizacao);
    syncAutorizacao();

    btnEnviarMaterial.addEventListener('click', () => {
      const materia = document.getElementById('env-mat-materia')?.value || 'Banco de Dados';
      const nome = document.getElementById('env-mat-nome')?.value.trim() || 'Novo material.pdf';
      const isEmenta = document.getElementById('check-arquivo-ementa')?.checked;
      const tbody = document.getElementById('tbody-materiais-p6');

      if (tbody) {
        const tr = document.createElement('tr');
        tr.dataset.status = 'processando';
        tr.innerHTML = `
          <td>${isEmenta ? '<span class="prof-badge is-danger" style="margin-right:8px;">Ementa</span>' : ''}<strong>${nome}</strong></td>
          <td>PDF</td>
          <td>${materia}</td>
          <td class="cell-muted">Agora</td>
          <td><span class="prof-badge is-warning">Processando</span></td>
          <td><button type="button" class="prof-link">Acompanhar</button></td>
        `;
        tbody.prepend(tr);
      }

      if (isEmenta) document.getElementById('banner-ementa-pendente')?.remove();
      checkAutorizo.checked = false;
      syncAutorizacao();
      abrirTela('materiais');
    });
  }

  if (dropzone && fileInput) {
    dropzone.addEventListener('click', () => fileInput.click());
    fileInput.addEventListener('change', () => {
      const arquivo = fileInput.files?.[0];
      if (!arquivo) return;
      document.getElementById('proc-arquivo-nome').textContent = arquivo.name;
      document.getElementById('proc-arquivo-status').textContent = 'Processando · 25%';
      document.getElementById('proc-arquivo-bar').style.width = '25%';
    });
  }

  // 11. Tela P3: Materiais enviados por alunos
  document.querySelectorAll('[data-mat-aluno-acao]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const acao = btn.dataset.matAlunoAcao;
      const tr = btn.closest('tr');
      if (!tr) return;
      tr.dataset.status = acao;
      tr.hidden = true;

      const aprovados = document.querySelectorAll('#tabela-mat-alunos tbody tr[data-status="aprovado"]').length;
      const reprovados = document.querySelectorAll('#tabela-mat-alunos tbody tr[data-status="reprovado"]').length;
      const aguardando = document.querySelectorAll('#tabela-mat-alunos tbody tr[data-status="aguardando"]').length;

      document.getElementById('tab-mat-aguardando').textContent = `Aguardando (${aguardando})`;
      document.getElementById('tab-mat-aprovados').textContent = aprovados ? `Aprovados (${aprovados})` : 'Aprovados';
      document.getElementById('tab-mat-reprovados').textContent = reprovados ? `Reprovados (${reprovados})` : 'Reprovados';
    });
  });

  // 12. Tela P2 e Modal P12: Configurar Tutor e Clonar Configuração
  document.querySelectorAll('.prof-tone-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.prof-tone-btn').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
    });
  });

  const listaObjetivos = document.getElementById('prof-objetivos-list');
  const btnAbrirNovoObj = document.getElementById('btn-abrir-novo-objetivo');
  const boxNovoObj = document.getElementById('box-novo-objetivo');

  if (listaObjetivos) {
    listaObjetivos.addEventListener('click', (e) => {
      const item = e.target.closest('.prof-objetivo-item');
      if (!item) return;
      if (e.target.matches('[data-move="up"]') && item.previousElementSibling) {
        listaObjetivos.insertBefore(item, item.previousElementSibling);
      } else if (e.target.matches('[data-move="down"]') && item.nextElementSibling) {
        listaObjetivos.insertBefore(item.nextElementSibling, item);
      } else if (e.target.matches('[data-remove-objetivo]')) {
        item.remove();
      } else if (e.target.matches('[data-edit-objetivo]')) {
        const strong = item.querySelector('strong');
        const novo = prompt('Editar título do objetivo:', strong?.textContent || '');
        if (novo && novo.trim() && strong) strong.textContent = novo.trim();
      }
    });
  }

  btnAbrirNovoObj?.addEventListener('click', () => { if (boxNovoObj) boxNovoObj.hidden = false; });
  document.getElementById('btn-cancelar-novo-objetivo')?.addEventListener('click', () => { if (boxNovoObj) boxNovoObj.hidden = true; });
  document.getElementById('btn-salvar-novo-objetivo')?.addEventListener('click', () => {
    const titulo = document.getElementById('novo-obj-titulo')?.value.trim();
    const orientacao = document.getElementById('novo-obj-orientacao')?.value.trim();
    if (!titulo || !listaObjetivos) return;
    const div = document.createElement('div');
    div.className = 'prof-objetivo-item';
    div.innerHTML = `
      <span style="color:var(--muted);cursor:grab;">⋮⋮</span>
      <div class="prof-objetivo-body"><strong></strong><span></span></div>
      <div class="prof-objetivo-controls">
        <button type="button" class="prof-link" data-move="up">↑</button>
        <button type="button" class="prof-link" data-move="down">↓</button>
        <button type="button" class="prof-link" data-edit-objetivo>Editar</button>
        <button type="button" class="prof-link" data-remove-objetivo>Excluir</button>
      </div>
    `;
    div.querySelector('strong').textContent = titulo;
    div.querySelector('span').textContent = orientacao ? `Orientação: ${orientacao}` : 'Orientação: Seguir materiais da disciplina.';
    listaObjetivos.appendChild(div);
    document.getElementById('novo-obj-titulo').value = '';
    document.getElementById('novo-obj-orientacao').value = '';
    boxNovoObj.hidden = true;
  });

  document.getElementById('btn-salvar-config-tutor')?.addEventListener('click', (e) => {
    const btn = e.currentTarget;
    btn.textContent = 'Salvo!';
    setTimeout(() => { btn.textContent = 'Salvar'; }, 1800);
  });

  const modalClonar = document.getElementById('modal-clonar-config');
  if (modalClonar) {
    const checksMat = modalClonar.querySelectorAll('.clonar-mat-check');
    const badgeCount = modalClonar.querySelector('#clonar-mat-count');
    const updateCount = () => {
      const marcados = [...checksMat].filter((c) => c.checked).length;
      if (badgeCount) badgeCount.textContent = `${marcados} de ${checksMat.length} selecionados`;
    };
    checksMat.forEach((c) => c.addEventListener('change', updateCount));
    updateCount();

    document.getElementById('btn-confirmar-clonar')?.addEventListener('click', () => {
      const origem = document.getElementById('clonar-turma-origem')?.value || 'ADS-2025.2 A';
      modalClonar.hidden = true;
      alert(`Configuração clonada de "${origem}" com sucesso!`);
    });
  }

  // 13. Tela P9: Conversas dos alunos
  document.getElementById('conv-filtro-busca')?.addEventListener('input', (e) => {
    const termo = e.target.value.trim().toLowerCase();
    document.querySelectorAll('#tabela-conversas-alunos tbody tr').forEach((tr) => {
      tr.hidden = termo !== '' && !tr.textContent.toLowerCase().includes(termo);
    });
  });

  document.querySelectorAll('.btn-ler-conversa').forEach((btn) => {
    btn.addEventListener('click', () => {
      const modal = document.getElementById('modal-ler-conversa');
      const titulo = document.getElementById('modal-conv-titulo');
      if (titulo) titulo.textContent = `${btn.dataset.aluno} — ${btn.dataset.assunto}`;
      if (modal) modal.hidden = false;
    });
  });
})();