import sqlite3
from datetime import datetime
from pathlib import Path

import click
from flask.cli import with_appcontext

from . import db
from .models import SetSong, Song, SongSet, User


def register_commands(app):
    app.cli.add_command(create_admin)
    app.cli.add_command(import_legacy)


@click.command("create-admin")
@click.option("--email", prompt=True)
@click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
@with_appcontext
def create_admin(email, password):
    email = email.strip().lower()
    user = User.query.filter_by(email=email).first() or User(email=email)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    click.echo(f"Admin ready: {email}")


@click.command("import-legacy")
@click.argument("source", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@with_appcontext
def import_legacy(source):
    """Import songs and sets from the legacy SQLite database without modifying it."""
    if Song.query.first() or SongSet.query.first():
        raise click.ClickException(
            "The target library already contains songs or sets. Import into an empty library."
        )

    connection = sqlite3.connect(f"file:{source.resolve()}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    tables = _legacy_tables(connection)
    required_tables = {"song", "song_set", "set_item"}
    if not required_tables.issubset(tables):
        raise click.ClickException(
            "The legacy schema was not recognized. Expected song, song_set, and set_item "
            f"tables; found: {', '.join(sorted(tables)) or 'none'}."
        )

    song_map = {}
    set_map = {}
    try:
        for row in connection.execute("SELECT id, title, lyrics FROM song ORDER BY id"):
            song = Song(title=row["title"].strip(), lyrics=row["lyrics"].strip())
            db.session.add(song)
            db.session.flush()
            song_map[row["id"]] = song

        for row in connection.execute(
            "SELECT id, name, created_at, archived FROM song_set ORDER BY id"
        ):
            fields = dict(
                name=row["name"].strip(),
                slug=SongSet.new_slug(),
                archived=bool(row["archived"]),
            )
            if row["created_at"]:
                fields["created_at"] = _parse_legacy_datetime(row["created_at"])
            song_set = SongSet(**fields)
            db.session.add(song_set)
            db.session.flush()
            set_map[row["id"]] = song_set

        item_count = 0
        for row in connection.execute(
            'SELECT song_id, song_set_id, "order" AS position FROM set_item '
            'ORDER BY song_set_id, "order", id'
        ):
            if row["song_id"] not in song_map or row["song_set_id"] not in set_map:
                raise click.ClickException("The legacy database contains an orphaned set item.")
            db.session.add(
                SetSong(
                    song=song_map[row["song_id"]],
                    song_set=set_map[row["song_set_id"]],
                    position=row["position"],
                )
            )
            item_count += 1
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    finally:
        connection.close()

    click.echo(
        f"Imported {len(song_map)} songs, {len(set_map)} sets, and {item_count} set items."
    )


def _legacy_tables(connection):
    return {
        row["name"]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
    }


def _parse_legacy_datetime(value):
    return datetime.fromisoformat(value) if value else None
