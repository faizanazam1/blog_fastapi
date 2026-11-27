const ownerTools = document.getElementById("owner-tools");

if (ownerTools) {
    const username = encodeURIComponent(ownerTools.dataset.username);

    ownerTools.querySelectorAll("[data-role]").forEach((button) => {
        button.addEventListener("click", async () => {
            const result = await sendJson(`/api/users/${username}/role`, "PATCH", {
                role: button.dataset.role,
            });
            if (result.ok) {
                window.location.reload();
            } else {
                alert(errorMessage(result.data));
            }
        });
    });

    document.getElementById("owner-delete-user").addEventListener("click", async () => {
        if (!confirm(`Delete ${ownerTools.dataset.username}'s account? This can't be undone.`)) {
            return;
        }
        const result = await sendJson(`/api/users/${username}`, "DELETE");
        if (result.ok) {
            window.location.href = "/";
        } else {
            alert(errorMessage(result.data));
        }
    });
}
