const ballot = document.querySelector("#ballot");
const status = document.querySelector("#status");
const submit = ballot.querySelector("button");

ballot.addEventListener("submit", async (event) => {
  event.preventDefault();
  const choice = new FormData(ballot).get("choice");
  submit.disabled = true;
  status.textContent = "Sending vote…";
  try {
    const response = await fetch("/api/vote", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ choice }),
      signal: AbortSignal.timeout(6000),
    });
    const data = await response.json();
    status.textContent = response.ok
      ? "Vote accepted. The tally updates in a moment."
      : data.error ?? "The vote could not be confirmed.";
  } catch {
    status.textContent = "The vote could not be confirmed. Try again.";
  } finally {
    submit.disabled = false;
  }
});
