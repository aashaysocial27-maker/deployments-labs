"""The deployment engines, the numbers the notebooks teach, the back-links, the exercise checks and the playground,
all offline."""
import os

os.environ.setdefault("LLMLAB_OFFLINE", "1")
os.environ["LLMLAB_NO_PROMPT"] = "1"
os.environ["LLMLAB_NO_LAUNCH"] = "1"

import inspect  # noqa: E402
import json  # noqa: E402

from deplab import (automate, bridge, capstone, checks, cloud, concepts, models, operate, package, quiz,  # noqa: E402
                    release, scale, world)


# ------------------------------------------------------------------ the course itself
def test_concepts_and_back_links():
    concepts.check()
    assert sorted(i for lab in concepts.LABS.values() for i in lab[2]) == list(range(1, 28))
    new_in_track = {1, 2, 15, 21}
    for i in range(1, 28):
        assert bool(concepts.BACK.get(i)) == (i not in new_in_track), i
    assert sum(len(v) for v in concepts.BACK.values()) == 42
    box = concepts.back_box(10)
    assert "From earlier tracks" in box and "colab.research.google.com" in box
    assert concepts.back_box(1) == ""           # nothing earlier: no box, no re-teaching


def test_back_links_point_only_at_earlier_tracks():
    for rows in concepts.BACK.values():
        for track, cid, why in rows:
            assert track in ("LLM", "RAG", "SD", "Agents", "Evals", "Security")
            e = concepts.earlier(track, cid)
            assert e["url"].endswith(".ipynb") and not why.endswith(".")


def test_quiz():
    for lab in range(0, 9):
        assert len(quiz.QUIZ[lab]) == 3
        assert quiz.check(lab, quiz.answers(lab)) == 3


def test_exercise_checks_accept_the_reference_and_reject_a_stub():
    for name, fn in inspect.getmembers(checks, inspect.isfunction):
        if not name.startswith("check_"):
            continue
        ref = getattr(checks, "ref_" + name[len("check_"):])
        assert fn(ref) is ref

        def stub(*a, **k):
            raise NotImplementedError
        assert fn(stub) is ref


def test_story_and_bridge():
    o = bridge.one_change()
    assert o["the critical case (v12)"] == "FAIL" and o["the critical case (v13)"] == "pass"
    assert bridge.failed_per_week(12, 0.04) == 0.48
    assert len(bridge.anatomy()) == 7 and len(bridge.journey()) == 7
    assert world.FINAL == world.CASSETTE["v13"]


# ------------------------------------------------------------------ the seven steps
def test_package():
    assert [r["pull on a new node (s)"] for r in package.image_table()] == [20.0, 3.0]
    assert package.surge_pull() == 540 and package.surge_pull(image_mb=1200) == 3600
    assert package.registry_storage()["stored with shared layers (GB)"] == 0.8
    assert package.compose_job()["6 stacks at peak (GB)"] == 7.2
    envs = {"dev": package.DEV, "staging": package.STAGING, "prod": package.PROD}
    assert package.check_config(envs) == []
    assert package.check_config(dict(envs, prod=package.PROD_25_NOV)) == ["prod timeout >= staging"]
    assert package.kv_bytes_per_token() == 131_072 and package.conversation_gb() == 1.0
    assert package.self_host_cost()["$ per 1 M tokens"] == 0.62


def test_automate():
    cp = automate.critical_path()
    assert cp["minutes"] == 8.5 and cp["off the path"] == ["scans", "integration"]
    assert automate.flaky_run_failure(600, 0.001) == 0.451 and automate.flaky_run_failure(600, 0.0001) == 0.058
    assert [automate.priority(f)[:2] for f in automate.FINDINGS] == ["P0", "P3", "P3", "P2", "P3"]
    assert automate.priority(automate.FINDINGS[0], vex={"CVE-2020-1747"}).startswith("none")
    assert automate.rescan()["digests to rescan nightly"] == 47
    assert [automate.admit(v)[0] for v in automate.IMAGES.values()] == [True, False, False]
    b12, b13 = automate.bundle(world.PROMPT_V12), automate.bundle(world.PROMPT_V13)
    assert automate.bundle_hash(b13) != automate.bundle_hash(automate.bundle(world.PROMPT_V13, model_id="other"))
    reg = automate.PromptRegistry()
    h12, h13 = reg.add(b12), reg.add(b13)
    reg.record_eval(h12, "PASS")
    reg.move("prod", h12, "Kiran")
    assert reg.move("prod", h13, "Sam").startswith("refused")
    reg.record_eval(h13, "PASS")
    reg.move("prod", h13, "Sam")
    assert reg.channels == {"prod": h13, "previous": h12}
    assert automate.prompt_traffic()["registry reads a minute"] == 432
    assert automate.mcnemar_p(12, 6) == 0.119
    assert automate.gate(12, 6, 14).startswith("BLOCK") and automate.gate(2, 12) == "PASS"
    assert automate.gate(12, 6).startswith("RERUN") and automate.gate(20, 2).startswith("BLOCK")
    assert automate.kappa() == 0.81
    assert automate.ask("v13")["answer"] == world.CASSETTE["v13"]


def test_models():
    assert models.dag_summary()["GPU minutes"] == 112
    assert [r["hours for 30 days"] for r in models.backfill_table()] == [25, 13, 7]
    assert models.seed_stats() == {"mean": 0.81, "sd": 0.003}
    assert models.real_gain(0.810, 0.003, 0.780, 0.004)["gain in sd"] == 6.0
    assert not models.real_gain(0.805, 0.004, 0.800, 0.004)["real"]
    assert [r["$ a day"] for r in models.cost_table()][:2] == [0.7, 2.2]
    assert models.shadow_check("v8")["verdict"].startswith("hold") and models.shadow_check("v8.1")["verdict"] == "promote"
    reg = models.Registry()
    assert reg.promote("v8", {}).startswith("refused")
    reg.promote("v8", {e: 1 for e in models.EVIDENCE})
    reg.rollback()
    assert reg.aliases == {"production": "v7", "previous": "v8"}


def test_cloud():
    assert sum(cloud.STACKS.values()) == 180 and cloud.blast_radius()["worst case, per stack"] == 41
    assert cloud.cost_diff()["+$ a month"] == 1_460
    assert cloud.plan_policy({"delete": ["aws_db_instance.main"]})[0].startswith("deny")
    assert cloud.availability()["availability"] == 0.9984 and cloud.availability(True)["availability"] == 0.999
    assert cloud.availability()["LLM's share (min)"] == 43
    assert cloud.concurrency(12, 1.5) == 18 and cloud.concurrency(60, 3) == 180
    assert cloud.retries() == {"without idempotency (₹ refunded)": 7_020, "with a conditional write (₹ refunded)": 2_340}


def test_scale():
    assert scale.pods_per_node() == 7 and scale.pods_per_node(request_vcpu=0.4) == 9
    assert scale.right_size()["fewer nodes at scale"] == "−22 %" and scale.pdb_may_move() == 1
    assert [scale.pods_needed(r, s) for r, s in [(40, 2.0), (95, 2.1), (60, 2)]] == [14, 30, 20]
    assert scale.SURGE_3_DEC["pods wanted"] == 34 and scale.scaling_lag() == 85
    assert scale.kv_capacity()["tokens in cache"] == "500 k" and scale.kv_capacity(util=0.92)["tokens in cache"] == "450 k"
    assert scale.gpu_cost_per_m() == 0.39 and scale.gpus_for() == 3 and scale.gpus_for(per_gpu=230) == 8


def test_release():
    assert [r["seconds"] for r in release.rollout_table()] == [600, 200, 100]
    assert release.mixed_requests() == 3_600
    assert release.canary_n(0.01, 0.015) == 7_750 and release.canary_n(0.01, 0.02) == 2_320
    assert [r["minutes to decide"] for r in release.step_table()] == [322.9, 32.3, 6.5]
    needed = release.canary_n(0.01, 0.015)
    assert [release.analyse(n, c, b, needed) for _, n, c, b in release.V13_STEPS] == ["WAIT: not enough requests to decide",
                                                                                     "PROMOTE", "PROMOTE"]
    assert release.analyse(8_000, 0.02, 0.01, needed).startswith("ABORT")
    assert release.bucket("asha") == 1_004 and release.enabled("asha", 25) and not release.enabled("asha", 25, kill=True)
    assert release.stable_share()["same users on the second time"]
    assert release.flag_facts()["possible combinations"] == 16_384


def test_operate():
    assert [r["detects in (s)"] for r in operate.probe_table()] == [300, 10, 30]
    assert operate.redis_blip(True)["serving"] == 0 and operate.redis_blip(False)["serving"] == 17
    assert [r["budget spent if it lasts"] for r in operate.rule_table()] == ["2%", "5%", "30%"]
    assert operate.budget_used(16, 0.2) == 0.0044 and operate.burn_rate(0.08) == 16.0
    assert operate.should_page(16, 16) and not operate.should_page(16, 0.5)
    assert operate.mttr()["MTTR (min)"] == 12
    assert "120 s" in operate.pick_rollback("model") and "one-way" in operate.pick_rollback("schema contract step")


def test_capstone(tmp_path):
    d = capstone.Design()
    rel = capstone.release(d)
    assert rel[-1]["minutes"] == 278 and rel[-1]["$"] == 145.9 and capstone.hours(rel) == 4.6
    assert capstone.monthly(d)[-1]["$ a month"] == 10_800
    assert capstone.monthly(capstone.Design(autoscaling=False))[-1]["$ a month"] == 11_931
    assert len(capstone.decisions()) == 27 and len(capstone.playbook()) == 12
    assert sorted(i for i, _ in capstone.DECISIONS) == list(range(1, 28))
    lean = capstone.Design(paired_eval_gate=False, canary_analysis=False, shadow_check=False)
    assert capstone.compare(lean)["safety checks off"] == 3 and capstone.compare(lean)["$ a month (yours)"] == 10_380
    assert capstone.triage("some users see old answers")["symptom"] == "Some users see old answers"
    p = capstone.save(d, tmp_path / "d.json")
    assert json.loads(p.read_text())["design"]["provenance"]


def test_playground_views_and_ui():
    from deplab import playground as P
    P.bridge_view()
    assert "prod timeout >= staging" in P.package_view(180, 5, 3, "info")[0]
    assert "BLOCK" in P.automate_view("v12", "offline", 12, 6, 14, 600, 0.001)[0]
    assert "hold" in P.models_view(0.81, 0.003, 0.78, 0.004, "v8", 1.5)[0]
    P.cloud_view(True, 12, 1.5)
    assert "wanted 34" in P.scale_view(95, 2.1, 6, 30, 1.0)[0]
    P.release_view(3, 0.01, 0.02, "asha", 25)
    P.operate_view(True, 16, 0.2, "model")
    P.design_view(P.LEVERS[:3], "pods restart in waves")
    P.build_ui()
