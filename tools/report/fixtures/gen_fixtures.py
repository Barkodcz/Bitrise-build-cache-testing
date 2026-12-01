import json, os
OUT = os.path.dirname(os.path.abspath(__file__))

def base(sid, stack, phase, extra_run=None):
    return {
        "schema_version": 1, "scenario_id": sid, "stack": stack, "phase": phase,
        "verdict_expected": None,
        "run": {"pipeline_id": "fixture", "build_slug": "fixture", "workflow": f"{sid.lower()}__{'1_seed' if phase=='seed' else '2_measure'}",
                "stack_id": "ubuntu-noble-24.04-bitrise-2025-android", "machine_type": None,
                "datacenter": "ams", "isolation": "isolated", "namespace": f"fixture-{sid}",
                "change_kind": "leaf", "started_at": "2026-11-26T10:00:00Z", **(extra_run or {})},
        "durations_s": {"total_workflow": None, "build_step": None, "cache_restore": None, "cache_save": None, "dependency_install": None},
        "remote_cache": None, "gradle": None, "xcode": None, "bazel": None,
        "key_based": [], "test_distribution": None, "notes": [], "raw_logs": [],
    }

def write(sid, phase, d):
    with open(os.path.join(OUT, f"{sid}__{phase}.json"), "w") as f:
        json.dump(d, f, indent=2)

def gradle_fixture(sid, seed_share, measure_share, seed_dur, measure_dur, engaged=True):
    seed = base(sid, "android", "seed")
    seed["durations_s"]["build_step"] = seed_dur
    seed["durations_s"]["total_workflow"] = seed_dur + 20
    seed["gradle"] = {"tasks_total": 100, "executed": int(100*(1-seed_share)), "from_cache": int(100*seed_share),
                       "up_to_date": 0, "skipped": 0, "no_source": 0, "from_cache_share": seed_share, "top_executed_tasks": []}
    seed["remote_cache"] = {"tool": "gradle", "hits": seed["gradle"]["from_cache"], "misses": seed["gradle"]["executed"],
                             "hit_rate": seed_share, "bytes_downloaded": None, "bytes_uploaded": None,
                             "download_upload_ratio": None, "proxy_total": None, "engaged": seed["gradle"]["from_cache"] > 0}
    write(sid, "seed", seed)

    measure = base(sid, "android", "measure")
    measure["durations_s"]["build_step"] = measure_dur
    measure["durations_s"]["total_workflow"] = measure_dur + 20
    executed = int(100*(1-measure_share))
    from_cache = int(100*measure_share)
    measure["gradle"] = {"tasks_total": 100, "executed": executed, "from_cache": from_cache,
                          "up_to_date": 0, "skipped": 0, "no_source": 0, "from_cache_share": measure_share, "top_executed_tasks": []}
    measure["remote_cache"] = {"tool": "gradle", "hits": from_cache, "misses": executed,
                                "hit_rate": measure_share, "bytes_downloaded": None, "bytes_uploaded": None,
                                "download_upload_ratio": None, "proxy_total": None, "engaged": engaged and from_cache > 0}
    write(sid, "measure", measure)

def xcode_fixture(sid, measure_hits, measure_total, engaged, seed_dur=60, measure_dur=20):
    seed = base(sid, "ios", "seed")
    seed["durations_s"]["build_step"] = seed_dur
    seed["durations_s"]["total_workflow"] = seed_dur + 30
    seed["xcode"] = {"proxy_hits": 0, "proxy_total": measure_total, "uploaded_blobs": measure_total,
                      "set_session_seen": engaged, "xcelerate_logs": [], "found_any_signal": True}
    seed["remote_cache"] = {"tool": "xcode", "hits": 0, "misses": measure_total, "hit_rate": 0.0,
                             "bytes_downloaded": None, "bytes_uploaded": None, "download_upload_ratio": None,
                             "proxy_total": measure_total, "engaged": engaged}
    write(sid, "seed", seed)

    measure = base(sid, "ios", "measure")
    measure["durations_s"]["build_step"] = measure_dur
    measure["durations_s"]["total_workflow"] = measure_dur + 30
    measure["xcode"] = {"proxy_hits": measure_hits, "proxy_total": measure_total,
                         "uploaded_blobs": measure_total - measure_hits, "set_session_seen": engaged,
                         "xcelerate_logs": [], "found_any_signal": True}
    measure["remote_cache"] = {"tool": "xcode", "hits": measure_hits, "misses": measure_total - measure_hits,
                                "hit_rate": (measure_hits / measure_total) if measure_total else None,
                                "bytes_downloaded": None, "bytes_uploaded": None, "download_upload_ratio": None,
                                "proxy_total": measure_total, "engaged": engaged}
    write(sid, "measure", measure)


def kb_fixture(sid, restore_hit, saved=True, seed_dur=40, measure_dur=38, stack="node", name="npm",
               key_based_entries=None):
    seed = base(sid, stack, "seed")
    seed["durations_s"]["dependency_install"] = seed_dur
    seed["durations_s"]["total_workflow"] = seed_dur + 10
    seed["key_based"] = key_based_entries or [
        {"name": name, "key": f"{name}-...", "restore_hit": "false", "archive_bytes": 50_000_000,
         "restore_s": 1.0, "save_s": 5.0, "saved": True}
    ]
    write(sid, "seed", seed)

    measure = base(sid, stack, "measure")
    measure["durations_s"]["dependency_install"] = measure_dur
    measure["durations_s"]["total_workflow"] = measure_dur + 10
    measure["key_based"] = key_based_entries or [
        {"name": name, "key": f"{name}-...", "restore_hit": restore_hit, "archive_bytes": 50_000_000,
         "restore_s": 1.0, "save_s": 5.0, "saved": saved}
    ]
    write(sid, "measure", measure)

# GOOD: high hit share, fast measure
gradle_fixture("AND-G01", seed_share=0.05, measure_share=0.72, seed_dur=300, measure_dur=180)
# BAD: no activation at all -> 0 hits
gradle_fixture("AND-B01", seed_share=0.0, measure_share=0.0, seed_dur=300, measure_dur=295, engaged=False)
# BAD: activation after build -> 0 hits for that build
gradle_fixture("AND-B02", seed_share=0.0, measure_share=0.0, seed_dur=300, measure_dur=298)
# BAD: volatile buildconfig -> near-0 share, duration ~= seed
gradle_fixture("AND-B03", seed_share=0.05, measure_share=0.08, seed_dur=300, measure_dur=290)
# BAD: --rerun-tasks -> 0 share
gradle_fixture("AND-B05", seed_share=0.05, measure_share=0.0, seed_dur=300, measure_dur=305)
# BAD: nobody pushes -> 0 share, not engaged
gradle_fixture("AND-B09", seed_share=0.0, measure_share=0.0, seed_dur=300, measure_dur=298, engaged=False)

# Node
kb_fixture("NODE-G01", restore_hit="exact")
kb_fixture("NODE-B01", restore_hit="false")
kb_fixture("NODE-B02", restore_hit="exact")  # stale-but-exact
kb_fixture("NODE-B03", restore_hit="exact", measure_dur=42)  # one build behind, slightly slower
kb_fixture("NODE-B05", restore_hit="exact", saved=True)

# Go: GO-G01 good (both caches hit); GO-B01 bad (no gobuild entry at all); GO-B02 bad (exact "hit"
# against a stale toolchain — restore_hit still reports exact, the point is the symptom isn't
# visible in restore_hit alone, see docs/scenarios/go/GO-B02.md).
kb_fixture("GO-G01", restore_hit="exact", stack="go", name="gobuild", seed_dur=20, measure_dur=6)
kb_fixture("GO-B01", restore_hit="exact", stack="go", name="gomod", seed_dur=20, measure_dur=19)
kb_fixture("GO-B02", restore_hit="exact", stack="go", name="gobuild", seed_dur=20, measure_dur=18)

# Rust: RS-G01 good (scoped cargo-target cache hits cleanly); RS-B01/RS-B02 bad (under-scoped key
# reports a hit, but the symptom is in wasted time / incompatible content, not restore_hit itself).
kb_fixture("RS-G01", restore_hit="exact", stack="rust", name="cargo-target", seed_dur=15, measure_dur=4)
kb_fixture("RS-B01", restore_hit="exact", stack="rust", name="cargo-target", seed_dur=15, measure_dur=14)
kb_fixture("RS-B02", restore_hit="exact", stack="rust", name="cargo-target", seed_dur=15, measure_dur=14)

# Python: PY-G01/PY-G02 good (clean hits); PY-B01 bad (restore≠save key -> permanent miss);
# PY-B02 bad (saved, but a much larger archive than PY-G01 for the same deps).
kb_fixture("PY-G01", restore_hit="exact", stack="python", name="pip-cache", seed_dur=10, measure_dur=3)
kb_fixture("PY-G02", restore_hit="exact", stack="python", name="poetry-cache", seed_dur=10, measure_dur=3)
kb_fixture("PY-B01", restore_hit="false", stack="python", name="poetry-cache", seed_dur=10, measure_dur=10)
kb_fixture("PY-B02", restore_hit="exact", stack="python", name="pip-venv", seed_dur=10, measure_dur=9)

# Maven: MVN-G01 good (clean hit); MVN-B01 bad (stale "hit", key never saw the submodule's dep
# change); MVN-B02 bad (saved, just a bigger archive).
kb_fixture("MVN-G01", restore_hit="exact", stack="jvm-maven", name="m2-repo", seed_dur=12, measure_dur=4)
kb_fixture("MVN-B01", restore_hit="exact", stack="jvm-maven", name="m2-repo", seed_dur=12, measure_dur=11)
kb_fixture("MVN-B02", restore_hit="exact", stack="jvm-maven", name="m2-repo", seed_dur=12, measure_dur=5)

# Ruby: RB-G01 good (clean hit); RB-B01/RB-B02 bad (restore reports a hit, but the underlying
# native gem is unusable -- caught and recovered inside tools/run-ruby.sh, not a hard failure).
kb_fixture("RB-G01", restore_hit="exact", stack="ruby", name="bundle", seed_dur=25, measure_dur=5)
kb_fixture("RB-B01", restore_hit="exact", stack="ruby", name="bundle", seed_dur=25, measure_dur=22)
kb_fixture("RB-B02", restore_hit="exact", stack="ruby", name="bundle", seed_dur=25, measure_dur=22)

# iOS: IOS-G01 good (high hit share, fast measure); IOS-B01/B03/B05 bad (never engaged, 0 hits);
# IOS-B04 bad (engaged but ~0 hits every build -- volatile flag).
xcode_fixture("IOS-G01", measure_hits=85, measure_total=100, engaged=True, seed_dur=90, measure_dur=25)
xcode_fixture("IOS-B01", measure_hits=0, measure_total=100, engaged=False, seed_dur=90, measure_dur=88)
xcode_fixture("IOS-B03", measure_hits=0, measure_total=100, engaged=False, seed_dur=90, measure_dur=89)
xcode_fixture("IOS-B04", measure_hits=2, measure_total=100, engaged=True, seed_dur=90, measure_dur=87)
xcode_fixture("IOS-B05", measure_hits=0, measure_total=100, engaged=False, seed_dur=90, measure_dur=88)

def flutter_fixture(sid, seed_share, measure_share, seed_dur, measure_dur, restore_hit,
                     key_name="flutter-pub", saved=True, engaged=True):
    seed = base(sid, "flutter", "seed")
    seed["durations_s"]["build_step"] = seed_dur
    seed["durations_s"]["total_workflow"] = seed_dur + 20
    seed["key_based"] = [
        {"name": key_name, "key": f"{key_name}-...", "restore_hit": "false", "archive_bytes": 40_000_000,
         "restore_s": 1.0, "save_s": 4.0, "saved": True}
    ]
    seed["gradle"] = {"tasks_total": 60, "executed": int(60 * (1 - seed_share)), "from_cache": int(60 * seed_share),
                       "up_to_date": 0, "skipped": 0, "no_source": 0, "from_cache_share": seed_share, "top_executed_tasks": []}
    seed["remote_cache"] = {"tool": "gradle", "hits": seed["gradle"]["from_cache"], "misses": seed["gradle"]["executed"],
                             "hit_rate": seed_share, "bytes_downloaded": None, "bytes_uploaded": None,
                             "download_upload_ratio": None, "proxy_total": None, "engaged": seed["gradle"]["from_cache"] > 0}
    write(sid, "seed", seed)

    measure = base(sid, "flutter", "measure")
    measure["durations_s"]["build_step"] = measure_dur
    measure["durations_s"]["total_workflow"] = measure_dur + 20
    measure["key_based"] = [
        {"name": key_name, "key": f"{key_name}-...", "restore_hit": restore_hit, "archive_bytes": 40_000_000,
         "restore_s": 1.0, "save_s": 4.0, "saved": saved}
    ]
    executed = int(60 * (1 - measure_share))
    from_cache = int(60 * measure_share)
    measure["gradle"] = {"tasks_total": 60, "executed": executed, "from_cache": from_cache,
                          "up_to_date": 0, "skipped": 0, "no_source": 0, "from_cache_share": measure_share, "top_executed_tasks": []}
    measure["remote_cache"] = {"tool": "gradle", "hits": from_cache, "misses": executed,
                                "hit_rate": measure_share, "bytes_downloaded": None, "bytes_uploaded": None,
                                "download_upload_ratio": None, "proxy_total": None, "engaged": engaged and from_cache > 0}
    write(sid, "measure", measure)


# Flutter: FL-G01 good (separate pub cache + real Gradle Build Cache hits); FL-B01 bad (combined
# pub+gradle key-based cache, no Build Cache activation at all -- exact "hit" survives a Gradle-only
# change); FL-B02 bad (bloated pub cache archive, but Gradle Build Cache still active, same hits as
# FL-G01); FL-B03 bad (pub cache only, no Build Cache activation -- 0 hits, not engaged).
flutter_fixture("FL-G01", seed_share=0.05, measure_share=0.75, seed_dur=120, measure_dur=35, restore_hit="exact")
flutter_fixture("FL-B01", seed_share=0.0, measure_share=0.0, seed_dur=120, measure_dur=118,
                restore_hit="exact", key_name="flutter-combined", engaged=False)
flutter_fixture("FL-B02", seed_share=0.05, measure_share=0.75, seed_dur=120, measure_dur=35,
                restore_hit="exact", key_name="flutter-pub-bloated")
flutter_fixture("FL-B03", seed_share=0.0, measure_share=0.0, seed_dur=120, measure_dur=117,
                restore_hit="exact", key_name="flutter-pub", engaged=False)

# Cross-cutting: X-B01 (cache before checkout — saved fine, restore outcome is the open question);
# X-B02 (too-broad $HOME path — much bigger archive than NODE-G01's); X-B03 (secret-looking file in
# a cached path — flagged by tools/lint/cache_lint.py, not a runtime metric).
kb_fixture("X-B01", restore_hit="false", stack="cross-cutting", name="xcutting-preclone", seed_dur=10, measure_dur=9)
kb_fixture("X-B02", restore_hit="exact", stack="cross-cutting", name="xcutting-broad", seed_dur=10, measure_dur=3,
           key_based_entries=[{"name": "xcutting-broad", "key": "xcutting-broad-...", "restore_hit": "exact",
                                "archive_bytes": 500_000_000, "restore_s": 4.0, "save_s": 6.0, "saved": True}])
kb_fixture("X-B03", restore_hit="exact", stack="cross-cutting", name="xcutting-secret", seed_dur=10, measure_dur=3)

def bazel_fixture(sid, seed_hits, measure_hits, total=30, seed_dur=60, measure_dur=20,
                   key_based_entries=None):
    seed = base(sid, "bazel", "seed")
    seed["durations_s"]["build_step"] = seed_dur
    seed["durations_s"]["total_workflow"] = seed_dur + 15
    seed["bazel"] = {"processes": total, "remote_cache_hit": seed_hits,
                      "local": total - seed_hits, "remote": None}
    seed["remote_cache"] = {"tool": "bazel", "hits": seed_hits, "misses": total - seed_hits,
                             "hit_rate": seed_hits / total if total else None,
                             "bytes_downloaded": None, "bytes_uploaded": None,
                             "download_upload_ratio": None, "proxy_total": total, "engaged": bool(seed_hits)}
    if key_based_entries:
        seed["key_based"] = key_based_entries
    write(sid, "seed", seed)

    measure = base(sid, "bazel", "measure")
    measure["durations_s"]["build_step"] = measure_dur
    measure["durations_s"]["total_workflow"] = measure_dur + 15
    measure["bazel"] = {"processes": total, "remote_cache_hit": measure_hits,
                         "local": total - measure_hits, "remote": None}
    measure["remote_cache"] = {"tool": "bazel", "hits": measure_hits, "misses": total - measure_hits,
                                "hit_rate": measure_hits / total if total else None,
                                "bytes_downloaded": None, "bytes_uploaded": None,
                                "download_upload_ratio": None, "proxy_total": total, "engaged": bool(measure_hits)}
    if key_based_entries:
        measure["key_based"] = key_based_entries
    write(sid, "measure", measure)


# Bazel: BZ-G01 good (rising hits); BZ-B01/B02/B03/B04 bad (near-0 hits for different reasons);
# BZ-B05 bad (same good hit pattern, but a large redundant key-based cache on top); BZ-B06
# observational (same good pattern, focused on test actions, no expectations to satisfy).
bazel_fixture("BZ-G01", seed_hits=2, measure_hits=26, seed_dur=90, measure_dur=20)
bazel_fixture("BZ-B01", seed_hits=0, measure_hits=0, seed_dur=90, measure_dur=88)
bazel_fixture("BZ-B02", seed_hits=0, measure_hits=0, seed_dur=90, measure_dur=85)
bazel_fixture("BZ-B03", seed_hits=0, measure_hits=0, seed_dur=90, measure_dur=89)
bazel_fixture("BZ-B04", seed_hits=2, measure_hits=0, seed_dur=90, measure_dur=88)
bazel_fixture("BZ-B05", seed_hits=2, measure_hits=26, seed_dur=90, measure_dur=20,
              key_based_entries=[{"name": "bazel-output-base", "key": "bazel-output-base-...",
                                   "restore_hit": "exact", "archive_bytes": 1_500_000_000,
                                   "restore_s": 8.0, "save_s": 10.0, "saved": True}])
bazel_fixture("BZ-B06", seed_hits=0, measure_hits=4, total=5, seed_dur=10, measure_dur=3)

print("fixtures written")
