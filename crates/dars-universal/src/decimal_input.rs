//! Bound decimal work before building a power of ten. The caller caps source bytes.
use crate::MathError;
use num_bigint::BigInt;
use num_rational::BigRational;
use num_traits::Signed;

pub(super) fn decimal(
    source: &str,
    digits: usize,
    exponent_limit: u32,
) -> Result<BigRational, MathError> {
    let negative = source.starts_with('-');
    let text = source.strip_prefix(['+', '-']).unwrap_or(source);
    let (body, exponent) = if let Some((body, exponent)) = text.split_once(['e', 'E']) {
        if exponent.is_empty()
            || !exponent
                .trim_start_matches(['+', '-'])
                .bytes()
                .all(|b| b.is_ascii_digit())
        {
            return Err(MathError::InvalidInput);
        }
        (body, exponent.parse::<i32>().map_err(|_| MathError::Limit)?)
    } else {
        (text, 0)
    };
    let (whole, fraction) = body.split_once('.').unwrap_or((body, ""));
    let count = whole.len() + fraction.len();
    if count == 0
        || !whole
            .bytes()
            .chain(fraction.bytes())
            .all(|b| b.is_ascii_digit())
    {
        return Err(MathError::InvalidInput);
    }
    if count > digits || exponent.unsigned_abs() > exponent_limit {
        return Err(MathError::Limit);
    }
    let numerator = BigInt::parse_bytes(format!("{whole}{fraction}").as_bytes(), 10)
        .ok_or(MathError::InvalidInput)?;
    let signed = if negative { -numerator } else { numerator };
    let power = exponent - fraction.len() as i32;
    let factor = BigInt::from(10).pow(power.unsigned_abs());
    let value = if power < 0 {
        BigRational::new(signed, factor)
    } else {
        BigRational::from_integer(signed * factor)
    };
    if value.abs() > BigRational::from_integer(BigInt::from(10).pow(100)) {
        return Err(MathError::Limit);
    }
    Ok(value)
}
