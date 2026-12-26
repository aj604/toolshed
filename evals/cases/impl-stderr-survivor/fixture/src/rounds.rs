//! One file per finished round, so a restarted worker knows where it was.

use std::{fs, io, path::PathBuf};

use crate::files::write_new;

pub struct Round {
    folder: PathBuf,
}

impl Round {
    pub fn in_folder(folder: PathBuf) -> io::Result<Self> {
        fs::create_dir_all(&folder)?;
        Ok(Self { folder })
    }

    /// Records a finished round. The first record wins: a second worker finishing the same round changes nothing.
    pub fn record(&self, number: u32, pages: &[String]) -> io::Result<()> {
        write_new(&self.folder.join(format!("{number}.round")), pages.join("\n").as_bytes())
    }

    /// The number of the last round, or 0.
    pub fn last(&self) -> u32 {
        let Ok(entries) = fs::read_dir(&self.folder) else { return 0 };
        entries.flatten().filter_map(|e| e.path().file_stem()?.to_str()?.parse().ok()).max().unwrap_or(0)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_first_record_of_a_round_wins() {
        let folder = std::env::temp_dir().join(format!("almanac-rounds-{}", std::process::id()));
        let rounds = Round::in_folder(folder.clone()).unwrap();
        assert_eq!(rounds.last(), 0);
        rounds.record(4, &["moon".into()]).unwrap();
        rounds.record(4, &["frost".into()]).unwrap();
        assert_eq!(rounds.last(), 4);
        assert_eq!(fs::read_to_string(folder.join("4.round")).unwrap(), "moon");
        fs::remove_dir_all(folder).unwrap();
    }
}
