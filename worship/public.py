from flask import Blueprint, render_template
from sqlalchemy import func

from .models import Song, SongSet

bp = Blueprint("public", __name__)


@bp.get("/songs")
def song_viewer():
    songs = Song.query.order_by(func.lower(Song.title)).all()
    return render_template("public/song_viewer.html", songs=songs)


@bp.get("/sets")
@bp.get("/")
def sets():
    active_sets = SongSet.query.filter_by(archived=False).order_by(
        SongSet.service_date.desc(), SongSet.id.desc()
    )
    return render_template("public/sets.html", sets=active_sets)


@bp.get("/sets/<slug>")
def set_view(slug):
    song_set = SongSet.query.filter_by(slug=slug, archived=False).first_or_404()
    return render_template("public/set_view.html", song_set=song_set)
