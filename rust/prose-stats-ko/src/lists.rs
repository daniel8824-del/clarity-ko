//! The habit lists, patterns, thresholds and labels, read from `data/lists.json`.
//! That file is written by `tools/export_lists.py` from the Python script's module
//! constants (and from that Python's own `\d` / `\s` sets); nothing here is typed in by hand.

use std::sync::OnceLock;

use fancy_regex::Regex;
use serde_json::{Map, Value};

use crate::py;

pub struct Lists {
    pub hedges: Vec<Regex>,
    pub boosters: Vec<String>,
    pub signposts: Vec<String>,
    pub contrastive: Vec<Regex>,
    pub vague_attribution: Vec<String>,
    pub importance: Vec<String>,
    pub importance_bare: Vec<Regex>,
    pub meta_re: Vec<Regex>,
    pub closer_re: Vec<Regex>,
    pub copula: Regex,
    pub adverbial_openers: Regex,
    pub false_agency: Regex,
    pub stock_openers: Vec<String>,
    pub stock_closers: Vec<String>,
    pub lexis: Vec<String>,
    pub chatbot: Vec<String>,
    pub translationese: Vec<(String, Regex)>,
    pub comma_after_connective: Regex,
    pub triad: Regex,
    pub sent_end: Regex,
    pub eojeol_re: Regex,
    pub hangul_re: Regex,
    pub latin_re: Regex,
    pub latin_token_re: Regex,
    pub dash_re: Regex,
    pub num_re: Regex,
    pub quote_re: Regex,
    pub causal_re: Regex,
    pub additive_re: Regex,
    pub body_min_eojeol: usize,
    pub fragment_max_eojeol: usize,
    pub sentence_final: Vec<char>,
    pub overload_eojeol: usize,
    pub same_ending_run: usize,
    pub pivot_max_eojeol: usize,
    pub short_text_eojeol: usize,
    pub labels: Map<String, Value>,
}

/// What the exporting Python's `re` matches for `\d` and `\s` (= `str.isspace`).
pub struct PyChars {
    pub space: Vec<(char, char)>,
    /// Class bodies (`\x{30}-\x{39}...`) to splice into a translated pattern.
    pub digit_class: String,
    pub space_class: String,
}

const JSON: &str = include_str!("../data/lists.json");

fn root(key: &str) -> &'static Map<String, Value> {
    static ROOT: OnceLock<Value> = OnceLock::new();
    ROOT.get_or_init(|| serde_json::from_str(JSON).expect("data/lists.json is JSON"))[key]
        .as_object()
        .unwrap_or_else(|| panic!("data/lists.json lacks object {key}"))
}

pub fn python() -> &'static PyChars {
    static PY: OnceLock<PyChars> = OnceLock::new();
    PY.get_or_init(|| {
        let ranges = |name: &str| -> Vec<(char, char)> {
            let char_at = |v: &Value| {
                v.as_u64()
                    .and_then(|n| char::from_u32(n as u32))
                    .unwrap_or_else(|| panic!("python.{name} holds a non-char"))
            };
            root("python")[name]
                .as_array()
                .unwrap_or_else(|| panic!("python.{name} is not a list"))
                .iter()
                .map(|r| (char_at(&r[0]), char_at(&r[1])))
                .collect()
        };
        let body = |rs: &[(char, char)]| -> String {
            rs.iter()
                .map(|&(lo, hi)| format!("\\x{{{:X}}}-\\x{{{:X}}}", lo as u32, hi as u32))
                .collect()
        };
        let (digit, space) = (ranges("digit"), ranges("space"));
        PyChars {
            digit_class: body(&digit),
            space_class: body(&space),
            space,
        }
    })
}

pub fn get() -> &'static Lists {
    static LISTS: OnceLock<Lists> = OnceLock::new();
    LISTS.get_or_init(load)
}

fn load() -> Lists {
    let c = root("constants");
    let field = |name: &str| {
        c.get(name)
            .unwrap_or_else(|| panic!("lists.json lacks {name}"))
    };
    let string = |name: &str| {
        field(name)
            .as_str()
            .unwrap_or_else(|| panic!("{name} is not a string"))
    };
    let strings = |name: &str| -> Vec<String> {
        field(name)
            .as_array()
            .unwrap_or_else(|| panic!("{name} is not a list"))
            .iter()
            .map(|v| {
                v.as_str()
                    .unwrap_or_else(|| panic!("{name} item is not a string"))
                    .to_string()
            })
            .collect()
    };
    let regexes = |name: &str| strings(name).iter().map(|p| py::re(p)).collect();
    let regex = |name: &str| py::re(string(name));
    let int = |name: &str| {
        field(name)
            .as_u64()
            .unwrap_or_else(|| panic!("{name} is not an int")) as usize
    };
    let object = |name: &str| {
        field(name)
            .as_object()
            .unwrap_or_else(|| panic!("{name} is not a dict"))
            .clone()
    };

    Lists {
        hedges: regexes("HEDGES"),
        boosters: strings("BOOSTERS"),
        signposts: strings("SIGNPOSTS"),
        contrastive: regexes("CONTRASTIVE"),
        vague_attribution: strings("VAGUE_ATTRIBUTION"),
        importance: strings("IMPORTANCE"),
        importance_bare: regexes("IMPORTANCE_BARE"),
        meta_re: regexes("META_RE"),
        closer_re: regexes("CLOSER_RE"),
        copula: regex("COPULA"),
        adverbial_openers: regex("ADVERBIAL_OPENERS"),
        false_agency: regex("FALSE_AGENCY"),
        stock_openers: strings("STOCK_OPENERS"),
        stock_closers: strings("STOCK_CLOSERS"),
        lexis: strings("LEXIS"),
        chatbot: strings("CHATBOT"),
        translationese: object("TRANSLATIONESE")
            .into_iter()
            .map(|(label, p)| {
                let p = p.as_str().expect("TRANSLATIONESE value is a pattern");
                (label, py::re(p))
            })
            .collect(),
        comma_after_connective: regex("COMMA_AFTER_CONNECTIVE"),
        triad: regex("TRIAD"),
        sent_end: regex("SENT_END"),
        eojeol_re: regex("EOJEOL_RE"),
        hangul_re: regex("HANGUL_RE"),
        latin_re: regex("LATIN_RE"),
        latin_token_re: regex("LATIN_TOKEN_RE"),
        dash_re: regex("DASH_RE"),
        num_re: regex("NUM_RE"),
        quote_re: regex("QUOTE_RE"),
        causal_re: regex("CAUSAL_RE"),
        additive_re: regex("ADDITIVE_RE"),
        body_min_eojeol: int("BODY_MIN_EOJEOL"),
        fragment_max_eojeol: int("FRAGMENT_MAX_EOJEOL"),
        sentence_final: string("SENTENCE_FINAL").chars().collect(),
        overload_eojeol: int("OVERLOAD_EOJEOL"),
        same_ending_run: int("SAME_ENDING_RUN"),
        pivot_max_eojeol: int("PIVOT_MAX_EOJEOL"),
        short_text_eojeol: int("SHORT_TEXT_EOJEOL"),
        labels: object("LABELS"),
    }
}

impl Lists {
    pub fn label(&self, key: &str) -> &str {
        self.labels[key].as_str().expect("LABELS value is a string")
    }
}

#[cfg(test)]
mod tests {
    #[test]
    fn every_exported_pattern_compiles() {
        let l = super::get();
        assert!(!l.hedges.is_empty() && !l.translationese.is_empty() && !l.labels.is_empty());
    }
}
