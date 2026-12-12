//! Rust port of `clarity-ko/scripts/prose_stats_ko.py`: `analyze(text)` and `report(stats)`.
//! Lists and patterns come from `data/lists.json` (see `lists.rs`); this file holds only the
//! counting steps, in the order the Python script runs them.

mod lists;
pub mod py;
mod wasm;

use std::collections::BTreeSet;
use std::sync::OnceLock;

use fancy_regex::Regex;

use lists::Lists;
use py::{count, head, search};

/// `statistics.mean` keeps an int when the mean is whole, and `round(int, 1)` keeps it an int.
pub enum Num {
    Int(u64),
    Float(f64),
}

pub enum Item {
    Count(usize),
    List(Vec<String>),
}

pub struct Stats {
    pub eojeols: usize,
    pub sentences: usize,
    pub paragraphs: usize,
    pub hangul_share: f64,
    pub body_sentence_cv: f64,
    pub all_sentence_cv: f64,
    pub short_line_share: f64,
    pub paragraph_eojeol_cv: f64,
    pub mean_body_sentence_eojeols: Num,
    pub hedge_booster_per_100: f64,
    pub hedge_per_100: f64,
    pub booster_per_100: f64,
    pub anchors_per_100: f64,
    pub signpost_opener_share: f64,
    pub high_signal_clusters: Vec<(&'static str, Vec<String>)>,
    pub look_here: Vec<(&'static str, Item)>,
}

/// Patterns written inside the Python functions rather than as module constants.
struct Inline {
    paragraph_break: Regex,     // re.split(r"\n\s*\n", text)
    trailing_non_hangul: Regex, // re.sub(r"[^<Hangul syllables>]+$", "", s)
    digit: Regex,               // re.search(r"\d", s)
}

fn inline() -> &'static Inline {
    static INLINE: OnceLock<Inline> = OnceLock::new();
    INLINE.get_or_init(|| Inline {
        paragraph_break: py::re(r"\n\s*\n"),
        trailing_non_hangul: py::re(r"[^\x{AC00}-\x{D7A3}]+$"),
        digit: py::re(r"\d"),
    })
}

fn sentences(l: &Lists, text: &str) -> Vec<String> {
    let mut out = Vec::new();
    for line in py::splitlines(text) {
        let line = py::strip(line);
        if line.is_empty() {
            continue;
        }
        let mut start = 0;
        for m in l.sent_end.find_iter(line) {
            let end = m.expect("regex backtrack limit").end();
            let piece = py::strip(&line[start..end]);
            if !piece.is_empty() {
                out.push(piece.to_string());
            }
            start = end;
        }
        let tail = py::strip(&line[start..]);
        if !tail.is_empty() {
            out.push(tail.to_string());
        }
    }
    out
}

fn paragraphs(text: &str) -> Vec<&str> {
    let mut pieces = Vec::new();
    let mut start = 0;
    for m in inline().paragraph_break.find_iter(text) {
        let m = m.expect("regex backtrack limit");
        pieces.push(&text[start..m.start()]);
        start = m.end();
    }
    pieces.push(&text[start..]);
    pieces
        .into_iter()
        .map(py::strip)
        .filter(|p| !p.is_empty())
        .collect()
}

fn eojeols(l: &Lists, s: &str) -> usize {
    count(&l.eojeol_re, s)
}

fn cv(values: &[usize]) -> f64 {
    let vals: Vec<usize> = values.iter().copied().filter(|&v| v > 0).collect();
    if vals.len() < 2 {
        return 0.0;
    }
    let mean = py::mean(&vals).as_f64();
    if mean != 0.0 {
        py::pstdev(&vals) / mean
    } else {
        0.0
    }
}

fn any_search(rxs: &[Regex], s: &str) -> bool {
    rxs.iter().any(|rx| search(rx, s))
}

fn any_in(phrases: &[String], s: &str) -> bool {
    phrases.iter().any(|p| s.contains(p.as_str()))
}

fn phrase_hits(text: &str, phrases: &[String]) -> Vec<String> {
    let hits: BTreeSet<&str> = phrases
        .iter()
        .map(String::as_str)
        .filter(|p| text.contains(p))
        .collect();
    hits.into_iter().map(str::to_string).collect()
}

fn regex_sentences(sents: &[String], patterns: &[Regex]) -> Vec<String> {
    sents
        .iter()
        .filter(|s| any_search(patterns, s))
        .map(|s| head(s, 90).to_string())
        .collect()
}

fn split_contrasts(l: &Lists, sents: &[String]) -> (Vec<String>, Vec<String>) {
    let (mut pivots, mut earned) = (Vec::new(), Vec::new());
    for s in sents {
        if !any_search(&l.contrastive, s) {
            continue;
        }
        let plain = eojeols(l, s) <= l.pivot_max_eojeol && !search(&l.causal_re, s);
        let bucket = if plain && !search(&l.additive_re, s) {
            &mut pivots
        } else {
            &mut earned
        };
        bucket.push(head(s, 90).to_string());
    }
    (pivots, earned)
}

fn importance_claims(l: &Lists, sents: &[String]) -> Vec<String> {
    sents
        .iter()
        .filter(|s| {
            let always = any_in(&l.importance, s);
            let unsupported = any_search(&l.importance_bare, s)
                && !search(&inline().digit, s)
                && !search(&l.causal_re, s);
            always || unsupported
        })
        .map(|s| head(s, 90).to_string())
        .collect()
}

fn unsourced(l: &Lists, sents: &[String]) -> Vec<String> {
    sents
        .iter()
        .filter(|s| any_in(&l.vague_attribution, s) && !search(&inline().digit, s))
        .map(|s| head(s, 90).to_string())
        .collect()
}

/// `re.sub(r"[^<Hangul syllables>]+$", "", s)` in ending_key and fragment_runs
fn strip_trailing_non_hangul(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    let mut start = 0;
    for m in inline().trailing_non_hangul.find_iter(s) {
        let m = m.expect("regex backtrack limit");
        out.push_str(&s[start..m.start()]);
        start = m.end();
    }
    out.push_str(&s[start..]);
    out
}

fn ending_key(sentence: &str) -> String {
    let core = strip_trailing_non_hangul(sentence);
    let n = py::len(&core);
    if n >= 3 {
        core.chars().skip(n - 3).collect()
    } else {
        String::new()
    }
}

fn same_ending_runs(l: &Lists, sents: &[String]) -> Vec<String> {
    let keys: Vec<String> = sents.iter().map(|s| ending_key(s)).collect();
    let (mut runs, mut i) = (Vec::new(), 0);
    while i < sents.len() {
        let key = &keys[i];
        let mut j = i + 1;
        while !key.is_empty() && j < sents.len() && keys[j] == *key {
            j += 1;
        }
        if !key.is_empty() && j - i >= l.same_ending_run {
            runs.push(format!(
                "「{key}」 {}문장 연속: {}",
                j - i,
                head(&sents[i], 60)
            ));
        }
        i = j;
    }
    runs
}

fn fragment_runs(l: &Lists, sents: &[String]) -> Vec<String> {
    let (mut runs, mut buf) = (Vec::new(), Vec::<&str>::new());
    for s in sents.iter().map(String::as_str).chain([""]) {
        let core = strip_trailing_non_hangul(s);
        let is_fragment = !core.is_empty()
            && eojeols(l, s) <= l.fragment_max_eojeol
            && s.chars().last().is_some_and(|c| ".!?".contains(c))
            && core
                .chars()
                .last()
                .is_some_and(|c| !l.sentence_final.contains(&c));
        if is_fragment {
            buf.push(s);
            continue;
        }
        if buf.len() >= 2 {
            runs.push(head(&buf.join(" "), 110).to_string());
        }
        buf.clear();
    }
    runs
}

fn signpost_of(l: &Lists, sentence: &str) -> bool {
    l.signposts.iter().any(|word| {
        sentence.strip_prefix(word.as_str()).is_some_and(|rest| {
            let next = head(rest, 1);
            next.is_empty() || !py::match_start(&l.hangul_re, next)
        })
    })
}

fn per_100(n: usize, n_words: usize) -> f64 {
    py::round(n as f64 / n_words as f64 * 100.0, 2)
}

fn share(n: usize, of: usize) -> f64 {
    if of == 0 {
        0.0
    } else {
        py::round(n as f64 / of as f64, 3)
    }
}

pub fn analyze(text: &str) -> Stats {
    let l = lists::get();
    let sents = sentences(l, text);
    let paras = paragraphs(text);
    let n_eojeols = eojeols(l, text);
    let n_words = n_eojeols.max(1);

    let sent_lens: Vec<usize> = sents.iter().map(|s| eojeols(l, s)).collect();
    let body_lens: Vec<usize> = sent_lens
        .iter()
        .copied()
        .filter(|&n| n >= l.body_min_eojeol)
        .collect();
    let n_short = sent_lens.iter().filter(|&&n| n < l.body_min_eojeol).count();

    let n_hedge: usize = l.hedges.iter().map(|rx| count(rx, text)).sum();
    let n_boost: usize = l
        .boosters
        .iter()
        .map(|b| text.matches(b.as_str()).count())
        .sum();

    let co_occur: Vec<String> = sents
        .iter()
        .filter(|s| any_search(&l.hedges, s) && any_in(&l.boosters, s))
        .map(|s| head(s, 110).to_string())
        .collect();

    let signpost_openers: Vec<String> = sents
        .iter()
        .filter(|s| signpost_of(l, s))
        .map(|s| head(s, 90).to_string())
        .collect();

    let n_hangul = count(&l.hangul_re, text);
    let n_latin = count(&l.latin_re, text);
    let hangul_share = if n_hangul + n_latin > 0 {
        py::round(n_hangul as f64 / (n_hangul + n_latin) as f64, 3)
    } else {
        0.0
    };

    let anchors =
        count(&l.num_re, text) + count(&l.quote_re, text) + count(&l.latin_token_re, text);

    let (pivots, long_contrasts) = split_contrasts(l, &sents);

    let translationese: Vec<String> = l
        .translationese
        .iter()
        .filter_map(|(label, rx)| {
            let n = count(rx, text);
            (n > 0).then(|| format!("{label} ×{n}"))
        })
        .collect();

    let triads: Vec<String> = l
        .triad
        .captures_iter(text)
        .map(|c| {
            let c = c.expect("regex backtrack limit");
            (1..=3)
                .map(|i| c.get(i).map_or("", |m| m.as_str()))
                .collect::<Vec<_>>()
                .join(" / ")
        })
        .take(25)
        .collect();

    let mut by_length: Vec<(&String, usize)> =
        sents.iter().zip(sent_lens.iter().copied()).collect();
    by_length.sort_by_key(|&(_, n)| std::cmp::Reverse(n)); // stable, like sorted(key=-n)
    let overloaded: Vec<String> = by_length
        .into_iter()
        .filter(|&(_, n)| n > l.overload_eojeol)
        .map(|(t, n)| format!("({n}어절) {}", head(t, 96)))
        .collect();

    let mut stock_openers = phrase_hits(text, &l.stock_openers);
    stock_openers.extend(regex_sentences(&sents, &l.meta_re));
    let mut stock_closers = phrase_hits(text, &l.stock_closers);
    stock_closers.extend(regex_sentences(&sents, &l.closer_re));

    let mean_body_sentence_eojeols = if body_lens.is_empty() {
        Num::Float(0.0)
    } else {
        match py::mean(&body_lens) {
            py::Mean::Int(i) => Num::Int(i),
            py::Mean::Float(f) => Num::Float(py::round(f, 1)),
        }
    };

    let para_lens: Vec<usize> = paras.iter().map(|p| eojeols(l, p)).collect();

    Stats {
        eojeols: n_eojeols,
        sentences: sents.len(),
        paragraphs: paras.len(),
        hangul_share,
        body_sentence_cv: py::round(cv(&body_lens), 3),
        all_sentence_cv: py::round(cv(&sent_lens), 3),
        short_line_share: share(n_short, sent_lens.len()),
        paragraph_eojeol_cv: py::round(cv(&para_lens), 3),
        mean_body_sentence_eojeols,
        hedge_booster_per_100: per_100(n_hedge + n_boost, n_words),
        hedge_per_100: per_100(n_hedge, n_words),
        booster_per_100: per_100(n_boost, n_words),
        anchors_per_100: per_100(anchors, n_words),
        signpost_opener_share: share(signpost_openers.len(), sents.len()),
        high_signal_clusters: vec![
            ("hedge_booster_same_sentence", co_occur),
            (
                "participial_openers",
                sents
                    .iter()
                    .filter(|s| py::match_start(&l.adverbial_openers, s))
                    .map(|s| head(s, 90).to_string())
                    .collect(),
            ),
            ("contrastive_pivots", pivots),
            ("fragment_runs", fragment_runs(l, &sents)),
            ("same_ending_runs", same_ending_runs(l, &sents)),
        ],
        look_here: vec![
            ("vague_attribution", Item::List(unsourced(l, &sents))),
            ("long_contrasts", Item::List(long_contrasts)),
            (
                "importance_claims",
                Item::List(importance_claims(l, &sents)),
            ),
            (
                "copula_displacement",
                Item::List(py::findall(&l.copula, text)),
            ),
            (
                "false_agency",
                Item::List(py::findall(&l.false_agency, text)),
            ),
            (
                "signpost_openers",
                Item::List(signpost_openers.into_iter().take(25).collect()),
            ),
            ("triads", Item::List(triads)),
            ("translationese", Item::List(translationese)),
            (
                "comma_after_connective",
                Item::Count(count(&l.comma_after_connective, text)),
            ),
            ("dash_count", Item::Count(count(&l.dash_re, text))),
            (
                "multi_dash_sentences",
                Item::List(
                    sents
                        .iter()
                        .filter(|s| count(&l.dash_re, s) >= 2)
                        .map(|s| head(s, 110).to_string())
                        .collect(),
                ),
            ),
            ("overloaded_sentences", Item::List(overloaded)),
            ("stock_openers", Item::List(stock_openers)),
            ("stock_closers", Item::List(stock_closers)),
            ("model_lexis", Item::List(phrase_hits(text, &l.lexis))),
            ("chatbot_residue", Item::List(phrase_hits(text, &l.chatbot))),
        ],
    }
}

// ---------------------------------------------------------------- json.dumps(indent=2)

enum J<'a> {
    Obj(Vec<(&'a str, J<'a>)>),
    List(&'a [String]),
    Int(u64),
    Float(f64),
}

fn write_json(v: &J, level: usize, out: &mut String) {
    let pad = |n: usize| "  ".repeat(n);
    match v {
        J::Int(i) => out.push_str(&i.to_string()),
        J::Float(f) => out.push_str(&py::float_repr(*f)),
        J::List([]) => out.push_str("[]"),
        J::List(items) => {
            out.push('[');
            for (k, item) in items.iter().enumerate() {
                out.push_str(if k == 0 { "\n" } else { ",\n" });
                out.push_str(&pad(level + 1));
                py::json_str(item, out);
            }
            out.push('\n');
            out.push_str(&pad(level));
            out.push(']');
        }
        J::Obj(fields) if fields.is_empty() => out.push_str("{}"),
        J::Obj(fields) => {
            out.push('{');
            for (k, (key, value)) in fields.iter().enumerate() {
                out.push_str(if k == 0 { "\n" } else { ",\n" });
                out.push_str(&pad(level + 1));
                py::json_str(key, out);
                out.push_str(": ");
                write_json(value, level + 1, out);
            }
            out.push('\n');
            out.push_str(&pad(level));
            out.push('}');
        }
    }
}

impl Stats {
    /// `json.dumps(analyze(text), indent=2, ensure_ascii=False)`
    pub fn to_json(&self) -> String {
        let int = |n: usize| J::Int(n as u64);
        let tree = J::Obj(vec![
            (
                "size",
                J::Obj(vec![
                    ("eojeols", int(self.eojeols)),
                    ("sentences", int(self.sentences)),
                    ("paragraphs", int(self.paragraphs)),
                    ("hangul_share", J::Float(self.hangul_share)),
                ]),
            ),
            (
                "cadence",
                J::Obj(vec![
                    ("body_sentence_cv", J::Float(self.body_sentence_cv)),
                    ("all_sentence_cv", J::Float(self.all_sentence_cv)),
                    ("short_line_share", J::Float(self.short_line_share)),
                    ("paragraph_eojeol_cv", J::Float(self.paragraph_eojeol_cv)),
                    (
                        "mean_body_sentence_eojeols",
                        match self.mean_body_sentence_eojeols {
                            Num::Int(i) => J::Int(i),
                            Num::Float(f) => J::Float(f),
                        },
                    ),
                ]),
            ),
            (
                "density",
                J::Obj(vec![
                    (
                        "hedge_booster_per_100",
                        J::Float(self.hedge_booster_per_100),
                    ),
                    ("hedge_per_100", J::Float(self.hedge_per_100)),
                    ("booster_per_100", J::Float(self.booster_per_100)),
                    ("anchors_per_100", J::Float(self.anchors_per_100)),
                    (
                        "signpost_opener_share",
                        J::Float(self.signpost_opener_share),
                    ),
                ]),
            ),
            (
                "high_signal_clusters",
                J::Obj(
                    self.high_signal_clusters
                        .iter()
                        .map(|(k, v)| (*k, J::List(v)))
                        .collect(),
                ),
            ),
            (
                "look_here",
                J::Obj(
                    self.look_here
                        .iter()
                        .map(|(k, v)| {
                            (
                                *k,
                                match v {
                                    Item::Count(n) => int(*n),
                                    Item::List(items) => J::List(items),
                                },
                            )
                        })
                        .collect(),
                ),
            ),
        ]);
        let mut out = String::new();
        write_json(&tree, 0, &mut out);
        out
    }
}

// ---------------------------------------------------------------- report

fn push_items(lines: &mut Vec<String>, label: &str, key: &str, items: &[String]) {
    lines.push(format!("  {label} {key} ({})", items.len()));
    for item in items.iter().take(8) {
        lines.push(format!("      {item}"));
    }
    if items.len() > 8 {
        lines.push(format!("      ... {} 개 더", items.len() - 8));
    }
}

/// `report(stats)`
pub fn report(s: &Stats) -> String {
    let l = lists::get();
    let f = py::float_repr;
    let mut lines: Vec<String> = Vec::new();
    lines.push(format!(
        "{} 어절, {} 문장, {} 문단",
        s.eojeols, s.sentences, s.paragraphs
    ));
    if s.hangul_share < 0.3 {
        lines.push(
            "  알림: 한글 비율이 낮다. 영어 글이면 clarity 의 scripts/prose_stats.py 를 쓴다."
                .into(),
        );
    }
    if s.eojeols < l.short_text_eojeol {
        lines.push(format!(
            "  알림: {} 어절 미만이다. 이 길이에서는 리듬과 밀도 숫자가 흔들린다.",
            l.short_text_eojeol
        ));
    }
    lines.push(String::new());
    lines.push("측정값(있는 그대로의 숫자, 목표가 아님)".into());
    lines.push(format!(
        "  본문 문장 길이 변동  body_sentence_cv       {}",
        f(s.body_sentence_cv)
    ));
    lines.push(format!(
        "  짧은 줄 비율         short_line_share       {}",
        f(s.short_line_share)
    ));
    lines.push(format!(
        "  완곡 / 100어절       hedge_per_100          {}",
        f(s.hedge_per_100)
    ));
    lines.push(format!(
        "  강조 / 100어절       booster_per_100        {}",
        f(s.booster_per_100)
    ));
    lines.push(format!(
        "  닻 / 100어절         anchors_per_100        {}",
        f(s.anchors_per_100)
    ));
    lines.push(format!(
        "  문두 접속 비율       signpost_opener_share  {}",
        f(s.signpost_opener_share)
    ));
    lines.push("  같은 글의 앞뒤 판끼리 견준다. 초안을 어떤 표준 값과 견주지 않는다.".into());
    lines.push("  닻 = 숫자 · 따옴표 인용 · 로마자 표기(이름 · 용어).".into());
    if s.short_line_share > 0.15 {
        lines.push(format!(
            "  알림: {} 어절 미만인 줄이 많다. 제목 · 목록 줄이면 본문 문장 길이 변동만 본다.",
            l.body_min_eojeol
        ));
    }

    lines.push(String::new());
    lines.push("강한 신호(앞뒤 문맥에서 확인)".into());
    for (key, items) in &s.high_signal_clusters {
        push_items(&mut lines, l.label(key), key, items);
    }

    lines.push(String::new());
    lines.push("살필 자리(가설이지 판정이 아님)".into());
    for (key, item) in &s.look_here {
        match item {
            Item::Count(n) => lines.push(format!("  {} {key}: {n}", l.label(key))),
            Item::List(items) if items.is_empty() => {}
            Item::List(items) => push_items(&mut lines, l.label(key), key, items),
        }
    }

    lines.push(String::new());
    lines.push("종합 점수는 일부러 없다. 숫자는 볼 자리를 찾아 줄 뿐 글을 채점하지 않는다.".into());
    lines.push(
        "글이 좋은지, 할 말이 있는지는 이 숫자로 알 수 없다. 그 문단을 읽고 판단한다.".into(),
    );
    lines.join("\n")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn empty_text_has_zero_sizes_and_both_outputs_render() {
        let s = analyze("");
        assert_eq!((s.eojeols, s.sentences, s.paragraphs), (0, 0, 0));
        assert!(
            s.to_json()
                .starts_with("{\n  \"size\": {\n    \"eojeols\": 0,")
        );
        assert!(report(&s).starts_with("0 "));
    }

    #[test]
    fn sentences_split_after_closing_quotes_only_before_space() {
        let l = lists::get();
        assert_eq!(
            sentences(l, "A.\u{201d} B? C.D\n\n E…"),
            ["A.\u{201d}", "B?", "C.D", "E…"]
        );
    }

    #[test]
    fn whole_mean_stays_an_int_in_json() {
        let s = analyze("one two three four five. six seven eight nine ten eleven twelve.");
        // body lens 5 and 7 -> mean 6, printed as `6` by Python, not `6.0`.
        assert!(s.to_json().contains("\"mean_body_sentence_eojeols\": 6\n"));
    }
}
