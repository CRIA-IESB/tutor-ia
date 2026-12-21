'use strict';
// Chamadas à API do Django (docs/api.md), para as páginas do aluno e do
// professor: corpo em JSON, cookie de sessão e o CSRF no cabeçalho.
(() => {
  function csrfToken() {
    // O valor muda depois da entrada: lê o cookie a cada chamada
    const found = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    return found ? decodeURIComponent(found[1]) : '';
  }

  // Devolve o corpo da resposta. No erro, lança um Error com a mensagem da
  // API, pronta para mostrar na tela, e o status HTTP em error.status
  window.tutorRequest = async (method, path, body) => {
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

    // A sessão acabou no meio do uso: a entrada fica na página inicial
    if (response.status === 401) location.assign('/');

    const error = new Error(
      data?.error?.message || 'Não foi possível concluir a ação.'
    );
    error.status = response.status;
    throw error;
  };
})();
