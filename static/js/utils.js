async function sendJson(url, method, body) {
    const options = { method: method, headers: {} };
    if (body !== undefined) {
        options.headers["Content-Type"] = "application/json";
        options.body = JSON.stringify(body);
    }

    const response = await fetch(url, options);

    let data = null;
    if (response.status !== 204) {
        try {
            data = await response.json();
        } catch {
        }
    }
    return { ok: response.ok, status: response.status, data: data };
}

function errorMessage(data) {
    if (!data || !data.detail) {
        return "Something went wrong. Please try again.";
    }
    if (typeof data.detail === "string") {
        return data.detail;
    }
    return data.detail
        .map((error) => `${error.loc[error.loc.length - 1]}: ${error.msg}`)
        .join(". ");
}

function showError(element, message) {
    element.textContent = message;
    element.classList.remove("d-none");
}

document.querySelectorAll(".load-more").forEach((button) => {
    button.addEventListener("click", async () => {
        const list = document.getElementById(button.dataset.target);
        const offset = list.querySelectorAll("article").length;

        const response = await fetch(`${button.dataset.url}?offset=${offset}`);
        if (!response.ok) {
            button.textContent = "Couldn't load posts. Click to try again.";
            return;
        }

        list.insertAdjacentHTML("beforeend", await response.text());
        if (response.headers.get("X-Has-More") !== "true") {
            button.remove();
        }
    });
});

function showRepostState(postId, reposted, count) {
    document.querySelectorAll(`.repost-button[data-post-id="${postId}"]`).forEach((button) => {
        button.dataset.reposted = reposted ? "true" : "false";
        button.classList.toggle("btn-success", reposted);
        button.classList.toggle("btn-outline-secondary", !reposted);
        button.querySelector(".repost-label").textContent = reposted ? "Reposted" : "Repost";
        button.querySelector(".repost-count").textContent = count;
    });
}

document.addEventListener("click", async (event) => {
    const button = event.target.closest(".repost-button");
    if (!button) {
        return;
    }
    const postId = button.dataset.postId;
    const method = button.dataset.reposted === "true" ? "DELETE" : "POST";

    button.disabled = true;
    const result = await sendJson(`/api/posts/${postId}/repost`, method);
    button.disabled = false;

    if (result.ok) {
        showRepostState(postId, result.data.reposted, result.data.repost_count);
    } else {
        alert(errorMessage(result.data));
    }
});

const logoutButton = document.getElementById("logout-button");
if (logoutButton) {
    logoutButton.addEventListener("click", async () => {
        await sendJson("/api/logout", "POST");
        window.location.href = "/";
    });
}
