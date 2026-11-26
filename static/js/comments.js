const commentsSection = document.getElementById("comments");
const postId = commentsSection.dataset.postId;

function showEditForm(comment, editing) {
    comment.querySelector(".comment-content").classList.toggle("d-none", editing);
    comment.querySelector(".comment-actions").classList.toggle("d-none", editing);
    comment.querySelector(".edit-comment-form").classList.toggle("d-none", !editing);
}

function openReplyForm(button) {
    const form = document.getElementById(`reply-form-${button.dataset.parentId}`);
    const textarea = form.querySelector("textarea");
    form.classList.remove("d-none");
    if (button.dataset.mention) {
        textarea.value = `@${button.dataset.mention} `;
    }
    textarea.focus();
}

async function deleteComment(comment) {
    if (!confirm("Delete this comment? Any replies to it will be deleted too.")) {
        return;
    }
    const result = await sendJson(`/api/comments/${comment.dataset.commentId}`, "DELETE");
    if (result.ok) {
        window.location.reload();
    } else {
        alert(errorMessage(result.data));
    }
}

commentsSection.addEventListener("click", (event) => {
    const button = event.target.closest("[data-action]");
    if (!button) {
        return;
    }
    const comment = button.closest(".comment");

    if (button.dataset.action === "reply") {
        openReplyForm(button);
    } else if (button.dataset.action === "cancel-reply") {
        button.closest("form").classList.add("d-none");
    } else if (button.dataset.action === "edit") {
        showEditForm(comment, true);
    } else if (button.dataset.action === "cancel-edit") {
        showEditForm(comment, false);
    } else if (button.dataset.action === "delete") {
        deleteComment(comment);
    }
});

commentsSection.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.target;
    const content = form.querySelector("textarea").value;

    let result;
    if (form.classList.contains("edit-comment-form")) {
        const commentId = form.closest(".comment").dataset.commentId;
        result = await sendJson(`/api/comments/${commentId}`, "PATCH", { content: content });
    } else {
        const parentId = form.dataset.parentId ? Number(form.dataset.parentId) : null;
        result = await sendJson(`/api/posts/${postId}/comments`, "POST", {
            content: content,
            parent_id: parentId,
        });
    }

    if (result.ok) {
        window.location.reload();
    } else {
        showError(form.querySelector(".form-error"), errorMessage(result.data));
    }
});
