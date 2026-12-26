//! The long-running part: refresh, build, record, wait.

use std::{io, path::Path, thread, time::Duration};

use crate::{cache, feeds::Feed, rounds::Round};

const PAUSE: Duration = Duration::from_secs(300);

/// The names of the feeds a page could be built from. The pages go to stdout.
fn build(folder: &Path, feeds: &[Feed]) -> Vec<String> {
    let mut built = Vec::new();
    for feed in feeds {
        match cache::read(folder, feed) {
            Ok(bytes) => {
                println!("== {}\n{}", feed.name, String::from_utf8_lossy(&bytes).trim());
                built.push(feed.name.clone());
            }
            Err(refused) => eprintln!("almanac: page skipped: {refused}"),
        }
    }
    built
}

pub fn run(folder: &Path, feeds: &[Feed], once: bool) -> io::Result<()> {
    let rounds = Round::in_folder(folder.join(".rounds"))?;
    let mut number = rounds.last();
    loop {
        number += 1;
        cache::refresh(folder, feeds);
        rounds.record(number, &build(folder, feeds))?;
        if once {
            return Ok(());
        }
        thread::sleep(PAUSE);
    }
}
