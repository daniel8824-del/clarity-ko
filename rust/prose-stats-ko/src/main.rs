//! `prose-stats-ko <file|-> [--json]`, the same command line as prose_stats_ko.py.

use std::io::Read;
use std::process::ExitCode;

const USAGE: &str = "Usage:
    prose-stats-ko draft.txt
    prose-stats-ko draft.txt --json
    python3 <clarity>/scripts/strip_markdown.py draft.md | prose-stats-ko -";

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let as_json = args.iter().any(|a| a == "--json");
    let Some(path) = args.iter().find(|a| !a.starts_with("--")) else {
        println!("{USAGE}");
        return ExitCode::FAILURE;
    };
    let mut bytes = Vec::new();
    let read = if path == "-" {
        std::io::stdin().read_to_end(&mut bytes).map(|_| ())
    } else {
        std::fs::read(path).map(|b| bytes = b)
    };
    if let Err(e) = read {
        eprintln!("{path}: {e}");
        return ExitCode::FAILURE;
    }
    let Ok(text) = String::from_utf8(bytes) else {
        eprintln!("{path}: not UTF-8");
        return ExitCode::FAILURE;
    };
    // Python reads text files with universal newlines: \r\n and \r become \n.
    let text = text.replace("\r\n", "\n").replace('\r', "\n");

    let stats = prose_stats_ko::analyze(&text);
    if as_json {
        println!("{}", stats.to_json());
    } else {
        println!("{}", prose_stats_ko::report(&stats));
    }
    ExitCode::SUCCESS
}
