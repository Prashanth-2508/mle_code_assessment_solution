const healthStatus = document.getElementById("health-status");
const matchesContainer = document.getElementById("matches-container");
const duplicatesContainer = document.getElementById("duplicates-container");
const lookupOutput = document.getElementById("lookup-output");

async function fetchJson(path) {
  const response = await fetch(path);
  if (!response.ok) {
    const error = await response.text();
    throw new Error(error || `Request failed with status ${response.status}`);
  }
  return response.json();
}

function buildTable(items, columns) {
  if (!items || !items.length) {
    return `<div class="panel-empty">No records found.</div>`;
  }

  const header = columns.map((column) => `<th>${column.label}</th>`).join("");
  const rows = items
    .map((row) => {
      const cells = columns
        .map((column) => {
          const value = row[column.key];
          return `<td>${column.formatter ? column.formatter(value, row) : String(value ?? "—")}</td>`;
        })
        .join("");
      return `<tr>${cells}</tr>`;
    })
    .join("");

  return `<table><thead><tr>${header}</tr></thead><tbody>${rows}</tbody></table>`;
}

function renderObject(value) {
  return `<pre class="json-output">${JSON.stringify(value, null, 2)}</pre>`;
}

async function refreshHealth() {
  try {
    const result = await fetchJson("/health");
    healthStatus.textContent = `Status: ${result.status}`;
  } catch (error) {
    healthStatus.textContent = `Unable to load health: ${error.message}`;
  }
}

async function refreshMatches() {
  try {
    const matches = await fetchJson("/matches?limit=50");
    matchesContainer.innerHTML = buildTable(matches, [
      { key: "crm_id", label: "CRM ID" },
      { key: "calendar_id", label: "Calendar ID" },
      { key: "score", label: "Score" },
      { key: "match", label: "Match", formatter: (value) => (value ? "✅" : "—") },
      { key: "reasons", label: "Reason Summary", formatter: (value) =>
          value ? Object.entries(value).map(([key, val]) => `${key}: ${val}`).join(", ") : "—"
      },
    ]);
  } catch (error) {
    matchesContainer.innerHTML = `<div class="panel-empty">Unable to load matches: ${error.message}</div>`;
  }
}

async function refreshDuplicates() {
  try {
    const duplicates = await fetchJson("/duplicates/calendar");
    duplicatesContainer.innerHTML = buildTable(duplicates, [
      { key: "record_a", label: "Calendar A" },
      { key: "record_b", label: "Calendar B" },
      { key: "score", label: "Score" },
      { key: "duplicate", label: "Duplicate", formatter: (value) => (value ? "✅" : "—") },
      { key: "reasons", label: "Reason Summary", formatter: (value) =>
          value ? Object.entries(value).map(([key, val]) => `${key}: ${val}`).join(", ") : "—"
      },
    ]);
  } catch (error) {
    duplicatesContainer.innerHTML = `<div class="panel-empty">Unable to load duplicates: ${error.message}</div>`;
  }
}

async function lookupScore() {
  const crmId = document.getElementById("crm-id").value.trim();
  const calendarId = document.getElementById("calendar-id").value.trim();
  if (!crmId || !calendarId) {
    lookupOutput.textContent = "Please enter both a CRM ID and a Calendar ID.";
    return;
  }

  lookupOutput.textContent = "Loading...";
  try {
    const score = await fetchJson(`/score?crm_id=${encodeURIComponent(crmId)}&calendar_id=${encodeURIComponent(calendarId)}`);
    lookupOutput.innerHTML = renderObject(score);
  } catch (error) {
    lookupOutput.textContent = `Unable to retrieve score: ${error.message}`;
  }
}

function attachListeners() {
  document.getElementById("refresh-health").addEventListener("click", refreshHealth);
  document.getElementById("refresh-matches").addEventListener("click", refreshMatches);
  document.getElementById("refresh-duplicates").addEventListener("click", refreshDuplicates);
  document.getElementById("lookup-score").addEventListener("click", lookupScore);
}

window.addEventListener("DOMContentLoaded", () => {
  attachListeners();
  refreshHealth();
  refreshMatches();
  refreshDuplicates();
});
