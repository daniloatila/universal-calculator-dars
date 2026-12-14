"""Exercise decimal and numerical boundaries through the instrumented release CLI."""

import argparse
import math
from decimal import Decimal as D
from fractions import Fraction
from pathlib import Path

from audit import (Suite, decimal_boundaries, historical_decimals, lognormal_boundaries,
                   near, regressions, result)


def probability(case):
    def law(name, distribution, parameters, *, error=None, **fields):
        payload = dict(distribution=distribution, parameters=parameters, **fields)
        proof = case("tails/"+name, "probability", "distribution", payload, error=error)
        if error is None:
            return result(proof)

    # On t(2), F(x) = (1 + x / sqrt(x²+2))/2. Subtract in Decimal because
    # the interval is smaller than the spacing of binary64 CDF values.
    def t2(x):
        return (1 + x / (x*x + 2).sqrt()) / 2

    for i, (a, b) in enumerate([(D(0), D("1e-20")), (D(1), D("1.00000000000000012"))]):
        out = law(f"t2-{i}", "student_t", dict(df=2), lower=str(a), upper=str(b))
        near(out["interval"]["probability"], float(t2(b) - t2(a)))
    for sign, tail in [(-1, "cdf"), (1, "survival")]:
        out = law("cauchy-"+tail, "student_t", dict(df=1), x=sign*10**15)
        near(out["point"][tail], math.atan(1e-15) / math.pi)

    # At the gamma and Weibull origin, a shape below one gives a pole.
    # At one the finite limiting density is the exponential rate.
    for name, params in [("gamma", dict(rate=2)), ("weibull", dict(scale="0.5"))]:
        for shape, density in [("0.5", None), ("1", 2), ("1.5", 0)]:
            out = law(f"{name}-edge-{shape}", name, dict(shape=shape, **params), x=0)
            assert out["point"]["density"] == density
            assert ("density" in out["undefined"]) == (density is None)
    out = law("fisher-edge", "fisher_f", dict(df1=2, df2=5), x=0)
    assert out["point"]["density"] == 1

    # The hypergeometric support starts at 3. Exact ratios of combinations
    # distinguish neighboring targets at the second jump (F(4) = 7/9).
    ways = sum(math.comb(8, k) * math.comb(2, 5-k) for k in (3, 4))
    for i, target in enumerate(("0.77777777777777777", "0.77777777777777778")):
        out = law(f"urn-{i}", "hypergeometric", dict(population=10, successes=8, draws=5),
                  x=4, probability=target)
        near(out["point"]["cdf"], ways / math.comb(10, 5))
        assert out["quantile"]["value"] == (4 if D(target)*math.comb(10, 5) <= ways else 5)

    for distribution, parameters in [
        ("beta", dict(alpha=2, beta=3)),
        ("uniform", dict(minimum=0, maximum=1)),
        ("lognormal", dict(log_mean=0, log_sd=1)),
    ]:
        out = law(distribution+"-below", distribution, parameters, x=-1, lower=-2, upper=-1)
        assert out["point"] == dict(x=-1, density=0, survival=1, cdf=0)
        assert out["interval"]["probability"] == 0
        if distribution != "lognormal":
            out = law(distribution+"-above", distribution, parameters, x=2, lower=2, upper=3)
            assert out["point"] == dict(x=2, density=0, survival=0, cdf=1)
            assert out["interval"]["probability"] == 0

    normal = dict(mean=0, sd=1)
    for name, value, code in [
        ("overlong", "1"+"0"*96, "limit"),
        ("overflow", "1e999", "domain"),
        ("low-magnitude", "1e-101", "limit"),
        ("high-magnitude", "1e101", "limit"),
    ]:
        law("parameter-"+name, "normal", normal, x=value, error=code)
    law("long-seed", "normal", normal, sample_count=1, seed="0"*21, error="invalid_input")
    assert law("same-bound", "normal", normal, lower=2, upper="2.0")["interval"]["probability"] == 0
    out = law("trivial-interval", "beta", dict(alpha=1, beta=1), lower=-2, upper="0.25")
    assert out["interval"]["probability"] == 0.25
    law("far-underflow", "normal", normal, lower=41, upper="41.00000001", error="limit")
    law("unresolved-median", "normal", normal, probability="0.50000000000000001", error="limit")
    law("unresolved-tail", "beta", dict(alpha=1, beta=1), probability="0.99999999999999999999", error="limit")
    law("collapsed-width", "uniform", dict(minimum=1, maximum="1.00000000000000001"), error="limit")
    law("collapsed-parameter", "binomial", dict(n=2, p="0.9999999999999999"), error="limit")
    law("lost-width", "gamma", dict(shape=2, rate=1), lower=1, upper="1.00000000000000012", error="limit")
    # The width 2^-40 is exactly representable, but subtracting two nearly
    # equal gamma CDFs would still lose significant digits.
    law("lost-cdf", "gamma", dict(shape=2, rate=1), lower=1, upper=str(1+D(2)**-40), error="limit")

    # An ambiguous inverse must fail explicitly when no affordable exact
    # tie breaker exists. At k=0 the binomial jump is (1-p)^n.
    for n, p in [(1025, "0.1"), (1000, "0.10000000000000000000000000001")]:
        jump = (1-D(p))**n
        law(f"power-{n}", "binomial", dict(n=n, p=p), probability=f"{jump:.55e}", error="limit")
    law("fractional-shape", "negative_binomial", dict(p="0.25", r="0.5"), probability="0.5", error="limit")
    law("transcendental", "poisson", {"lambda": 1}, probability=str(D(-1).exp())[:65], error="limit")
    for field, options in [("inverse", dict(probability="0.5")), ("sample", dict(sample_count=1, seed=0))]:
        law("geometric-"+field, "geometric", dict(p="1e-50"), **options, error="limit")

    # Degenerate urns terminate sampling early without drawing extra balls.
    out = law("empty-urn", "hypergeometric", dict(population=5, successes=0, draws=4),
              sample_count=4, seed=2, x=0)
    assert out["samples"] == [0]*4 and out["point"]["mass"] == 1
    out = law("right-infinite", "exponential", dict(rate=2), probability=1)
    assert out["quantile"]["value"] is None and out["undefined"]["quantile"] == "infinite_support_endpoint"


def simulation(case):
    # Exercise risk-level validation before normalization and rank arithmetic.
    for i, (token, code) in enumerate([
        ("-0.5", "domain"), ("1", "domain"), ("1e1", "domain"), ("1e", "invalid_input"),
        ("0."+"0"*65, "limit"), ("0."+"9"*32, "limit"), ("9e-33", "limit"),
        ("0.9e-32", "limit"),
    ]):
        case(f"risk/invalid-{i}", "simulation", "monte_carlo",
             dict(model="historical_risk", losses=[0, 1], risk_level=token), error=code)

    # Compare upper-tail integration at and just above an empirical jump.
    for i, token in enumerate(("+5e-1", "0.500000000000000001")):
        out = result(case(f"risk/rank-{i}", "simulation", "monte_carlo",
                          dict(model="historical_risk", losses=[8, 0, 1, 4], risk_level=token)))
        risk = out["loss_risk"]
        assert risk["level_exact"] == token and risk["value_at_risk"] == (1 if i == 0 else 4)
        tail_size = 4 * (1-D(token))
        near(risk["expected_shortfall"], float((8 + (tail_size-1)*4)/tail_size))

    fixed = dict(model="finance", samples=2, seed="0", initial=1, drift=0, volatility=0, steps=1)
    for field in ("drift", "volatility", "shock"):
        case("risk/"+field, "simulation", "monte_carlo", {**fixed, field: "2.000000000000000001"}, error="limit")
    case("risk/nonfinite", "simulation", "monte_carlo", {**fixed, "drift": 2, "steps": 400}, error="limit")
    # The base account stays fixed while the paired shock pushes exp(100)
    # times the initial amount beyond the simulation's 1e140 output limit.
    case("risk/sensitivity", "simulation", "monte_carlo",
         {**fixed, "initial": "1e100", "shock": 2, "steps": 50}, error="limit")
    walk = result(case("risk/walk-scale", "simulation", "monte_carlo",
                       dict(model="random_walk", samples=2, seed=0, steps=2, sd=0, drift="1e100")))
    assert walk["mean"] == 2e100 and walk["variance"] == 0


def optimization(case):
    # Exact endpoints, diagnostic outcomes and one-step iterates exercise
    # the whole CLI path, including options and proof serialization.
    bracket = dict(lower="0", upper="2")

    def solve(operation, expression, options, status, reason):
        label = f"diagnostic/{operation}-{reason}-{expression}"
        out = result(case(label, "optimization", operation, expression, options))
        assert (out["status"], out["reason"]) == (status, reason), (label, out)
        return out

    for expression, x in [("x", 0), ("x-2", 2)]:
        out = solve("bisection", expression, bracket, "converged", "zero_sample")
        assert out["iterations"] == 0 and out["point"] == [x] and out["value"] == 0
    out = solve("secant", "x-2", dict(initial="5", second="2"), "converged", "zero_sample")
    assert out["point"] == [2] and out["iterations"] == 0
    first = dict(initial="1", max_iterations=1)
    # Newton's first iterate for x²-2 from 1 is 3/2. Its residual is 1/4.
    out = solve("newton", "x^2-2", first, "iteration_limit", "maximum_iterations")
    assert out["point"] == [1.5] and out["iterations"] == 1 and out["residual"] == 0.25
    out = solve("minimize_univariate", "x^2", dict(lower="1", upper="3", max_iterations=1),
                "iteration_limit", "maximum_iterations")
    assert out["point"] == [1] and out["value"] == 1
    near(out["residual"], math.sqrt(5) - 1)

    for operation, expr, options, reason in [
        ("hybrid", "x-1", {**bracket, "initial": "3"}, "initial_outside_bracket"),
        ("bisection", "1e16*(x^2-2)", bracket, "floating_point_resolution"),
        # Both methods try x=0 first. A rounded exp(-900) must not turn
        # either strictly nonzero value into a spurious exact root.
        ("bisection", "exp(-900*(1-x*x))*(x-0.25)", dict(lower="-1", upper="1"), "undefined_iterate"),
        ("newton", "-x+exp(-900*(1-x*x))*(x-1)^2", dict(initial="1"), "undefined_iterate"),
        ("secant", "ln(x)", dict(initial="2", second="-1"), "undefined_initial_point"),
        ("newton", "1e-15*x+1", dict(initial="0"), "iterate_outside_numeric_limits"),
        ("newton", "1e16*(x-2)+1", dict(initial="2"), "floating_point_resolution"),
        ("newton", "ln(x)+2", dict(initial="1"), "domain_continuity_unresolved"),
        ("maximize_univariate", "1/(x-1)", bracket, "domain_continuity_unresolved"),
        ("bfgs", "abs(x)+y^2", {}, "undefined_gradient"),
        ("bfgs", "x+y", dict(lower="1", upper="0"), "invalid_bound_interval"),
        ("bfgs", "ln(x)+y^2", {}, "undefined_initial_point"),
    ]:
        solve(operation, expr, options, "inconclusive", reason)


def tables(case):
    for i, (source, config, code) in enumerate([
        ('[{"id":1,"id":2}]', dict(format="json"), "invalid_input"),
        ('[{"id":[1]}]', dict(format="json"), "invalid_input"),
        ('[{"' + "a"*129 + '":1}]', dict(format="json"), "invalid_input"),
        ("x\n1", dict(encoding="utf16le"), "invalid_input"),
        ("x\n1", dict(delimiter=":"), "invalid_input"),
        ("x\n1", dict(steps=[dict(op="select", columns=["x", "x"])]), "invalid_input"),
        ("x\n1", dict(steps=[dict(op="group", by="x", column="x", name="sum", aggregate="sum")]), "domain"),
        ("x\n1", dict(steps=[dict(op="join", column="x", name="v", mode="left", lookup=[["", "a"]])]), "domain"),
        # Lowercasing U+0130 expands each two-byte code point to three UTF-8 bytes.
        ("x\n" + "\u0130"*1500, dict(steps=[dict(op="text", column="x", name="v", transform="lowercase")]), "limit"),
    ]):
        case(f"input-boundary/{i}", "data-lab", "dataset", source, config, error=code)

    # Group Z has no valid numbers. Its mean is null and excluded from the sum.
    groups = dict(types={"v": "decimal"}, steps=[dict(op="group", by="k", column="v", aggregate="mean", name="m")])
    out = result(case("group/missing", "data-lab", "dataset", "k,v\nA,1\nA,2\nZ,\nZ,\n", groups))
    profile = out["profile"][1]
    assert out["rows"] == 2 and profile["origins"]["null"] == 1
    assert profile["statistics"]["sum"] == "3/2"

    # The source fits the byte limit, but 128 decoded records alone
    # exceed the space left by the 32 KiB fixed cost of a 64 KiB budget.
    records = "[" + ",".join(['{"x":1}']*128) + "]"
    case("input-budget/decoded", "data-lab", "dataset", records,
         dict(format="json", resource_budget_bytes=65536), error="resource_budget")
    out = result(case("input-budget/default", "data-lab", "dataset", records, dict(format="json")))
    assert out["rows"] == 128

    # Squaring 10^200 twice is within the 4096-bit budget. The third
    # square exceeds it in both a calculated column and a cross-product.
    powers = [dict(op="calculate", name=f"x{i+1}", left=dict(column=f"x{i}"),
                   operator="multiply", right=dict(column=f"x{i}")) for i in range(3)]
    numeric = dict(types={"x0": "decimal"})
    source = "x0\n1e200\n"
    assert (10**800).bit_length() <= 4096 < (10**1600).bit_length()
    out = result(case("rational-budget/below", "data-lab", "dataset", source, dict(**numeric, steps=powers[:2])))
    assert out["profile"][2]["statistics"]["sum"] == str(10**800)
    for label, settings in [
        ("product", dict(steps=powers)),
        ("cross", dict(steps=powers[:2], analysis={"x": "x2", "y": "x2"})),
    ]:
        case(f"rational-budget/{label}", "data-lab", "dataset", source, {**numeric, **settings}, error="limit")

    # Pairwise coprime denominators make rational sums grow even when
    # every cell and the numerical value of the sum are small.
    primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]
    terms = [Fraction(1, p**int(110/math.log10(p))) for p in primes]
    assert sum(terms[:-1]).denominator.bit_length() <= 4096 < sum(terms).denominator.bit_length()
    partial = "k,v\n" + "".join(f"A,{value}\n" for value in terms[:-1])
    out = result(case("rational-budget/partial", "data-lab", "dataset", partial, groups))
    assert Fraction(out["profile"][1]["statistics"]["mean"]) == sum(terms[:-1]) / (len(terms)-1)
    source = "k,v\n" + "".join(f"A,{value}\n" for value in terms)
    for label, config in [("summary", dict(types=groups["types"])), ("group", groups)]:
        case(f"rational-budget/{label}", "data-lab", "dataset", source, config, error="limit")


def main():
    if not __debug__:
        raise RuntimeError("Python assertions are required")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    suite = Suite(parser.parse_args().cli)
    regressions(suite, None)
    decimal_boundaries(suite.case)
    historical_decimals(suite.case)
    lognormal_boundaries(suite.case)
    probability(suite.case)
    simulation(suite.case)
    optimization(suite.case)
    tables(suite.case)
    print(f"Verified {len(suite.vectors)} additional CLI requests: {dict(suite.counts)}")


if __name__ == "__main__":
    main()
