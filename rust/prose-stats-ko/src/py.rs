//! The pieces of Python's runtime that the port depends on, reproduced exactly:
//! `re` pattern meaning, `str` whitespace and line splitting, code-point slicing,
//! `statistics.mean` / `pstdev`, `round(x, n)`, `repr(float)` and `json.dumps` strings.

use fancy_regex::Regex;

/// Backtracking steps allowed per search (fancy-regex default: 1,000,000).
pub const BACKTRACK_LIMIT: usize = 1_000_000_000;

use crate::lists;

/// Python `str.isspace()`, which is also what `\s` matches in a `str` pattern. The set comes
/// from the exporting Python; Rust's own White_Space lacks U+001C..U+001F.
pub fn is_space(c: char) -> bool {
    lists::python()
        .space
        .iter()
        .any(|&(lo, hi)| (lo..=hi).contains(&c))
}

/// Python `str.strip()` with no argument.
pub fn strip(s: &str) -> &str {
    s.trim_matches(is_space)
}

/// Python `str.splitlines()`.
pub fn splitlines(s: &str) -> Vec<&str> {
    let mut out = Vec::new();
    let mut start = 0;
    let mut it = s.char_indices().peekable();
    while let Some((i, c)) = it.next() {
        let is_break = matches!(
            c,
            '\n' | '\r'
                | '\u{b}'
                | '\u{c}'
                | '\u{1c}'
                | '\u{1d}'
                | '\u{1e}'
                | '\u{85}'
                | '\u{2028}'
                | '\u{2029}'
        );
        if !is_break {
            continue;
        }
        out.push(&s[start..i]);
        start = i + c.len_utf8();
        if c == '\r' && it.peek().map(|&(_, n)| n) == Some('\n') {
            it.next();
            start += 1;
        }
    }
    if start < s.len() {
        out.push(&s[start..]);
    }
    out
}

/// Python `s[:n]` (code points).
pub fn head(s: &str, n: usize) -> &str {
    match s.char_indices().nth(n) {
        Some((i, _)) => &s[..i],
        None => s,
    }
}

/// Python `len(s)` (code points).
pub fn len(s: &str) -> usize {
    s.chars().count()
}

/// Rewrite a Python `re` pattern into fancy-regex syntax with the same meaning.
/// - `\d` `\D` `\s` `\S` become explicit classes of the code points the exporting Python's
///   `re` matches (its Unicode tables, and U+001C..U+001F in `\s`), not Rust's own.
/// - `$` outside a class becomes Python's "end, or before a final newline".
/// - `[`, `&`, `~` inside a class are literal in Python but operators in Rust, so they are escaped.
pub fn translate(pattern: &str) -> String {
    let py = lists::python();
    let mut out = String::with_capacity(pattern.len() + 16);
    let mut in_class = false;
    let mut class_pos = 0; // chars seen since '[' (a leading ']' or '^]' is literal)
    let mut chars = pattern.chars();
    while let Some(c) = chars.next() {
        if c == '\\' {
            let e = chars.next().expect("pattern ends with a lone backslash");
            let class = match e.to_ascii_lowercase() {
                'd' => Some(&py.digit_class),
                's' => Some(&py.space_class),
                _ => None,
            };
            match (class, e.is_ascii_uppercase(), in_class) {
                (Some(body), false, true) => out.push_str(body),
                (Some(body), false, false) => out.push_str(&format!("[{body}]")),
                (Some(body), true, false) => out.push_str(&format!("[^{body}]")),
                (Some(_), true, true) => {
                    panic!("\\{e} inside a character class is not ported: {pattern}")
                }
                (None, _, _) => {
                    out.push('\\');
                    out.push(e);
                }
            }
            class_pos += 1;
            continue;
        }
        if in_class {
            match c {
                ']' if class_pos > 0 => in_class = false,
                '^' if class_pos == 0 => {
                    out.push('^');
                    continue;
                }
                '[' | '&' | '~' => out.push('\\'),
                ']' => out.push('\\'),
                _ => {}
            }
            out.push(c);
            class_pos += 1;
            continue;
        }
        match c {
            '[' => {
                in_class = true;
                class_pos = 0;
                out.push('[');
            }
            '$' => out.push_str(r"(?=\n?\z)"),
            _ => out.push(c),
        }
    }
    assert!(!in_class, "unterminated character class: {pattern}");
    out
}

/// Compile a Python pattern. The patterns come from the exported JSON, so a failure is a build bug.
pub fn re(pattern: &str) -> Regex {
    // Python `re` has no backtrack cap; fancy-regex stops at 1M steps by default, which a long
    // run of dots before a non-space (e.g. "....다") already exceeds. Raise the cap far past any
    // real document so the same text that Python counts is counted here too.
    fancy_regex::RegexBuilder::new(&translate(pattern))
        .backtrack_limit(BACKTRACK_LIMIT)
        .build()
        .unwrap_or_else(|e| panic!("pattern {pattern:?}: {e}"))
}

/// `len(re.findall(rx, text))`.
pub fn count(rx: &Regex, text: &str) -> usize {
    rx.find_iter(text).fold(0, |n, m| {
        m.expect("regex backtrack limit");
        n + 1
    })
}

/// `bool(rx.search(text))`.
pub fn search(rx: &Regex, text: &str) -> bool {
    rx.is_match(text).expect("regex backtrack limit")
}

/// `bool(rx.match(text))`: a match that starts at 0.
pub fn match_start(rx: &Regex, text: &str) -> bool {
    rx.find(text)
        .expect("regex backtrack limit")
        .is_some_and(|m| m.start() == 0)
}

/// `[m.group() for m in rx.finditer(text)]`.
pub fn findall(rx: &Regex, text: &str) -> Vec<String> {
    rx.find_iter(text)
        .map(|m| m.expect("regex backtrack limit").as_str().to_string())
        .collect()
}

/// `statistics.mean(ints)`: an int when the exact mean is whole, otherwise the correctly
/// rounded float.
pub enum Mean {
    Int(u64),
    Float(f64),
}

pub fn mean(values: &[usize]) -> Mean {
    let sum: u64 = values.iter().map(|&v| v as u64).sum();
    let n = values.len() as u64;
    if sum.is_multiple_of(n) {
        Mean::Int(sum / n)
    } else {
        Mean::Float(sum as f64 / n as f64)
    }
}

impl Mean {
    pub fn as_f64(&self) -> f64 {
        match *self {
            Mean::Int(i) => i as f64,
            Mean::Float(f) => f,
        }
    }
}

fn gcd(mut a: u128, mut b: u128) -> u128 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn bit_length(x: u128) -> i64 {
    (128 - x.leading_zeros()) as i64
}

/// `statistics.pstdev(ints)`: the correctly rounded square root of the exact population
/// variance, by the same steps as `statistics._float_sqrt_of_frac`.
pub fn pstdev(values: &[usize]) -> f64 {
    let n = values.len() as u128;
    let sx: u128 = values.iter().map(|&v| v as u128).sum();
    let sxx: u128 = values.iter().map(|&v| (v as u128) * (v as u128)).sum();
    // mss = (n*sxx - sx^2) / n^2, reduced like a Fraction.
    let (num, den) = (n * sxx - sx * sx, n * n);
    let g = gcd(num, den).max(1);
    let (num, den) = (num / g, den / g);

    const SQRT_BIT_WIDTH: i64 = 2 * 53 + 3;
    let q = (bit_length(num) - bit_length(den) - SQRT_BIT_WIDTH).div_euclid(2);
    assert!(q < 0, "variance too large for the port");
    let shift = (-2 * q) as u32;
    // Q = (num << shift) // den and whether the division was exact, without overflowing:
    // long division one bit at a time; the remainder stays below den.
    let (mut quot, mut rem) = (num / den, num % den);
    for _ in 0..shift {
        rem <<= 1;
        quot <<= 1;
        if rem >= den {
            rem -= den;
            quot |= 1;
        }
    }
    let a = quot.isqrt();
    let rto = a | u128::from(!(rem == 0 && a * a == quot));
    // rto < 2^57, so `as f64` is the correctly rounded int-to-float; 2^-q scaling is exact.
    rto as f64 / f64::from_bits(((1023 - q) as u64) << 52)
}

/// Python `round(x, ndigits)` for a float: correctly rounded, ties to even.
pub fn round(x: f64, ndigits: usize) -> f64 {
    format!("{x:.ndigits$}")
        .parse()
        .expect("formatted float parses")
}

/// Python `repr(float)`.
pub fn float_repr(x: f64) -> String {
    assert!(x.is_finite(), "non-finite float {x}");
    let sci = format!("{x:e}"); // shortest round-trip digits, e.g. "-1.25e-5"
    let (mant, exp) = sci.split_once('e').expect("LowerExp has an exponent");
    let exp: i32 = exp.parse().expect("exponent is an integer");
    let (sign, mant) = mant.strip_prefix('-').map_or(("", mant), |m| ("-", m));
    let digits: String = mant.chars().filter(|&c| c != '.').collect();
    if (-4..16).contains(&exp) {
        let point = exp + 1; // digits before the decimal point
        let body = if point <= 0 {
            format!("0.{}{}", "0".repeat((-point) as usize), digits)
        } else if point as usize >= digits.len() {
            format!("{}{}.0", digits, "0".repeat(point as usize - digits.len()))
        } else {
            format!(
                "{}.{}",
                &digits[..point as usize],
                &digits[point as usize..]
            )
        };
        format!("{sign}{body}")
    } else {
        let mant = if digits.len() == 1 {
            digits
        } else {
            format!("{}.{}", &digits[..1], &digits[1..])
        };
        let esign = if exp < 0 { '-' } else { '+' };
        format!("{sign}{mant}e{esign}{:02}", exp.abs())
    }
}

/// `json.dumps(s, ensure_ascii=False)`.
pub fn json_str(s: &str, out: &mut String) {
    out.push('"');
    for c in s.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            '\u{8}' => out.push_str("\\b"),
            '\u{c}' => out.push_str("\\f"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out.push('"');
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn round_matches_python_including_ties() {
        // python3 -c "print(round(0.0625,3), round(0.125,2), round(2.675,2), round(1/3,3))"
        assert_eq!(round(0.0625, 3), 0.062);
        assert_eq!(round(0.125, 2), 0.12);
        assert_eq!(round(2.675, 2), 2.67);
        assert_eq!(round(1.0 / 3.0, 3), 0.333);
    }

    #[test]
    fn float_repr_matches_python() {
        for (x, want) in [
            (0.0, "0.0"),
            (1.0, "1.0"),
            (0.1, "0.1"),
            (12.5, "12.5"),
            (0.0001, "0.0001"),
            (0.00001, "1e-05"),
            (1.5e16, "1.5e+16"),
            (1e15, "1000000000000000.0"),
            (123.456, "123.456"),
        ] {
            assert_eq!(float_repr(x), want, "{x}");
        }
    }

    #[test]
    fn pstdev_is_correctly_rounded() {
        // python3 -c "import statistics as s; print([repr(s.pstdev(v)) for v in ([1,2],[3,7,7,19],[5,5],[2,3,9,14,1])])"
        assert_eq!(pstdev(&[1, 2]), 0.5);
        assert_eq!(pstdev(&[3, 7, 7, 19]), 6.0);
        assert_eq!(pstdev(&[5, 5]), 0.0);
        assert_eq!(float_repr(pstdev(&[2, 3, 9, 14, 1])), "4.955804677345547");
    }

    #[test]
    fn splitlines_and_strip_follow_python() {
        assert_eq!(
            splitlines("a\r\nb\rc\u{2028}d\u{1c}e\n"),
            ["a", "b", "c", "d", "e"]
        );
        assert_eq!(splitlines("a\n\nb"), ["a", "", "b"]);
        assert_eq!(strip("\u{1f} x \u{3000}"), "x");
    }

    #[test]
    fn translated_space_class_includes_python_separators() {
        assert!(search(&re(r"a\sb"), "a\u{1f}b"));
        assert!(!search(&re(r"[^.\s]x"), "\u{1f}x"));
        assert!(search(&re(r"a$"), "a\n"));
        assert!(!search(&re(r"a$"), "a\n\n"));
    }

    #[test]
    fn json_str_escapes_like_python() {
        let mut s = String::new();
        json_str("\"\\\n\u{1}é\u{7f}", &mut s);
        assert_eq!(s, "\"\\\"\\\\\\n\\u0001é\u{7f}\"");
    }
}
