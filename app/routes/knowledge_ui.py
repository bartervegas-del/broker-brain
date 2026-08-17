from pathlib import Path

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app.config import get_settings
from app.knowledge.store import ensure_schema, insert_story, list_stories, story_public_id

router = APIRouter(prefix="/knowledge", tags=["knowledge-admin"])
TEMPLATES = Jinja2Templates(
    directory=str(Path(__file__).resolve().parent.parent / "templates")
)


def _logged_in(request: Request) -> bool:
    return bool(request.session.get("knowledge_ok"))


def _login_redirect() -> RedirectResponse:
    return RedirectResponse(url="/knowledge/login", status_code=303)


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    if _logged_in(request):
        return RedirectResponse(url="/knowledge/", status_code=303)
    settings = get_settings()
    return TEMPLATES.TemplateResponse(
        request,
        "knowledge_login.html",
        {
            "title": "Barter Knowledge — Sign in",
            "error": None,
            "ui_enabled": settings.knowledge_ui_enabled,
        },
    )


@router.post("/login")
def login_submit(request: Request, password: str = Form(...)):
    settings = get_settings()
    if not settings.knowledge_ui_enabled:
        return TEMPLATES.TemplateResponse(
            request,
            "knowledge_login.html",
            {
                "title": "Barter Knowledge — Sign in",
                "error": "Not configured. Set KNOWLEDGE_ADMIN_PASSWORD in server .env.",
                "ui_enabled": False,
            },
            status_code=503,
        )
    if password.strip() != settings.knowledge_admin_password.strip():
        return TEMPLATES.TemplateResponse(
            request,
            "knowledge_login.html",
            {
                "title": "Barter Knowledge — Sign in",
                "error": "Wrong password. Ask your team lead for the team password.",
                "ui_enabled": True,
            },
            status_code=401,
        )
    request.session["knowledge_ok"] = True
    return RedirectResponse(url="/knowledge/", status_code=303)


@router.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/knowledge/login", status_code=303)


@router.get("/", response_class=HTMLResponse)
def home(request: Request):
    if not _logged_in(request):
        return _login_redirect()
    settings = get_settings()
    ensure_schema(settings.data_dir)
    stories = list_stories(settings.data_dir, limit=50)
    return TEMPLATES.TemplateResponse(
        request,
        "knowledge_home.html",
        {"title": "Barter Knowledge", "stories": stories, "count": len(stories)},
    )


@router.get("/add", response_class=HTMLResponse)
def add_form(request: Request):
    if not _logged_in(request):
        return _login_redirect()
    return TEMPLATES.TemplateResponse(
        request,
        "knowledge_add.html",
        {"title": "Share a barter story", "error": None},
    )


@router.post("/add")
def add_submit(
    request: Request,
    expert_name: str = Form(...),
    story_type: str = Form(...),
    title: str = Form(...),
    business_type: str = Form(""),
    situation: str = Form(...),
    objection: str = Form(""),
    winning_move: str = Form(...),
    sample_reply: str = Form(""),
    tags: str = Form(""),
    pricing_notes: str = Form(""),
    prior_barter_member: str = Form("unknown"),
    signup_steps: str = Form(""),
    after_signup: str = Form(""),
):
    if not _logged_in(request):
        return _login_redirect()

    expert_name = expert_name.strip()
    title = title.strip()
    situation = situation.strip()
    winning_move = winning_move.strip()

    if not expert_name or not title or not situation or not winning_move:
        return TEMPLATES.TemplateResponse(
            request,
            "knowledge_add.html",
            {
                "title": "Share a barter story",
                "error": "Please fill in your name, title, story, and what worked.",
            },
            status_code=400,
        )

    st = story_type.strip().lower()
    if st not in ("trade", "sales"):
        st = "trade"

    pbm: int | None = None
    if prior_barter_member == "yes":
        pbm = 1
    elif prior_barter_member == "no":
        pbm = 0

    settings = get_settings()
    story_id = insert_story(
        settings.data_dir,
        story_type=st,  # type: ignore[arg-type]
        expert_name=expert_name,
        title=title,
        business_type=business_type,
        situation=situation,
        objection=objection,
        winning_move=winning_move,
        sample_reply=sample_reply,
        tags=tags,
        pricing_notes=pricing_notes,
        prior_barter_member=pbm,
        signup_steps=signup_steps,
        after_signup=after_signup,
    )

    return TEMPLATES.TemplateResponse(
        request,
        "knowledge_thanks.html",
        {
            "title": "Thank you",
            "expert_name": expert_name,
            "story_id": story_public_id(story_id, st),  # type: ignore[arg-type]
        },
    )
