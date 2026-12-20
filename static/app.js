// BİL4040 Proje ve Görev Yönetim Sistemi — İstemci Mantığı (Harici kütüphane kullanılmaz)

const STATUSES = ["Yapılacak", "Devam Ediyor", "Tamamlandı"];

const state = {
  projects: [],
  people: [],
  selectedProjectId: null,
  members: [],
  tasks: [],
  workload: null,
  priorityFilter: "",
};

// DOM Öğeleri — Projeler
const projectForm = document.getElementById("project-form");
const projectNameInput = document.getElementById("project-name");
const formError = document.getElementById("form-error");
const projectList = document.getElementById("project-list");
const emptyState = document.getElementById("empty-state");
const projectCount = document.getElementById("project-count");

// DOM Öğeleri — Kişiler
const personForm = document.getElementById("person-form");
const personNameInput = document.getElementById("person-name");
const personEmailInput = document.getElementById("person-email");
const personError = document.getElementById("person-error");
const peopleList = document.getElementById("people-list");
const peopleEmpty = document.getElementById("people-empty");
const peopleCount = document.getElementById("people-count");

// DOM Öğeleri — Çalışma Alanı
const workspacePlaceholder = document.getElementById("workspace-placeholder");
const workspaceContent = document.getElementById("workspace-content");
const selectedProjectTitle = document.getElementById("selected-project-title");
const kpiMembers = document.getElementById("kpi-members");
const kpiTasks = document.getElementById("kpi-tasks");
const kpiOpenPoints = document.getElementById("kpi-open-points");

// DOM Öğeleri — Üyeler ve İş Yükü
const memberForm = document.getElementById("member-form");
const memberSelect = document.getElementById("member-select");
const memberError = document.getElementById("member-error");
const memberList = document.getElementById("member-list");
const membersEmpty = document.getElementById("members-empty");
const memberCount = document.getElementById("member-count");
const workloadList = document.getElementById("workload-list");

// DOM Öğeleri — Görevler ve Pano
const taskForm = document.getElementById("task-form");
const taskTitleInput = document.getElementById("task-title");
const taskPrioritySelect = document.getElementById("task-priority");
const taskPointsSelect = document.getElementById("task-points");
const taskAssigneeSelect = document.getElementById("task-assignee");
const taskError = document.getElementById("task-error");
const priorityFilterSelect = document.getElementById("priority-filter");

const colTodoList = document.getElementById("col-todo-list");
const colProgressList = document.getElementById("col-progress-list");
const colDoneList = document.getElementById("col-done-list");
const countTodo = document.getElementById("count-todo");
const countProgress = document.getElementById("count-progress");
const countDone = document.getElementById("count-done");

async function apiRequest(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || "İşlem gerçekleştirilemedi.");
  }
  return data;
}

// ------------------------------------------------------------------
// Render Fonksiyonları
// ------------------------------------------------------------------
function renderProjects() {
  projectList.innerHTML = "";
  projectCount.textContent = `${state.projects.length} proje`;

  if (state.projects.length === 0) {
    emptyState.hidden = false;
    projectList.hidden = true;
    workspacePlaceholder.hidden = false;
    workspaceContent.hidden = true;
    return;
  }

  emptyState.hidden = true;
  projectList.hidden = false;

  state.projects.forEach((project) => {
    const item = document.createElement("li");
    item.className = "project-item";
    item.dataset.projectId = String(project.id);
    if (project.id === state.selectedProjectId) {
      item.classList.add("active");
    }

    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "project-select-btn";
    btn.dataset.projectId = String(project.id);
    btn.addEventListener("click", () => selectProject(project.id));

    const nameSpan = document.createElement("span");
    nameSpan.className = "project-name";
    nameSpan.textContent = project.name;

    const metaSpan = document.createElement("span");
    metaSpan.className = "project-meta";
    metaSpan.textContent = `#${project.id}`;

    btn.appendChild(nameSpan);
    btn.appendChild(metaSpan);
    item.appendChild(btn);
    projectList.appendChild(item);
  });
}

function renderPeople() {
  peopleList.innerHTML = "";
  peopleCount.textContent = `${state.people.length} kişi`;

  if (state.people.length === 0) {
    peopleEmpty.hidden = false;
    peopleList.hidden = true;
  } else {
    peopleEmpty.hidden = true;
    peopleList.hidden = false;

    state.people.forEach((person) => {
      const li = document.createElement("li");
      li.className = "person-item";
      li.dataset.personId = String(person.id);

      const nameSpan = document.createElement("span");
      nameSpan.className = "person-name";
      nameSpan.textContent = person.name;

      const emailSpan = document.createElement("span");
      emailSpan.className = "person-email";
      emailSpan.textContent = person.email;

      li.appendChild(nameSpan);
      li.appendChild(emailSpan);
      peopleList.appendChild(li);
    });
  }

  // Üye ekleme seçicisini güncelle
  const currentSelected = memberSelect.value;
  memberSelect.innerHTML = '<option value="">Kişi seçin...</option>';
  state.people.forEach((person) => {
    const option = document.createElement("option");
    option.value = String(person.id);
    option.textContent = `${person.name} (${person.email})`;
    memberSelect.appendChild(option);
  });
  memberSelect.value = currentSelected;
}

function renderMembers() {
  memberList.innerHTML = "";
  memberCount.textContent = `${state.members.length} üye`;
  kpiMembers.textContent = String(state.members.length);

  if (state.members.length === 0) {
    membersEmpty.hidden = false;
    memberList.hidden = true;
  } else {
    membersEmpty.hidden = true;
    memberList.hidden = false;
    state.members.forEach((member) => {
      const li = document.createElement("li");
      li.className = "member-chip";
      li.textContent = member.name;
      memberList.appendChild(li);
    });
  }

  // Görev atama seçicisinde yalnızca proje üyeleri görünür (Bölüm 5 kuralı)
  const previousAssignee = taskAssigneeSelect.value;
  taskAssigneeSelect.innerHTML = '<option value="">Atanmamış</option>';
  state.members.forEach((member) => {
    const option = document.createElement("option");
    option.value = String(member.id);
    option.textContent = member.name;
    taskAssigneeSelect.appendChild(option);
  });
  if (state.members.some((m) => String(m.id) === previousAssignee)) {
    taskAssigneeSelect.value = previousAssignee;
  }
}

function renderWorkload() {
  workloadList.innerHTML = "";
  if (!state.workload) {
    kpiOpenPoints.textContent = "0 puan";
    return;
  }

  kpiOpenPoints.textContent = `${state.workload.total_open_points} puan`;

  state.workload.members.forEach((item) => {
    const row = document.createElement("div");
    row.className = "workload-row";
    row.dataset.workloadPersonId = String(item.person_id);

    const name = document.createElement("span");
    name.className = "workload-name";
    name.textContent = `${item.name} (${item.open_task_count} açık görev)`;

    const pts = document.createElement("span");
    pts.className = "workload-points";
    pts.textContent = `${item.open_points} puan`;

    row.appendChild(name);
    row.appendChild(pts);
    workloadList.appendChild(row);
  });

  // Atanmamış görevlerin açık puan toplamı ayrıca gösterilir (Bölüm 5 Sayfa 37)
  const unassignedRow = document.createElement("div");
  unassignedRow.className = "workload-row unassigned";
  unassignedRow.dataset.workloadUnassigned = "true";

  const unassignedLabel = document.createElement("span");
  unassignedLabel.className = "workload-name";
  unassignedLabel.textContent = `Atanmamış Görevler (${state.workload.unassigned_open_task_count} açık görev)`;

  const unassignedPts = document.createElement("span");
  unassignedPts.className = "workload-points";
  unassignedPts.textContent = `${state.workload.unassigned_open_points} puan`;

  unassignedRow.appendChild(unassignedLabel);
  unassignedRow.appendChild(unassignedPts);
  workloadList.appendChild(unassignedRow);
}

function buildTaskCard(task) {
  const card = document.createElement("article");
  card.className = "task-card";
  card.dataset.taskId = String(task.id);

  const title = document.createElement("div");
  title.className = "task-card-title";
  title.textContent = task.title;

  const badges = document.createElement("div");
  badges.className = "task-badges";

  const prio = document.createElement("span");
  prio.className = `prio-badge prio-${task.priority.toLowerCase()}`;
  prio.textContent = task.priority;

  const points = document.createElement("span");
  points.className = "points-badge";
  points.textContent = `${task.effort_points} puan`;

  badges.appendChild(prio);
  badges.appendChild(points);

  const controls = document.createElement("div");
  controls.className = "task-controls";

  // Durum değiştirme seçicisi (sürükle-bırak kapsam dışında, açık kontrol kullanılır)
  const statusSelect = document.createElement("select");
  statusSelect.setAttribute("aria-label", `${task.title} durumu`);
  STATUSES.forEach((st) => {
    const opt = document.createElement("option");
    opt.value = st;
    opt.textContent = st;
    if (st === task.status) opt.selected = true;
    statusSelect.appendChild(opt);
  });
  statusSelect.addEventListener("change", () =>
    updateTask(task.id, { status: statusSelect.value })
  );

  // Atanan üye değiştirme seçicisi
  const assigneeSelect = document.createElement("select");
  assigneeSelect.setAttribute("aria-label", `${task.title} atanan kişi`);
  const unassignedOpt = document.createElement("option");
  unassignedOpt.value = "";
  unassignedOpt.textContent = "Atanmamış";
  assigneeSelect.appendChild(unassignedOpt);

  state.members.forEach((member) => {
    const opt = document.createElement("option");
    opt.value = String(member.id);
    opt.textContent = member.name;
    if (task.assignee_id === member.id) opt.selected = true;
    assigneeSelect.appendChild(opt);
  });
  assigneeSelect.addEventListener("change", () =>
    updateTask(task.id, {
      assignee_id: assigneeSelect.value === "" ? null : Number(assigneeSelect.value),
    })
  );

  controls.appendChild(statusSelect);
  controls.appendChild(assigneeSelect);

  card.appendChild(title);
  card.appendChild(badges);
  card.appendChild(controls);
  return card;
}

function renderBoard() {
  const filteredTasks = state.priorityFilter
    ? state.tasks.filter((t) => t.priority === state.priorityFilter)
    : state.tasks;

  kpiTasks.textContent = String(state.tasks.length);

  const groups = {
    "Yapılacak": [],
    "Devam Ediyor": [],
    "Tamamlandı": [],
  };
  filteredTasks.forEach((task) => {
    if (groups[task.status]) {
      groups[task.status].push(task);
    }
  });

  const columns = [
    { key: "Yapılacak", container: colTodoList, badge: countTodo },
    { key: "Devam Ediyor", container: colProgressList, badge: countProgress },
    { key: "Tamamlandı", container: colDoneList, badge: countDone },
  ];

  columns.forEach(({ key, container, badge }) => {
    const list = groups[key];
    const colPoints = list.reduce((acc, t) => acc + Number(t.effort_points || 0), 0);
    badge.textContent = `${list.length} (${colPoints}p)`;
    container.innerHTML = "";

    if (list.length === 0) {
      const empty = document.createElement("p");
      empty.className = "column-empty";
      empty.textContent = "Görev yok";
      container.appendChild(empty);
      return;
    }

    list.forEach((task) => {
      container.appendChild(buildTaskCard(task));
    });
  });
}

// ------------------------------------------------------------------
// Veri Yükleme ve Etkileşimler
// ------------------------------------------------------------------
async function loadSelectedProjectDetails() {
  if (state.selectedProjectId === null) {
    workspacePlaceholder.hidden = false;
    workspaceContent.hidden = true;
    return;
  }

  const project = state.projects.find((p) => p.id === state.selectedProjectId);
  if (!project) {
    workspacePlaceholder.hidden = false;
    workspaceContent.hidden = true;
    return;
  }

  workspacePlaceholder.hidden = true;
  workspaceContent.hidden = false;
  selectedProjectTitle.textContent = `Seçili Proje: ${project.name}`;

  const [members, tasks, workload] = await Promise.all([
    apiRequest(`/api/projects/${project.id}/members`),
    apiRequest(`/api/projects/${project.id}/tasks`),
    apiRequest(`/api/projects/${project.id}/workload`),
  ]);

  state.members = members;
  state.tasks = tasks;
  state.workload = workload;

  renderMembers();
  renderWorkload();
  renderBoard();
}

async function selectProject(projectId) {
  state.selectedProjectId = projectId;
  memberError.textContent = "";
  taskError.textContent = "";
  renderProjects();
  await loadSelectedProjectDetails();
}

async function refreshAll(preferredProjectId = null) {
  const [projects, people] = await Promise.all([
    apiRequest("/api/projects"),
    apiRequest("/api/people"),
  ]);

  state.projects = projects;
  state.people = people;

  if (preferredProjectId !== null) {
    state.selectedProjectId = preferredProjectId;
  } else if (
    state.selectedProjectId === null ||
    !state.projects.some((p) => p.id === state.selectedProjectId)
  ) {
    state.selectedProjectId = state.projects.length > 0 ? state.projects[0].id : null;
  }

  renderProjects();
  renderPeople();
  await loadSelectedProjectDetails();
}

async function updateTask(taskId, changes) {
  taskError.textContent = "";
  try {
    await apiRequest(`/api/tasks/${taskId}`, {
      method: "PATCH",
      body: JSON.stringify(changes),
    });
    await loadSelectedProjectDetails();
  } catch (err) {
    taskError.textContent = err.message;
    await loadSelectedProjectDetails();
  }
}

// Form Olayları
projectForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  formError.textContent = "";

  try {
    const created = await apiRequest("/api/projects", {
      method: "POST",
      body: JSON.stringify({ name: projectNameInput.value }),
    });
    projectNameInput.value = "";
    projectNameInput.focus();
    await refreshAll(created.id);
  } catch (err) {
    formError.textContent = err.message;
  }
});

personForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  personError.textContent = "";

  try {
    await apiRequest("/api/people", {
      method: "POST",
      body: JSON.stringify({
        name: personNameInput.value,
        email: personEmailInput.value,
      }),
    });
    personNameInput.value = "";
    personEmailInput.value = "";
    personNameInput.focus();
    await refreshAll(state.selectedProjectId);
  } catch (err) {
    personError.textContent = err.message;
  }
});

memberForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  memberError.textContent = "";
  if (state.selectedProjectId === null) return;

  try {
    await apiRequest(`/api/projects/${state.selectedProjectId}/members`, {
      method: "POST",
      body: JSON.stringify({
        person_id: memberSelect.value === "" ? null : Number(memberSelect.value),
      }),
    });
    memberSelect.value = "";
    await loadSelectedProjectDetails();
  } catch (err) {
    memberError.textContent = err.message;
  }
});

taskForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  taskError.textContent = "";
  if (state.selectedProjectId === null) return;

  try {
    await apiRequest(`/api/projects/${state.selectedProjectId}/tasks`, {
      method: "POST",
      body: JSON.stringify({
        title: taskTitleInput.value,
        priority: taskPrioritySelect.value,
        effort_points: Number(taskPointsSelect.value),
        assignee_id:
          taskAssigneeSelect.value === "" ? null : Number(taskAssigneeSelect.value),
      }),
    });
    taskTitleInput.value = "";
    taskTitleInput.focus();
    await loadSelectedProjectDetails();
  } catch (err) {
    taskError.textContent = err.message;
  }
});

priorityFilterSelect.addEventListener("change", () => {
  state.priorityFilter = priorityFilterSelect.value;
  renderBoard();
});

// Başlangıç yüklemesi
refreshAll().catch(() => {
  formError.textContent = "Sunucuya bağlanılamadı. Lütfen tekrar deneyin.";
});
