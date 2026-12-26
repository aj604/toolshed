//! The feeds file, and the checksum that pins a feed.

use std::path::PathBuf;

#[derive(Clone, Debug, PartialEq)]
pub struct Feed {
    pub name: String,
    pub pin: String,
    pub source: PathBuf,
}

/// FNV-1a, in hex. It catches damage, not tampering.
pub fn checksum(bytes: &[u8]) -> String {
    let hash = bytes.iter().fold(0xcbf2_9ce4_8422_2325_u64, |h, b| (h ^ u64::from(*b)).wrapping_mul(0x0100_0000_01b3));
    format!("{hash:016x}")
}

/// One feed per line: name, pin, source. Blank lines and `#` comments are skipped.
pub fn parse(text: &str) -> Result<Vec<Feed>, String> {
    let mut feeds = Vec::new();
    for (n, line) in text.lines().enumerate() {
        let line = line.trim();
        if line.is_empty() || line.starts_with('#') {
            continue;
        }
        let mut words = line.splitn(3, ' ');
        match (words.next(), words.next(), words.next()) {
            (Some(name), Some(pin), Some(source)) => feeds.push(Feed { name: name.into(), pin: pin.into(), source: source.into() }),
            _ => return Err(format!("line {}: expected a name, a pin and a source", n + 1)),
        }
    }
    Ok(feeds)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_names_pins_and_sources() {
        let feeds = parse("# coast\ntides 00ff /mnt/feeds/high tides.txt\n\n").unwrap();
        assert_eq!(feeds, [Feed { name: "tides".into(), pin: "00ff".into(), source: "/mnt/feeds/high tides.txt".into() }]);
        assert_eq!(parse("tides 00ff").unwrap_err(), "line 1: expected a name, a pin and a source");
    }
}
