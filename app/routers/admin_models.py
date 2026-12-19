"""Admin: Model Performance page (version history, metrics, manual retrain)."""
from datetime import timedelta

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth import flash, require_admin
from app.charts import bar_chart_svg
from app.database import get_db
from app.ml import retrain
from app.models.learning import Interaction
from app.models.ml_model import ModelVersion
from app.models.reading import ReadingAttempt
from app.models.user import User
from app.models.writing import TextSubmission
from app.security import verify_csrf
from app.web import render

router = APIRouter()

HISTORY_ROWS = 25
CHART_VERSIONS = 12

# name -> (English title, Tamil title, what it does)
MODEL_INFO = {
    "level": ("Level prediction", "நிலை கணிப்பு", "Predicts A1-C2 from placement answers."),
    "grammar": ("Grammar error classifier", "இலக்கணப் பிழை வகைப்பாடு", "Finds the main mistake type in a sentence."),
    "writing": ("Writing score model", "எழுத்து மதிப்பெண் மாதிரி", "Scores a paragraph from 0 to 100."),
    "reading": ("Reading difficulty classifier", "வாசிப்புக் கடினம்", "Tells the CEFR level of a passage."),
}


def _local(stamp):
    """Stored times are UTC; show Indian time."""
    return (stamp + timedelta(hours=5, minutes=30)).strftime("%d %b %Y, %H:%M") if stamp else "-"


def _show(value, percent):
    """Metric text: accuracy and F1 as percent, MAE as a plain number."""
    if value is None:
        return "–"
    return f"{value * 100:.1f}%" if percent else f"{value:.3f}"


def _chart_value(value, percent):
    return round(value * 100, 1) if percent else round(value, 3)


def _model_block(db, name):
    rows = db.execute(
        select(
            ModelVersion.version, ModelVersion.created_at, ModelVersion.is_active, ModelVersion.status,
            ModelVersion.accuracy, ModelVersion.f1, ModelVersion.mae, ModelVersion.train_rows,
            ModelVersion.test_rows, ModelVersion.real_rows, ModelVersion.notes,
        )
        .where(ModelVersion.model_name == name)
        .order_by(ModelVersion.version.desc())
        .limit(HISTORY_ROWS)
    ).all()
    title, title_ta, about = MODEL_INFO.get(name, (name.title(), "", ""))
    history = [
        {
            "version": r.version,
            "when": _local(r.created_at),
            "active": bool(r.is_active),
            "status": r.status,
            "accuracy": _show(r.accuracy, True),
            "f1": _show(r.f1, True),
            "mae": _show(r.mae, False),
            "train": r.train_rows or 0,
            "test": r.test_rows or 0,
            "real": r.real_rows or 0,
            "notes": (r.notes or "")[:140],
        }
        for r in rows
    ]
    active = next((h for h in history if h["active"]), None)
    # chart: F1 if the model has it, else accuracy, else MAE (lower is better)
    metric, percent = None, True
    for key in ("f1", "accuracy", "mae"):
        if any(getattr(r, key) is not None for r in rows):
            metric, percent = key, key != "mae"
            break
    chart = ""
    recent = [r for r in rows if metric and getattr(r, metric) is not None][:CHART_VERSIONS][::-1]
    if recent:
        chart = bar_chart_svg(
            [f"v{r.version}" for r in recent],
            [_chart_value(getattr(r, metric), percent) for r in recent],
            f"{title} {metric}",
        )
    metric_label = {"f1": "Macro F1 (%)", "accuracy": "Accuracy (%)", "mae": "MAE (lower is better)"}.get(metric, "")
    return {
        "name": name, "title": title, "title_ta": title_ta, "about": about,
        "active": active, "history": history, "chart": chart, "metric_label": metric_label,
        "accepted": sum(1 for h in history if h["status"] == "accepted"),
        "rejected": sum(1 for h in history if h["status"] == "rejected"),
    }


def _data_stats(db):
    def count(stmt):
        return int(db.scalar(stmt) or 0)

    return {
        "answers_real": count(select(func.count(Interaction.id)).where(Interaction.is_synthetic.is_(False))),
        "answers_synth": count(select(func.count(Interaction.id)).where(Interaction.is_synthetic.is_(True))),
        "texts_real": count(select(func.count(TextSubmission.id)).where(TextSubmission.is_synthetic.is_(False))),
        "texts_synth": count(select(func.count(TextSubmission.id)).where(TextSubmission.is_synthetic.is_(True))),
        "reading_attempts": count(select(func.count(ReadingAttempt.id))),
    }


@router.get("/admin/models")
def models_page(request: Request, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    last_at, last_info = retrain.last_run_info(db)
    context = {
        "active": "admin",
        "models": [_model_block(db, name) for name in MODEL_INFO],
        "state": retrain.get_state(),
        "last_at": last_at,
        "last_info": last_info,
        "stats": _data_stats(db),
    }
    return render(request, "admin_models.html", context)


@router.post("/admin/models/retrain")
def retrain_now(
    request: Request,
    csrf_token: str = Form(""),
    admin: User = Depends(require_admin),
):
    verify_csrf(request, csrf_token)
    started, message = retrain.start("manual")
    flash(request, message + (" Reload this page in a minute to see the result." if started else ""),
          "success" if started else "info")
    return RedirectResponse("/admin/models", status_code=303)
