from datetime import date

from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import login_required
from sqlalchemy import func

from . import db
from .models import SetSong, Song, SongSet

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.get("/")
@login_required
def dashboard():
    return render_template(
        "admin/dashboard.html",
        song_count=Song.query.count(),
        active_set_count=SongSet.query.filter_by(archived=False).count(),
        recent_sets=SongSet.query.order_by(SongSet.service_date.desc(), SongSet.id.desc()).limit(8),
    )


@bp.get("/songs")
@login_required
def songs():
    query = request.args.get("q", "").strip()
    songs_query = Song.query
    if query:
        songs_query = songs_query.filter(Song.title.ilike(f"%{query}%"))
    return render_template(
        "admin/songs.html", songs=songs_query.order_by(func.lower(Song.title)), query=query
    )


@bp.route("/songs/new", methods=["GET", "POST"])
@login_required
def song_new():
    if request.method == "POST":
        song = Song(title=request.form["title"].strip(), lyrics=request.form["lyrics"].strip())
        if not song.title:
            flash("A title is required.", "danger")
        else:
            db.session.add(song)
            db.session.commit()
            flash("Song added.", "success")
            return redirect(url_for("admin.songs"))
    return render_template("admin/song_form.html", song=None)


@bp.route("/songs/<int:song_id>/edit", methods=["GET", "POST"])
@login_required
def song_edit(song_id):
    song = db.get_or_404(Song, song_id)
    if request.method == "POST":
        song.title = request.form["title"].strip()
        song.lyrics = request.form["lyrics"].strip()
        if not song.title:
            flash("A title is required.", "danger")
        else:
            db.session.commit()
            flash("Song updated.", "success")
            return redirect(url_for("admin.songs"))
    return render_template("admin/song_form.html", song=song)


@bp.post("/songs/<int:song_id>/delete")
@login_required
def song_delete(song_id):
    song = db.get_or_404(Song, song_id)
    if SetSong.query.filter_by(song_id=song.id).first():
        flash("Remove this song from all sets before deleting it.", "danger")
    else:
        db.session.delete(song)
        db.session.commit()
        flash("Song deleted.", "success")
    return redirect(url_for("admin.songs"))


@bp.get("/sets")
@login_required
def sets():
    show_archived = request.args.get("archived") == "1"
    return render_template(
        "admin/sets.html",
        sets=SongSet.query.filter_by(archived=show_archived).order_by(
            SongSet.service_date.desc(), SongSet.id.desc()
        ),
        show_archived=show_archived,
    )


@bp.route("/sets/new", methods=["GET", "POST"])
@login_required
def set_new():
    if request.method == "POST":
        song_set = SongSet(name=request.form["name"].strip(), slug=SongSet.new_slug())
        _update_set_fields(song_set)
        if not song_set.name:
            flash("A set name is required.", "danger")
        else:
            db.session.add(song_set)
            db.session.commit()
            return redirect(url_for("admin.set_edit", set_id=song_set.id))
    return render_template("admin/set_form.html", song_set=None, songs=[])


@bp.route("/sets/<int:set_id>/edit", methods=["GET", "POST"])
@login_required
def set_edit(set_id):
    song_set = db.get_or_404(SongSet, set_id)
    if request.method == "POST":
        song_set.name = request.form["name"].strip()
        _update_set_fields(song_set)
        if not song_set.name:
            flash("A set name is required.", "danger")
        else:
            db.session.commit()
            flash("Set updated.", "success")
            return redirect(url_for("admin.set_edit", set_id=set_id))
    return render_template(
        "admin/set_form.html",
        song_set=song_set,
        songs=Song.query.order_by(func.lower(Song.title)),
    )


@bp.post("/sets/<int:set_id>/songs")
@login_required
def set_add_song(set_id):
    song_set = db.get_or_404(SongSet, set_id)
    song = db.get_or_404(Song, int(request.form["song_id"]))
    next_position = max((entry.position for entry in song_set.entries), default=-1) + 1
    db.session.add(SetSong(song_set=song_set, song=song, position=next_position))
    db.session.commit()
    return redirect(url_for("admin.set_edit", set_id=set_id))


@bp.post("/sets/<int:set_id>/songs/<int:entry_id>/remove")
@login_required
def set_remove_song(set_id, entry_id):
    entry = SetSong.query.filter_by(id=entry_id, song_set_id=set_id).first_or_404()
    db.session.delete(entry)
    db.session.flush()
    _renumber_entries(set_id)
    db.session.commit()
    return redirect(url_for("admin.set_edit", set_id=set_id))


@bp.post("/sets/<int:set_id>/reorder")
@login_required
def set_reorder(set_id):
    song_set = db.get_or_404(SongSet, set_id)
    entry_ids = request.get_json(silent=True) or []
    expected = {entry.id for entry in song_set.entries}
    if set(entry_ids) != expected or len(entry_ids) != len(expected):
        abort(400, "The supplied order does not match this set.")
    for index, entry_id in enumerate(entry_ids):
        db.session.get(SetSong, entry_id).position = -(index + 1)
    db.session.flush()
    for index, entry_id in enumerate(entry_ids):
        db.session.get(SetSong, entry_id).position = index
    db.session.commit()
    return jsonify(ok=True)


@bp.post("/sets/<int:set_id>/archive")
@login_required
def set_archive(set_id):
    song_set = db.get_or_404(SongSet, set_id)
    song_set.archived = not song_set.archived
    db.session.commit()
    flash("Set restored." if not song_set.archived else "Set archived.", "success")
    return redirect(url_for("admin.sets", archived=int(song_set.archived)))


def _update_set_fields(song_set):
    raw_date = request.form.get("service_date", "")
    song_set.service_date = date.fromisoformat(raw_date) if raw_date else None


def _renumber_entries(set_id):
    entries = SetSong.query.filter_by(song_set_id=set_id).order_by(SetSong.position).all()
    for index, entry in enumerate(entries):
        entry.position = index

