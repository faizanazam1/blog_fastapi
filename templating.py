from fastapi.templating import Jinja2Templates

from security import can_delete_comment, can_edit_comment, can_manage_post, is_admin

templates = Jinja2Templates(directory="templates")

templates.env.globals["is_admin"] = is_admin
templates.env.globals["can_manage_post"] = can_manage_post
templates.env.globals["can_edit_comment"] = can_edit_comment
templates.env.globals["can_delete_comment"] = can_delete_comment
