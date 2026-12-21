const form = document.querySelector("#shortener-form");
const destination = document.querySelector("#destination");
const customCode = document.querySelector("#custom-code");
const expiresInHours = document.querySelector("#expires-in-hours");
const submitButton = document.querySelector("#submit-button");
const result = document.querySelector("#result");
const shortLink = document.querySelector("#short-link");
const expiryLabel = document.querySelector("#expiry-label");
const copyButton = document.querySelector("#copy-button");
const message = document.querySelector("#message");
const domainPrefix = document.querySelector("#domain-prefix");

domainPrefix.textContent = `${window.location.origin}/`;

function showMessage(text) {
  message.textContent = text;
  message.hidden = false;
}

function clearMessage() {
  message.textContent = "";
  message.hidden = true;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearMessage();
  result.hidden = true;

  if (!form.checkValidity()) {
    form.reportValidity();
    return;
  }

  submitButton.disabled = true;
  submitButton.textContent = "Shortening...";

  const payload = {
    destination: destination.value.trim()
  };
  if (customCode.value.trim()) {
    payload.custom_code = customCode.value.trim();
  }
  if (expiresInHours.value.trim()) {
    payload.expires_in_hours = Number(expiresInHours.value);
  }

  try {
    const response = await fetch("/api/links", {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify(payload)
    });

    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "Unable to shorten this URL");
    }

    shortLink.textContent = data.short_url;
    shortLink.href = data.short_url;
    if (data.expires_at) {
      const expiresAt = new Date(data.expires_at);
      expiryLabel.textContent = `Expires ${expiresAt.toLocaleString()}`;
    } else {
      expiryLabel.textContent = "No expiration";
    }
    result.hidden = false;
  } catch (error) {
    showMessage(error.message);
  } finally {
    submitButton.disabled = false;
    submitButton.textContent = "Shorten";
  }
});

copyButton.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(shortLink.href);
    copyButton.textContent = "Copied";
    window.setTimeout(() => {
      copyButton.textContent = "Copy";
    }, 1600);
  } catch (_) {
    showMessage("Copy failed. Select the short link and copy it manually.");
  }
});
