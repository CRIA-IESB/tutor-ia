'use strict';
// Tela de Avisos do professor ligada à API (docs/api.md, S3-03): a fila de
// dúvidas das turmas dele, a troca que gerou cada aviso, responder ao aluno
// e marcar como resolvido.
//
// O professor.js, das telas de exemplo, não é carregado aqui: ele trabalha
// com dados fixos. Esta página usa só os estilos dele (professor.css).
(() => {
  const request = window.tutorRequest;
  const BADGE_BY_STATUS = {
    open: 'is-danger',
    replied: 'is-success',
    resolved: 'is-neutral',
  };

  // Passado o prazo de guarda, a API não devolve mais a troca
  const EXPIRED = 'Esta mensagem passou do prazo de guarda e não está mais '
    + 'disponível.';
  const NO_TOPIC = 'Pergunta fora do prazo de guarda';

  const state = {
    filter: 'open',
    // Aviso aberto no painel da direita, no formato de GET .../alerts/{id}/
    current: null,
  };

  const byId = (id) => document.getElementById(id);

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function shortDate(isoDate) {
    return new Date(isoDate).toLocaleString('pt-BR', {
      day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit',
    });
  }

  // Aviso no alto da página: confirmação (verde) ou erro (rosa)
  function showNotice(message, isError = false) {
    const notice = byId('aviso-pagina');
    notice.className = isError ? 'prof-rose-alert' : 'prof-toast-banner';
    notice.textContent = message;
    notice.hidden = !message;
  }

  // --- Fila ---

  function alertCard(alert) {
    const top = element('div', 'prof-aviso-card-top');
    top.append(
      element('strong', '', alert.reason.label),
      element('span',
        `prof-badge ${BADGE_BY_STATUS[alert.status.value] || 'is-neutral'}`,
        alert.status.label)
    );
    const card = element('button', 'prof-aviso-card');
    card.type = 'button';
    card.dataset.alertId = alert.id;
    card.append(
      top,
      element('small', '',
        `${alert.student_name} · ${shortDate(alert.created_at)}`),
      element('p', '', alert.topic || NO_TOPIC)
    );
    card.addEventListener('click', () => openAlert(alert.id));
    return card;
  }

  function markCurrentCard() {
    document.querySelectorAll('#lista-avisos-w4 .prof-aviso-card')
      .forEach((card) => {
        const current = Number(card.dataset.alertId) === state.current?.id;
        card.classList.toggle('active', current);
      });
  }

  function showNewCount(count) {
    const badge = byId('badge-sininho-avisos');
    badge.textContent = String(count);
    badge.hidden = count === 0;
  }

  async function loadQueue() {
    const onlyNew = state.filter === 'open';
    const alerts = await request(
      'GET', `/api/teacher/alerts/${onlyNew ? '?status=open' : ''}`
    );
    byId('lista-avisos-w4').replaceChildren(...alerts.map(alertCard));
    markCurrentCard();

    const empty = byId('lista-vazia');
    empty.textContent = onlyNew
      ? 'Nenhum aviso novo. Os já tratados estão em "Todos".'
      : 'Nenhum aviso das suas turmas até agora.';
    empty.hidden = alerts.length > 0;

    showNewCount(
      alerts.filter((alert) => alert.status.value === 'open').length
    );
  }

  // --- Detalhe do aviso ---

  function answerTitle(answer) {
    return answer?.grounded === false
      ? 'Fora do material desta disciplina'
      : 'Resposta do tutor';
  }

  // Bloco com título e texto, sempre como texto simples
  function messageBox(className, title, text) {
    const box = element('div', className);
    box.append(element('strong', '', title), element('p', '', text));
    return box;
  }

  // Outra dúvida da mesma conversa, no formato da principal
  function otherExchange(exchange) {
    const thread = element('div', 'prof-aviso-thread');
    thread.append(
      element('small', '', exchange.reason.label),
      element('div', 'prof-msg-student',
        exchange.question?.content || EXPIRED),
      messageBox('prof-msg-bot-alert', answerTitle(exchange.answer),
        exchange.answer?.content || EXPIRED)
    );
    if (exchange.comment) {
      thread.append(messageBox(
        'prof-msg-student', 'Comentário do aluno', exchange.comment
      ));
    }
    return thread;
  }

  function showDetail(alert) {
    const classroom = alert.classroom;
    byId('aviso-det-tipo').textContent = alert.reason.label;
    byId('aviso-det-titulo').textContent = alert.topic || NO_TOPIC;
    byId('aviso-det-meta').textContent = [
      alert.student_name,
      `${classroom.subject_name} · Turma ${classroom.code}`,
      shortDate(alert.created_at),
      `modo ${alert.mode.label}`,
      alert.status.label,
    ].join(' · ');

    byId('aviso-det-pergunta').textContent = alert.question?.content || EXPIRED;
    byId('aviso-det-alerta-titulo').textContent = answerTitle(alert.answer);
    byId('aviso-det-alerta-texto').textContent =
      alert.answer?.content || EXPIRED;
    byId('aviso-det-comentario').hidden = !alert.comment;
    byId('aviso-det-comentario-texto').textContent = alert.comment || '';
    byId('aviso-det-outras').hidden = alert.other_exchanges.length === 0;
    byId('aviso-det-outras-lista').replaceChildren(
      ...alert.other_exchanges.map(otherExchange)
    );

    byId('aviso-det-resposta').hidden = !alert.teacher_reply;
    byId('aviso-det-resposta-texto').textContent =
      alert.teacher_reply?.content || '';
    // Aviso já respondido ou resolvido não aceita outra ação (409)
    byId('aviso-det-acoes').hidden = alert.status.value !== 'open';

    byId('aviso-escolha').hidden = true;
    byId('aviso-detalhe').hidden = false;
  }

  function closeDetail() {
    state.current = null;
    byId('aviso-detalhe').hidden = true;
    byId('aviso-escolha').hidden = false;
  }

  async function openAlert(id) {
    showNotice('');
    try {
      state.current = await request('GET', `/api/teacher/alerts/${id}/`);
      showDetail(state.current);
      markCurrentCard();
    } catch (error) {
      showNotice(error.message, true);
    }
  }

  // --- Responder e resolver ---

  function openReplyDialog() {
    const alert = state.current;
    byId('modal-duvida-meta').textContent =
      `${alert.student_name} · ${alert.classroom.subject_name}`;
    byId('modal-duvida-textarea').value = '';
    byId('modal-duvida-erro').hidden = true;
    byId('modal-responder-duvida').hidden = false;
    byId('modal-duvida-textarea').focus();
  }

  function closeReplyDialog() {
    byId('modal-responder-duvida').hidden = true;
  }

  function showReplyError(message) {
    const box = byId('modal-duvida-erro');
    box.textContent = message;
    box.hidden = false;
  }

  async function sendReply() {
    const text = byId('modal-duvida-textarea').value.trim();
    if (!text) {
      showReplyError('Escreva a resposta para o aluno.');
      return;
    }
    const button = byId('btn-enviar-resposta');
    button.disabled = true;
    try {
      state.current = await request(
        'POST', `/api/teacher/alerts/${state.current.id}/reply/`, { text }
      );
      closeReplyDialog();
      showDetail(state.current);
      showNotice('Resposta enviada: ela já aparece na conversa do aluno.');
      await loadQueue();
    } catch (error) {
      showReplyError(error.message);
    } finally {
      button.disabled = false;
    }
  }

  async function resolveAlert() {
    const button = byId('btn-aviso-resolver');
    button.disabled = true;
    try {
      await request(
        'POST', `/api/teacher/alerts/${state.current.id}/resolve/`
      );
      closeDetail();
      showNotice('Aviso marcado como resolvido.');
    } catch (error) {
      showNotice(error.message, true);
    } finally {
      button.disabled = false;
    }
    // Também depois do erro: outro professor pode ter tratado o aviso (409)
    await loadQueue();
  }

  // --- Filtro, saída e começo ---

  async function chooseFilter(tab) {
    state.filter = tab.dataset.filter;
    document.querySelectorAll('.prof-tab').forEach((other) => {
      other.classList.toggle('active', other === tab);
      other.setAttribute('aria-pressed', String(other === tab));
    });
    try {
      await loadQueue();
    } catch (error) {
      showNotice(error.message, true);
    }
  }

  async function logout() {
    try {
      await request('POST', '/api/auth/logout/');
    } finally {
      location.assign('/');
    }
  }

  function connectButtons() {
    document.querySelectorAll('.prof-tab').forEach((tab) => {
      tab.addEventListener('click', () => chooseFilter(tab));
    });
    byId('btn-sair').addEventListener('click', logout);
    byId('btn-aviso-responder').addEventListener('click', openReplyDialog);
    byId('btn-aviso-resolver').addEventListener('click', resolveAlert);
    byId('btn-enviar-resposta').addEventListener('click', sendReply);

    const dialog = byId('modal-responder-duvida');
    dialog.querySelector('[data-close-modal]')
      .addEventListener('click', closeReplyDialog);
    dialog.addEventListener('click', (event) => {
      if (event.target === dialog) closeReplyDialog();
    });
    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') closeReplyDialog();
    });
  }

  async function start() {
    try {
      const session = await request('GET', '/api/auth/session/');
      if (!session.authenticated || session.user.role !== 'teacher') {
        // A entrada, e o aviso para quem não é professor, ficam na inicial
        location.replace('/');
        return;
      }
      byId('prof-nome').textContent = `Professor — ${session.user.name}`;
      connectButtons();
      byId('app').hidden = false;
      await loadQueue();
    } catch (error) {
      byId('app').hidden = false;
      showNotice(`Não foi possível abrir os avisos. ${error.message}`, true);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start, { once: true });
  } else {
    start();
  }
})();
