// RSVP and event sign-in buttons. Plain fetch; no framework.
(function () {
  "use strict";

  const csrf = document.querySelector('meta[name="csrf-token"]').content;
  const feedback = document.getElementById("feedback");

  function show(kind, message) {
    feedback.className = "alert text-center alert-" + kind;
    feedback.textContent = message;
  }

  async function post(url, body) {
    const resp = await fetch(url, {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
      body: JSON.stringify(body || {}),
    });
    let data = {};
    try { data = await resp.json(); } catch (_) { /* non-JSON error page */ }
    return { ok: resp.ok, status: resp.status, data: data };
  }

  function done(button, label) {
    button.disabled = true;
    button.className = "btn btn-lg btn-secondary";
    button.textContent = label;
  }

  async function rsvp(button) {
    const r = await post(button.dataset.url);
    if (r.status === 401) return show("danger", "Please sign in, then try again.");
    if (!r.ok) return show("danger", r.data.error || "Something went wrong.");
    done(button, "RSVP'd ✓");
    show("success", "Thanks for letting us know you are coming!");
  }

  function signIn(button) {
    if (!navigator.geolocation) {
      return show("danger", "Geolocation is not supported by this browser. Please contact the honors program.");
    }
    show("info", "Checking your location…");
    navigator.geolocation.getCurrentPosition(
      async function (pos) {
        const r = await post(button.dataset.url, {
          latitude: pos.coords.latitude,
          longitude: pos.coords.longitude,
        });
        if (r.status === 401) return show("danger", "Please sign in, then try again.");
        if (!r.ok) return show("danger", r.data.error || "Sign-in failed.");
        done(button, "Signed in ✓");
        show("success", "You are signed in! Enjoy the event!");
      },
      function () { show("danger", "We could not get your location. Enable location services and try again."); },
      { enableHighAccuracy: true, timeout: 15000 }
    );
  }

  document.querySelectorAll("[data-action]").forEach(function (button) {
    button.addEventListener("click", function () {
      if (button.dataset.action === "rsvp") rsvp(button);
      else if (button.dataset.action === "sign-in") signIn(button);
    });
  });
})();
