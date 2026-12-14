"""Independent native oracles. Run with Python >= 3.11 from the repository root."""

import argparse
import calendar
import hashlib
import json
import math
import platform
import random
import statistics
import subprocess
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal as D, ROUND_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP, getcontext, localcontext
from fractions import Fraction as Q
from pathlib import Path

SEED = 802026
ROUNDS = 16
getcontext().prec = 100
CENT = D("0.01")
BRL = {"currency": "BRL", "rounding": "half_up"}


def encode(value):
    return json.dumps(value, separators=(",", ":"), allow_nan=False)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def run(argv, data=None):
    completed = subprocess.run(argv, input=data, capture_output=True, timeout=8, check=False)
    assert completed.returncode in (0, 1), (argv, completed.returncode, completed.stderr[:128])
    response = json.loads(completed.stdout)
    assert response["ok"] is (completed.returncode == 0), (argv, response)
    return response


class Suite:
    def __init__(self, exe):
        self.exe = exe.resolve(strict=True)
        self.vectors = {}
        self.counts = Counter()
        self.groups = Counter()
        self.regressions = []

    def case(self, name, module, operation, payload, options=None, *, error=None, exactness=None):
        key = f"{module}/{operation}/{name}"
        assert key not in self.vectors, key
        if module == "standard":
            args = ["eval", payload]
            data = None
        elif module == "data-lab":
            args = ["dataset", encode(options)]
            data = payload.encode()
        else:
            text = payload if isinstance(payload, str) else encode(payload)
            request = dict(schema=1, module=module, operation=operation, input=text, options=options or {})
            args = ["tool", encode(request)]
            data = None
        response = run([self.exe, *args], data)
        self.vectors[key] = dict(args=args, data=payload if data else None, response=response)
        self.counts[module] += 1
        self.groups[name.split("/")[0]] += 1
        if error is not None:
            assert response == {"ok": False, "code": error}, (key, args, response)
            return response["code"]
        assert response["ok"], (key, args, response)
        if module == "standard":
            return Q(response["exact"])
        proof = response["proof"]
        assert proof["module"] == module and proof["engine_version"] == "1.0.0", (key, proof)
        if module != "data-lab":
            assert proof["operation"] == operation and proof["expression"] == text, (key, proof)
        if exactness is not None:
            assert proof["exactness"] == exactness, (key, proof)
        return proof


def result(proof):
    return json.loads(proof["result"])


def exact(proof):
    assert proof["exactness"] == "exact", proof
    return Q(proof["result"])


def fields(proof):
    return dict(token.split("=", 1) for token in proof["result"].split("; "))


def near(value, reference, relative=1e-12, absolute=0.0):
    assert math.isfinite(value) and math.isclose(value, reference, rel_tol=relative, abs_tol=absolute), (
        value, reference, relative, absolute
    )


def regressions(suite, baseline):
    """Expected values come from decimal identities or domain rules, independently of the old CLI."""
    error = "limit"
    # For the three 1e-20 probabilities, the second-order and higher terms
    # are far smaller than one binary64 ulp of the reported leading term.
    cases = [
        ("frechet", "events", '{"p_a":1,"p_b":1e-20,"p_ab":0}', "", "domain"),
        ("upper-bound", "events", '{"p_a":"1.000000000000000000001","p_b":0,"p_ab":0}', "", "domain"),
        ("complement", "events", '{"p_a":0.99999999999999999999,"p_b":1e-20,"p_ab":0}', "complement_a", 1e-20),
        ("underflow", "distribution", '{"distribution":"poisson","parameters":{"lambda":1e-500},"x":1}', "", error),
        ("drift", "monte_carlo", '{"model":"random_walk","seed":2,"steps":1,"sd":1,"drift":1e-500,"samples":2}', "", error),
        ("near-jump", "distribution", '{"distribution":"bernoulli","parameters":{"p":0.5},"x":0.9999999999999999999}', "", error),
        ("near-degenerate", "distribution", '{"distribution":"bernoulli","parameters":{"p":0.9999999999999999999}}', "", error),
        ("collapsed-bounds", "distribution", '{"distribution":"normal","parameters":{"mean":0,"sd":1},"lower":1,"upper":"1.000000000000000001"}', "", error),
        ("poisson", "distribution", '{"distribution":"poisson","parameters":{"lambda":1e-20},"x":0}', "point.survival", 1e-20),
        ("exponential", "distribution", '{"distribution":"exponential","parameters":{"rate":1e-20},"x":1}', "point.cdf", 1e-20),
        ("normal", "distribution", '{"distribution":"normal","parameters":{"mean":0,"sd":1},"lower":0,"upper":1e-20}', "interval.probability", 1e-20 / math.sqrt(math.tau)),
        ("uniform", "distribution", '{"distribution":"uniform","parameters":{"minimum":-1,"maximum":1},"lower":0,"upper":1e-20}', "interval.probability", 5e-21),
    ]
    for label, op, payload, path, expected in cases:
        module = "simulation" if op == "monte_carlo" else "probability"
        name = "regression/" + label
        observed = suite.case(name, module, op, payload, error=None if path else expected)

        def select(proof):
            output = result(proof)
            for key in path.split("."):
                output = output[key]
            return output

        if path:
            observed = select(observed)
            near(observed, expected)
        row = dict(name=label, expected=expected, observed=observed)
        if baseline:
            vector = suite.vectors[f"{module}/{op}/{name}"]
            old = run([baseline, *vector["args"]])
            assert old["ok"], (label, old)
            row["before"] = select(old["proof"]) if path else "accepted"
            assert row["before"] != observed, row
        suite.regressions.append(row)


def algebra_and_units(case, rng, i):
    label = f"property/{i:02}"
    mirror = f"metamorphic/{i:02}"
    a, b, c, d = rng.sample(range(1, 99), 4)
    x, y = Q(a, b), Q(c, d)
    expression = f"({x}+{y})^2-({x}-{y})^2"
    assert case(label, "standard", "eval", expression) == 4*x*y
    assert case(mirror, "standard", "eval", f"4*({x})*({y})") == 4*x*y

    log = case(label, "scientific", "evaluate", f"ln({a+1})", {"precision": 60}, exactness="approximate")
    assert log["precision"] == 60 and log["error_bound"] is None
    assert abs(D(log["result"]) - D(a+1).ln()) < D("1e-58")
    assert exact(case(mirror, "scientific", "evaluate", f"sin({360 * a + 90}°)")) == 1
    root = case(label, "algebra", "solve", f"{a}*x+{b}={c}")
    assert root["result"] == f"x={Q(c-b, a)} [m=1]", root
    identity = case(mirror, "algebra", "solve", f"(x-{d})/(x-{d})=1", exactness="symbolic")
    assert identity["result"] == "all real x" and f"x-{d} != 0" in identity["constraints"]

    power = 2 + a % 5
    primitive = Q(c**(power+1) - d**(power+1), power+1)
    for name, l, h, expected in [(label, d, c, primitive), (mirror, c, d, -primitive)]:
        integral = case(name, "calculus", "integral", f"x^{power}", dict(lower=str(l), upper=str(h)))
        assert exact(integral) == expected
    det = exact(case(label, "linear_algebra", "determinant", f"{a} {b};{c} {d}"))
    assert det == a*d - b*c
    assert exact(case(mirror, "linear_algebra", "determinant", f"{c} {d};{a} {b}")) == -det
    polygon = [f"{a} {b}", f"{a+c} {b}", f"{a} {b+d}"]
    for name, vertices, direction in [(label, polygon, "counterclockwise"), (mirror, polygon[::-1], "clockwise")]:
        measure = fields(case(name, "geometry", "polygon", ";".join(vertices)))
        assert Q(measure["area"]) == Q(c*d, 2) and measure["orientation"] == direction

    n, k = max(a, b), min(a, b)
    for name, choice in [(label, k), (mirror, n-k)]:
        count = exact(case(name, "discrete-mathematics", "combinations", f"{n} {choice}"))
        assert count == math.comb(n, k)
    width = rng.choice([8, 16, 32, 64])
    word = rng.randrange(2**width)
    bits = fields(case(label, "programmer", "convert", f"{word:X}", dict(base=16, width=width, signed=True)))
    assert int(bits["binary"], 2) == word
    assert int(bits["decimal"]) == int.from_bytes(word.to_bytes(width//8), signed=True)

    celsius = Q(a-b, d)
    fahrenheit = exact(case(label, "converter", "convert", str(celsius), {"from": "degC", "to": "degF"}))
    assert fahrenheit == 32 + celsius * Q(9, 5)
    assert exact(case(mirror, "converter", "convert", str(fahrenheit), {"from": "degF", "to": "degC"})) == celsius
    length = exact(case(f"transfer/{i:02}", "converter", "convert", str(a), {"from": "cm", "to": "m"}))
    assert length == Q(a, 100)
    wave = dict(wavelength=str(length), frequency=str(b))
    measured = result(case(f"transfer/{i:02}", "physics-engineering", "wave", wave))["values"]
    assert measured["phase_speed"]["unit"] == "m/s" and Q(measured["phase_speed"]["value"]) == length*b
    volts = Q(a, 1000)
    for name, payload in [
        (label, dict(voltage=str(volts), resistance=str(b))),
        (mirror, dict(voltage=str(a), resistance=str(b), units=dict(voltage="mV"))),
    ]:
        circuit = result(case(name, "physics-engineering", "ohm", payload))["values"]
        assert circuit["current"]["unit"] == "A" and Q(circuit["current"]["value"]) == volts/b
        assert circuit["power"]["unit"] == "W" and Q(circuit["power"]["value"]) == volts*volts/b


def dates_and_finance(case, rng, i):
    label = f"property/{i:02}"
    mirror = f"metamorphic/{i:02}"
    year = [1600, 1700, 1800, 1900, 2000, 2100, 2400, 9999][i % 8]
    start = date(year, 2, calendar.monthrange(year, 2)[1])
    end = start + timedelta(days=rng.randint(8, 134))
    details = fields(case(label, "date-time", "calendar", str(start)))
    assert int(details["day_of_year"]) == start.timetuple().tm_yday
    assert tuple(int(details[k]) for k in ("iso_year", "iso_week", "weekday")) == start.isocalendar()
    holiday = start + timedelta(days=4)
    workdays = sum(
        day.weekday() < 5 and day != holiday
        for day in (start + timedelta(days=k) for k in range(1, (end-start).days+1))
    )
    for name, left, right, sign in [(label, start, end, 1), (mirror, end, start, -1)]:
        actual = case(name, "date-time", "business_days", f"{left}|{right}", {"holidays": str(holiday)})
        assert int(fields(actual)["business_days"]) == sign*workdays

    currency, scale, rounding, mode = [
        ("BRL", CENT, "half_even", ROUND_HALF_EVEN), ("BRL", CENT, "half_up", ROUND_HALF_UP),
        ("JPY", D("1"), "half_up", ROUND_HALF_UP), ("KWD", D(".001"), "toward_zero", ROUND_DOWN),
    ][i % 4]
    rate = scale/2
    periods = 2*i + 1
    amount = D(1) + rate * periods
    simple = result(case(label, "financial", "simple_interest", dict(principal="1", rate=str(rate), periods=periods),
                         dict(currency=currency, rounding=rounding)))
    assert Q(simple["amount_exact"]) == Q(amount)
    assert D(simple["amount"]) == amount.quantize(scale, rounding=mode)

    principal, n = rng.randint(10, 1000), rng.randint(2, 12)
    fraction = D(rng.randint(1, 50)) / 1000
    payload = dict(initial=str(principal), periods=n, rate=str(fraction), contribution="12", timing="end")
    investment = result(case(label, "investment", "project", payload, BRL))
    factor = (1+fraction)**n
    expected = principal*factor + 12*(factor-1)/fraction
    assert D(investment["final_balance"]) == expected.quantize(CENT, rounding=ROUND_HALF_UP)
    price = result(case(label, "business", "price", dict(unit_cost=str(principal), markup=str(fraction)), BRL))
    assert Q(price["price_exact"]) == principal * (1+Q(fraction))
    assert D(price["margin"]) == (fraction/(1+fraction)).quantize(D("1e-12"), rounding=ROUND_HALF_UP)

    loan_year = 2023 + i % 4
    loan = dict(principal=str(principal), periods=n, rate=str(fraction), start_date=f"{loan_year}-01-31")
    schedule = result(case(label, "loans", "sac", loan, BRL))
    assert D(schedule["summary"]["balance_end"]) == 0
    assert D(schedule["summary"]["interest"]) == (principal*fraction*(n+1)/2).quantize(CENT, rounding=ROUND_HALF_UP)
    expected_dates = []
    for month in range(2, n+2):
        due_year, due_month = loan_year + (month-1)//12, 1 + (month-1)%12
        expected_dates.append(str(date(due_year, due_month, calendar.monthrange(due_year, due_month)[1])))
    assert [row["date"] for row in schedule["rows"]] == expected_dates

    # Exercise the product's scoped CDB schedule. Legal applicability is reviewed separately.
    days = [30, 179, 180, 181, 359, 360, 361, 364][i % 8]
    redeemed = date(2026, 1, 1) + timedelta(days=days)
    policy = dict(product="cdb", purchase_date="2026-01-01", redemption_date=str(redeemed),
                  principal="1000", redemption=str(1000+principal))
    tax = result(case(label, "tax", "br_investment_tax", policy, BRL))
    bracket = D(".225") if days <= 180 else D(".20") if days <= 360 else D(".175")
    assert tax["holding_days"] == days and D(tax["iof"]) == 0
    assert D(tax["income_tax"]) == (principal*bracket).quantize(CENT, rounding=ROUND_HALF_UP)
    assert D(tax["net_gain"]) + D(tax["income_tax"]) == principal


def inference(case, rng, i):
    label = f"property/{i:02}"
    mirror = f"metamorphic/{i:02}"
    values = [rng.randint(-5_000, 10_000) for _ in range(10+i)]
    scaled = [Q(x, 100) for x in values]
    data = "id,value\n" + "".join(f'"id,{j}",{D(n)/100}\n' for j, n in enumerate(values))
    profile = result(case(label, "data-lab", "dataset", data, {"types": {"value": "decimal"}}))
    column = profile["profile"][1]["statistics"]
    assert profile["sha256"] == digest(data.encode())
    assert Q(column["sum"]) == sum(scaled) and Q(column["mean"]) == statistics.mean(scaled)
    # Transfer the exact aggregate into a second engine without binary64 coercion.
    assert case(f"transfer/{i:02}", "standard", "eval", f"({column['mean']})*{len(values)}") == sum(scaled)
    for name, shift, order in [(label, 0, values), (mirror, 10**16, values[::-1])]:
        observations = [str(D(shift) + D(x)/100) for x in order]
        stats = result(case(name, "statistics", "descriptive", {"values": observations}))["exact"]
        assert Q(stats["mean"]) == statistics.mean(scaled) + shift
        assert Q(stats["median"]) == statistics.median(scaled) + shift
        assert Q(stats["variance"]) == statistics.variance(scaled)

    for name, sequence in [(label, values), (mirror, values[::-1])]:
        request = dict(model="historical_risk", losses=sequence, risk_level="0.875")
        risk = result(case(name, "simulation", "monte_carlo", request))["loss_risk"]
        losses = sorted(sequence, reverse=True)
        count = Q(len(losses), 8)
        whole = math.floor(count)
        shortfall = (sum(losses[:whole]) + (count-whole)*losses[whole]) / count
        near(risk["expected_shortfall"], shortfall)
        assert risk["value_at_risk"] == losses[whole]

    rate = D(10)**(-1 - 6*i)
    exp = result(case(label, "probability", "distribution",
                      dict(distribution="exponential", parameters={"rate": str(rate)}, x=1)))
    poisson = result(case(mirror, "probability", "distribution",
                          dict(distribution="poisson", parameters={"lambda": str(rate)}, x=0)))
    # Decimal cancellation at rate=1e-91 still leaves nine digits at precision 100.
    # Use the alternating series for a full-precision independent reference.
    term, cumulative = rate, rate
    for k in range(2, 42):
        term *= -rate / k
        cumulative += term
    near(exp["point"]["cdf"], float(cumulative))
    near(poisson["point"]["survival"], float(cumulative))

    square = rng.choice([2, 3, 5, 6, 7, 8])
    proof = case(label, "optimization", "bisection", f"x^2-{square}", dict(lower="0", upper="4"))
    optimum = result(proof)
    assert proof["error_bound"] is None and optimum["status"] == "converged"
    near(optimum["point"][0], math.sqrt(square), relative=1e-9)
    assert abs(optimum["point"][0]**2-square) < 1e-9
    slope, intercept = rng.randint(1, 10), rng.randint(1, 4)
    graph = result(case(label, "graph-lab", "explicit", dict(expressions=[f"{slope}*x-{intercept}"]),
                        dict(samples=24, find_roots=True)))
    assert len(graph["roots"]) == 1 and graph["roots"][0][0] == 0
    near(graph["roots"][0][1], intercept/slope, relative=1e-8)
    for x, y in graph["series"][0]["points"]:
        near(y, slope*x-intercept, absolute=1e-12)


def boundaries(case):
    for k in [2, 3, 5, 7, 11]:
        flows = {"flows": ["-1", "0", str(k)]}
        proof = case(f"certificate/{k}", "financial", "irr", flows, BRL)
        solved = result(proof)
        assert solved["status"] == "solved" and len(solved["roots"]) == 1
        root = solved["roots"][0]
        lower, upper = Q(root["lower_exact"]), Q(root["upper_exact"])
        assert -1 < lower < upper and (1+lower)**2 < k < (1+upper)**2
        assert upper-lower < Q(1, 10**10) and lower <= Q(root["rate"]) <= upper

    gap = {"from": "America/New_York", "to": "UTC", "disambiguation": "reject"}
    case("boundary/gap", "date-time", "timezone", "2026-03-08T02:30:00", gap, error="nonexistent_local_time")
    fold = "2026-11-01T01:30:00"
    case("boundary/fold", "date-time", "timezone", fold, gap, error="ambiguous_local_time")
    for mode, hour in (("earlier", 5), ("later", 6)):
        zone = case("boundary/"+mode, "date-time", "timezone", fold, {**gap, "disambiguation": mode})
        assert fields(zone)["utc"] == f"2026-11-01T0{hour}:30:00Z"
    case("boundary/century", "date-time", "calendar", "1900-02-29", error="invalid_input")
    case("boundary/overflow", "date-time", "period", "9999-12-31", {"days": "1"}, error="domain")
    case("boundary/zero", "standard", "eval", "1/0", error="division_by_zero")
    case("boundary/pole", "scientific", "evaluate", "tan(90°)", error="domain")
    case("boundary/near-domain", "scientific", "evaluate", "asin(1.00000000000000000000001)", error="domain")
    case("boundary/singularity", "calculus", "integral", "1/x", {"lower": "-1", "upper": "1"}, error="domain")
    case("boundary/absolute-zero", "converter", "convert", "-459.67000000000000000001",
         {"from": "degF", "to": "K"}, error="domain")
    case("boundary/dimension", "converter", "convert", "3", {"from": "kg", "to": "s"}, error="domain")
    pole = result(case("boundary/pole", "optimization", "bisection", "1/(x-0.3)", dict(lower="0", upper="1")))
    assert pole["status"] == "inconclusive" and pole["reason"] == "domain_continuity_unresolved"
    quad = case("boundary/quadrature", "calculus", "numerical_integral", "exp(x)", dict(lower="0", upper="1"))
    near(float(quad["result"]), math.expm1(1), relative=1e-8)
    assert quad["error_bound"] is None and any("uncertified" in item for item in quad["constraints"])
    recipe = dict(model="random_walk", samples=200, seed="18446744073709551615", steps=10, sd=1)
    a = case("boundary/seed", "simulation", "monte_carlo", recipe)
    b = case("metamorphic/repeat", "simulation", "monte_carlo", recipe)
    assert a == b and result(a)["samples"] == 200


def decimal_boundaries(case):
    """Generalized inverses at exact rational jumps, decimal widths and complements."""
    def binomial(n, p, k):
        return sum(math.comb(n, i) * p**i * (1-p)**(n-i) for i in range(k + 1))

    # The calls deliberately contain raw JSON numbers, including multiple
    # decimals that have the same binary64 representation as a CDF jump.
    jumps = [
        ("bernoulli", {"p": .1}, 0, Q(9, 10)),
        ("bernoulli", {"p": .2}, 0, Q(4, 5)),
        ("bernoulli", {"p": .5}, 0, Q(1, 2)),
        ("binomial", {"p": .1, "n": 2}, 0, binomial(2, Q(1, 10), 0)),
        ("binomial", {"p": .1, "n": 2}, 1, binomial(2, Q(1, 10), 1)),
        ("binomial", {"p": .7, "n": 9}, 5, binomial(9, Q(7, 10), 5)),
        ("binomial", {"p": .5, "n": 31}, 15, Q(1, 2)),
        ("geometric", {"p": .2}, 3, 1 - Q(4, 5)**3),
        ("negative_binomial", {"p": .2, "r": 2}, 1, Q(1, 5)**2 * (1 + 2*Q(4, 5))),
        ("hypergeometric", {"population": 10, "draws": 1, "successes": 1}, 0, Q(9, 10)),
        ("discrete_uniform", {"minimum": 1, "maximum": 10}, 9, Q(9, 10)),
        ("discrete_uniform", {"minimum": -2, "maximum": 1}, -1, Q(1, 2)),
    ]
    for i, (law, params, x, cdf) in enumerate(jumps):
        threshold = D(cdf.numerator) / cdf.denominator
        assert Q(threshold) == cdf
        for side, label in [(-1, "below"), (0, "equal"), (1, "above")]:
            q = threshold + side * D("1e-20")
            payload = encode(dict(distribution=law, parameters=params, x=x))
            payload = payload[:-1] + ',"probability":' + str(q) + '}'
            output = result(case(f"decimal-jump/{i:02}-{law}-{label}", "probability", "distribution", payload))
            near(output["point"]["cdf"], float(cdf))
            assert output["quantile"]["value"] == x + (side > 0), (payload, output)

    def distribution(law, params, **kwargs):
        return result(case("decimal-width/"+law, "probability", "distribution",
                           dict(distribution=law, parameters=params, **kwargs)))

    width = D("1.2e-16")
    interval = dict(lower=1, upper=str(1 + width))
    uniform = distribution("uniform", dict(minimum=1, maximum="1.0000000000000002"), **interval)
    near(uniform["interval"]["probability"], float(width / D("2e-16")))
    near(uniform["variance"], float(D("2e-16")**2 / 12))
    normal = distribution("normal", dict(mean=1, sd="1e-15"), **interval)
    near(normal["interval"]["probability"], math.erf(float(width / D("1e-15")) / math.sqrt(2)) / 2)
    cauchy = distribution("student_t", dict(df=1), lower=0, upper="1e-20")
    near(cauchy["interval"]["probability"], math.atan(1e-20) / math.pi)
    for exponent in (16, 20):
        target = 1 - D(10)**(-exponent)
        payload = dict(distribution="exponential", parameters={"rate": 1}, probability=str(target))
        output = result(case(f"decimal-complement/exponential-{exponent}", "probability", "distribution", payload))
        near(output["quantile"]["value"], float(-(1-target).ln()))
    for law, params, power in [("uniform", dict(minimum=0, maximum=1), 1),
                               ("beta", dict(alpha=1, beta=1), 1), ("beta", dict(alpha=2, beta=1), 2)]:
        x = 1 - D("1e-20")
        payload = dict(distribution=law, parameters=params, x=str(x), lower=str(x), upper=2)
        output = result(case(f"decimal-complement/{law}-{power}", "probability", "distribution", payload))
        near(output["point"]["survival"], float(1-x**power))
        near(output["interval"]["probability"], float(1-x**power))
    for i, joint in enumerate(("0.25", "0.2500000000000002", "0.2499999999999999999")):
        output = result(case(f"decimal-independence/{i}", "probability", "events",
                             dict(p_a=.5, p_b=.5, p_ab=joint)))
        assert output["independent"] is (Q(joint) == Q(1, 4))


def lognormal_boundaries(case):
    # The Rust engine uses an integer series. Python Decimal.ln and exp
    # retain enough guard digits for the smallest permitted sd squared.
    with localcontext() as context:
        context.prec = 270
        tiny = D("1e-20")
        for i, (x, mean, sd) in enumerate([
            (D("1.00000000000000004"), D(0), tiny),
            (1 + tiny, D(0), tiny),
            (1 - tiny, D(0), tiny),
            (D(1), D(0), D("1e-10")),
            (D(1), D(0), D("1e-100")),
            (D(2), D(2).ln().quantize(D("1e-70")), D("1e-70")),
            (D("0.125"), D("0.125").ln().quantize(D("1e-70")), D("1e-70")),
        ]):
            params = dict(log_mean=str(mean), log_sd=str(sd))
            payload = dict(distribution="lognormal", parameters=params, x=str(x))
            output = result(case(f"lognormal/point-{i}", "probability", "distribution", payload))
            z = (x.ln() - mean) / sd
            near(output["point"]["cdf"], math.erfc(-float(z) / math.sqrt(2)) / 2)
            near(output["point"]["survival"], math.erfc(float(z) / math.sqrt(2)) / 2)
            near(output["point"]["density"], float((-z*z/2).exp() / (x*sd)) / math.sqrt(math.tau))
            near(output["mean"], float((mean + sd*sd/2).exp()))
            near(output["variance"], float(((sd*sd).exp()-1) * (2*mean + sd*sd).exp()))
        for i, (low, high, sd) in enumerate([
            (D("0.5"), D(2), D(1)),
            (D(1), D("1.00000000000000012"), D("1e-15")),
            (D(-1), D(1), D(1)),
            (D(-1), D(0), D(1)),
        ]):
            params = dict(log_mean=0, log_sd=str(sd))
            payload = dict(distribution="lognormal", parameters=params, lower=str(low), upper=str(high))
            output = result(case(f"lognormal/interval-{i}", "probability", "distribution", payload))

            def cdf(x):
                return (1 + math.erf(float(x.ln()/sd) / math.sqrt(2))) / 2 if x > 0 else 0

            near(output["interval"]["probability"], cdf(high) - cdf(low))
    payload = dict(distribution="lognormal", parameters=dict(log_mean=0, log_sd="1e-20"),
                   sample_count=2, seed=1)
    case("lognormal/sample-resolution", "probability", "distribution", payload, error="limit")
    for i, (law, parameters, x) in enumerate([
        ("gamma", dict(shape="1.000000000000000001", rate=2), 0),
        ("weibull", dict(shape="0.999999999999999999", scale=1), 0),
        ("beta", dict(alpha="1.00000000000000001", beta=1), 0),
        ("beta", dict(alpha=1, beta="0.99999999999999999"), 1),
        ("student_t", dict(df="1.00000000000000001"), 1),
        ("student_t", dict(df="2.00000000000000001"), 1),
        ("fisher_f", dict(df1="2.00000000000000001", df2=5), 0),
        ("fisher_f", dict(df1=2, df2="2.00000000000000001"), 1),
        ("fisher_f", dict(df1=2, df2="4.00000000000000001"), 1),
    ]):
        payload = dict(distribution=law, parameters=parameters, x=x)
        case(f"decimal-pole/{i}-{law}", "probability", "distribution", payload, error="limit")


def historical_decimals(case):
    # Source observations with the same binary64 value must stay distinct.
    # Include both JSON numbers and quoted decimal/exponent spellings.
    for i, (observations, threshold) in enumerate([
        ('[1,1]', '"1.000000000000000001"'),
        ('["0.99999999999999999999",1]', '1'),
        ('[1,1.000000000000000001]', '1.000000000000000001'),
        ('[-1,-1.000000000000000001,-0.99999999999999999999]', '-1'),
        ('["0.0001",1e-4,0.000099999999999999999]', '1e-4'),
        ('[-1,1.000000000000000001]', '0.0'),
    ]):
        losses = [Q(x) for x in json.loads(observations, parse_float=str)]
        token = threshold.strip('"')
        count = sum(x >= Q(token) for x in losses)
        payload = ('{"model":"historical_risk","risk_level":0.5,"losses":'
                   + observations + ',"threshold":' + threshold + '}')
        output = result(case(f"decimal-history/{i}", "simulation", "monte_carlo", payload))
        event = output["event"]
        assert event["count"] == count and event["threshold_exact"] == token, output
        assert event["confidence_interval"] is None
        near(event["probability"], count / len(losses))
        near(output["mean"], float(statistics.mean(losses)))
        near(output["variance"], float(statistics.variance(losses)))
        near(output["quantiles"]["p50"], float(statistics.median(losses)))
        near(output["loss_risk"]["value_at_risk"], float(statistics.median_low(losses)))
        tail = sorted(losses, reverse=True)
        n = Q(len(tail), 2)
        k = math.floor(n)
        near(output["loss_risk"]["expected_shortfall"], float((sum(tail[:k]) + (n-k)*tail[k])/n))
    for i, level in enumerate(("0.49999999999999999", "0.99990000000000001")):
        case(f"decimal-history/level-{i}", "simulation", "monte_carlo",
             dict(model="historical_risk", losses=[1, 2], confidence_level=level), error="domain")


def bounded_fuzz(case, rng):
    # Grammar-generated rational trees, then a single invalid code-point mutation.
    # Python computes each expected Fraction while constructing the syntax tree.
    def tree(depth):
        if depth == 0:
            n = rng.randint(1, 9999)
            return str(n), Q(n)
        left, x = tree(depth-1)
        right, y = tree(depth-1)
        operator = rng.choice("+-*/" if y else "+-*")
        expected = {"+": Q.__add__, "-": Q.__sub__, "*": Q.__mul__, "/": Q.__truediv__}[operator](x, y)
        return f"({left}{operator}{right})", expected

    for i in range(64):
        expression, expected = tree(rng.randint(1, 4))
        assert case(f"fuzz-valid/{i:02}", "standard", "eval", expression) == expected
        index = rng.randrange(len(expression)+1)
        mutant = expression[:index] + "@" + expression[index:]
        case(f"fuzz-invalid/{i:02}", "standard", "eval", mutant, error="invalid_character")
        # A malformed nested numerical token must not choose between duplicate parameters.
        value = f"{rng.randrange(1, 10)}e-{rng.randrange(1, 90)}"
        duplicate = '{"distribution":"poisson","parameters":{"lambda":' + value + ',"lambda":0}}'
        case(f"fuzz-invalid/{i:02}", "probability", "distribution", duplicate, error="invalid_input")


def main():
    if not __debug__:
        raise RuntimeError("Python assertions are required")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    parser.add_argument("--baseline", type=Path, help="Optional archived 0.9.1 executable")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--vectors", type=Path, required=True, help="Private inputs for parity.mjs")
    args = parser.parse_args()
    suite = Suite(args.cli)
    baseline = args.baseline.resolve(strict=True) if args.baseline else None
    if baseline:
        assert subprocess.check_output([baseline, "--version"], text=True).strip() == "dars 0.9.1"
    rng = random.Random(SEED)
    regressions(suite, baseline)
    boundaries(suite.case)
    decimal_boundaries(suite.case)
    historical_decimals(suite.case)
    lognormal_boundaries(suite.case)
    for i in range(ROUNDS):
        algebra_and_units(suite.case, rng, i)
        dates_and_finance(suite.case, rng, i)
        inference(suite.case, rng, i)
    bounded_fuzz(suite.case, rng)
    assert len(suite.counts) == 22, suite.counts
    source = hashlib.sha256()
    for path in sorted(Path("crates").glob("*/src/**/*.rs")):
        source.update(path.as_posix().encode() + b"\0" + path.read_bytes().replace(b"\r\n", b"\n") + b"\0")
    vectors = encode(suite.vectors).encode()
    report = {
        "commit": git("rev-parse", "HEAD"),
        "sources_modified_since_commit": bool(git("status", "--porcelain", "--", "crates", "Cargo.lock", "scripts/objective-08/math")),
        "rust_sources_lf_sha256": source.hexdigest(),
        "runner_lf_sha256": digest(Path(__file__).read_bytes().replace(b"\r\n", b"\n")),
        "cli_version": subprocess.check_output([suite.exe, "--version"], text=True).strip(),
        "cli_sha256": digest(suite.exe.read_bytes()),
        "baseline_sha256": digest(baseline.read_bytes()) if baseline else None,
        "environment": {"os": platform.system(), "architecture": platform.machine(), "python": platform.python_version()},
        "seed": SEED, "rounds": ROUNDS, "passed": len(suite.vectors),
        "modules": dict(sorted(suite.counts.items())), "groups": dict(sorted(suite.groups.items())),
        "regressions": suite.regressions, "vectors_sha256": digest(vectors),
        "case_ids": list(suite.vectors),
    }
    for path in (args.vectors, args.out):
        path.parent.mkdir(parents=True, exist_ok=True)
    args.vectors.write_bytes(vectors)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Passed {report['passed']} deterministic requests across {len(suite.counts)} native modules.")


if __name__ == "__main__":
    main()
