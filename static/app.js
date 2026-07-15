// App state
let activePriority = 'medium';

// DOM Elements
const addTaskForm = document.getElementById('add-task-form');
const taskTitleInput = document.getElementById('task-title-input');
const taskDescInput = document.getElementById('task-desc-input');
const taskDueInput = document.getElementById('task-due-input');
const taskTagsInput = document.getElementById('task-tags-input');
const priorityButtons = document.querySelectorAll('.priority-btn');

const searchInput = document.getElementById('search-input');
const statusFilter = document.getElementById('status-filter');
const priorityFilter = document.getElementById('priority-filter');
const sortSelect = document.getElementById('sort-select');
const taskListContainer = document.getElementById('task-list-container');
const clearCompletedBtn = document.getElementById('clear-completed-btn');

// Stats DOM Elements
const statTotal = document.getElementById('stat-total');
const statCompleted = document.getElementById('stat-completed');
const statRate = document.getElementById('stat-rate');
const rateBar = document.getElementById('rate-bar');
const statPending = document.getElementById('stat-pending');
const statRunning = document.getElementById('stat-running');
const statOverdue = document.getElementById('stat-overdue');

// Initialize page
document.addEventListener('DOMContentLoaded', () => {
    fetchTasks();
    fetchStats();
    setupEventListeners();
});

// Setup UI event handlers
function setupEventListeners() {
    // Form priority buttons
    priorityButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            priorityButtons.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            activePriority = btn.getAttribute('data-priority');
        });
    });

    // Form submit
    addTaskForm.addEventListener('submit', handleAddTask);

    // Filters and sorting change triggers
    searchInput.addEventListener('input', debounce(fetchTasks, 300));
    statusFilter.addEventListener('change', fetchTasks);
    priorityFilter.addEventListener('change', fetchTasks);
    sortSelect.addEventListener('change', fetchTasks);

    // Clear completed action
    clearCompletedBtn.addEventListener('click', handleClearCompleted);
}

// Fetch tasks list from server API
async function fetchTasks() {
    const qParams = new URLSearchParams();
    
    if (searchInput.value.trim()) qParams.append('search', searchInput.value.trim());
    if (statusFilter.value) qParams.append('status', statusFilter.value);
    if (priorityFilter.value) qParams.append('priority', priorityFilter.value);
    if (sortSelect.value) qParams.append('sort_by', sortSelect.value);

    try {
        const response = await fetch(`/api/tasks?${qParams.toString()}`);
        if (!response.ok) throw new Error('Failed to fetch tasks');
        const tasks = await response.json();
        renderTasks(tasks);
    } catch (err) {
        taskListContainer.innerHTML = `
            <div class="glass-card" style="text-align: center; color: var(--red); padding: 2rem; border-color: rgba(239, 68, 68, 0.2);">
                Error loading tasks: ${err.message}
            </div>
        `;
    }
}

// Fetch stats dashboard values
async function fetchStats() {
    try {
        const response = await fetch('/api/stats');
        if (!response.ok) throw new Error('Failed to fetch statistics');
        const stats = await response.json();
        updateStatsDashboard(stats);
    } catch (err) {
        console.error('Stats fetch error:', err);
    }
}

// Update DOM elements for database stats
function updateStatsDashboard(stats) {
    statTotal.textContent = stats.total;
    statCompleted.textContent = stats.completed;
    statRate.textContent = `${stats.completion_rate}%`;
    rateBar.style.width = `${stats.completion_rate}%`;
    statPending.textContent = stats.pending;
    statRunning.textContent = stats.in_progress;
    statOverdue.textContent = stats.overdue;
}

// Render task list dynamically into container
function renderTasks(tasks) {
    if (tasks.length === 0) {
        taskListContainer.innerHTML = `
            <div class="glass-card" style="text-align: center; color: var(--text-muted); padding: 3rem;">
                No tasks found matching your filters.
            </div>
        `;
        return;
    }

    const todayStr = new Date().toISOString().split('T')[0];

    taskListContainer.innerHTML = '';
    tasks.forEach(task => {
        const card = document.createElement('div');
        card.className = `task-card ${task.status === 'completed' ? 'completed-task' : ''}`;
        
        // Priority styling class
        let pLabel = task.priority.toUpperCase();
        
        // Due Date warnings
        let dueHTML = '';
        if (task.due_date) {
            const isOverdue = task.status !== 'completed' && task.due_date < todayStr;
            dueHTML = `
                <div class="due-badge ${isOverdue ? 'overdue' : ''}">
                    📅 Due: ${task.due_date} ${isOverdue ? '⚠️ (Overdue)' : ''}
                </div>
            `;
        }

        // Tags pill rendering
        let tagsHTML = '';
        if (task.tags && task.tags.length > 0) {
            tagsHTML = task.tags.map(t => `<span class="tag-pill">${t}</span>`).join(' ');
        }

        // Cycle status logic on clicking status badge
        const statusMap = {
            'pending': { text: '⌛ Wait', color: 'rgba(245, 158, 11, 0.2)', textCol: 'var(--yellow)' },
            'in-progress': { text: '➔ Run', color: 'rgba(59, 130, 246, 0.2)', textCol: 'var(--primary)' },
            'completed': { text: '✔ Done', color: 'rgba(16, 185, 129, 0.2)', textCol: 'var(--green)' }
        };
        const st = statusMap[task.status] || statusMap['pending'];

        card.innerHTML = `
            <div>
                <label class="checkbox-container">
                    <input type="checkbox" ${task.status === 'completed' ? 'checked' : ''} onchange="toggleTaskComplete(${task.id}, this.checked)">
                    <span class="checkmark"></span>
                </label>
            </div>
            
            <div class="task-info">
                <div class="task-title-row">
                    <span class="task-title">${escapeHTML(task.title)}</span>
                    <span class="priority-badge ${task.priority}">${pLabel}</span>
                    <span class="priority-badge" style="background: ${st.color}; color: ${st.textCol}; cursor: pointer;" title="Click to cycle status" onclick="cycleTaskStatus(${task.id}, '${task.status}')">
                        ${st.text}
                    </span>
                </div>
                ${task.description ? `<p class="task-desc">${escapeHTML(task.description)}</p>` : ''}
                <div class="task-meta">
                    ${dueHTML}
                    ${tagsHTML}
                </div>
            </div>
            
            <div class="task-actions">
                <button class="icon-btn" onclick="editTaskPrompt(${task.id}, '${escapeQuote(task.title)}', '${escapeQuote(task.description)}')" title="Edit Task">📝</button>
                <button class="icon-btn delete-btn" onclick="deleteTask(${task.id})" title="Delete Task">🗑️</button>
            </div>
        `;
        
        taskListContainer.appendChild(card);
    });
}

// Add task form submission
async function handleAddTask(e) {
    e.preventDefault();
    const title = taskTitleInput.value.trim();
    if (!title) return;

    const description = taskDescInput.value.trim();
    const due_date = taskDueInput.value || null;
    const tagsRaw = taskTagsInput.value.trim();
    const tags = tagsRaw ? tagsRaw.split(',').map(t => t.trim()).filter(Boolean) : [];

    const payload = {
        title,
        description,
        priority: activePriority,
        due_date,
        tags
    };

    try {
        const response = await fetch('/api/tasks', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (!response.ok) {
            const data = await response.json();
            throw new Error(data.detail || 'Failed to add task');
        }

        // Reset Form
        taskTitleInput.value = '';
        taskDescInput.value = '';
        taskDueInput.value = '';
        taskTagsInput.value = '';
        priorityButtons.forEach(b => b.classList.remove('active'));
        document.querySelector('.priority-btn[data-priority="medium"]').classList.add('active');
        activePriority = 'medium';

        // Reload views
        fetchTasks();
        fetchStats();
    } catch (err) {
        alert('Error adding task: ' + err.message);
    }
}

// Toggle status between completed (checked) and pending (unchecked)
async function toggleTaskComplete(id, checked) {
    const status = checked ? 'completed' : 'pending';
    try {
        const response = await fetch(`/api/tasks/${id}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status })
        });
        if (!response.ok) throw new Error('Failed to update status');
        fetchTasks();
        fetchStats();
    } catch (err) {
        alert('Error updating task: ' + err.message);
    }
}

// Cycle status through: pending -> in-progress -> completed -> pending
async function cycleTaskStatus(id, currentStatus) {
    const statusCycle = {
        'pending': 'in-progress',
        'in-progress': 'completed',
        'completed': 'pending'
    };
    const nextStatus = statusCycle[currentStatus] || 'pending';
    
    try {
        const response = await fetch(`/api/tasks/${id}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status: nextStatus })
        });
        if (!response.ok) throw new Error('Failed to cycle status');
        fetchTasks();
        fetchStats();
    } catch (err) {
        alert('Error cycling status: ' + err.message);
    }
}

// Prompts inline edit
async function editTaskPrompt(id, currentTitle, currentDesc) {
    const newTitle = prompt("Edit Task Title:", currentTitle);
    if (newTitle === null) return; // cancelled
    if (newTitle.trim() === '') {
        alert("Title cannot be empty!");
        return;
    }

    const newDesc = prompt("Edit Description:", currentDesc);
    if (newDesc === null) return;

    try {
        const response = await fetch(`/api/tasks/${id}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title: newTitle.trim(), description: newDesc.trim() })
        });
        if (!response.ok) throw new Error('Failed to update task details');
        fetchTasks();
    } catch (err) {
        alert('Error editing task: ' + err.message);
    }
}

// Delete task
async function deleteTask(id) {
    if (!confirm("Are you sure you want to delete this task?")) return;
    try {
        const response = await fetch(`/api/tasks/${id}`, { method: 'DELETE' });
        if (!response.ok) throw new Error('Failed to delete task');
        fetchTasks();
        fetchStats();
    } catch (err) {
        alert('Error deleting task: ' + err.message);
    }
}

// Clear completed tasks
async function handleClearCompleted() {
    try {
        const response = await fetch('/api/tasks/clear', { method: 'POST' });
        if (!response.ok) throw new Error('Failed to clear completed tasks');
        const data = await response.json();
        if (data.cleared_count > 0) {
            fetchTasks();
            fetchStats();
        } else {
            alert('No completed tasks to clear.');
        }
    } catch (err) {
        alert('Error: ' + err.message);
    }
}

// Debounce helper
function debounce(func, delay) {
    let timer;
    return function (...args) {
        clearTimeout(timer);
        timer = setTimeout(() => func.apply(this, args), delay);
    };
}

// Escaping utilities
function escapeHTML(str) {
    return str.replace(/[&<>'"]/g, 
        tag => ({
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            "'": '&#39;',
            '"': '&quot;'
        }[tag] || tag)
    );
}

function escapeQuote(str) {
    return str.replace(/'/g, "\\'").replace(/"/g, '&quot;');
}
