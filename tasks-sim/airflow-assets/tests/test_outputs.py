"""Inspects the parsed DAGs: data-aware scheduling of finance_report."""
import subprocess

import pytest
from airflow.models.dagbag import DagBag

from include.lake import ORDERS_PATH, PAYMENTS_PATH


@pytest.fixture(scope="module")
def bag():
    return DagBag("/app/dags", include_examples=False)


def ev(node, truth):
    """Evaluate an asset condition tree against a set of updated URIs."""
    if hasattr(node, "objects"):
        fn = all if type(node).__name__ == "AssetAll" else any
        return fn(ev(o, truth) for o in node.objects)
    return getattr(node, "uri", None) in truth


def cond(dag):
    tt = dag.timetable
    assert type(tt).__name__ == "AssetTriggeredTimetable", (
        f"{dag.dag_id} is scheduled by {type(tt).__name__}, not by assets"
    )
    return tt.asset_condition


def outlet_map(bag):
    out = {}
    for dag in bag.dags.values():
        for t in dag.tasks:
            for o in t.outlets:
                out.setdefault(o.uri, []).append((dag.dag_id, t.task_id))
    return out


def test_dags_parse(bag):
    assert not bag.import_errors, bag.import_errors
    r = subprocess.run(["airflow", "dags", "list-import-errors"], capture_output=True, text=True, cwd="/app")
    assert "No data found" in r.stdout + r.stderr or r.returncode == 0


def test_consumer_not_time_scheduled(bag):
    cond(bag.dags["finance_report"])


def test_consumer_needs_both_assets(bag):
    c = cond(bag.dags["finance_report"])
    assert ev(c, {ORDERS_PATH, PAYMENTS_PATH}), "does not run when both are updated"
    assert not ev(c, {ORDERS_PATH}), "runs on orders alone"
    assert not ev(c, {PAYMENTS_PATH}), "runs on payments alone"
    assert {a.uri for _, a in c.iter_assets()} == {ORDERS_PATH, PAYMENTS_PATH}, "depends on unknown assets"


def test_producer_outlets_on_the_load_tasks(bag):
    out = outlet_map(bag)
    assert out.get(ORDERS_PATH) == [("ingest_orders", "load_orders")], out
    assert out.get(PAYMENTS_PATH) == [("ingest_payments", "load_payments")], out
    assert set(out) == {ORDERS_PATH, PAYMENTS_PATH}, f"stray assets: {set(out)}"


def test_other_dags_untouched(bag):
    assert set(bag.dags) == {"ingest_orders", "ingest_payments", "finance_report", "refresh_dashboard", "cleanup_tmp"}
    sched = {
        "ingest_orders": "0 2 * * *",
        "ingest_payments": "30 2 * * *",
        "cleanup_tmp": "0 3 * * 0",
    }
    for dag_id, expr in sched.items():
        tt = bag.dags[dag_id].timetable
        assert type(tt).__name__ == "CronTriggerTimetable" and tt.summary == expr, (dag_id, tt)
    c = cond(bag.dags["refresh_dashboard"])
    assert ev(c, {ORDERS_PATH}) and not ev(c, {PAYMENTS_PATH})
    assert {a.uri for _, a in c.iter_assets()} == {ORDERS_PATH}


def test_tasks_intact(bag):
    ids = lambda d: sorted(t.task_id for t in bag.dags[d].tasks)
    assert ids("finance_report") == ["join_orders_and_payments", "publish_report"]
    assert ids("ingest_orders") == ["extract_orders", "load_orders"]
    assert ids("ingest_payments") == ["extract_payments", "load_payments"]
    fr = bag.dags["finance_report"]
    assert fr.get_task("publish_report").upstream_task_ids == {"join_orders_and_payments"}
    assert bag.dags["ingest_payments"].get_task("load_payments").upstream_task_ids == {"extract_payments"}
