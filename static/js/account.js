document.getElementById("avatar-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const file = document.getElementById("avatar-file").files[0];
    const formData = new FormData();
    formData.append("file", file);

    const response = await fetch("/api/users/me/avatar", { method: "PUT", body: formData });
    if (response.ok) {
        window.location.reload();
    } else {
        showError(document.getElementById("avatar-error"), errorMessage(await response.json()));
    }
});

const removeAvatarButton = document.getElementById("remove-avatar");
if (removeAvatarButton) {
    removeAvatarButton.addEventListener("click", async () => {
        const result = await sendJson("/api/users/me/avatar", "DELETE");
        if (result.ok) {
            window.location.reload();
        } else {
            showError(document.getElementById("avatar-error"), errorMessage(result.data));
        }
    });
}

document.getElementById("password-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const errorBox = document.getElementById("password-error");
    const successBox = document.getElementById("password-success");
    errorBox.classList.add("d-none");
    successBox.classList.add("d-none");

    const newPassword = document.getElementById("new-password").value;
    if (newPassword !== document.getElementById("new-password-repeat").value) {
        showError(errorBox, "New passwords don't match.");
        return;
    }

    const result = await sendJson("/api/users/me/password", "PATCH", {
        current_password: document.getElementById("current-password").value,
        new_password: newPassword,
    });

    if (result.ok) {
        event.target.reset();
        successBox.textContent = "Password changed.";
        successBox.classList.remove("d-none");
    } else {
        showError(errorBox, errorMessage(result.data));
    }
});

const deleteAccountButton = document.getElementById("delete-account");
if (deleteAccountButton) {
    deleteAccountButton.addEventListener("click", async () => {
        if (!confirm("Delete your account? This can't be undone.")) {
            return;
        }
        const username = deleteAccountButton.dataset.username;
        const result = await sendJson(`/api/users/${encodeURIComponent(username)}`, "DELETE");
        if (result.ok) {
            window.location.href = "/";
        } else {
            alert(errorMessage(result.data));
        }
    });
}
