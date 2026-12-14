//! Decimal requests retain endpoints and probabilities until differences and
//! discrete comparisons are resolved. Sampling keeps its separate binary path.
use super::{Checked, Law, MathError, Model, Sampling, Scalar, discrete_tail, required};
use num_bigint::BigInt;
use num_rational::BigRational as Q;
use num_traits::{One, ToPrimitive, Zero};
use statrs::distribution::{Beta, Continuous};
use std::collections::BTreeMap;

fn rounded(q: &Q) -> Checked<f64> {
    q.to_f64()
        .filter(|x| x.is_finite() && (*x != 0.0 || q.is_zero()))
        .ok_or(MathError::Limit)
}

fn normal_tail(z: f64, upper: bool) -> f64 {
    let u = if upper { z } else { -z };
    0.5 * libm::erfc(u * std::f64::consts::FRAC_1_SQRT_2)
}

fn normal_density(z: f64) -> f64 {
    libm::exp(-0.5 * z * z) / libm::sqrt(2.0 * std::f64::consts::PI)
}

// Retain the offset from the log mean even when the submitted decimal
// rounds to 1. For 1 <= m <= 2, ln(m) = 2 atanh((m-1)/(m+1)).
// The ratio is at most 1/3. At 512 fractional bits, 180 odd terms
// suffice. The input range needs at most 333 binary shifts, and the
// smallest allowed standard deviation is 1e-100.
fn scaled_log(x: &Q) -> Q {
    let unit = BigInt::one() << 512usize;
    let series = |n: &BigInt, d: &BigInt| {
        let mut term = ((n - d) * &unit) / (n + d);
        let square = (&term * &term) >> 512usize;
        let mut sum = BigInt::zero();
        for k in 0..180 {
            if term.is_zero() {
                break;
            }
            sum += &term / (2 * k + 1);
            term = (term * &square) >> 512usize;
        }
        sum * 2
    };
    let (mut n, mut d) = (x.numer().clone(), x.denom().clone());
    let mut e: i32 = 0;
    while n < d {
        n <<= 1;
        e -= 1;
    }
    while n >= (&d << 1usize) {
        d <<= 1;
        e += 1;
    }
    let mut sum = series(&n, &d);
    if e != 0 {
        sum += series(&BigInt::from(2), &BigInt::one()) * e;
    }
    Q::new(sum, unit)
}

pub(super) struct DecimalQuery<'a> {
    model: &'a Model,
    parameters: &'a BTreeMap<String, Scalar>,
}

impl<'a> DecimalQuery<'a> {
    pub(super) fn new(model: &'a Model, parameters: &'a BTreeMap<String, Scalar>) -> Self {
        Self { model, parameters }
    }

    fn parameter(&self, name: &str) -> Checked<Q> {
        required(self.parameters, name)?.exact()
    }

    pub(super) fn moments(&self) -> Checked<(Option<f64>, Option<f64>)> {
        if let Sampling::Uniform(..) = self.model.sampling {
            let (a, b) = (self.parameter("minimum")?, self.parameter("maximum")?);
            let width = &b - &a;
            let center = (a + b) / BigInt::from(2);
            return Ok((
                Some(rounded(&center)?),
                Some(rounded(&(width.pow(2) / BigInt::from(12)))?),
            ));
        }
        Ok(self.model.moments())
    }

    /// Density or mass, lower and upper tails.
    pub(super) fn point(&self, raw: &Scalar, x: f64) -> Checked<(f64, f64, f64)> {
        match self.model.sampling {
            Sampling::Uniform(..) => {
                let (a, b) = (self.parameter("minimum")?, self.parameter("maximum")?);
                let width = &b - &a;
                let value = raw.exact()?;
                let density = if value >= a && value <= b {
                    rounded(&width.recip())?
                } else {
                    0.0
                };
                let clipped = value.clamp(a.clone(), b.clone());
                Ok((
                    density,
                    rounded(&((&clipped - a) / &width))?,
                    rounded(&((b - clipped) / width))?,
                ))
            }
            Sampling::Normal { sd, .. } => {
                let z =
                    rounded(&((raw.exact()? - self.parameter("mean")?) / self.parameter("sd")?))?;
                Ok((
                    normal_density(z) / sd,
                    normal_tail(z, false),
                    normal_tail(z, true),
                ))
            }
            Sampling::LogNormal { sd, .. } => {
                if x <= 0.0 {
                    return Ok((0.0, 0.0, 1.0));
                }
                let z = rounded(
                    &((scaled_log(&raw.exact()?) - self.parameter("log_mean")?)
                        / self.parameter("log_sd")?),
                )?;
                let density = libm::exp(
                    -0.5 * z * z
                        - libm::log(x)
                        - libm::log(sd)
                        - 0.5 * libm::log(std::f64::consts::TAU),
                );
                Ok((density, normal_tail(z, false), normal_tail(z, true)))
            }
            Sampling::Beta(a, b) => {
                let v = raw.exact()?;
                if v < Q::zero() {
                    return Ok((0.0, 0.0, 1.0));
                }
                if v > Q::one() {
                    return Ok((0.0, 1.0, 0.0));
                }
                let complement = rounded(&(Q::one() - &v))?;
                if a == 1.0 && b == 1.0 {
                    return Ok((1.0, x, complement));
                }
                let (cdf, sf) = discrete_tail::beta_tails(a, b, x, complement)?;
                // Reflect around 1/2 so an interior x rounded to 1 does not
                // acquire the singularity or zero density of the endpoint.
                let density = if x > 0.5 {
                    Beta::new(b, a)
                        .map_err(|_| MathError::Domain)?
                        .pdf(complement)
                } else {
                    self.model.density(x)
                };
                Ok((density, cdf, sf))
            }
            Sampling::Bernoulli(_) if (0.0..1.0).contains(&x) => {
                let p = self.parameter("p")?;
                let q = rounded(&(Q::one() - &p))?;
                Ok((if x == 0.0 { q } else { 0.0 }, q, rounded(&p)?))
            }
            _ => Ok((
                self.model.density(x),
                self.model.tail(x, false)?,
                self.model.tail(x, true)?,
            )),
        }
    }

    pub(super) fn interval(
        &self,
        lower: &Scalar,
        upper: &Scalar,
        lo: f64,
        hi: f64,
    ) -> Checked<f64> {
        let m = self.model;
        if m.discrete() {
            let before = lo.ceil() - 1.0;
            let left = m.tail(before, false)?;
            return if left > 0.5 {
                Ok(m.tail(before, true)? - m.tail(hi, true)?)
            } else {
                Ok(m.tail(hi, false)? - left)
            };
        }
        if lo == hi {
            return Ok(0.0);
        }
        let (l, h) = (lower.exact()?, upper.exact()?);
        let width = &h - &l;
        match m.sampling {
            Sampling::Uniform(..) => {
                let (a, b) = (self.parameter("minimum")?, self.parameter("maximum")?);
                let overlap = (h.min(b.clone()) - l.max(a.clone())).max(Q::zero());
                return rounded(&(overlap / (b - a)));
            }
            Sampling::Exponential(rate) => {
                let left = l.max(Q::zero());
                let span = (&h - &left).max(Q::zero());
                return Ok(
                    libm::exp(-rate * rounded(&left)?) * -libm::expm1(-rate * rounded(&span)?)
                );
            }
            Sampling::Normal { .. } | Sampling::LogNormal { .. } => {
                let (left, right) = if matches!(m.sampling, Sampling::LogNormal { .. }) {
                    if h <= Q::zero() {
                        return Ok(0.0);
                    }
                    let (mean, sd) = (self.parameter("log_mean")?, self.parameter("log_sd")?);
                    let right = (scaled_log(&h) - &mean) / &sd;
                    if l <= Q::zero() {
                        return Ok(normal_tail(rounded(&right)?, false));
                    }
                    ((scaled_log(&l) - mean) / sd, right)
                } else {
                    let (mean, sd) = (self.parameter("mean")?, self.parameter("sd")?);
                    ((&l - &mean) / &sd, (&h - mean) / sd)
                };
                let width = rounded(&(&right - &left))?;
                let z = rounded(&((&left + &right) / BigInt::from(2)))?;
                if width * (1.0 + z.abs()) <= 1e-4 {
                    // Midpoint density integral through second order. The
                    // relative remainder is O((width * (1+|z|))^4).
                    if z.abs() > 40.0 {
                        return Err(MathError::Limit);
                    }
                    let correction = (z * z - 1.0) * width * width / 24.0;
                    let mass = width * normal_density(z) * (1.0 + correction);
                    return (mass > 0.0).then_some(mass).ok_or(MathError::Limit);
                }
                let (a, b) = (rounded(&left)?, rounded(&right)?);
                let mass = if a > 0.0 {
                    normal_tail(a, true) - normal_tail(b, true)
                } else {
                    normal_tail(b, false) - normal_tail(a, false)
                };
                return (mass > 0.0).then_some(mass).ok_or(MathError::Limit);
            }
            Sampling::Student(1.0) => {
                // atan(hi)-atan(lo) with quadrant and narrow width preserved.
                return Ok(libm::atan2(rounded(&width)?, rounded(&(Q::one() + l * h))?)
                    / std::f64::consts::PI);
            }
            Sampling::Student(df) => {
                let w = rounded(&width)?;
                let z = lo.midpoint(hi);
                let denom = df + z * z;
                if (df + 1.0) * w <= 1e-4 * libm::sqrt(denom) {
                    let curvature = (df + 1.0) / denom * ((df + 2.0) * z * z - df) / denom;
                    let mass = w * m.density(z) * (1.0 + curvature * w * w / 24.0);
                    return (mass > 0.0 && mass.is_finite())
                        .then_some(mass)
                        .ok_or(MathError::Limit);
                }
            }
            Sampling::Beta(1.0, 1.0) => {
                return rounded(&(h.min(Q::one()) - l.max(Q::zero())).max(Q::zero()));
            }
            _ => {}
        }
        let (min, max) = m.bounds();
        let above = if matches!(m.sampling, Sampling::Beta(..)) {
            l >= Q::one()
        } else {
            lo >= max
        };
        if hi <= min || above {
            return Ok(0.0);
        }
        // Decline an ill-conditioned subtraction when there is no direct
        // interval formula. Both a lost width and a lost tail are ambiguous.
        if ((hi - lo) / rounded(&width)? - 1.0).abs() > 1e-8 {
            return Err(MathError::Limit);
        }
        let tails = |raw: &Scalar, x: f64| -> Checked<(f64, f64)> {
            if matches!(m.sampling, Sampling::Beta(..)) {
                let (_, cdf, sf) = self.point(raw, x)?;
                Ok((cdf, sf))
            } else {
                Ok((m.tail(x, false)?, m.tail(x, true)?))
            }
        };
        let (cdf_a, sf_a) = tails(lower, lo)?;
        let (cdf_b, sf_b) = tails(upper, hi)?;
        let (a, b) = if cdf_a > 0.5 {
            (sf_a, sf_b)
        } else {
            (cdf_b, cdf_a)
        };
        if a - b <= 1e-8 * a {
            return Err(MathError::Limit);
        }
        Ok(a - b)
    }

    pub(super) fn quantile(&self, q: &Q) -> Checked<f64> {
        let upper = q + q > Q::one();
        let target = if upper {
            rounded(&(Q::one() - q))?
        } else {
            rounded(q)?
        };
        match self.model.sampling {
            Sampling::Bernoulli(_) => return Ok(f64::from(*q > Q::one() - self.parameter("p")?)),
            Sampling::Exponential(rate) if target > 0.0 => {
                let log = if upper {
                    libm::log(target)
                } else {
                    libm::log1p(-target)
                };
                return Ok(-log / rate);
            }
            Sampling::Uniform(..) => {
                let a = self.parameter("minimum")?;
                return rounded(&(&a + (self.parameter("maximum")? - &a) * q));
            }
            _ => {}
        }
        if !self.model.discrete() && target == 0.5 && q + q != Q::one() {
            return Err(MathError::Limit);
        }
        if let Law::Integer { lo, hi } = self.model.law {
            let rank = (q * BigInt::from(hi - lo + 1))
                .ceil()
                .to_integer()
                .to_i64()
                .ok_or(MathError::Limit)?;
            return Ok((lo + rank.max(1) - 1) as f64);
        }
        self.model.search_quantile(upper, target, Some((self, q)))
    }

    /// Resolve a discrete boundary exactly or signal insufficient resolution.
    pub(super) fn reached(&self, x: i64, q: &Q) -> Checked<bool> {
        let k = u64::try_from(x).map_err(|_| MathError::Limit)?;
        match self.model.sampling {
            Sampling::Binomial { n, .. } => binomial_reached(n, &self.parameter("p")?, k, q),
            Sampling::Geometric(_) => {
                let miss = Q::one() - self.parameter("p")?;
                bounded_power(k, &miss)?;
                Ok(miss.pow(k as i32) <= Q::one() - q)
            }
            Sampling::NegativeBinomial { .. } => {
                let r = self.parameter("r")?;
                if !r.is_integer() {
                    return Err(MathError::Limit);
                }
                let r = r.to_integer().to_u64().ok_or(MathError::Limit)?;
                // At most k failures before the r-th success.
                binomial_reached(k + r, &(Q::one() - self.parameter("p")?), k, q)
            }
            Sampling::Hypergeometric {
                population,
                successes,
                draws,
            } => {
                let first = draws.saturating_sub(population - successes);
                let mut term =
                    choose(successes, first) * choose(population - successes, draws - first);
                let mut sum = term.clone();
                for i in first..k {
                    term = term * (successes - i) * (draws - i)
                        / ((i + 1) * (population - successes + i + 1 - draws));
                    sum += &term;
                }
                Ok(sum * q.denom() >= choose(population, draws) * q.numer())
            }
            _ => Err(MathError::Limit),
        }
    }
}

fn choose(n: u64, k: u64) -> BigInt {
    let k = k.min(n - k);
    (1..=k).fold(BigInt::one(), |value, i| value * (n - k + i) / i)
}

fn bounded_power(n: u64, p: &Q) -> Checked<()> {
    if n > 1024 || p.denom().bits().saturating_mul(n) > 65536 {
        return Err(MathError::Limit);
    }
    Ok(())
}

fn binomial_reached(n: u64, p: &Q, k: u64, q: &Q) -> Checked<bool> {
    if k >= n {
        return Ok(true);
    }
    if p + p == Q::one() && 2 * k + 1 == n {
        return Ok(q + q <= Q::one());
    }
    bounded_power(n, p)?;
    // Common denominator d^n, numerator terms C(n,i) a^i (d-a)^(n-i).
    let a = p.numer();
    let d = p.denom();
    let b = d - a;
    let mut term = b.pow(n as u32);
    let mut sum = term.clone();
    for i in 0..k {
        term = term * (n - i) * a / ((i + 1) * &b);
        sum += &term;
    }
    Ok(sum * q.denom() >= d.pow(n as u32) * q.numer())
}
