"""The Deployment Playground: PR #4412 (prompt v13) from merge to every customer, and the 3 December reranker
incident. Move a slider and watch what it costs, how long it takes and what it catches.

    from deplab.playground import launch
    launch()            # in Colab: prints a public link to share; elsewhere http://127.0.0.1:7860

Tabs follow the seven steps of the Deployment decks, plus Lab 0 and the capstone. Each tab names the Deployment
concepts it covers and links (one line each) only the earlier LLM, RAG, System Design, Agents, Evals and AI Security
concepts it uses: no re-teaching.
"""
from __future__ import annotations

import os
import sys
import warnings

import pandas as pd

from llmlab import keys, models, providers

from . import automate, bridge, capstone, cloud, concepts, models as mdl, operate, package, release, scale, world

warnings.filterwarnings("ignore", message=".*IProgress not found.*")
CSS = ".gradio-container {max-width: 1250px !important}"


def _df(rows) -> pd.DataFrame:
    return pd.DataFrame(rows) if rows else pd.DataFrame({"": ["(nothing)"]})


def _kv(d: dict) -> pd.DataFrame:
    return pd.DataFrame([{"": k, "value": str(v)} for k, v in d.items()])


def header(lab: int) -> str:
    title, q, ids, _ = concepts.LABS[lab]
    col = concepts.LAB_COLOURS[lab]
    chips_ = "".join(f"<span style='font:600 11px system-ui;padding:1px 6px;border-radius:8px;background:{col};"
                     f"color:white;margin-right:4px'>Deploy {i} · {concepts.CONCEPTS[i][0]}</span>" for i in ids)
    return (f"<div style='font:600 15px system-ui'>Step {lab} · {title} <i style='font-weight:400;color:#555'>"
            f"{q}</i></div><div>{chips_}</div>")


def back(*ids: int) -> str:
    """The back-link box for a tab: only the earlier concepts these Deployment concepts use."""
    return concepts.back_box(*ids) or "> Nothing from earlier tracks here: these concepts are new."


# ------------------------------------------------------------------ views (plain functions: tested without a browser)
def bridge_view():
    o = bridge.one_change()
    info = (f"**{o['PR']}**\n\n**Asha:** {o['Asha asks']}\n\n**v12:** {o['v12 answers']} → critical case "
            f"**{o['the critical case (v12)']}**\n\n**v13:** {o['v13 answers']} → critical case "
            f"**{o['the critical case (v13)']}**")
    return info, _df(bridge.anatomy()), _df(bridge.scale()), _df(bridge.what_changes()), _df(bridge.journey())


def package_view(image_mb, prod_timeout, prod_replicas, prod_log):
    prod = dict(package.PROD, model_timeout_s=int(prod_timeout), replicas_min=int(prod_replicas), log_level=prod_log)
    failed = package.check_config({"dev": package.DEV, "staging": package.STAGING, "prod": prod})
    info = (f"**Your image ({int(image_mb)} MB):** pull on a new node ≈ **{package.pull_seconds(image_mb)} s**; "
            f"a 3-node surge pulls {package.surge_pull(image_mb=image_mb):,} MB\n\n**Config policy:** "
            + ("✅ all rules pass" if not failed else "❌ " + "; ".join(failed)))
    return (info, _df(package.image_table()), _kv(package.registry_storage()),
            _df([{"build": b, "seconds": s} for b, s in package.BUILD_TIMES]), _kv(package.compose_job()),
            _kv(package.laptop_fits()), _kv(package.self_host_cost()))


def automate_view(version, model, b, c, critical, n_tests, p_flaky, session=None):
    a = automate.ask(version, model, session)
    g = automate.grade(a["answer"])
    reg = automate.PromptRegistry()
    h12, h13 = reg.add(automate.bundle(world.PROMPT_V12)), reg.add(automate.bundle(world.PROMPT_V13))
    reg.record_eval(h12, "PASS")
    reg.move("prod", h12, "Kiran")
    steps = [("prod → v13 before its eval", reg.move("prod", h13, "Sam"))]
    reg.record_eval(h13, "PASS")
    steps.append(("prod → v13 with a passing eval report", reg.move("prod", h13, "Sam")))
    steps.append(("rollback: prod → previous", reg.move("prod", reg.channels["previous"], "Kiran")))
    info = (f"**Prompt {version} answers** (by {a['by']}): {a['answer']}\n\n**Critical case:** "
            f"{g['critical: refund time']} · **Gate** (b = {int(b)}, c = {int(c)}, p = "
            f"{automate.mcnemar_p(int(b), int(c))}, critical fails = {int(critical)}): "
            f"**{automate.gate(int(b), int(c), int(critical))}**\n\n**A run of {int(n_tests)} tests fails for no "
            f"reason** {automate.flaky_run_failure(int(n_tests), p_flaky):.1%} of the time")
    pri = [{"package": f["package"], "CVE": f["cve"], "CVSS": f["cvss"], "EPSS": f["epss"],
            "reachable": f["reachable"], "priority": automate.priority(f)} for f in automate.FINDINGS]
    adm = [{"image": k, "admitted": ok, "why": why} for k, (ok, why) in
           ((k, automate.admit(v)) for k, v in automate.IMAGES.items())]
    cp = automate.critical_path()
    path = [{"stage": s, "minutes": m, "on the critical path": s in cp["path"]} for s, (m, _) in automate.PIPELINE.items()]
    return (info, _df(path), _df([{"stage": s, "findings": n} for s, n in automate.FUNNEL]), _df(pri), _df(adm),
            _df([{"what": s, "result": r} for s, r in steps]))


def models_view(mean_new, sd_new, mean_old, sd_old, candidate, latency_limit):
    r = mdl.real_gain(mean_new, sd_new, mean_old, sd_old)
    sh = mdl.shadow_check(candidate, max_latency_ratio=latency_limit)
    reg = mdl.Registry()
    log = [("14:00 promote v8, no evidence", reg.promote("v8", {}, "14:00")),
           ("14:00 promote v8, all evidence", reg.promote("v8", {e: 1 for e in mdl.EVIDENCE}, "14:00")),
           ("14:10 roll back", reg.rollback("14:10"))]
    info = (f"**Gain {r['gain']} = {r['gain in sd']} pooled sd** → {'real' if r['real'] else 'not real (under 3 sd)'}"
            f"\n\n**Shadow check for {candidate}:** {sh['latency vs v7']} latency → **{sh['verdict']}**")
    return (info, _kv(mdl.dag_summary()), _df(mdl.backfill_table()), _df(mdl.cost_table()),
            _df([{"step": a, "registry says": b} for a, b in log]))


def cloud_view(fallback, rate, seconds):
    av = cloud.availability(fallback)
    info = (f"**End to end:** {av['availability']:.2%} → ≈ {av['downtime a month (min)']} min down a month\n\n"
            f"**Functions in flight:** {rate} req/s × {seconds} s = **{cloud.concurrency(rate, seconds)}**")
    return (info, _kv(cloud.blast_radius()), _df([{"": k, "value": v} for k, v in cloud.POLICY_140.items()]),
            _df([{"plan": "destroys the database", "policy": "; ".join(cloud.plan_policy(
                {"delete": ["aws_db_instance.main"]}))},
                 {"plan": "GPU pool 2 → 4", "policy": "; ".join(cloud.plan_policy({"monthly_delta": 1_460}))},
                 {"plan": "adds a log bucket", "policy": "; ".join(cloud.plan_policy({"create": ["aws_s3_bucket.logs"]}))}]),
            _kv(cloud.retries()), _kv(cloud.serverless_cost()))


def scale_view(rate, latency, per_pod, cap, gpu_util):
    n = scale.pods_needed(rate, latency, int(per_pod), int(cap))
    want = scale.pods_needed(rate, latency, int(per_pod), 10_000)
    info = (f"**{rate} req/s × {latency} s = {round(rate * latency)} in flight → {n} pods**"
            + (f" (wanted {want}; the cap holds it at {int(cap)}: queue the rest)" if want > n else ""))
    table = [{"req/s": r, "pods": scale.pods_needed(r, latency, int(per_pod), int(cap))} for r in (12, 40, 60, 95)]
    return (info, _df(table), _kv(scale.right_size()), _kv(scale.kv_capacity(util=gpu_util)),
            _df([{"setting": s, "pairs/s per GPU": p, "p95 ms": m, "GPUs for 1,800 pairs/s": scale.gpus_for(1_800, p)}
                 for s, p, m in scale.BATCHING]), _kv(scale.self_host_vs_api()))


def release_view(max_surge, p1, p2, user, percent):
    n = release.canary_n(p1, p2)
    steps = [{"step": s, "requests": k, "canary errors": f"{c:.1%}", "baseline": f"{b:.1%}",
              "decision": release.analyse(k, c, b, release.canary_n(0.01, 0.015))} for s, k, c, b in release.V13_STEPS]
    b = release.bucket(user)
    info = (f"**Rolling update, maxSurge {int(max_surge)}:** {release.rollout_seconds(12, int(max_surge))} s\n\n"
            f"**Canary {p1:.1%} vs {p2:.1%}:** {n:,} requests per arm\n\n**{user}** is in bucket **{b:,}** → "
            f"{'sees' if release.enabled(user, percent) else 'does not see'} the new dispute flow at {percent:.0f} %")
    return (info, _df(release.rollout_table()), _df(release.step_table(p1, p2)), _df(steps),
            _kv(release.BLUE_GREEN), _kv(release.flag_facts()))


def operate_view(shared_redis, burn, hours, change):
    used = operate.budget_used(burn, hours)
    info = (f"**Burn {burn}× for {hours} h** spends **{used:.1%}** of the 30-day error budget · page now: "
            f"{operate.should_page(burn, burn)}\n\n**Rollback:** {operate.pick_rollback(change)}")
    return (info, _df(operate.probe_table()), _kv(operate.redis_blip(shared_redis)), _df(operate.rule_table()),
            _df(operate.rollback_table()), _df(operate.three_december()), _kv(operate.mttr()))


LEVERS = list(capstone.BLIND_SPOTS)


def design_view(levers, symptom):
    d = capstone.Design(**{k: (k in (levers or [])) for k in LEVERS})
    c = capstone.compare(d)
    info = (f"**One release:** {c['release hours (yours)']} h, ${c['release $ (yours)']} (deck: "
            f"{c['release hours (deck)']} h, ${c['release $ (deck)']}) · **A month:** ${c['$ a month (yours)']:,} "
            f"(deck ${c['$ a month (deck)']:,}) · **Safety checks off:** {c['safety checks off']}")
    return (info, _df(capstone.release(d)), _df(capstone.monthly(d)), _df(capstone.blind_spots(d)),
            _kv(capstone.triage(symptom or "latency jumps after a change")), _df(capstone.decisions()))


def build_ui():
    import gradio as gr

    model_choices = [("offline (recorded answers, free)", "offline")] + [(m.label, m.key) for m in models.MODELS.values()
                                                                        if m.provider == "claude"]
    with gr.Blocks(title="Deployment Playground") as demo:
        gr.HTML('<div style="font:700 24px system-ui;margin:4px 0">🚀 Deployment Playground</div>'
                '<div style="font:14px system-ui;color:#4b5563">ExampleBank ships 12 changes a week. Sam\'s PR #4412 '
                'fixes the refund prompt (v13: "within 5 working days, POL-12 §3"); on 3 December a slower reranker '
                'was promoted and rolled back in 10 minutes. Each tab is one step from merge to every customer. '
                'Concepts are numbered as in the Deployment decks; "LLM n", "RAG n", "SD n", "Agents n", "Evals n" '
                'and "Security n" link back to the earlier tracks.</div>')
        status = gr.Markdown(f"**Answering now:** {providers.mode()}")
        session = gr.State({})
        with gr.Accordion("🔑 API keys (optional): Claude, OpenAI, Gemini, Grok", open=False):
            gr.Markdown("Keys typed here stay in **this browser tab only**, in memory. Everything runs free offline. "
                        "With a Claude key, pick a Claude model to answer Asha with prompt v12 or v13 (Step 2).")
            with gr.Row():
                boxes = {p: gr.Textbox(type="password", label=f"{keys.PROVIDERS[p][2]} key") for p in keys.PROVIDERS}
            use = gr.Button("Use these keys", variant="primary")

            def apply_keys(sess, *vals):
                sess = dict(sess or {})
                for p, v in zip(keys.PROVIDERS, vals):
                    if v and v.strip():
                        sess[p] = v.strip()
                return sess, f"**Answering now:** {providers.mode(sess)}"
            use.click(apply_keys, [session, *boxes.values()], [session, status])
        with gr.Accordion("🗺️ Bridge map: the 27 Deployment concepts and the earlier concepts they build on", open=False):
            gr.HTML(concepts.map_html())
            gr.Markdown(concepts.bridge_table())

        with gr.Tab("🌉 0 · From security to deployment"):
            b0 = gr.Button("Show PR #4412", variant="primary")
            r0 = gr.Markdown()
            an0 = gr.Dataframe(label="One change, merge to every customer", wrap=True)
            with gr.Row():
                sc0 = gr.Dataframe(label="The scale", wrap=True)
                w0 = gr.Dataframe(label="What changes from the Security track", wrap=True)
            j0 = gr.Dataframe(label="PR #4412 through the seven steps", wrap=True)
            b0.click(bridge_view, None, [r0, an0, sc0, w0, j0])

        with gr.Tab("📦 1 · Package"):
            gr.HTML(header(1))
            gr.Markdown(back(1, 2, 3, 4))
            with gr.Row():
                pi = gr.Slider(50, 2_000, 180, step=10, label="Image size, MB (1)")
                pt = gr.Slider(1, 30, 10, step=1, label="Prod model timeout, s (3): try 5")
                pr = gr.Slider(1, 10, 3, step=1, label="Prod minimum replicas (3)")
                pl = gr.Radio(["info", "debug"], value="info", label="Prod log level (3)")
            pb = gr.Button("Check", variant="primary")
            pin = gr.Markdown()
            with gr.Row():
                pim = gr.Dataframe(label="Old vs slim image (1)")
                prg = gr.Dataframe(label="Registry with shared layers (1)")
                pbt = gr.Dataframe(label="Build times (1)")
            with gr.Row():
                pco = gr.Dataframe(label="One Compose stack per CI job (2)", wrap=True)
                pla = gr.Dataframe(label="An 8B model on a laptop (4)")
                psh = gr.Dataframe(label="Self-hosting maths (4)")
            pb.click(package_view, [pi, pt, pr, pl], [pin, pim, prg, pbt, pco, pla, psh])

        with gr.Tab("⚙️ 2 · Automate"):
            gr.HTML(header(2))
            gr.Markdown(back(5, 6, 7, 8, 9, 10))
            with gr.Row():
                av = gr.Radio(["v12", "v13"], value="v13", label="Prompt version (9)")
                am = gr.Dropdown(model_choices, value="offline", label="Who answers Asha")
            with gr.Row():
                ab_ = gr.Slider(0, 30, 2, step=1, label="Regressed cases b (10)")
                ac = gr.Slider(0, 30, 12, step=1, label="Improved cases c (10)")
                acr = gr.Slider(0, 20, 0, step=1, label="Critical cases failing (10)")
            with gr.Row():
                an = gr.Slider(50, 2_000, 600, step=50, label="Tests in a run (5)")
                ap = gr.Slider(0.0, 0.002, 0.001, step=0.0001, label="Flaky rate per test (5)")
            abt = gr.Button("Run the pipeline", variant="primary")
            ain = gr.Markdown()
            with gr.Row():
                apa = gr.Dataframe(label="Pipeline and its critical path (5, 6)")
                afu = gr.Dataframe(label="60 advisories → 1 that blocks (7)")
            apr = gr.Dataframe(label="Priority by exploitation and reachability (7)", wrap=True)
            with gr.Row():
                aad = gr.Dataframe(label="Admission: signature + provenance (8)", wrap=True)
                arg = gr.Dataframe(label="Prompt registry channels (9)", wrap=True)
            abt.click(automate_view, [av, am, ab_, ac, acr, an, ap, session], [ain, apa, afu, apr, aad, arg])

        with gr.Tab("🧪 3 · Models"):
            gr.HTML(header(3))
            gr.Markdown(back(11, 12, 13, 14))
            with gr.Row():
                mn = gr.Number(0.810, label="New mean nDCG (12)")
                msn = gr.Number(0.003, label="New sd over seeds")
                mo = gr.Number(0.780, label="Old mean")
                mso = gr.Number(0.004, label="Old sd")
            with gr.Row():
                mc = gr.Radio(["v8", "v8.1"], value="v8", label="Candidate in shadow (13)")
                ml = gr.Slider(1.0, 4.0, 1.5, step=0.1, label="Latency limit vs v7")
            mb = gr.Button("Compare and promote", variant="primary")
            mi = gr.Markdown()
            with gr.Row():
                mdg = gr.Dataframe(label="Nightly retrain DAG (11)")
                mbf = gr.Dataframe(label="30-day backfill (11)")
            with gr.Row():
                mct = gr.Dataframe(label="What each version costs (13)")
                mrg = gr.Dataframe(label="Registry: 3 December (14)", wrap=True)
            mb.click(models_view, [mn, msn, mo, mso, mc, ml], [mi, mdg, mbf, mct, mrg])

        with gr.Tab("☁️ 4 · Cloud"):
            gr.HTML(header(4))
            gr.Markdown(back(15, 16, 17))
            with gr.Row():
                cf = gr.Checkbox(False, label="Human-handover fallback when the LLM API is down (16)")
                cr = gr.Slider(1, 100, 12, step=1, label="Dispute events a second (17)")
                cs = gr.Slider(0.5, 5, 1.5, step=0.5, label="Seconds each (17)")
            cb = gr.Button("Check", variant="primary")
            ci = gr.Markdown()
            with gr.Row():
                cbr = gr.Dataframe(label="Six stacks, not one state (15)")
                cpo = gr.Dataframe(label="Policy on 140 infra PRs (15)")
            cpl = gr.Dataframe(label="Three plans through the policy (15)", wrap=True)
            with gr.Row():
                cre = gr.Dataframe(label="A retried event, three times (17)")
                csv = gr.Dataframe(label="Functions vs a container (17)", wrap=True)
            cb.click(cloud_view, [cf, cr, cs], [ci, cbr, cpo, cpl, cre, csv])

        with gr.Tab("📈 5 · Scale"):
            gr.HTML(header(5))
            gr.Markdown(back(18, 19, 20))
            with gr.Row():
                sr = gr.Slider(1, 150, 95, step=1, label="Requests a second (19)")
                sl = gr.Slider(0.5, 5, 2.1, step=0.1, label="Seconds each (19)")
                sp = gr.Slider(1, 20, 6, step=1, label="In flight per pod (19)")
                sc = gr.Slider(5, 100, 30, step=1, label="Max pods: LLM quota (19)")
                su = gr.Slider(0.5, 1.0, 1.0, step=0.01, label="GPU memory used (20)")
            sb = gr.Button("Scale", variant="primary")
            si = gr.Markdown()
            with gr.Row():
                spt = gr.Dataframe(label="Pods by load (19)")
                srs = gr.Dataframe(label="Right-sizing (18)")
                skv = gr.Dataframe(label="80 GB GPU: KV cache (20)")
            with gr.Row():
                sbt = gr.Dataframe(label="Reranker batching (20)")
                ssh = gr.Dataframe(label="Self-host or API? (19)", wrap=True)
            sb.click(scale_view, [sr, sl, sp, sc, su], [si, spt, srs, skv, sbt, ssh])

        with gr.Tab("🚦 6 · Release"):
            gr.HTML(header(6))
            gr.Markdown(back(21, 22, 23, 24))
            with gr.Row():
                rs = gr.Slider(1, 12, 3, step=1, label="maxSurge (21)")
                rp1 = gr.Slider(0.005, 0.05, 0.01, step=0.005, label="Baseline error rate (23)")
                rp2 = gr.Slider(0.01, 0.10, 0.015, step=0.005, label="Error rate to detect (23)")
                ru = gr.Textbox("asha", label="User (24)")
                rpc = gr.Slider(0, 100, 25, step=5, label="Rollout % (21)")
            rb = gr.Button("Release", variant="primary")
            ri = gr.Markdown()
            with gr.Row():
                rro = gr.Dataframe(label="Rolling update, 12 pods (21)")
                rst = gr.Dataframe(label="Time to decide at each step (23)")
            rv = gr.Dataframe(label="Prompt v13's canary (23)", wrap=True)
            with gr.Row():
                rbg = gr.Dataframe(label="Blue/green index swap (22)", wrap=True)
                rff = gr.Dataframe(label="Feature flags (24)", wrap=True)
            rb.click(release_view, [rs, rp1, rp2, ru, rpc], [ri, rro, rst, rv, rbg, rff])

        with gr.Tab("🩺 7 · Operate"):
            gr.HTML(header(7))
            gr.Markdown(back(25, 26, 27))
            with gr.Row():
                orr = gr.Checkbox(False, label="Readiness checks the shared Redis (25)")
                obu = gr.Slider(1, 30, 16, step=0.5, label="Burn rate (26)")
                oho = gr.Slider(0.1, 72, 0.2, step=0.1, label="Hours it lasts (26)")
                och = gr.Dropdown(["flag", "prompt", "model", "image", "config", "schema contract step"],
                                  value="model", label="What changed (27)")
            obt = gr.Button("Check", variant="primary")
            oin = gr.Markdown()
            with gr.Row():
                opr = gr.Dataframe(label="Three probes (25)", wrap=True)
                ore = gr.Dataframe(label="A 40-second Redis slowdown (25)", wrap=True)
            with gr.Row():
                oru = gr.Dataframe(label="Burn-rate alert rules (26)")
                orb = gr.Dataframe(label="Rollback paths (27)")
            with gr.Row():
                oti = gr.Dataframe(label="3 December, minute by minute", wrap=True)
                omt = gr.Dataframe(label="MTTR, 12 minutes")
            obt.click(operate_view, [orr, obu, oho, och], [oin, opr, ore, oru, orb, oti, omt])

        with gr.Tab("🏁 Capstone · Your deployment platform"):
            gr.Markdown("Pick your levers. The release budget and the monthly plan run on your design.")
            dl = gr.CheckboxGroup(LEVERS, value=LEVERS, label="Levers on")
            dsy = gr.Textbox("latency jumps right after a change", label="Incident symptom (playbook)")
            dbtn = gr.Button("Evaluate my design", variant="primary")
            do = gr.Markdown()
            with gr.Row():
                drl = gr.Dataframe(label="One release, PR to 100 %", wrap=True)
                dmo = gr.Dataframe(label="$ a month", wrap=True)
            dbs = gr.Dataframe(label="What you lose", wrap=True)
            dtr = gr.Dataframe(label="Playbook: where to look first", wrap=True)
            dde = gr.Dataframe(label="Decision register: 27 decisions", wrap=True)
            dbtn.click(design_view, [dl, dsy], [do, drl, dmo, dbs, dtr, dde])
        gr.Markdown("<sub>ExampleBank, PowerCo, the people and every ID and number are invented for teaching; prices "
                    "are illustrative. The tools named are real and widely used.</sub>")
    return demo


def launch(share: bool | None = None, port: int | None = None, password: str | None = None, **kw):
    """Start the playground. In Colab, share=True by default and a public link is printed."""
    import gradio as gr
    demo = build_ui()
    if os.environ.get("LLMLAB_NO_LAUNCH") == "1":        # CI: build the app to test it, don't serve it
        print("Playground built (not launched: LLMLAB_NO_LAUNCH=1).")
        return demo
    if share is None:
        share = "google.colab" in sys.modules
    auth = ("learner", password) if password else None
    from llmlab.guide import HEAD
    demo.launch(share=share, server_port=port, auth=auth, prevent_thread_lock=True, css=CSS, head=HEAD,
                theme=gr.themes.Soft(), quiet=True, **kw)
    if not share:
        print(f"Playground running at http://127.0.0.1:{port or os.environ.get('GRADIO_SERVER_PORT', 7860)}")
    return demo
