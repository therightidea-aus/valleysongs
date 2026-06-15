import sqlite3

from worship import db
from worship.models import SetSong, Song, SongSet


def test_admin_requires_login(client):
    response = client.get("/admin/")
    assert response.status_code == 302
    assert "/login" in response.location


def test_song_crud_and_public_view(auth):
    auth.post("/admin/songs/new", data={"title": "Amazing Grace", "lyrics": "Amazing grace"})
    response = auth.get("/songs")
    assert b"Amazing Grace" in response.data
    assert b"Amazing grace" in response.data


def test_authenticated_admin_navigation(auth):
    response = auth.get("/admin/")
    assert b'<a class="brand" href="/admin/">Valley Songs</a>' in response.data
    assert b'<a class="nav-public" href="/">Public viewer</a>' in response.data
    assert b'>Dashboard</a>' not in response.data
    assert b'>Songs</a>' in response.data
    assert b'>Sets</a>' in response.data
    assert b'Log out</button>' in response.data


def test_set_public_view_and_reorder(app, auth):
    with app.app_context():
        first = Song(title="First", lyrics="One")
        second = Song(title="Second", lyrics="Two")
        song_set = SongSet(name="Sunday", slug="sunday-test")
        db.session.add_all([first, second, song_set])
        db.session.flush()
        a = SetSong(song_set=song_set, song=first, position=0)
        b = SetSong(song_set=song_set, song=second, position=1)
        db.session.add_all([a, b])
        db.session.commit()
        set_id, a_id, b_id = song_set.id, a.id, b.id

    response = auth.post(f"/admin/sets/{set_id}/reorder", json=[b_id, a_id])
    assert response.status_code == 200
    response = auth.get("/sets/sunday-test")
    assert response.data.index(b"Second") < response.data.index(b"First")


def test_archived_set_is_not_public(app, auth):
    with app.app_context():
        song_set = SongSet(name="Old set", slug="old-set", archived=True)
        db.session.add(song_set)
        db.session.commit()
    assert auth.get("/sets/old-set").status_code == 404


def test_public_sets_index_only_shows_active_sets(app, client):
    with app.app_context():
        db.session.add_all(
            [
                SongSet(name="Current Sunday", slug="current-sunday"),
                SongSet(name="Old Sunday", slug="old-sunday", archived=True),
            ]
        )
        db.session.commit()

    response = client.get("/")
    assert response.status_code == 200
    assert b"Current Sunday" in response.data
    assert b"/sets/current-sunday" in response.data
    assert b"Old Sunday" not in response.data
    assert b"Active song sets" not in response.data
    assert b"Manage" not in response.data
    assert b"Choose a song" in response.data
    assert b'href="/songs"' in response.data

    alias_response = client.get("/sets")
    assert alias_response.status_code == 200
    assert b"Current Sunday" in alias_response.data


def test_legacy_import_preserves_sets_order_and_archive_state(app, tmp_path):
    source = tmp_path / "legacy.db"
    connection = sqlite3.connect(source)
    connection.executescript(
        """
        CREATE TABLE song (
            id INTEGER PRIMARY KEY, title VARCHAR(150) NOT NULL,
            lyrics TEXT NOT NULL, archived BOOLEAN
        );
        CREATE TABLE song_set (
            id INTEGER PRIMARY KEY, name VARCHAR(100) NOT NULL,
            created_at DATETIME, archived BOOLEAN
        );
        CREATE TABLE set_item (
            id INTEGER PRIMARY KEY, "order" INTEGER NOT NULL,
            song_id INTEGER, song_set_id INTEGER
        );
        INSERT INTO song VALUES (10, 'First', 'One', 0), (20, 'Second', 'Two', 0);
        INSERT INTO song_set VALUES (5, 'Old Sunday', '2025-06-26 07:08:56', 1);
        INSERT INTO set_item VALUES (1, 0, 20, 5), (2, 1, 10, 5);
        """
    )
    connection.commit()
    connection.close()

    runner = app.test_cli_runner()
    result = runner.invoke(args=["import-legacy", str(source)])
    assert result.exit_code == 0
    assert "Imported 2 songs, 1 sets, and 2 set items." in result.output

    with app.app_context():
        song_set = SongSet.query.one()
        assert song_set.archived is True
        assert [entry.song.title for entry in song_set.entries] == ["Second", "First"]
