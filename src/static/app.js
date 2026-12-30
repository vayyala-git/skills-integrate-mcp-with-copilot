document.addEventListener("DOMContentLoaded", () => {
  const activitiesList = document.getElementById("activities-list");
  const activitySelect = document.getElementById("activity");
  const signupForm = document.getElementById("signup-form");
  const signupContainer = document.getElementById("signup-container");
  const messageDiv = document.getElementById("message");
  const loginDialog = document.getElementById("login-dialog");
  const loginForm = document.getElementById("login-form");
  const loginError = document.getElementById("login-error");
  const loginOpen = document.getElementById("login-open");
  const logoutButton = document.getElementById("logout");
  const requestHeaders = { "X-Requested-With": "XMLHttpRequest" };
  let authenticated = false;

  function showMessage(message, isError = false) {
    messageDiv.textContent = message;
    messageDiv.className = isError ? "error" : "success";
  }

  function setAuthenticated(value) {
    authenticated = value;
    loginOpen.classList.toggle("hidden", value);
    logoutButton.classList.toggle("hidden", !value);
    signupContainer.classList.toggle("hidden", !value);
  }

  async function fetchActivities() {
    try {
      const response = await fetch("/activities");
      if (!response.ok) throw new Error("Unable to load activities");
      const activities = await response.json();
      activitiesList.replaceChildren();
      activitySelect.replaceChildren(new Option("-- Select an activity --", ""));

      Object.entries(activities).forEach(([name, details]) => {
        const card = document.createElement("div");
        card.className = "activity-card";
        const heading = document.createElement("h4");
        heading.textContent = name;
        const description = document.createElement("p");
        description.textContent = details.description;
        const schedule = document.createElement("p");
        schedule.textContent = `Schedule: ${details.schedule}`;
        const availability = document.createElement("p");
        availability.textContent = `Availability: ${details.max_participants - details.participants.length} spots left`;
        const participants = document.createElement("div");
        participants.className = "participants-container";
        if (details.participants.length) {
          const section = document.createElement("div");
          section.className = "participants-section";
          const title = document.createElement("h5");
          title.textContent = "Participants:";
          const list = document.createElement("ul");
          list.className = "participants-list";
          details.participants.forEach((email) => {
            const item = document.createElement("li");
            const label = document.createElement("span");
            label.className = "participant-email";
            label.textContent = email;
            item.appendChild(label);
            if (authenticated) {
              const remove = document.createElement("button");
              remove.className = "delete-btn";
              remove.textContent = "❌";
              remove.setAttribute("aria-label", `Unregister ${email} from ${name}`);
              remove.addEventListener("click", () => unregister(name, email));
              item.appendChild(remove);
            }
            list.appendChild(item);
          });
          section.append(title, list);
          participants.appendChild(section);
        } else {
          const empty = document.createElement("p");
          empty.textContent = "No participants yet";
          participants.appendChild(empty);
        }
        card.append(heading, description, schedule, availability, participants);
        activitiesList.appendChild(card);
        activitySelect.add(new Option(name, name));
      });
    } catch (error) {
      activitiesList.textContent = "Failed to load activities. Please try again later.";
      console.error("Error fetching activities:", error);
    }
  }

  async function changeRegistration(url, method) {
    try {
      const response = await fetch(url, { method, headers: requestHeaders });
      const result = await response.json();
      if (response.status === 401) {
        setAuthenticated(false);
        await fetchActivities();
      }
      showMessage(response.ok ? result.message : result.detail, !response.ok);
      if (response.ok) {
        signupForm.reset();
        await fetchActivities();
      }
    } catch (error) {
      showMessage("Request failed. Please try again.", true);
      console.error("Registration request failed:", error);
    }
  }

  function unregister(activity, email) {
    return changeRegistration(
      `/activities/${encodeURIComponent(activity)}/unregister?email=${encodeURIComponent(email)}`,
      "DELETE"
    );
  }

  signupForm.addEventListener("submit", (event) => {
    event.preventDefault();
    const email = document.getElementById("email").value;
    const activity = activitySelect.value;
    changeRegistration(
      `/activities/${encodeURIComponent(activity)}/signup?email=${encodeURIComponent(email)}`,
      "POST"
    );
  });

  loginOpen.addEventListener("click", () => loginDialog.showModal());
  document.getElementById("login-cancel").addEventListener("click", () => {
    loginForm.reset();
    loginError.classList.add("hidden");
    loginDialog.close();
  });
  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      const response = await fetch("/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username: document.getElementById("username").value,
          password: document.getElementById("password").value,
        }),
      });
      const result = await response.json();
      if (!response.ok) {
        loginError.textContent = result.detail;
        loginError.classList.remove("hidden");
        return;
      }
      loginForm.reset();
      loginError.classList.add("hidden");
      loginDialog.close();
      setAuthenticated(true);
      showMessage("Logged in");
      await fetchActivities();
    } catch (error) {
      loginError.textContent = "Login failed. Please try again.";
      loginError.classList.remove("hidden");
      console.error("Login failed:", error);
    }
  });

  logoutButton.addEventListener("click", async () => {
    try {
      const response = await fetch("/logout", { method: "POST", headers: requestHeaders });
      if (!response.ok && response.status !== 401) throw new Error("Logout failed");
      setAuthenticated(false);
      showMessage("Logged out");
      await fetchActivities();
    } catch (error) {
      showMessage("Logout failed. Please try again.", true);
      console.error("Logout failed:", error);
    }
  });

  async function initialize() {
    try {
      const response = await fetch("/session");
      if (!response.ok) throw new Error("Unable to check session");
      const session = await response.json();
      setAuthenticated(session.authenticated);
    } catch (error) {
      setAuthenticated(false);
      showMessage("Unable to check login status.", true);
      console.error("Session check failed:", error);
    }
    await fetchActivities();
  }

  initialize();
});
