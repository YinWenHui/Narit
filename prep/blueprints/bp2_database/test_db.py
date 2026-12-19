"""pytest -q test_db.py   (set PG_URL=postgresql://postgres@localhost/postgres to also test PostgreSQL)"""
import os, pytest, db

URLS = [None] + ([os.environ["PG_URL"]] if os.environ.get("PG_URL") else [])


@pytest.fixture(params=URLS, ids=lambda u: "pg" if u else "sqlite")
def res(request):
    con, d = db.connect(request.param); db.load(con, d); return db.run_all(con, d, show=False)


def test_all_queries_run(res): assert len(res) == 17
def test_ool_episode_is_bus_dip(res):
    assert len(res["Q04"]) == 1 and res["Q04"][0][0] == "bus_V" and res["Q04"][0][3] == 31
def test_gap_found(res): assert len(res["Q05"]) == 1 and float(res["Q05"][0][2]) == 60
def test_spike_found(res): assert any(r[0] == "temp_elec_C" and float(r[3]) > 20 for r in res["Q07"])
def test_stuck_found(res): assert res["Q08"][0][0] == "hv_bias_V" and res["Q08"][0][3] == 202
def test_sep_onset(res): assert res["Q10"][0][2] >= 10            # >=10 high minutes in first episode
def test_packets(res): assert tuple(res["Q14"][0][1:]) == (48, 1, 2)
def test_alerts(res): assert res["Q17"][0][:3] == ("bus_V", "critical", 31)
