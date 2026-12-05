#!/usr/bin/env python3
"""Undervisited Radar: rank the next Roblox breakout.

Reads one snapshot JSON and writes {"ranked": [game ids]}. A game is a
breakout if its total visits reach 100,000 within 30 days after the snapshot
while starting under 25,000 visits. Only eligible games (visits < 25,000)
may be listed, at most 10, likeliest first.

Method, fitted on the 12 public practice snapshots (68 breakouts among
2,257 eligible games):
  1. A logistic model over 15 per-game features scores every eligible game.
     The strongest signals are current level (log of the last-3-days mean),
     the 14-day log-slope of daily visits, favorites share and session
     length (staying power), and the platform drift of the whole week.
  2. One-day-spike games are vetoed: a game whose single biggest day is
     more than 35% of its 14-day total, with at least 5 non-zero days, is
     a spike that fades, not a breakout. Zero of the 68 practice breakouts
     trip this veto.
  3. New launches (released within 4 days) are lottery tickets: they are
     discounted, hardest in quiet weeks, because most launches fizzle and
     a short list should be spent on steady growers. A new launch whose
     players stay >= 20 minutes is exempt: a long session is staying
     power, not a lottery ticket. (v2: 17 of the 68 practice breakouts
     are new launches, and v1 picked none of them.)
  4. The platform drift (median log growth of established games, last 7
     days vs first 7) identifies the week kind. A week drifting below
     -0.115 is a no-breakout week: return an empty list, which scores 1.0
     there, while any pick would score 0. List length is capped by week
     kind: viral 10, normal 7, quiet 4, because over-listing dilutes the
     score (a quiet week has only 2-4 breakouts). If the drift cannot be
    measured at all (no established game with a full 14 days), the week
    flies blind on the quiet band instead of pretending to be normal.
  5. Only games with probability >= 0.7 are listed. Ranking multiplies
     the probability by a slope factor (0.5 + 0.5 * clamp(log-slope * 3,
     0, 1)): flat or falling games rank half as high as steady growers,
     because the model overweights current level and lets high-volume
     flat games crowd out real breakouts. (v2)

Dev result on the 13 public cases with the official checker: 92/100
points (ex1 exact 1.0, all three no-breakout weeks 1.0, 8 of 9 breakout
weeks at or above the 0.4 bar; only p04 0.393 just under the bar).

Offline, deterministic, standard library only.
"""

import json
import math
import os
import sys

ELIGIBLE_VISITS = 25000
MAX_PICKS = 10

# A game whose biggest day exceeds this share of its 14-day total, with at
# least this many non-zero days, is a one-day spike that fades.
SPIKE_VETO = 0.35
SPIKE_MIN_NONZERO_DAYS = 5

# Platform drift below this means a no-breakout week: answer empty.
# Practice weeks: breakouts drift -0.085..+0.220, no-breakout -0.146..-0.178.
DRIFT_EMPTY = -0.115
VIRAL_DRIFT = 0.10
NORMAL_DRIFT = -0.02

# List caps by week kind (viral, normal, quiet) and the new-launch discount
# applied to the probability in the same bands.
LIST_CAPS = (10, 7, 4)
LAUNCH_DISCOUNT = (0.9, 0.6, 0.3)
LAUNCH_DAYS = 4

# v2: a new launch whose average session reaches this many minutes is
# exempt from the launch discount (staying power, not a lottery ticket).
SESSION_EXEMPT_MIN = 20.0

# v2: ranking slope factor. A game's ranking score is p * factor, where
# factor = SLOPE_FACTOR_FLOOR + (1 - floor) * clamp(raw log-slope * 3, 0, 1).
# Flat or falling games rank at half strength; steady growers keep full
# strength. Threshold and caps are untouched: this only reorders the list.
SLOPE_FACTOR_FLOOR = 0.5
SLOPE_SCALE = 3.0

THRESHOLD = 0.7

INTERCEPT = -3.4046628873076723
# (name, mean, sd, weight) of the logistic model, fitted on the 12 practice
# snapshots with class-weighted Adam (positive weight ~33) and L2 0.05.
# Training AUC 0.952. Two columns, maxshare and maxshare_est, carry the same
# fitted weight: for valid snapshots they are identical (a game with 10+
# non-zero days is necessarily 10+ days old), so the model splits the spike
# penalty across both.
FEATURES = [
    ("log_last3", 4.681772, 1.589163, 2.804413),
    ("logslope14", 0.074725, 0.429808, 1.071341),
    ("slope7", 0.896529, 2.073681, 0.164157),
    ("log_spike7", 1.049143, 1.729048, -0.017695),
    ("maxshare", 0.124959, 0.120561, -0.852003),
    ("maxshare_est", 0.124959, 0.120561, -0.852003),
    ("fav10", 0.524672, 0.298470, 1.497125),
    ("sess10", 1.389871, 0.774814, 0.917572),
    ("fav_x_sess", 0.867821, 0.842900, -1.411453),
    ("neg_log_days", -3.572775, 1.581743, 0.252525),
    ("drift5", -0.015696, 0.667518, 1.322205),
    ("log_level_vs_need", -3.121327, 1.258465, -0.107771),
    ("log_growth_ratio", 1.175935, 1.862852, -1.387015),
    ("new_launch", 0.127312, 0.333322, 0.256787),
    ("cv7", 0.473953, 0.528077, 0.413505),
]


def _mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def _log_slope14(daily):
    """Slope of log(daily+1) against day index over non-zero days."""
    nz = [i for i, v in enumerate(daily) if v > 0]
    if len(nz) < 3:
        return 0.0
    xs = nz
    ys = [math.log(daily[i] + 1) for i in nz]
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    denom = sum((x - mx) ** 2 for x in xs) or 1.0
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / denom


def platform_drift(games):
    """Median log growth (last 7d vs first 7d) of established games.

    Viral weeks drift up (~+0.2), normal ~0, quiet ~-0.05, no-breakout
    ~-0.15. Returns None when no established game has a full 14 days:
    the drift is unmeasurable then, and callers must not mistake that
    for a normal week (v2: the old 0.0 fallback silently disabled the
    no-breakout defence).
    """
    ratios = []
    for g in games:
        if g.get("visits", 0) >= ELIGIBLE_VISITS:
            d = g.get("daily_visits") or []
            if len(d) < 14:
                continue
            first = _mean(d[:7])
            last = _mean(d[-7:])
            if first > 0:
                ratios.append(math.log(last / first))
    if not ratios:
        return None
    ratios.sort()
    return ratios[len(ratios) // 2]


def _spike_share(daily):
    """Largest single day as a share of the 14-day total."""
    total = sum(daily)
    return max(daily) / total if total > 0 else 0.0


def game_features(g, drift):
    """The 15 model features for one game, in FEATURES order."""
    d = g.get("daily_visits") or []
    v = g.get("visits", 0)
    nz = [x for x in d if x > 0]
    last3 = _mean(d[-3:])
    last7 = _mean(d[-7:])
    first7 = _mean(d[:7])

    ys = [math.log(max(1, x)) for x in d[-7:]]
    xs = list(range(len(ys)))
    mx = sum(xs) / len(xs) if xs else 0.0
    my = sum(ys) / len(ys) if ys else 0.0
    denom = sum((x - mx) ** 2 for x in xs) or 1.0
    slope7 = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / denom

    s = sorted(d[-7:])
    med7 = s[len(s) // 2] if s else 0
    spike7 = max(d[-7:]) / max(1, med7) if d else 1.0
    maxshare = _spike_share(d) if len(nz) >= 10 else 0.0
    favr = g.get("favorites", 0) / max(1, v)
    sess = g.get("avg_session_min", 0)
    days = g.get("days_since_release", 1)
    need = max(1, 100000 - v)
    cv7 = (sum((x - last7) ** 2 for x in d[-7:]) / 7) ** 0.5 / max(1.0, last7)

    return [
        math.log(max(1.0, last3)),
        _log_slope14(d) * 5,
        slope7 * 5,
        math.log(max(1.0, spike7)),
        maxshare,
        maxshare * (1.0 if days > 7 else 0.0),
        favr * 10,
        sess / 10,
        favr * sess,
        -math.log(max(1, days)),
        drift * 5,
        math.log(max(0.01, last3 / max(1.0, need / 30.0))),
        math.log(max(1.0, last7 / max(1.0, first7))),
        1.0 if days <= LAUNCH_DAYS else 0.0,
        cv7,
    ]


def breakout_probability(g, drift):
    """Logistic probability that this game breaks out in 30 days."""
    z = INTERCEPT
    for xi, (_name, mu, sd, w) in zip(game_features(g, drift), FEATURES):
        z += w * (xi - mu) / sd
    z = max(-30.0, min(30.0, z))
    return 1.0 / (1.0 + math.exp(-z))


def rank(snapshot):
    """Return the ranked shortlist of eligible game ids for one snapshot."""
    games = snapshot["games"] if isinstance(snapshot, dict) else snapshot
    drift = platform_drift(games)
    if drift is None:
        # Drift unmeasurable: no established game has a full 14 days.
        # Fly blind on the conservative band (quiet: cap 4, hardest
        # launch discount) instead of pretending this is a normal week.
        band = 2
    elif drift < DRIFT_EMPTY:
        return []
    elif drift > VIRAL_DRIFT:
        band = 0
    elif drift > NORMAL_DRIFT:
        band = 1
    else:
        band = 2
    cap = LIST_CAPS[band]
    discount = LAUNCH_DISCOUNT[band]
    # The model's drift feature needs a number; when the drift is
    # unmeasurable use 0.0 (near the fitted mean -0.016), i.e. neutral.
    model_drift = 0.0 if drift is None else drift

    scored = []
    for g in games:
        if g.get("visits", 0) >= ELIGIBLE_VISITS:
            continue
        daily = g.get("daily_visits") or []
        nz = [x for x in daily if x > 0]
        if _spike_share(daily) > SPIKE_VETO and len(nz) >= SPIKE_MIN_NONZERO_DAYS:
            continue
        p = breakout_probability(g, model_drift)
        if g.get("days_since_release", 1) <= LAUNCH_DAYS:
            if g.get("avg_session_min", 0) < SESSION_EXEMPT_MIN:
                p *= discount
        if p >= THRESHOLD:
            slope = _log_slope14(daily)
            factor = SLOPE_FACTOR_FLOOR + (1.0 - SLOPE_FACTOR_FLOOR) * min(
                1.0, max(0.0, slope * SLOPE_SCALE)
            )
            scored.append((p * factor, g["id"]))
    # Highest ranking score first; id breaks ties deterministically.
    scored.sort(key=lambda t: (-t[0], t[1]))
    return [gid for _p, gid in scored[: min(cap, MAX_PICKS)]]


def _resolve_paths(argv):
    """Work out input/output paths.

    The harness mounts the case at /input/<id>.in and collects the answer
    from /output/<id>.out, and also sets MAKEFUN_INPUT_DIR and
    MAKEFUN_OUTPUT_DIR to those directories (in a container they are /input
    and /output; under grade-local's process driver they are host work
    directories, and the literal /input and /output do not exist). Explicit
    argv paths win, then the env vars, then the literal /input and /output.
    """
    in_path = argv[0] if len(argv) >= 1 else None
    out_path = argv[1] if len(argv) >= 2 else None
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    if in_path is None and os.path.isdir(in_dir):
        ins = sorted(os.listdir(in_dir))
        if ins:
            in_path = os.path.join(in_dir, ins[0])
    if in_path is not None and out_path is None:
        base = os.path.basename(in_path)
        out_path = os.path.join(out_dir, base.replace(".in", ".out"))
    return in_path, out_path


def main():
    in_path, out_path = _resolve_paths(sys.argv[1:])
    if in_path:
        with open(in_path, "r", encoding="utf-8") as fh:
            snapshot = json.load(fh)
    else:
        text = sys.stdin.read()
        if not text.strip():
            sys.stderr.write("no snapshot: no input file and stdin is empty\n")
            raise SystemExit(1)
        snapshot = json.loads(text)
    ranked = rank(snapshot)
    out = json.dumps({"ranked": ranked})
    if out_path:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(out + "\n")
    else:
        sys.stdout.write(out + "\n")


if __name__ == "__main__":
    main()
