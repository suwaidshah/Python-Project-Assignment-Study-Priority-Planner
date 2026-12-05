(() => {
  'use strict';

  const STORAGE_KEY = 'studymate-tasks-v1';
  const STATUSES = ['Pending', 'In Progress', 'Completed'];
  const $ = (selector) => document.querySelector(selector);

  const form = $('#task-form');
  const list = $('#task-list');
  let tasks = loadTasks();
  let toastTimer;
  let serverReady = false;
  let syncBusy = false;

  function loadTasks() {
    try {
      const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
      return Array.isArray(saved)
        ? saved.filter((task) => task && task.id && task.name && task.deadline)
        : [];
    } catch {
      return [];
    }
  }

  function saveTasks() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(tasks));
    } catch {
      showToast('Could not update this browser’s local task copy.');
    }
  }

  function setSyncState(connected, message) {
    serverReady = connected;
    const status = $('#sync-status');
    status.className = `sync-pill ${connected ? 'is-connected' : 'is-offline'}`;
    $('#sync-label').textContent = message;
    form.querySelectorAll('input, select, button').forEach((control) => {
      if (control.id !== 'editing-id') control.disabled = !connected;
    });
    $('#sync-button').disabled = syncBusy;
  }

  async function apiRequest(url, method = 'GET', payload) {
    const options = { method, headers: { 'Accept': 'application/json' } };
    if (payload !== undefined) {
      options.headers['Content-Type'] = 'application/json';
      options.body = JSON.stringify(payload);
    }

    let response;
    try {
      response = await fetch(url, options);
    } catch {
      const error = new Error('Could not reach Flask. Start the web app and sync again.');
      error.offline = true;
      throw error;
    }

    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      const error = new Error(data.error || 'The server could not save this change.');
      error.status = response.status;
      throw error;
    }
    return data;
  }

  async function syncFromCSV(showMessage = false) {
    if (syncBusy) return;
    syncBusy = true;
    $('#sync-button').disabled = true;
    $('#sync-label').textContent = 'Syncing with tasks.csv…';

    try {
      const data = await apiRequest('/api/tasks');
      if (!Array.isArray(data.tasks)) throw new Error('The server returned an invalid task list.');
      tasks = data.tasks;
      saveTasks();
      setSyncState(true, 'Synced with tasks.csv');
      render();
      if (showMessage) showToast('Planner synced with tasks.csv.');
    } catch (error) {
      tasks = loadTasks();
      setSyncState(false, 'Showing browser copy · CSV offline');
      render();
      if (showMessage) showToast(error.message);
    } finally {
      syncBusy = false;
      $('#sync-button').disabled = false;
    }
  }

  function handleWriteError(error) {
    if (error.offline || (error.status && error.status >= 500)) {
      setSyncState(false, 'Showing browser copy · CSV offline');
    }
    showToast(error.message || 'Could not save the task.');
    render();
  }

  function localDate(date = new Date()) {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
  }

  function calculatePriority(task) {
    const daysLeft = Math.round(
      (new Date(`${task.deadline}T00:00:00`) -
        new Date(`${localDate()}T00:00:00`)) / 86400000
    );

    const urgency =
      daysLeft <= 1 ? 4 :
      daysLeft <= 3 ? 3 :
      daysLeft <= 7 ? 2 : 1;

    const importance = { Low: 1, Medium: 2, High: 3 }[task.importance] || 2;
    const difficulty = { Easy: 1, Medium: 2, Hard: 3 }[task.difficulty] || 2;
    const hours = Number(task.hours) || 0;

    const effort =
      hours <= 2 ? 1 :
      hours <= 5 ? 2 :
      hours <= 8 ? 3 : 4;

    const score = urgency + importance + difficulty + effort;
    const priority = score <= 6 ? 'Low' : score <= 10 ? 'Medium' : 'High';

    return { score, priority };
  }

  function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, (character) => ({
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#39;'
    })[character]);
  }

  function formatDate(value) {
    return new Date(`${value}T00:00:00`).toLocaleDateString(undefined, {
      month: 'short',
      day: 'numeric',
      year: 'numeric'
    });
  }

  function showToast(message) {
    const toast = $('#toast');
    toast.textContent = message;
    toast.classList.add('show');

    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove('show'), 2300);
  }

  function orderedTasks(items) {
    const sort = $('#sort-select').value;

    return [...items].sort((a, b) => {
      const priorityA = calculatePriority(a);
      const priorityB = calculatePriority(b);

      if (sort === 'deadline') {
        return a.deadline.localeCompare(b.deadline) || a.id.localeCompare(b.id);
      }

      if (sort === 'newest') {
        return b.createdAt - a.createdAt;
      }

      return priorityB.score - priorityA.score ||
        a.deadline.localeCompare(b.deadline) ||
        a.id.localeCompare(b.id);
    });
  }

  function render() {
    tasks.forEach((task) => Object.assign(task, calculatePriority(task)));

    const pending = tasks.filter((task) => task.status === 'Pending').length;
    const inProgress = tasks.filter((task) => task.status === 'In Progress').length;
    const completed = tasks.filter((task) => task.status === 'Completed').length;
    const active = tasks.filter((task) => task.status !== 'Completed');

    $('#stat-all').textContent = tasks.length;
    $('#stat-pending').textContent = pending;
    $('#stat-progress').textContent = inProgress;
    $('#stat-completed').textContent = completed;

    const focusTask = orderedTasks(active)[0];

    if (focusTask) {
      $('#focus-title').textContent = focusTask.name;
      $('#focus-detail').textContent =
        `${focusTask.priority} priority · due ${formatDate(focusTask.deadline)} · ` +
        `${focusTask.hours} estimated hour${Number(focusTask.hours) === 1 ? '' : 's'}`;
      $('#focus-badge').textContent = `${focusTask.priority.toUpperCase()} PRIORITY`;

      $('#focus-badge').style.color =
        focusTask.priority === 'High' ? '#d46b66' :
        focusTask.priority === 'Medium' ? '#c58a30' : '#4f9c75';
    } else {
      $('#focus-title').textContent =
        tasks.length ? 'Everything is completed!' : 'You’re all caught up!';

      $('#focus-detail').textContent = tasks.length
        ? 'Take a moment to celebrate your progress.'
        : 'Add a task and we’ll help you decide what to work on first.';

      $('#focus-badge').textContent = tasks.length ? 'WELL DONE' : 'ALL CLEAR';
      $('#focus-badge').style.color = '';
    }

    const search = $('#search-input').value.trim().toLowerCase();
    const status = $('#status-filter').value;
    const priority = $('#priority-filter').value;

    const filtered = orderedTasks(tasks.filter((task) => {
      const matchesSearch =
        !search ||
        task.name.toLowerCase().includes(search) ||
        task.subject.toLowerCase().includes(search);

      return matchesSearch &&
        (status === 'all' || task.status === status) &&
        (priority === 'all' || task.priority === priority);
    }));

    $('#task-count').textContent =
      `${filtered.length} task${filtered.length === 1 ? '' : 's'}`;

    if (!filtered.length) {
      const hasTasks = tasks.length > 0;

      list.innerHTML = `
        <div class="empty-state">
          <span>✧</span>
          <strong>${hasTasks ? 'No tasks match those filters' : 'Your planner is ready'}</strong>
          <p>${hasTasks
            ? 'Try changing your search or filters.'
            : 'Add your first assignment below to get started.'}</p>
        </div>`;
      return;
    }

    list.innerHTML = filtered.map((task) => {
      const priorityClass = task.priority.toLowerCase();

      const statusClass =
        task.status === 'In Progress' ? 'status-progress' :
        task.status === 'Completed' ? 'status-completed' : '';

      return `
        <article class="task-card">
          <div class="task-main">
            <div class="task-title" title="${escapeHTML(task.name)}">
              ${escapeHTML(task.name)}
            </div>
            <div class="task-sub">
              ${escapeHTML(task.subject)} · ${escapeHTML(task.taskType)}
            </div>
          </div>

          <div class="task-meta">
            <span class="task-meta-label">DEADLINE</span>
            <span class="task-meta-value">${formatDate(task.deadline)}</span>
          </div>

          <div class="task-meta">
            <span class="task-meta-label">PRIORITY</span>
            <span class="priority-pill priority-${priorityClass}">
              ${task.priority} · ${task.score}
            </span>
          </div>

          <div class="task-meta">
            <span class="task-meta-label">TIME</span>
            <span class="task-meta-value">${escapeHTML(task.hours)} hrs</span>
          </div>

          <div class="task-meta">
            <span class="task-meta-label">STATUS</span>
            <select
              class="status-select ${statusClass}"
              data-action="status"
              data-id="${escapeHTML(task.id)}"
              aria-label="Status for ${escapeHTML(task.name)}"
              ${serverReady ? '' : 'disabled'}
            >
              ${STATUSES.map((item) =>
                `<option${task.status === item ? ' selected' : ''}>${item}</option>`
              ).join('')}
            </select>
          </div>

          <div class="task-actions">
            <button
              class="icon-button"
              type="button"
              data-action="edit"
              data-id="${escapeHTML(task.id)}"
              aria-label="Edit ${escapeHTML(task.name)}"
              title="Edit"
              ${serverReady ? '' : 'disabled'}
            >✎</button>

            <button
              class="icon-button delete"
              type="button"
              data-action="delete"
              data-id="${escapeHTML(task.id)}"
              aria-label="Delete ${escapeHTML(task.name)}"
              title="Delete"
              ${serverReady ? '' : 'disabled'}
            >×</button>
          </div>
        </article>`;
    }).join('');
  }

  function resetForm() {
    form.reset();
    $('#editing-id').value = '';
    $('#task-importance').value = 'Medium';
    $('#task-difficulty').value = 'Medium';
    $('#task-deadline').min = localDate();
    $('#submit-button').innerHTML = '<span>＋</span> Add task';
    $('#cancel-edit').classList.add('hidden');
  }

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (!serverReady) return showToast('Connect to tasks.csv before saving changes.');

    const id = $('#editing-id').value;
    const existing = tasks.find((task) => task.id === id);
    const deadline = $('#task-deadline').value;
    const hours = Number($('#task-hours').value);

    if (!deadline || deadline < localDate()) {
      return showToast('Choose today or a future deadline.');
    }

    if (!(hours > 0)) {
      return showToast('Estimated hours must be greater than zero.');
    }

    const task = {
      name: $('#task-name').value.trim(),
      subject: $('#task-subject').value.trim(),
      taskType: $('#task-type').value.trim(),
      deadline,
      importance: $('#task-importance').value,
      difficulty: $('#task-difficulty').value,
      hours
    };

    $('#submit-button').disabled = true;
    try {
      const result = await apiRequest(
        existing ? `/api/tasks/${encodeURIComponent(id)}` : '/api/tasks',
        existing ? 'PUT' : 'POST',
        task
      );
      tasks = result.tasks;
      saveTasks();
      render();
      resetForm();
      showToast(result.message || (existing ? 'Task updated.' : 'Task added.'));

      if (!existing) {
        $('#tasks').scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    } catch (error) {
      handleWriteError(error);
    } finally {
      $('#submit-button').disabled = !serverReady;
    }
  });

  list.addEventListener('click', async (event) => {
    const button = event.target.closest('button[data-action]');
    if (!button) return;
    if (!serverReady) return showToast('Connect to tasks.csv before changing tasks.');

    const task = tasks.find((item) => item.id === button.dataset.id);
    if (!task) return;

    if (button.dataset.action === 'delete') {
      if (!window.confirm(`Delete “${task.name}”?`)) return;
      button.disabled = true;
      try {
        const result = await apiRequest(`/api/tasks/${encodeURIComponent(task.id)}`, 'DELETE');
        tasks = result.tasks;
        saveTasks();
        if ($('#editing-id').value === task.id) resetForm();
        render();
        showToast(result.message || 'Task deleted.');
      } catch (error) {
        handleWriteError(error);
      }
    } else if (button.dataset.action === 'edit') {
      $('#editing-id').value = task.id;
      $('#task-name').value = task.name;
      $('#task-subject').value = task.subject;
      $('#task-type').value = task.taskType;
      $('#task-deadline').value = task.deadline;
      $('#task-deadline').min = localDate();
      $('#task-importance').value = task.importance;
      $('#task-difficulty').value = task.difficulty;
      $('#task-hours').value = task.hours;
      $('#submit-button').textContent = 'Save changes';
      $('#cancel-edit').classList.remove('hidden');

      $('#add-task').scrollIntoView({ behavior: 'smooth', block: 'start' });
      $('#task-name').focus({ preventScroll: true });
    }
  });

  list.addEventListener('change', async (event) => {
    const select = event.target.closest('select[data-action="status"]');
    if (!select) return;
    if (!serverReady) return showToast('Connect to tasks.csv before changing status.');

    const task = tasks.find((item) => item.id === select.dataset.id);

    if (task) {
      const previousStatus = task.status;
      select.disabled = true;
      try {
        const result = await apiRequest(
          `/api/tasks/${encodeURIComponent(task.id)}/status`,
          'PATCH',
          { status: select.value }
        );
        tasks = result.tasks;
        saveTasks();
        render();
        showToast(result.message || `Status changed to ${select.value}.`);
      } catch (error) {
        task.status = previousStatus;
        handleWriteError(error);
      }
    }
  });

  $('#cancel-edit').addEventListener('click', resetForm);
  $('#sync-button').addEventListener('click', () => syncFromCSV(true));

  ['search-input', 'status-filter', 'priority-filter', 'sort-select'].forEach((id) => {
    const eventName = id === 'search-input' ? 'input' : 'change';
    $(`#${id}`).addEventListener(eventName, render);
  });

  $('#today-label').textContent = new Date().toLocaleDateString(undefined, {
    weekday: 'short',
    month: 'short',
    day: 'numeric'
  });

  $('#task-deadline').min = localDate();

  resetForm();
  setSyncState(false, 'Connecting to tasks.csv…');
  render();
  syncFromCSV();
})();
