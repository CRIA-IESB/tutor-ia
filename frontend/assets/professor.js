'use strict';
(() => {
  if (document.body.dataset.role !== 'professor') return;

  // 1. Navegação entre views e seleção única no menu lateral
  const views = document.querySelectorAll('[data-prof-view]');
  const breadcrumb = document.getElementById('prof-breadcrumb-atual');

  function abrirTela(slug, navElement) {
    if (!views.length) return;
    views.forEach((sec) => {
      sec.hidden = sec.dataset.profView !== slug;
    });

    document.querySelectorAll('.sidebar-menu .nav-item').forEach((item) => {
      if (navElement && item.closest('.sidebar-menu')) {
        item.classList.toggle('active', item === navElement);
      } else {
        item.classList.toggle('active', item.dataset.goView === slug);
      }
    });

    const alvo = document.querySelector(`[data-prof-view="${slug}"]`);
    if (breadcrumb && alvo) {
      breadcrumb.textContent = alvo.dataset.profTitle || slug;
    }
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  document.querySelectorAll('[data-go-view]').forEach((el) => {
    el.addEventListener('click', (e) => {
      if (views.length) {
        e.preventDefault();
        abrirTela(el.dataset.goView, el.closest('.sidebar-menu') ? el : null);
      }
    });
  });

  // 2. Abas de filtro com contadores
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

  // 3. Busca instantânea em tabelas
  document.querySelectorAll('[data-table-search]').forEach((input) => {
    const tabela = document.querySelector(input.dataset.tableSearch);
    if (!tabela) return;
    input.addEventListener('input', () => {
      const termo = input.value.trim().toLowerCase();
      tabela.querySelectorAll('tbody tr').forEach((tr) => {
        tr.hidden = termo !== '' && !tr.textContent.toLowerCase().includes(termo);
      });
    });
  });

  // 4. Modais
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

  // 5. Tela P7: Checkbox de autorização de uso e Dropzone
  const checkAutorizo = document.getElementById('check-autorizo-material');
  const btnEnviarMaterial = document.getElementById('btn-enviar-material');
  const dropzone = document.getElementById('prof-dropzone');
  const fileInput = document.getElementById('prof-file-input');

  if (checkAutorizo && btnEnviarMaterial) {
    const syncAutorizacao = () => {
      btnEnviarMaterial.disabled = !checkAutorizo.checked;
    };
    checkAutorizo.addEventListener('change', syncAutorizacao);
    syncAutorizacao();
  }

  if (dropzone && fileInput) {
    dropzone.addEventListener('click', () => fileInput.click());
    fileInput.addEventListener('change', () => {
      const arquivo = fileInput.files?.[0];
      const tituloProc = document.getElementById('proc-arquivo-nome');
      if (arquivo && tituloProc) tituloProc.textContent = arquivo.name;
    });
  }

  // 6. Tela P2: Tom do tutor, reordenação e criação de novo objetivo
  document.querySelectorAll('.prof-tone-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.prof-tone-btn').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
    });
  });

  const listaObjetivos = document.getElementById('prof-objetivos-list');
  const btnAbrirNovoObj = document.getElementById('btn-abrir-novo-objetivo');
  const boxNovoObj = document.getElementById('box-novo-objetivo');
  const btnSalvarNovoObj = document.getElementById('btn-salvar-novo-objetivo');
  const btnCancelarNovoObj = document.getElementById('btn-cancelar-novo-objetivo');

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
      }
    });
  }

  btnAbrirNovoObj?.addEventListener('click', () => {
    if (boxNovoObj) boxNovoObj.hidden = false;
  });

  btnCancelarNovoObj?.addEventListener('click', () => {
    if (boxNovoObj) boxNovoObj.hidden = true;
  });

  btnSalvarNovoObj?.addEventListener('click', () => {
    const tituloInput = document.getElementById('novo-obj-titulo');
    const orientInput = document.getElementById('novo-obj-orientacao');
    const titulo = tituloInput?.value.trim();
    const orientacao = orientInput?.value.trim();
    if (!titulo || !listaObjetivos) return;

    const div = document.createElement('div');
    div.className = 'prof-objetivo-item';
    div.innerHTML = `
      <span>⋮⋮</span>
      <div class="prof-objetivo-body">
        <strong></strong>
        <span></span>
      </div>
      <div class="prof-objetivo-controls">
        <button type="button" class="prof-link" data-move="up">↑</button>
        <button type="button" class="prof-link" data-move="down">↓</button>
        <button type="button" class="prof-link">Editar</button>
        <button type="button" class="prof-link" data-remove-objetivo>Excluir</button>
      </div>
    `;
    div.querySelector('strong').textContent = titulo;
    div.querySelector('span').textContent = orientacao ? `Orientação: ${orientacao}` : 'Sem orientação adicional.';
    listaObjetivos.appendChild(div);

    if (tituloInput) tituloInput.value = '';
    if (orientInput) orientInput.value = '';
    if (boxNovoObj) boxNovoObj.hidden = true;
  });

  // 7. Tela P13: Ranking clicável e distribuição de créditos
  const painelCreditos = document.getElementById('painel-distribuir-creditos');
  if (painelCreditos) {
    let alunoAlvo = null;
    let saldoCota = 180;
    const totalTurma = 32;

    const labelAluno = document.getElementById('cred-aluno-label');
    const inputQtd = document.getElementById('cred-qtd-input');
    const resumoEl = document.getElementById('cred-resumo');
    const saldoEl = document.getElementById('cred-saldo-cota');
    const distribuidoEl = document.getElementById('cred-distribuido');
    const btnDar = document.getElementById('btn-dar-creditos');

    function atualizarCalculoCreditos() {
      const modo = painelCreditos.querySelector('input[name="cred-destino"]:checked')?.value || 'um';
      const qtd = Math.max(0, parseInt(inputQtd?.value || '0', 10));
      const total = modo === 'turma' ? qtd * totalTurma : (alunoAlvo ? qtd : 0);
      const saldoDepois = saldoCota - total;

      if (resumoEl) {
        resumoEl.textContent = `Total: ${total} créditos · saldo da cota depois: ${Math.max(0, saldoDepois)}`;
      }
      if (btnDar) {
        btnDar.disabled = total <= 0 || saldoDepois < 0 || (modo === 'um' && !alunoAlvo);
      }
    }

    function selecionarAluno(nome) {
      alunoAlvo = nome;
      if (labelAluno) labelAluno.textContent = `Um aluno: ${alunoAlvo}`;
      document.querySelectorAll('#tabela-ranking tbody tr').forEach((tr) => {
        tr.classList.toggle('is-selected-row', tr.dataset.aluno === alunoAlvo);
      });
      const radioUm = painelCreditos.querySelector('input[value="um"]');
      if (radioUm) radioUm.checked = true;
      atualizarCalculoCreditos();
    }

    document.querySelectorAll('#tabela-ranking tbody tr[data-aluno]').forEach((tr) => {
      tr.addEventListener('click', () => selecionarAluno(tr.dataset.aluno));
    });

    painelCreditos.addEventListener('change', atualizarCalculoCreditos);
    inputQtd?.addEventListener('input', atualizarCalculoCreditos);

    btnDar?.addEventListener('click', () => {
      const modo = painelCreditos.querySelector('input[name="cred-destino"]:checked')?.value || 'um';
      const qtd = Math.max(0, parseInt(inputQtd?.value || '0', 10));
      const total = modo === 'turma' ? qtd * totalTurma : (alunoAlvo ? qtd : 0);
      if (total <= 0 || total > saldoCota) return;

      saldoCota -= total;
      if (saldoEl) saldoEl.textContent = String(saldoCota);
      if (distribuidoEl) distribuidoEl.textContent = String(500 - saldoCota);

      document.querySelectorAll('#tabela-ranking tbody tr').forEach((tr) => {
        if (modo === 'turma' || tr.dataset.aluno === alunoAlvo) {
          const cel = tr.querySelector('.col-cred-dados');
          if (cel) {
            const atual = parseInt(cel.textContent.replace(/\D/g, '') || '0', 10);
            cel.textContent = `+${atual + qtd}`;
            cel.className = 'col-cred-dados cell-green';
          }
        }
      });
      atualizarCalculoCreditos();
    });

    atualizarCalculoCreditos();
  }

  // 8. Tela W4: Seleção de avisos
  document.querySelectorAll('.prof-aviso-card').forEach((card) => {
    card.addEventListener('click', () => {
      document.querySelectorAll('.prof-aviso-card').forEach((c) => c.classList.remove('active'));
      card.classList.add('active');
    });
  });

  // 9. Modal M1: Cronômetro de gravação
  const modalGravar = document.getElementById('modal-gravar-aula');
  if (modalGravar) {
    const timerEl = modalGravar.querySelector('#gravar-timer');
    const btnPausar = modalGravar.querySelector('#btn-gravar-pausar');
    let segundos = 0;
    let pausado = false;
    let intervalo = null;

    const fmt = (s) => [Math.floor(s / 3600), Math.floor((s % 3600) / 60), s % 60]
      .map((n) => String(n).padStart(2, '0')).join(':');

    new MutationObserver(() => {
      if (!modalGravar.hidden && !intervalo) {
        segundos = 0;
        pausado = false;
        if (timerEl) timerEl.textContent = '00:00:00';
        intervalo = setInterval(() => {
          if (!pausado) {
            segundos += 1;
            if (timerEl) timerEl.textContent = fmt(segundos);
          }
        }, 1000);
      } else if (modalGravar.hidden && intervalo) {
        clearInterval(intervalo);
        intervalo = null;
      }
    }).observe(modalGravar, { attributes: true, attributeFilter: ['hidden'] });

    btnPausar?.addEventListener('click', () => {
      pausado = !pausado;
      btnPausar.textContent = pausado ? 'Retomar' : 'Pausar';
    });
  }

  // 10. Modal P12: Contador de materiais selecionados para clonagem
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
  }
})();