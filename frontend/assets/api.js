'use strict';
// Ponte entre as telas do aluno e a API do Django (docs/api.md).
//
// O tutor.js e o avaliacao.js foram escritos para o tutor.php: mandam uma
// "ação" (iniciar, nova, perguntar, avaliar) e esperam {ok, resposta, ...}.
// Aqui cada ação vira a chamada da rota nova, e a volta sai no formato que
// eles já leem. Este arquivo também faz o que o PHP fazia antes de entregar
// a página: confere a sessão, preenche matéria, objetivos, créditos e o
// histórico, e só então carrega o tutor.js.
(() => {
  // Conversa aberta nesta aba e matéria escolhida: valem até fechar a aba
  const CONVERSATION_KEY = 'tutor_conversation_id';
  const SUBJECT_KEY = 'tutor_subject_id';

  // Ícone e texto de cada cartão; o rótulo vem da API
  const OBJECTIVE_CARDS = {
    ask_questions: ['question', 'Esclareça conceitos e pontos da matéria.'],
    learn_from_scratch: ['book', 'Comece pelos fundamentos da matéria.'],
    test_knowledge: ['quiz', 'Responda questões e receba orientações.'],
    prepare_presentation: ['slides', 'Estruture as ideias de uma apresentação.'],
    study_plan: ['calendar', 'Organize seu preparo para as avaliações.'],
    generate_prompts: ['prompt', 'Elabore desafios e roteiros para praticar.'],
  };
  const MODE_NOTES = {
    socratic: 'Aprenda por perguntas e pistas.',
  };
  // A tela guarda a avaliação com os nomes do tutor.php
  const RATING_ON_PAGE = { useful: 'util', not_useful: 'nao_util' };
  const RATING_ON_API = { util: 'useful', nao_util: 'not_useful' };

  const state = {
    user: null,
    subjects: [],
    subject: null,
    objective: null,
    mode: null,
    conversationId: null,
  };
  // Cópia do aviso de conversa vazia, antes de o tutor.js trocar o conteúdo
  let emptyChat = null;

  // --- Chamadas ---

  function csrfToken() {
    // O valor muda depois da entrada: lê o cookie a cada chamada
    const found = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    return found ? decodeURIComponent(found[1]) : '';
  }

  async function request(method, path, body) {
    const options = { method, credentials: 'same-origin', headers: {} };
    if (method !== 'GET') options.headers['X-CSRFToken'] = csrfToken();
    if (body !== undefined) {
      options.headers['Content-Type'] = 'application/json';
      options.body = JSON.stringify(body);
    }

    let response;
    try {
      response = await fetch(path, options);
    } catch {
      throw new Error('Não foi possível falar com o servidor. Tente de novo.');
    }
    if (response.status === 204) return null;

    let data = null;
    try {
      data = await response.json();
    } catch {
      // Erro sem corpo em JSON: fica a mensagem padrão abaixo
    }
    if (response.ok) return data;

    // A sessão acabou no meio do uso: recarregar mostra a entrada
    if (response.status === 401 && state.user) location.reload();

    const error = new Error(
      data?.error?.message || 'Não foi possível concluir a ação.'
    );
    error.status = response.status;
    throw error;
  }

  // --- Montagem da página ---

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function setText(selector, text) {
    document.querySelectorAll(selector).forEach((node) => {
      node.textContent = text;
    });
  }

  function initials(name) {
    const words = name.trim().split(/\s+/);
    const letters = words[0][0] + (words.length > 1 ? words.at(-1)[0] : '');
    return letters.toUpperCase();
  }

  function classroomLabel(subject) {
    return `Turma ${subject.classroom.code}`;
  }

  function showUser() {
    setText('[data-user-name]', state.user.name);
    setText('[data-user-initials]', initials(state.user.name));
  }

  function objectiveCard(objective, checked) {
    const [icon, note] = OBJECTIVE_CARDS[objective.value] || ['question', ''];
    const label = element('label', 'choice');
    const input = element('input');
    input.type = 'radio';
    input.name = 'objetivo';
    input.value = objective.value;
    input.checked = checked;

    const image = element('img');
    image.src = `/assets/icons/${icon}.svg`;
    image.alt = '';
    const iconBox = element('span', 'choice-icon');
    iconBox.append(image);

    const surface = element('span', 'choice-surface');
    surface.append(
      iconBox,
      element('strong', '', objective.label),
      element('small', '', note)
    );
    label.append(input, surface);
    return label;
  }

  function modeCard(mode, checked) {
    const label = element('label', 'choice mode-choice');
    const input = element('input');
    input.type = 'radio';
    input.name = 'modo';
    input.value = mode.value;
    input.checked = checked;

    const surface = element('span', 'choice-surface');
    surface.append(
      element('span', 'mode-check'),
      element('strong', '', mode.label),
      element('small', '', MODE_NOTES[mode.value] || '')
    );
    label.append(input, surface);
    return label;
  }

  function showSubject() {
    const subject = state.subject;
    setText('[data-subject-name]', subject.name);
    setText('[data-subject-label]',
      `${subject.name} · ${classroomLabel(subject)}`);
    setText('[data-classroom]',
      `${classroomLabel(subject)} · ${subject.classroom.period}`);
    setText('[data-subject-intro]',
      `Explore ${subject.name} com um tutor orientado ao seu objetivo `
      + 'de aprendizagem.');

    document.querySelector('.objectives-grid').replaceChildren(
      ...subject.objectives.map((objective) =>
        objectiveCard(objective, objective.value === state.objective.value))
    );
    document.querySelector('.modes-grid').replaceChildren(
      ...subject.modes.map((mode) =>
        modeCard(mode, mode.value === state.mode.value))
    );
  }

  function showStudyChoice() {
    setText('#active-objective', state.objective.label);
    setText('#active-mode', state.mode.label);
  }

  function showCredits(credits) {
    const period = credits.period === 'day' ? 'hoje' : 'neste mês';
    const left = credits.remaining === 1
      ? 'crédito restante'
      : 'créditos restantes';
    setText('#creditos', `${credits.remaining} ${left} ${period}`);
  }

  // As fontes entram no texto no formato que o markdown.js já desenha
  function withSources(message) {
    const titles = (message.sources || []).map((source) => source.title);
    if (!titles.length) return message.content;
    return `${message.content}\n\nFontes do material:\n${titles.join('\n')}`;
  }

  // Linha do histórico, com a mesma estrutura que o tutor.php entregava
  function messageRow(message) {
    const fromStudent = message.author === 'student';
    const row = element('div',
      `bubble-row ${fromStudent ? 'user-row' : 'assistant-row'}`);
    const bubble = element('div', 'bubble');
    const body = element('div');

    if (fromStudent) {
      bubble.append(element('strong', '', 'Você'));
      body.textContent = message.content;
    } else if (message.author === 'teacher') {
      // Resposta do professor a uma dúvida: sem avaliação e sem fontes
      bubble.append(element('strong', '', 'P'));
      const teacher = state.subject.classroom.teacher_name || 'Professor';
      body.dataset.md = '1';
      window.renderMarkdown(body,
        `**${teacher} respondeu:**\n\n${message.content}`, []);
    } else {
      bubble.append(element('strong', '', 'T'));
      row.dataset.respostaId = message.id;
      row.dataset.avaliacao = RATING_ON_PAGE[message.rating] || '';
      body.dataset.md = '1';
      window.renderMarkdown(body, withSources(message), []);
    }

    bubble.append(body);
    row.append(bubble);
    return row;
  }

  function showHistory(messages) {
    if (!messages.length) return;
    document.getElementById('conversation')
      .replaceChildren(...messages.map(messageRow));
    document.getElementById('resume-chat').hidden = false;
    setText('#recent-summary',
      `Conversa em andamento com ${messages.length} mensagem(ns).`);
  }

  function shortDate(isoDate) {
    return new Date(isoDate).toLocaleString('pt-BR', {
      day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit',
    });
  }

  function conversationLine(conversation) {
    const text = element('div');
    text.append(
      element('strong', '', conversation.title || 'Conversa sem título'),
      element('span', 'meta',
        `${conversation.objective.label} · ${shortDate(conversation.updated_at)}`)
    );
    const open = element('button', 'button-outline', 'Abrir');
    open.type = 'button';
    open.addEventListener('click', () => {
      // Recarregar monta a página já com o histórico dessa conversa
      rememberConversation(conversation.id);
      location.reload();
    });
    const line = element('article', 'linha');
    line.append(text, open);
    return line;
  }

  // Conversas já feitas nesta matéria, na tela de opções de estudo
  function showPastConversations(conversations) {
    const others = conversations
      .filter((conversation) => conversation.id !== state.conversationId);
    if (!others.length) return;
    document.getElementById('conversation-list')
      .replaceChildren(...others.map(conversationLine));
    document.getElementById('past-conversations').hidden = false;
  }

  function showEmptyChat() {
    // O tutor.js vê a troca e monta as boas-vindas com os atalhos
    document.getElementById('conversation')
      .replaceChildren(emptyChat.cloneNode(true));
  }

  // --- Estado da conversa ---

  function rememberConversation(id) {
    state.conversationId = id;
    sessionStorage.setItem(CONVERSATION_KEY, String(id));
  }

  function forgetConversation() {
    state.conversationId = null;
    sessionStorage.removeItem(CONVERSATION_KEY);
  }

  async function restoreConversation() {
    const id = sessionStorage.getItem(CONVERSATION_KEY);
    if (!id) return null;
    try {
      return await request('GET', `/api/conversations/${id}/`);
    } catch (error) {
      forgetConversation();
      // 404: a conversa é de outro aluno que usou esta aba, ou não existe
      if (error.status === 404) return null;
      throw error;
    }
  }

  function chooseSubject(conversation) {
    const wanted = conversation
      ? conversation.subject.id
      : Number(sessionStorage.getItem(SUBJECT_KEY));
    state.subject = state.subjects.find((subject) => subject.id === wanted)
      || state.subjects[0];
    state.objective = conversation?.objective || state.subject.objectives[0];
    state.mode = conversation?.mode || state.subject.modes[0];
  }

  // Objetivo e modo escolhidos valem para a próxima conversa, que só é
  // criada na primeira pergunta: assim não ficam conversas vazias
  function startOver(objectiveValue) {
    const { objectives, modes } = state.subject;
    const modeValue = document
      .querySelector('#start-form input[name="modo"]:checked')?.value;
    state.objective = objectives.find((item) => item.value === objectiveValue)
      || objectives[0];
    state.mode = modes.find((item) => item.value === modeValue) || modes[0];
    forgetConversation();
    showStudyChoice();
  }

  // --- Ações que o tutor.js e o avaliacao.js mandavam ao tutor.php ---

  const actions = {
    async iniciar({ objetivo }) {
      startOver(objetivo);
      showEmptyChat();
      return { objetivo: state.objective.label, modo: state.mode.label };
    },

    async nova() {
      // A conversa anterior continua guardada no histórico do aluno
      forgetConversation();
      return {};
    },

    async perguntar({ pergunta }) {
      if (!state.conversationId) {
        const conversation = await request(
          'POST',
          `/api/subjects/${state.subject.id}/conversations/`,
          { objective: state.objective.value, mode: state.mode.value }
        );
        rememberConversation(conversation.id);
      }
      const data = await request(
        'POST',
        `/api/conversations/${state.conversationId}/questions/`,
        { question: pergunta }
      );
      showCredits(data.credits);
      return { resposta: withSources(data.reply), resposta_id: data.reply.id };
    },

    async avaliar({ resposta_id: messageId, avaliacao }) {
      await request(
        'PUT',
        `/api/conversations/${state.conversationId}/messages/${messageId}`
          + '/rating/',
        { rating: RATING_ON_API[avaliacao] }
      );
      return { avaliacao };
    },

    // Botão "Enviar dúvida ao professor" (duvida_professor.js)
    async professor({ resposta_id: messageId }) {
      await request(
        'POST',
        `/api/conversations/${state.conversationId}/messages/${messageId}`
          + '/help/',
        {}
      );
      return {};
    },
  };

  // Chamada pelo tutor.js e pelo avaliacao.js no lugar do fetch ao tutor.php
  window.tutorApi = async (action, fields = {}) => {
    const run = actions[action];
    if (!run) throw new Error('Esta ação ainda não está ligada à API.');
    return { ok: true, ...(await run(fields)) };
  };

  // --- Entrada e saída ---

  function showLogin(message) {
    const alert = document.getElementById('login-alert');
    alert.textContent = message || '';
    alert.hidden = !message;
    document.getElementById('login').hidden = false;
  }

  async function submitLogin(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const button = form.querySelector('button[type="submit"]');
    button.disabled = true;
    try {
      await request('POST', '/api/auth/login/', {
        username: form.username.value.trim(),
        password: form.password.value,
      });
      location.reload();
    } catch (error) {
      showLogin(error.message);
      button.disabled = false;
    }
  }

  async function logout() {
    try {
      await request('POST', '/api/auth/logout/');
    } finally {
      sessionStorage.removeItem(CONVERSATION_KEY);
      sessionStorage.removeItem(SUBJECT_KEY);
      location.reload();
    }
  }

  // --- Ajustes depois que o tutor.js montou a parte dele ---

  // Atalhos das boas-vindas: o tutor.js monta formulários para o tutor.php
  function handlePhpForm(event) {
    const form = event.target;
    const action = form.querySelector('input[name="acao"]')?.value;
    if (action !== 'iniciar') return;
    event.preventDefault();

    startOver(form.querySelector('input[name="objetivo"]')?.value);
    const question = document.getElementById('pergunta');
    question.value = form.querySelector('input[name="sugestao"]')?.value || '';
    // O contador de caracteres do tutor.js acompanha o evento input
    question.dispatchEvent(new Event('input', { bubbles: true }));
    question.focus();
  }

  // O tutor.js lista matérias fixas do protótipo: entram as do aluno
  function replaceSubjectOptions() {
    const popover = document.querySelector('.discipline-popover');
    if (!popover) return;
    popover.querySelectorAll('.discipline-option')
      .forEach((option) => option.remove());

    for (const subject of state.subjects) {
      const current = subject.id === state.subject.id;
      const button = element('button',
        `discipline-option${current ? ' active' : ''}`);
      button.type = 'button';
      const name = element('span', '', subject.name);
      name.append(element('small', '',
        `${subject.code} · ${classroomLabel(subject)}`));
      button.append(name, element('span', '', current ? '✓' : ''));
      button.addEventListener('click', () => {
        if (current) return;
        // Outra matéria: outra lista de objetivos e outra conversa
        sessionStorage.setItem(SUBJECT_KEY, String(subject.id));
        forgetConversation();
        location.reload();
      });
      popover.append(button);
    }
  }

  // Partes do tutor.js que dependem de páginas e rotas só do tutor.php
  function removePhpOnlyParts() {
    document.querySelectorAll('.sidebar a[href$=".php"]')
      .forEach((link) => link.remove());
    document
      .querySelector('#start-form input[value="Treino pela prova"]')
      ?.closest('label').remove();
    document.getElementById('prova-selector')?.remove();
    setText('.profile-pop-head span',
      `Aluno · ${classroomLabel(state.subject)}`);
  }

  function connectLogout() {
    document.getElementById('logout-form')
      .addEventListener('submit', (event) => {
        event.preventDefault();
        logout();
      });
    // O "Sair" do menu do perfil clica no primeiro botão .logout da página,
    // que aqui é o do tema: a saída é tratada antes de chegar nele
    document.addEventListener('click', (event) => {
      if (!event.target.closest('#btn-pop-sair')) return;
      event.stopPropagation();
      logout();
    }, true);
  }

  function loadScript(source) {
    return new Promise((resolve, reject) => {
      const script = element('script');
      script.src = source;
      script.onload = resolve;
      script.onerror = () =>
        reject(new Error(`Não foi possível carregar ${source}.`));
      document.head.append(script);
    });
  }

  async function openStudentPage() {
    state.subjects = await request('GET', '/api/subjects/');
    if (!state.subjects.length) {
      showLogin('Este aluno não está matriculado em nenhuma matéria.');
      return;
    }
    const conversation = await restoreConversation();
    const credits = await request('GET', '/api/credits/');

    chooseSubject(conversation);
    if (conversation) state.conversationId = conversation.id;
    emptyChat = document.getElementById('empty-chat').cloneNode(true);
    showUser();
    showSubject();
    showStudyChoice();
    showHistory(conversation?.messages || []);
    showPastConversations(await request(
      'GET', `/api/subjects/${state.subject.id}/conversations/`
    ));
    document.getElementById('app').hidden = false;

    // A matéria guardada pelo seletor do protótipo trocaria o título
    localStorage.removeItem('tutor_disciplina_id');
    document.addEventListener('submit', handlePhpForm, true);
    connectLogout();
    await loadScript('/assets/tutor.js');
    await loadScript('/assets/avaliacao.js');
    await loadScript('/assets/duvida_professor.js');

    removePhpOnlyParts();
    replaceSubjectOptions();
    // Por último: o tutor.js reescreveria o saldo como "interações hoje"
    showCredits(credits);
  }

  async function start() {
    document.getElementById('login-form')
      .addEventListener('submit', submitLogin);
    try {
      const session = await request('GET', '/api/auth/session/');
      if (!session.authenticated) {
        showLogin();
      } else if (session.user.role !== 'student') {
        showLogin(`Você entrou como ${session.user.name}, que não é aluno. `
          + 'Esta tela é a do aluno: entre com um usuário de aluno.');
      } else {
        state.user = session.user;
        await openStudentPage();
      }
    } catch (error) {
      document.getElementById('app').hidden = true;
      showLogin(`Não foi possível abrir o tutor. ${error.message}`);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start, { once: true });
  } else {
    start();
  }
})();
