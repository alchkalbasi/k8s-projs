const totalLabel = document.querySelector("#total");
const tally = document.querySelector(".tally");
const status = document.querySelector("#status");
const number = new Intl.NumberFormat();

async function refresh() {
  try {
    const response = await fetch("/api/results", { signal: AbortSignal.timeout(4000) });
    if (!response.ok) throw new Error("Results request failed.");
    const { counts, total } = await response.json();

    totalLabel.textContent = `${number.format(total)} ${total === 1 ? "vote" : "votes"}`;
    for (const choice of ["mountains", "coast"]) {
      const percent = total === 0 ? 0 : (100 * counts[choice]) / total;
      document.getElementById(choice).value = percent;
      document.getElementById(choice + "-label").textContent =
        `${number.format(counts[choice])} · ${percent.toFixed(1)}%`;
    }
    tally.hidden = false;
    status.textContent = "";
  } catch {
    status.textContent = tally.hidden
      ? "Results are temporarily unavailable. Retrying…"
      : "Showing the last available tally. Retrying…";
    if (tally.hidden) totalLabel.textContent = "Waiting for votes to load.";
  } finally {
    setTimeout(refresh, 2000);
  }
}

refresh();
