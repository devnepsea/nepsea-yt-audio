const loadForm = document.getElementById("load-form");
const urlInput = document.getElementById("url");
const loadBtn = document.getElementById("load-btn");
const loadLabel = loadBtn.querySelector(".btn-label");
const loadSpinner = loadBtn.querySelector(".spinner");
const statusBox = document.getElementById("status");

const infoPanel = document.getElementById("info-panel");
const infoThumb = document.getElementById("info-thumb");
const infoTitle = document.getElementById("info-title");
const infoUploader = document.getElementById("info-uploader");
const infoDetails = document.getElementById("info-details");
const dlAudio = document.getElementById("dl-audio");
const dlVideo = document.getElementById("dl-video");

const progressPanel = document.getElementById("progress-panel");
const progressLabel = document.getElementById("progress-label");
const progressPercent = document.getElementById("progress-percent");
const progressFill = document.getElementById("progress-fill");
const progressActions = document.getElementById("progress-actions");
const downloadLink = document.getElementById("download-link");

const historyList = document.getElementById("history-list");
const clearHistoryBtn = document.getElementById("clear-history");

document.getElementById("year").textContent = new Date().getFullYear();

let currentUrl = "";
let pollTimer = null;

function showStatus(msg, type) {
  statusBox.textContent = msg;
  statusBox.className = "status " + (type || "");
  statusBox.hidden = false;
}
function hideStatus() { statusBox.hidden = true; }

function setLoading(loading) {
  loadBtn.disabled = loading;
  loadSpinner.hidden = !loading;
  loadLabel.textContent = loading ? "Loading..." : "Load Video";
}

function fmtDuration(s) {
  if (!s) return "";
  const m = Math.floor(s / 60), sec = s % 60;
  return `${m}:${sec.toString().padStart(2, "0")}`;
}

async function loadInfo(url) {
  hideStatus();
  infoPanel.hidden = true;
  progressPanel.hidden = true;
  progressActions.hidden = true;
  setLoading(true);
  try {
    const res = await fetch("/api/info", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Failed to load info");

    currentUrl = data.webpage_url || url;
    infoThumb.src = data.thumbnail || "";
    infoTitle.textContent = data.title;
    infoUploader.textContent = `By ${data.uploader}`;
    const parts = [];
    if (data.duration) parts.push(fmtDuration(data.duration));
    if (data.video_format?.height) parts.push(`${data.video_format.height}p`);
    if (data.audio_format?.abr) parts.push(`${Math.round(data.audio_format.abr)}kbps`);
    parts.push(data.extractor);
    infoDetails.textContent = parts.join(" • ");

    dlVideo.disabled = !data.has_video;
    if (!data.has_video) dlVideo.style.opacity = 0.5;

    infoPanel.hidden = false;
  } catch (err) {
    showStatus(`❌ ${err.message}`, "error");
  } finally {
    setLoading(false);
  }
}

function startPolling(jobId) {
  if (pollTimer) clearInterval(pollTimer);
  pollTimer = setInterval(async () => {
    try {
      const res = await fetch(`/api/job/${jobId}`);
      const job = await res.json();
      if (!res.ok) throw new Error(job.error || "Job failed");

      progressPanel.hidden = false;
      if (job.status === "queued") {
        progressLabel.textContent = "Queued...";
      } else if (job.status === "downloading") {
        progressLabel.textContent = job.mode === "audio" ? "Downloading audio..." : "Downloading video...";
      } else if (job.status === "processing") {
        progressLabel.textContent = "Converting / merging...";
      } else if (job.status === "done") {
        progressLabel.textContent = `✅ ${job.filename}`;
      } else if (job.status === "error") {
        progressLabel.textContent = `❌ ${job.error}`;
        clearInterval(pollTimer);
        showStatus(`❌ ${job.error}`, "error");
        return;
      }

      const pct = Math.min(100, Math.max(0, job.progress || 0));
      progressPercent.textContent = `${pct}%`;
      progressFill.style.width = `${pct}%`;

      if (job.status === "done") {
        clearInterval(pollTimer);
        progressActions.hidden = false;
        downloadLink.href = `/api/job/${jobId}/file`;
        downloadLink.setAttribute("download", job.filename);

        // auto-trigger download
        downloadLink.click();

        // save to history
        await fetch(`/api/job/${jobId}/save-history`, { method: "POST" });
        await refreshHistory();
      }
    } catch (err) {
      clearInterval(pollTimer);
      showStatus(`❌ ${err.message}`, "error");
    }
  }, 600);
}

async function startDownload(mode) {
  if (!currentUrl) return;
  hideStatus();
  progressPanel.hidden = false;
  progressLabel.textContent = "Starting...";
  progressPercent.textContent = "0%";
  progressFill.style.width = "0%";
  progressActions.hidden = true;

  try {
    const res = await fetch("/api/download", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: currentUrl, mode }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Failed to start");
    startPolling(data.job_id);
  } catch (err) {
    showStatus(`❌ ${err.message}`, "error");
  }
}

async function refreshHistory() {
  try {
    const res = await fetch("/api/history");
    const items = await res.json();
    historyList.innerHTML = "";
    if (!items.length) {
      historyList.innerHTML = `<li><span class="muted">No history yet.</span></li>`;
      return;
    }
    items.forEach((it) => {
      const li = document.createElement("li");
      const left = document.createElement("span");
      left.textContent = it.title || it.filename;
      const right = document.createElement("span");
      right.innerHTML = `<span class="h-mode">${it.mode}</span>`;
      li.appendChild(left);
      li.appendChild(right);
      historyList.appendChild(li);
    });
  } catch (e) {
    // silent
  }
}

loadForm.addEventListener("submit", (e) => {
  e.preventDefault();
  const url = urlInput.value.trim();
  if (url) loadInfo(url);
});

dlAudio.addEventListener("click", () => startDownload("audio"));
dlVideo.addEventListener("click", () => startDownload("video"));

clearHistoryBtn.addEventListener("click", async () => {
  await fetch("/api/history/clear", { method: "POST" });
  refreshHistory();
});

refreshHistory();
