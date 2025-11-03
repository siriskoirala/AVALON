const socket = io();
let playerName = "";
let mySid = "";
let latestState = null;
let myRole = "";
let gameTimeBaseSeconds = 0;
let gameTimeAnchor = Date.now();
let phaseTimerState = null;

const actionArea = () => document.getElementById("action-area");
const clockEl = () => document.getElementById("gameClock");
const phaseTimerEl = () => document.getElementById("phase-timer");

function escapeHtml(input = "") {
  return `${input}`.replace(/[&<>"']/g, ch => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  }[ch] || ch));
}

function formatTime(seconds) {
  const total = Math.max(0, Math.floor(seconds || 0));
  const hrs = Math.floor(total / 3600);
  const mins = Math.floor((total % 3600) / 60);
  const secs = total % 60;
  if (hrs > 0) {
    return [hrs, mins, secs].map(v => String(v).padStart(2, "0")).join(":");
  }
  return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
}

function formatPhaseName(phase = "") {
  const lower = `${phase}`.toLowerCase();
  const mapping = {
    proposal_discussion: "Proposal Discussion",
    vote_discussion: "Vote Discussion",
  };
  if (mapping[lower]) return mapping[lower];
  return `${phase}`.replace(/_/g, " ")
    .replace(/\w+/g, word => word.charAt(0).toUpperCase() + word.slice(1));
}

function renderGameClock() {
  const el = clockEl();
  if (!el) return;
  if (!latestState) {
    el.innerText = "Game Time: 00:00";
    return;
  }
  let seconds = gameTimeBaseSeconds;
  if (latestState.status === "running") {
    seconds += Math.max(0, Math.floor((Date.now() - gameTimeAnchor) / 1000));
  }
  el.innerText = `Game Time: ${formatTime(seconds)}`;
}

function formatTimerLabel(label = "") {
  const map = {
    proposal_discussion: "Team discussion",
    vote_discussion: "Voting huddle",
  };
  return map[label] || "Phase timer";
}

function renderPhaseTimer() {
  const el = phaseTimerEl();
  if (!el) return;
  if (!latestState || !phaseTimerState) {
    el.innerText = "";
    el.classList.add("hidden");
    return;
  }
  let seconds = phaseTimerState.seconds;
  if (phaseTimerState.running && latestState.status === "running") {
    seconds = Math.max(0, phaseTimerState.seconds - Math.floor((Date.now() - phaseTimerState.anchor) / 1000));
  }
  el.innerText = `${formatTimerLabel(phaseTimerState.label)}: ${formatTime(seconds)}`;
  el.classList.remove("hidden");
}

function populateTranscript(container, entries) {
  if (!container) return;
  container.innerHTML = "";
  if (!entries || !entries.length) {
    const empty = document.createElement("p");
    empty.innerText = "No transcript captured for this session.";
    container.appendChild(empty);
    return;
  }
  const frag = document.createDocumentFragment();
  entries.forEach(entry => {
    const row = document.createElement("div");
    row.className = "transcript-row";

    const timeSpan = document.createElement("span");
    timeSpan.className = "transcript-time";
    timeSpan.innerText = `[${formatTime(entry.at)}]`;

    const speaker = document.createElement("span");
    speaker.className = "transcript-speaker";
    const name = entry?.details?.name || "Facilitator";
    speaker.innerText = `${name}:`;

    const message = document.createElement("span");
    message.className = "transcript-message";
    message.innerText = ` ${entry?.details?.message || ""}`;

    row.appendChild(timeSpan);
    row.appendChild(speaker);
    if (entry?.details?.ai) {
      const aiTag = document.createElement("span");
      aiTag.className = "transcript-ai";
      aiTag.innerText = " 🤖";
      speaker.appendChild(aiTag);
    }
    row.appendChild(message);
    frag.appendChild(row);
  });

  container.appendChild(frag);
}

function openReplayModal(data) {
  const modal = document.getElementById("replayModal");
  const summary = document.getElementById("replaySummary");
  const transcript = document.getElementById("replayTranscript");
  if (!modal || !summary || !transcript) return;

  const players = (data.players || []).map(p => `<li>${escapeHtml(p.name)} — ${escapeHtml(p.role || "Unknown")} (${escapeHtml(p.alignment || "?")})${p.ai ? " 🤖" : ""}</li>`).join("");
  const missions = (data.history || []).map(m => {
    const team = (m.team || []).join(", ");
    return `<li>Mission ${escapeHtml(m.mission)}: ${escapeHtml(m.result)} — Fails: ${escapeHtml(m.fails)} — Team: ${escapeHtml(team)}</li>`;
  }).join("");

  summary.innerHTML = `
    <p><strong>Winner:</strong> ${escapeHtml(data.winner || "Unknown")}</p>
    <p><strong>Players:</strong></p>
    <ul class="replay-list">${players || "<li>No players recorded.</li>"}</ul>
    <p><strong>Missions:</strong></p>
    <ul class="replay-list">${missions || "<li>No missions recorded.</li>"}</ul>
  `;

  populateTranscript(transcript, data.transcript || []);
  modal.classList.remove("hidden");
}

function closeReplayModal() {
  const modal = document.getElementById("replayModal");
  if (modal) {
    modal.classList.add("hidden");
  }
}

function setActionCard(content) {
  const area = actionArea();
  if (!area) return;
  area.innerHTML = "";
  if (content) area.appendChild(content);
}

socket.on("connected", d => {
  mySid = d.sid;
  console.log("[client] Connected with SID:", mySid);
});

// ----- Lobby -----
function joinGame() {
  playerName = document.getElementById("name").value.trim();
  if (!playerName) return alert("Enter your name!");
  socket.emit("join_game", { name: playerName, sid: mySid });
  updateControls();
}

function toggleReady() {
  if (!playerName) return alert("Join first!");
  socket.emit("toggle_ready", { name: playerName });
}

function handleStartButton() {
  if (!latestState) return;

  if (!playerName) {
    if (latestState.status === "running") {
      alert("Game already in progress. Join to participate.");
      return;
    }
    socket.emit("start_ai_simulation");
    return;
  }

  const isHost = latestState.players.some(p => p.name === playerName && p.host);
  if (!isHost) {
    alert("Only the host can control the game.");
    return;
  }

  if (latestState.status === "idle" || latestState.phase === "lobby") {
    socket.emit("start_game", { host: playerName });
  } else if (latestState.status === "running") {
    socket.emit("pause_game", { host: playerName });
  } else if (latestState.status === "paused") {
    socket.emit("resume_game", { host: playerName });
  } else if (latestState.status === "ended") {
    alert("Game has ended. Use Start New Game.");
  }
}

function endGame() {
  if (!playerName) return alert("Join first!");
  if (!latestState) return;
  const isHost = latestState.players.some(p => p.name === playerName && p.host);
  if (!isHost) return alert("Only the host can end the game.");
  socket.emit("end_game", { host: playerName });
}

function startNewGame() {
  if (!playerName) return alert("Join first!");
  if (!latestState) return;
  const isHost = latestState.players.some(p => p.name === playerName && p.host);
  if (!isHost) return alert("Only the host can reset the lobby.");
  socket.emit("start_new_game", { host: playerName });
  setActionCard(null);
}

// ----- Chat -----
function sendChat() {
  const msg = document.getElementById("chatInput").value.trim();
  if (!msg) return;
  if (!playerName) return alert("Join first!");
  socket.emit("chat_message", { name: playerName, message: msg });
  document.getElementById("chatInput").value = "";
}

socket.on("chat_update", d => {
  const c = document.getElementById("chat");
  c.innerHTML += `<b>${d.name}:</b> ${d.message}<br>`;
  c.scrollTop = c.scrollHeight;
});

// ----- Game State -----
socket.on("state", d => {
  latestState = d;
  gameTimeBaseSeconds = d.game_time_seconds || 0;
  gameTimeAnchor = Date.now();
  if (d.phase_timer) {
    phaseTimerState = {
      label: d.phase_timer.label,
      seconds: d.phase_timer.seconds_remaining || 0,
      anchor: Date.now(),
      running: d.status === "running",
    };
  } else {
    phaseTimerState = null;
  }

  const ul = document.getElementById("players");
  ul.innerHTML = "";
  d.players.forEach(p => {
    ul.innerHTML += `<li>${p.name} ${p.ready ? "✅" : "❌"}${p.host ? " 👑" : ""}${p.ai ? " 🤖" : ""}</li>`;
  });

  const phaseText = `Phase: ${formatPhaseName(d.phase)} | Mission: ${d.mission || 0} | Good: ${d.successes || 0} | Evil: ${d.fails || 0} | Status: ${(d.status || "idle").toUpperCase()}`;
  document.getElementById("phase").innerText = phaseText;

  const rejectionInfo = document.getElementById("rejections");
  if (rejectionInfo) {
    rejectionInfo.innerText = `Rejections in a row: ${d.rejections_in_row || 0} / ${d.max_rejections || 5}`;
  }

  const teamSizeInfo = document.getElementById("team-size");
  if (teamSizeInfo) {
    teamSizeInfo.innerText = d.required_team_size
      ? `This round requires ${d.required_team_size} player${d.required_team_size === 1 ? "" : "s"} on the team.`
      : "";
  }

  const replayBtn = document.getElementById("replayBtn");
  if (replayBtn) {
    if (d.transcript_ready) {
      replayBtn.classList.remove("hidden");
      replayBtn.disabled = false;
    } else {
      replayBtn.classList.add("hidden");
    }
  }

  if (d.phase !== "voting") {
    const votePrompt = document.getElementById("votePrompt");
    if (votePrompt) votePrompt.remove();
  }
  if (d.phase !== "mission") {
    const missionPrompt = document.getElementById("missionPrompt");
    if (missionPrompt) missionPrompt.remove();
  }
  if (d.phase !== "assassin") {
    const assassinPrompt = document.getElementById("assassinPrompt");
    if (assassinPrompt) assassinPrompt.remove();
  }

  renderGameClock();
  renderPhaseTimer();
  updateControls();
  updateRounds(d);
});

socket.on("private_role", d => {
  alert(d.msg);
  const match = d.msg.match(/Your role is \*\*(.+)\*\*/);
  if (match) myRole = match[1];
});

socket.on("replay_data", data => {
  if (!data || !data.available) {
    alert("Replay not available yet.");
    return;
  }
  openReplayModal(data);
});

// ----- Proposal -----
socket.on("prompt_proposal", d => {
  const section = document.getElementById("proposal-section");
  const list = document.getElementById("proposal-list");
  list.innerHTML = "";

  if (d.leader === playerName) {
    section.classList.remove("hidden");
    const names = d.players && d.players.length ? d.players : (latestState?.players || []);
    list.innerHTML = names.map(p => {
      const n = typeof p === "string" ? p : p.name;
      return `<label><input type="checkbox" value="${n}"> ${n}</label><br>`;
    }).join("");
  } else {
    section.classList.add("hidden");
  }
});

function submitProposal() {
  const checks = document.querySelectorAll("#proposal-list input[type=checkbox]");
  const team = Array.from(checks).filter(c => c.checked).map(c => c.value);
  const required = latestState?.required_team_size || 0;
  if (required && team.length !== required) {
    alert(`Select exactly ${required} players.`);
    return;
  }
  if (team.length === 0) return alert("Select at least one player!");
  socket.emit("proposal_submit", { team });
  document.getElementById("proposal-section").classList.add("hidden");
}

socket.on("proposal_error", d => {
  if (d.message) alert(d.message);
  const section = document.getElementById("proposal-section");
  if (section) {
    section.classList.remove("hidden");
  }
});

// ----- Voting -----
socket.on("prompt_vote", d => {
  if (d.player !== playerName) return;
  const container = document.createElement("div");
  container.id = "votePrompt";
  container.className = "action-card";
  container.innerHTML = `
    <b>Voting time!</b>
    <p>Approve the proposed team?</p>
    <div class="action-buttons">
      <button id="approveBtn" class="primary">✅ Approve</button>
      <button id="rejectBtn" class="secondary">❌ Reject</button>
    </div>
  `;
  setActionCard(container);

  document.getElementById("approveBtn").onclick = () => {
    socket.emit("vote_submit", { name: playerName, vote: "Approve" });
    container.remove();
  };
  document.getElementById("rejectBtn").onclick = () => {
    socket.emit("vote_submit", { name: playerName, vote: "Reject" });
    container.remove();
  };
});

// ----- Rounds panel -----
function updateRounds(state) {
  const container = document.getElementById("rounds");
  if (!container) return;
  container.innerHTML = "";

  const maxMission = Math.max(state.mission, state.history?.length || 0, 1);
  for (let i = 1; i <= maxMission; i++) {
    const result = state.history?.find(h => h.mission === i);
    const r = document.createElement("div");
    r.className = "round-entry";
    r.style = `
      border:1px solid #ccc;
      border-radius:6px;
      margin:6px 0;
      padding:8px;
      background:#fafafa;
    `;

    const isCurrent = i === state.mission && state.phase !== "finished";
    const pastTeam = result?.team?.length ? result.team.join(", ") : "n/a";
    const pastResult = result?.result || "Pending";
    const proposalText = isCurrent && state.proposed_team?.length
      ? `Proposal: ${state.proposed_team.join(", ")}`
      : result
        ? `Team: ${pastTeam}`
        : "(no proposal yet)";
    const outcomeText = result
      ? `Result: ${pastResult} ${pastResult === "Fail" ? `(${result.fails} fail${result.fails === 1 ? "" : "s"})` : ""}`
      : isCurrent
        ? `Waiting on ${formatPhaseName(state.phase)}`
        : "Pending";

    r.innerHTML = `
      <b>Round ${i} ${isCurrent ? "→ current" : ""}</b><br>
      ${proposalText}<br>
      ${outcomeText}
    `;
    container.appendChild(r);
  }
}

// ----- Mission -----
socket.on("prompt_mission", d => {
  if (d.player !== playerName) return;
  const container = document.createElement("div");
  container.id = "missionPrompt";
  container.className = "action-card mission";
  container.innerHTML = `
    <b>Mission action</b>
    <p>Choose your contribution.</p>
    <div class="action-buttons">
      <button id="successBtn" class="primary">✅ Success</button>
      <button id="failBtn" class="secondary">💀 Fail</button>
    </div>
  `;
  setActionCard(container);

  document.getElementById("successBtn").onclick = () => {
    socket.emit("mission_action", { name: playerName, action: "Success" });
    container.remove();
  };
  document.getElementById("failBtn").onclick = () => {
    socket.emit("mission_action", { name: playerName, action: "Fail" });
    container.remove();
  };
});

// ----- Assassin -----
socket.on("prompt_assassin", d => {
  if (myRole !== "Assassin") return;
  const container = document.createElement("div");
  container.id = "assassinPrompt";
  container.className = "action-card assassin";
  container.innerHTML = `
    <b>Assassin's Choice</b>
    <p>Select who you believe is Merlin:</p>
    <select id="assassinSelect">
      ${d.targets.map(t => `<option value="${t}">${t}</option>`).join("")}
    </select>
    <div class="action-buttons">
      <button id="assassinConfirm" class="primary">🎯 Confirm</button>
    </div>
  `;
  setActionCard(container);
  document.getElementById("assassinConfirm").onclick = () => {
    const target = document.getElementById("assassinSelect").value;
    socket.emit("assassin_guess", { assassin: playerName, target });
    container.remove();
  };
});

// ----- DOM Bindings -----
window.addEventListener("DOMContentLoaded", () => {
  document.getElementById("lobby-url").innerText = window.location.href;
  document.getElementById("joinBtn").onclick = joinGame;
  document.getElementById("readyBtn").onclick = toggleReady;
  document.getElementById("startBtn").onclick = handleStartButton;
  document.getElementById("endBtn").onclick = endGame;
  document.getElementById("newGameBtn").onclick = startNewGame;
  document.getElementById("sendBtn").onclick = sendChat;
  document.getElementById("submitTeam").onclick = submitProposal;

  document.getElementById("chatInput").addEventListener("keypress", e => {
    if (e.key === "Enter") {
      e.preventDefault();
      sendChat();
    }
  });

  const replayBtn = document.getElementById("replayBtn");
  if (replayBtn) {
    replayBtn.onclick = () => socket.emit("request_replay", {});
  }

  const closeReplayBtn = document.getElementById("closeReplay");
  if (closeReplayBtn) {
    closeReplayBtn.onclick = closeReplayModal;
  }

  const replayModal = document.getElementById("replayModal");
  if (replayModal) {
    replayModal.addEventListener("click", e => {
      if (e.target === replayModal) {
        closeReplayModal();
      }
    });
  }

  window.addEventListener("keydown", e => {
    if (e.key === "Escape") {
      closeReplayModal();
    }
  });

  setInterval(() => {
    renderGameClock();
    renderPhaseTimer();
  }, 1000);

  updateControls();
  console.log("[client] Ready ✅");
});

function updateControls() {
  const readyBtn = document.getElementById("readyBtn");
  const startBtn = document.getElementById("startBtn");
  const endBtn = document.getElementById("endBtn");
  const newGameBtn = document.getElementById("newGameBtn");
  const joinBtn = document.getElementById("joinBtn");
  const nameInput = document.getElementById("name");

  if (playerName && latestState) {
    const joined = latestState.players.some(p => p.name === playerName);
    joinBtn.disabled = joined;
    nameInput.disabled = joined;
  } else {
    joinBtn.disabled = false;
    nameInput.disabled = false;
  }

  readyBtn.disabled = !playerName || !latestState || latestState.phase !== "lobby";

  if (!latestState) {
    startBtn.disabled = true;
    startBtn.innerText = "Start Game";
    endBtn.disabled = true;
    newGameBtn.disabled = true;
    return;
  }

  if (!playerName) {
    const aiStartAvailable = ["idle", "ended"].includes(latestState.status) || latestState.phase === "lobby";
    startBtn.innerText = "Start AI Game";
    startBtn.disabled = !aiStartAvailable;
    endBtn.disabled = true;
    newGameBtn.disabled = true;
    return;
  }

  const isHost = latestState.players.some(p => p.name === playerName && p.host);
  const allReady = latestState.players.filter(p => !p.ai).every(p => p.ready);

  if (!isHost) {
    startBtn.disabled = true;
    startBtn.innerText = latestState.status === "running" ? "Pause Game" :
      latestState.status === "paused" ? "Resume Game" : "Start Game";
    endBtn.disabled = true;
    newGameBtn.disabled = latestState.status !== "ended";
    return;
  }

  if (latestState.status === "idle" || latestState.phase === "lobby") {
    startBtn.innerText = "Start Game";
    startBtn.disabled = !allReady;
    endBtn.disabled = true;
    newGameBtn.disabled = true;
  } else if (latestState.status === "running") {
    startBtn.innerText = "Pause Game";
    startBtn.disabled = false;
    endBtn.disabled = false;
    newGameBtn.disabled = true;
  } else if (latestState.status === "paused") {
    startBtn.innerText = "Resume Game";
    startBtn.disabled = false;
    endBtn.disabled = false;
    newGameBtn.disabled = true;
  } else if (latestState.status === "ended") {
    startBtn.innerText = "Start Game";
    startBtn.disabled = true;
    endBtn.disabled = true;
    newGameBtn.disabled = false;
  }
}
