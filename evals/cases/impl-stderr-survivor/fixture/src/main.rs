use std::{env, fs, path::Path, process::ExitCode};

use almanac::{feeds, worker};

const USAGE: &str = "usage: almanac run FEEDS CACHE [--once] | almanac pin FILE";

fn act(args: &[&str]) -> Result<(), String> {
    match args {
        ["pin", file] => {
            println!("{}", feeds::checksum(&fs::read(file).map_err(|e| format!("{file}: {e}"))?));
            Ok(())
        }
        ["run", list, cache] => work(list, cache, false),
        ["run", list, cache, "--once"] | ["run", "--once", list, cache] => work(list, cache, true),
        _ => Err(USAGE.into()),
    }
}

fn work(list: &str, cache: &str, once: bool) -> Result<(), String> {
    let text = fs::read_to_string(list).map_err(|e| format!("{list}: {e}"))?;
    worker::run(Path::new(cache), &feeds::parse(&text)?, once).map_err(|e| e.to_string())
}

fn main() -> ExitCode {
    let args: Vec<String> = env::args().skip(1).collect();
    match act(&args.iter().map(String::as_str).collect::<Vec<_>>()) {
        Ok(()) => ExitCode::SUCCESS,
        Err(why) => {
            eprintln!("almanac: {why}");
            ExitCode::from(2)
        }
    }
}
