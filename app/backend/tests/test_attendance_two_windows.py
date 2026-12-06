"""S2-23: the same sheet open in two windows. The older window must not silently overwrite what the newer one saved
(a page sends `was`, the mark it loaded; the API refuses a save that would replace a mark it never saw)."""
from test_attendance import _login, _user, math_tue, sana, seeded  # noqa: F401  (fixtures)


def put(client, sid, marks, today="2026-11-04"):
    """`marks`: name -> (status, was); was "omit" leaves the key out (an older client)."""
    roster = {r["name"]: r["student_id"] for r in client.get(f"/api/tutor/sessions/{sid}/attendance").json()["records"]}
    recs = []
    for name, sid_ in roster.items():
        status, was = marks.get(name, ("present", "omit"))
        rec = {"student_id": sid_, "status": status}
        if was != "omit":
            rec["was"] = was
        recs.append(rec)
    return client.put(f"/api/tutor/sessions/{sid}/attendance", params={"today": today}, json={"records": recs})


def everyone(client, sid, was):
    names = [r["name"] for r in client.get(f"/api/tutor/sessions/{sid}/attendance").json()["records"]]
    return {n: ("present", was) for n in names}


def test_a_stale_window_is_refused_and_nothing_is_changed(sana, math_tue):
    sid = math_tue.id
    marks = everyone(sana, sid, None)  # both windows loaded the unmarked sheet
    assert put(sana, sid, marks).status_code == 200  # window 1 submits everyone present
    second = dict(marks)
    second["Zain Malik"] = ("absent", None)  # window 2 still thinks nobody was marked
    r = put(sana, sid, second)
    assert r.status_code == 409 and r.json()["error"]["code"] == "attendance_changed"
    assert "Reload the page" in r.json()["error"]["message"]
    after = {x["name"]: x["status"] for x in sana.get(f"/api/tutor/sessions/{sid}/attendance").json()["records"]}
    assert set(after.values()) == {"present"}  # window 2 changed nothing
    assert len(sana.get(f"/api/tutor/sessions/{sid}/attendance/history").json()["history"]) == 6


def test_a_current_window_saves_and_may_correct(sana, math_tue):
    sid = math_tue.id
    assert put(sana, sid, everyone(sana, sid, None)).status_code == 200
    fresh = everyone(sana, sid, "present")  # reloaded: was is what is stored
    fresh["Zain Malik"] = ("absent", "present")
    r = put(sana, sid, fresh)
    assert r.status_code == 200 and r.json()["absent"] == 1


def test_the_same_value_from_a_stale_window_is_harmless(sana, math_tue):
    sid = math_tue.id
    assert put(sana, sid, everyone(sana, sid, None)).status_code == 200
    assert put(sana, sid, everyone(sana, sid, None)).status_code == 200  # old window, but it saves what is already there
    assert len(sana.get(f"/api/tutor/sessions/{sid}/attendance/history").json()["history"]) == 6


def test_a_client_that_sends_no_was_still_works(sana, math_tue):
    sid = math_tue.id
    assert put(sana, sid, {}).status_code == 200
    assert put(sana, sid, {"Zain Malik": ("absent", "omit")}).status_code == 200  # last write wins, as before
