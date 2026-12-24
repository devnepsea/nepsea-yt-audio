const form = document.getElementById("convert-form");
const urlInput = document.getElementById("url");
const btn = document.getElementById("submit-btn");
const btnLabel = btn.querySelector(".btn-label");
const spinner = btn.querySelector(".spinner");
const status = document.getElementById("status");

document.getElementById("year").textContent = new Date().getFullYear();

function showStatus(msg, type) {
  status.textContent = msg;
  status.className = "status " + (type || "");
  status.hidden = false;
}

function setLoading(loading) {
  btn.disabled = loading;
  spinner.hidden = !loading;
  btnLabel.textContent = loading ? "Converting..." : "Download MP3";
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const url = urlInput.value.trim();
  if (!url) return;

  setLoading(true);
  status.hidden = true;

  try {
    const res = await fetch("/download", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    });

    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      throw new Error(data.error || "Conversion failed.");
    }

    const blob = await res.blob();
    const disposition = res.headers.get("Content-Disposition") || "";
    const match = disposition.match(/filename="?([^"]+)"?/);
    const filename = match ? match[1] : "audio.mp3";

    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(link.href);

    showStatus(`✅ Saved: ${filename}`, "success");
  } catch (err) {
    showStatus(`❌ ${err.message}`, "error");
  } finally {
    setLoading(false);
  }
});
